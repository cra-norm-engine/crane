"""System assessment workflows against PostgreSQL, including approval bypasses."""

from copy import deepcopy
from hashlib import sha256
from uuid import uuid4

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError

from app.core.exceptions import ConflictException, ValidationException
from app.models.artifact import Artifact, ArtifactProductLink, ArtifactRevision
from app.models.enums import (
    ArtifactSourceType,
    EvidenceType,
    RiskAssessmentStatus,
    RiskItemStatus,
    RiskLevel,
)
from app.models.product import Product, ProductRelease
from app.models.release_gate import ReleaseGate
from app.models.risk_assessment import RiskAssessment
from app.models.user import User
from app.schemas.risk_assessment import (
    RiskAssessmentApproveRequest,
    RiskAssessmentCreate,
    RiskAssessmentDuplicateVersionRequest,
    RiskAssessmentUpdate,
)
from app.schemas.risk_item import RiskItemCreate, RiskItemUpdate
from app.schemas.system_risk import (
    CompositionSave,
    CoverageDecision,
    SystemComposition,
    SystemRiskReview,
)
from app.services.risk_assessment_service import RiskAssessmentService
from app.services.risk_item_service import RiskItemService
from app.services.system_risk_rules import candidates
from app.services.system_risk_service import SystemRiskService


@pytest.fixture
def setup_station(db_session, tmp_path):
    owner = User(
        email=f"owner-{uuid4()}@example.com",
        full_name="Assessor",
        hashed_password="unused",
        is_active=True,
    )
    reviewer = User(
        email=f"reviewer-{uuid4()}@example.com",
        full_name="Reviewer",
        hashed_password="unused",
        is_active=True,
    )
    product = Product(
        product_code=f"STATION-{uuid4()}",
        name="Sorting station",
        description="Sorting cell",
        manufacturer_name="Test Manufacturer",
        intended_use="Sort parts",
        product_type="hardware",
    )
    db_session.add_all([owner, reviewer, product])
    db_session.flush()
    release = ProductRelease(product_id=product.id, system_version=1, user_version="1.0")
    db_session.add(release)
    db_session.flush()
    service = RiskAssessmentService(db_session)
    assessment = service.create(
        RiskAssessmentCreate(
            product_id=product.id,
            product_release_id=release.id,
            title="Station assessment",
            methodology="Scenario assessment",
            summary="Pilot",
            owner_user_id=owner.id,
        ),
        actor_user_id=owner.id,
    )
    artifact = Artifact(
        title="Integration test",
        artifact_type=EvidenceType.test_report,
        created_by_user_id=owner.id,
    )
    db_session.add(artifact)
    db_session.flush()
    path = tmp_path / "verification.txt"
    path.write_text("Verified test result")
    revision = ArtifactRevision(
        artifact_id=artifact.id,
        revision_number=1,
        source_type=ArtifactSourceType.upload,
        storage_path=str(path),
        sha256=sha256(path.read_bytes()).hexdigest(),
        integrity_status="verified",
        uploaded_by_user_id=owner.id,
    )
    db_session.add_all(
        [revision, ArtifactProductLink(artifact_id=artifact.id, product_id=product.id)]
    )
    db_session.commit()
    composition = SystemComposition.model_validate(
        {
            "intended_purpose": "Sort parts",
            "boundary": "Marketed station",
            "deployment_conditions": "Industrial cell",
            "modes": ["normal", "maintenance"],
            "components": [
                {
                    "key": "PLC",
                    "name": "PLC",
                    "kind": "plc",
                    "version": "1.0",
                    "configuration": "Protected programming",
                    "zone": "control",
                },
                {
                    "key": "IPC",
                    "name": "Mini PC",
                    "kind": "computer",
                    "version": "1",
                    "configuration": "Hardened",
                    "zone": "supervision",
                },
            ],
            "interfaces": [
                {
                    "key": "commands",
                    "source": "IPC",
                    "target": "PLC",
                    "kind": "control",
                    "protocol": "Industrial Ethernet",
                    "purpose": "Commands",
                    "modes": ["normal"],
                }
            ],
        }
    )
    return owner, reviewer, product, release, assessment, composition, revision


def ready_system(db_session, setup_station):
    owner, reviewer, product, release, assessment, composition, revision = setup_station
    risk = RiskItemService(db_session).create(
        RiskItemCreate(
            risk_assessment_id=assessment.id,
            title="Unexpected motion",
            description="Command abuse",
            threat_scenario="Compromised IPC changes commands",
            asset_affected="Conveyor",
            likelihood=RiskLevel.medium,
            impact=RiskLevel.high,
            risk_level=RiskLevel.high,
            mitigation_plan="Independent local limits",
            residual_risk_level=RiskLevel.low,
            status=RiskItemStatus.mitigated,
            system_review=SystemRiskReview(
                instance_keys=["IPC", "PLC"],
                interface_keys=["commands"],
                likelihood_reason="Restricted entry",
                consequence="Unexpected movement",
                residual_reason="Local limits tested",
                controls_verified=True,
                verification_revision_ids=[revision.id],
            ),
        ),
        actor_user_id=owner.id,
    )
    composition.inventory_reviewed = composition.interfaces_reviewed = True
    composition.residual_conclusion = "Integration risks addressed through verified local limits."
    composition.coverage = [
        CoverageDecision(
            key=c["key"],
            disposition="assessed",
            rationale="Reviewed station scenario and tested protective measures",
            risk_item_ids=[risk.id],
        )
        for c in candidates(composition)
    ]
    review = SystemRiskService(db_session).save(
        assessment.id, CompositionSave(composition=composition), owner.id
    )
    assert review["blockers"] == []
    return risk, review


def test_cross_product_release_and_approval_status_bypasses(db_session, setup_station):
    owner, reviewer, product, release, assessment, *_ = setup_station
    service = RiskAssessmentService(db_session)
    with pytest.raises(ConflictException):
        service.create(
            RiskAssessmentCreate(
                product_id=product.id,
                title="Bypass",
                methodology="x",
                summary="x",
                owner_user_id=owner.id,
                status=RiskAssessmentStatus.approved,
            ),
            actor_user_id=owner.id,
        )
    with pytest.raises(ConflictException):
        service.update(
            assessment.id,
            RiskAssessmentUpdate(status=RiskAssessmentStatus.approved),
            actor_user_id=owner.id,
        )
    other = Product(
        product_code=str(uuid4()),
        name="Other",
        description="Other",
        manufacturer_name="Other",
        intended_use="Other",
        product_type="software",
    )
    db_session.add(other)
    db_session.flush()
    with pytest.raises(ConflictException):
        service.create(
            RiskAssessmentCreate(
                product_id=other.id,
                product_release_id=release.id,
                title="Mismatch",
                methodology="x",
                summary="x",
                owner_user_id=owner.id,
            ),
            actor_user_id=owner.id,
        )


def test_optimistic_save_and_scope_validation(db_session, setup_station):
    owner, _, _, _, assessment, composition, _ = setup_station
    service = SystemRiskService(db_session)
    saved = service.save(assessment.id, CompositionSave(composition=composition), owner.id)
    with pytest.raises(ConflictException):
        service.save(assessment.id, CompositionSave(composition=composition), owner.id)
    composition.coverage = [
        CoverageDecision(
            key="system:shared",
            disposition="assessed",
            rationale="Reviewed",
            risk_item_ids=[uuid4()],
        )
    ]
    with pytest.raises(ValidationException):
        service.save(
            assessment.id,
            CompositionSave(composition=composition, expected_digest=saved["digest"]),
            owner.id,
        )


def test_review_freezes_content_and_report_uses_explicit_selection(db_session, setup_station):
    owner, reviewer, product, release, assessment, composition, revision = setup_station
    risk, state = ready_system(db_session, setup_station)
    from app.schemas.evidence_item import EvidenceItemCreate, EvidenceItemUpdate
    from app.services.evidence_item_service import EvidenceItemService

    evidence = EvidenceItemService(db_session).create(
        EvidenceItemCreate(
            risk_assessment_id=assessment.id,
            title="Review notes",
            evidence_type=EvidenceType.link,
            external_url="https://example.test/notes",
            uploaded_by_user_id=owner.id,
        ),
        actor_user_id=owner.id,
    )
    service = RiskAssessmentService(db_session)
    service.submit_for_review(assessment.id, actor_user_id=owner.id)
    with pytest.raises(ConflictException):
        RiskItemService(db_session).update(
            risk.id, RiskItemUpdate(title="Changed during review"), actor_user_id=owner.id
        )
    with pytest.raises(ConflictException):
        service.approve(assessment.id, RiskAssessmentApproveRequest(), actor_user_id=owner.id)
    approved = service.approve(
        assessment.id, RiskAssessmentApproveRequest(), actor_user_id=reviewer.id
    )
    assert approved.reviewer_user_id == reviewer.id
    with pytest.raises(ConflictException):
        EvidenceItemService(db_session).update(
            evidence.id, EvidenceItemUpdate(title="Changed after approval"), actor_user_id=owner.id
        )
    SystemRiskService(db_session).select_for_release(assessment.id, reviewer.id)
    draft = service.duplicate_version(
        assessment.id, RiskAssessmentDuplicateVersionRequest(), actor_user_id=owner.id
    )
    from app.services.release_report_service import ReleaseReportService

    report = ReleaseReportService(db_session)._risk_section(release.id, product.id)
    assert report["assessment_id"] == str(assessment.id)
    assert report["composition"]["components"][0]["key"] == "PLC"
    report_service = ReleaseReportService(db_session)
    html = report_service._render_html(report_service.build_report_data(release.id))
    assert "System integration assessment" in html
    assert "Local limits tested" in html
    assert draft.status == RiskAssessmentStatus.draft
    assert draft.composition_json["coverage"] == []
    frozen = deepcopy(db_session.get(RiskAssessment, assessment.id).approval_snapshot_json)
    with pytest.raises(ConflictException):
        service.update(
            assessment.id, RiskAssessmentUpdate(summary="Altered"), actor_user_id=owner.id
        )
    with pytest.raises(ConflictException):
        RiskItemService(db_session).delete(risk.id, actor_user_id=owner.id)
    assert db_session.get(RiskAssessment, assessment.id).approval_snapshot_json == frozen
    with pytest.raises(ConflictException):
        service.duplicate_version(
            assessment.id,
            RiskAssessmentDuplicateVersionRequest(reset_status_to_draft=False),
            actor_user_id=owner.id,
        )


def test_changed_source_context_blocks_system_approval(db_session, setup_station):
    owner, reviewer, product, release, assessment, composition, revision = setup_station
    ready_system(db_session, setup_station)
    product.intended_use = "Additional operating mode"
    db_session.commit()
    service = SystemRiskService(db_session)
    assert service.get(assessment.id)["sources_stale"]
    RiskAssessmentService(db_session).submit_for_review(assessment.id, actor_user_id=owner.id)
    with pytest.raises(ConflictException, match="Source context changed"):
        RiskAssessmentService(db_session).approve(
            assessment.id, RiskAssessmentApproveRequest(), actor_user_id=reviewer.id
        )


def test_unknown_claim_and_external_verification_cannot_establish_assurance(
    db_session, setup_station
):
    from app.schemas.system_risk import ComponentClaim

    owner, _, _, _, assessment, composition, revision = setup_station
    composition.claims = [
        ComponentClaim(
            key="network",
            component_key="PLC",
            claim="Programming access is protected",
            source_revision_id=revision.id,
            source_locator="Section 2",
            assumptions="Trusted control network",
        )
    ]
    state = SystemRiskService(db_session).save(
        assessment.id, CompositionSave(composition=composition), owner.id
    )
    assert any("network" in b for b in state["blockers"])
    revision.sha256 = None
    revision.integrity_status = "external"
    revision.source_type = ArtifactSourceType.external_link
    db_session.commit()
    assert SystemRiskService(db_session).get(assessment.id)["sources_stale"]


def test_architecture_changes_reopen_coverage_and_control_verification(db_session, setup_station):
    owner, _, _, _, assessment, composition, _ = setup_station
    risk, state = ready_system(db_session, setup_station)
    composition.components[0].version = "new firmware"
    saved = SystemRiskService(db_session).save(
        assessment.id,
        CompositionSave(composition=composition, expected_digest=state["digest"]),
        owner.id,
    )
    assert saved["composition"]["coverage"] == []
    assert not saved["composition"]["inventory_reviewed"]
    changed = RiskItemService(db_session).get(risk.id)
    assert changed.system_review["controls_verified"] is False
    assert changed.residual_risk_level is None
    assert changed.status == RiskItemStatus.in_progress


def test_retained_document_tampering_is_detected(db_session, setup_station):
    from pathlib import Path

    owner, reviewer, _, _, assessment, _, revision = setup_station
    ready_system(db_session, setup_station)
    Path(revision.storage_path).write_text("Modified after verification")
    state = SystemRiskService(db_session).get(assessment.id)
    assert state["sources_stale"]
    assert any("valid integrity" in b for b in state["blockers"])


def test_any_contributor_is_prevented_from_approving(db_session, setup_station):
    owner, reviewer, _, _, assessment, _, _ = setup_station
    risk, _ = ready_system(db_session, setup_station)
    RiskItemService(db_session).update(
        risk.id,
        RiskItemUpdate(description="Reviewer edited this content"),
        actor_user_id=reviewer.id,
    )
    RiskAssessmentService(db_session).submit_for_review(assessment.id, actor_user_id=owner.id)
    with pytest.raises(ConflictException, match="independent"):
        RiskAssessmentService(db_session).approve(
            assessment.id, RiskAssessmentApproveRequest(), actor_user_id=reviewer.id
        )


def test_database_guards_preserve_approved_evidence(db_session, setup_station):
    owner, reviewer, _, _, assessment, _, _ = setup_station
    risk, _ = ready_system(db_session, setup_station)
    service = RiskAssessmentService(db_session)
    service.submit_for_review(assessment.id, actor_user_id=owner.id)
    service.approve(assessment.id, RiskAssessmentApproveRequest(), actor_user_id=reviewer.id)
    with pytest.raises(DBAPIError, match="immutable"):
        with db_session.begin_nested():
            db_session.execute(
                text("UPDATE risk_assessments SET summary = 'bypass' WHERE id = :id"),
                {"id": assessment.id},
            )
    with pytest.raises(DBAPIError, match="immutable"):
        with db_session.begin_nested():
            db_session.execute(text("DELETE FROM risk_items WHERE id = :id"), {"id": risk.id})


def test_component_assessment_reuse_generates_unrated_source_scenarios(db_session, setup_station):
    from app.schemas.system_risk import ComponentClaim

    owner, reviewer, product, release, assessment, composition, revision = setup_station
    component_product = Product(
        product_code=str(uuid4()),
        name="Controller PDE",
        description="PLC",
        manufacturer_name="Test Manufacturer",
        intended_use="Control",
        product_type="firmware",
    )
    db_session.add(component_product)
    db_session.flush()
    component_release = ProductRelease(
        product_id=component_product.id, system_version=1, user_version="PLC 1"
    )
    db_session.add(component_release)
    db_session.flush()
    service = RiskAssessmentService(db_session)
    source = service.create(
        RiskAssessmentCreate(
            product_id=component_product.id,
            product_release_id=component_release.id,
            title="PLC risk assessment",
            methodology="Scenario assessment",
            summary="Component baseline",
            owner_user_id=owner.id,
        ),
        actor_user_id=owner.id,
    )
    source_risk = RiskItemService(db_session).create(
        RiskItemCreate(
            risk_assessment_id=source.id,
            title="Programming access",
            description="Assumes trusted management",
            threat_scenario="Untrusted management host writes logic",
            asset_affected="PLC logic",
            likelihood=RiskLevel.low,
            impact=RiskLevel.medium,
            risk_level=RiskLevel.low,
            mitigation_plan="Restrict programming",
            residual_risk_level=RiskLevel.low,
        ),
        actor_user_id=owner.id,
    )
    service.submit_for_review(source.id, actor_user_id=owner.id)
    service.approve(source.id, RiskAssessmentApproveRequest(), actor_user_id=reviewer.id)
    composition.components[0].component_release_id = component_release.id
    composition.claims = [
        ComponentClaim(
            key="trust",
            component_key="PLC",
            claim="Programming access restricted",
            source_assessment_id=source.id,
            source_locator="Programming access scenario",
            assumptions="Trusted control network",
        )
    ]
    saved = SystemRiskService(db_session).save(
        assessment.id, CompositionSave(composition=composition), owner.id
    )
    candidate = next(c for c in saved["candidates"] if c["key"].startswith("source:"))
    assert candidate["source_risk_id"] == str(source_risk.id)
    assert "risk_level" not in candidate
    assert candidate["scenario"] == source_risk.threat_scenario
    assert any("Programming access" in b for b in saved["blockers"])
    retained = saved["sources"]["claims"]["trust"]
    assert retained["risk_items"][0]["risk_level"] == "low"
    assert retained["approval_digest"]


def test_gate_requires_selected_assessment_and_bundle_retains_system_evidence(
    db_session, setup_station
):
    import io
    import json
    import zipfile

    from app.models.enums import ArtifactReviewDecision, RequirementAssessmentStatus
    from app.models.requirement_assessment import ReleaseRequirementAssessment
    from app.services.release_gate_service import ReleaseGateService

    owner, reviewer, product, release, assessment, _, revision = setup_station
    revision.original_filename = r"..\..\verification.txt"
    db_session.commit()
    ready_system(db_session, setup_station)
    gates = ReleaseGateService(db_session)
    gates.get_or_create_by_release(release.id)
    gate = db_session.scalar(
        select(ReleaseGate).where(ReleaseGate.product_release_id == release.id)
    )
    from app.models.release_gate import ReleaseGateEvidenceLink

    for item in gate.items:
        item.evidence_links.append(
            ReleaseGateEvidenceLink(
                release_gate_item_id=item.id,
                artifact_revision_id=revision.id,
                linked_by_user_id=owner.id,
                decision=ArtifactReviewDecision.waived,
            )
        )
    db_session.commit()
    with pytest.raises(ConflictException, match="Select an approved risk assessment"):
        gates.approve_gate(release.id, actor_user_id=reviewer.id)
    service = RiskAssessmentService(db_session)
    service.submit_for_review(assessment.id, actor_user_id=owner.id)
    service.approve(assessment.id, RiskAssessmentApproveRequest(), actor_user_id=reviewer.id)
    SystemRiskService(db_session).select_for_release(assessment.id, reviewer.id)
    db_session.add(
        ReleaseRequirementAssessment(
            product_release_id=release.id,
            status=RequirementAssessmentStatus.approved,
            version=1,
            approved_by_user_id=reviewer.id,
        )
    )
    db_session.commit()
    approved = gates.approve_gate(release.id, actor_user_id=reviewer.id)
    assert approved["gate"]["risk_assessment_id"] == assessment.id
    archive, digest, filename = gates.get_bundle(release.id)
    with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
        assert all(".." not in name.replace("\\", "/").split("/") for name in bundle.namelist())
        frozen = json.loads(bundle.read("risk_assessment.json"))
        assert frozen["assessment_id"] == str(assessment.id)
        verification_file = next(
            name for name in bundle.namelist() if name.startswith(f"system_evidence/{revision.id}/")
        )
        assert bundle.read(verification_file) == b"Verified test result"
    with pytest.raises(ConflictException, match="frozen"):
        SystemRiskService(db_session).select_for_release(assessment.id, reviewer.id)


def test_system_api_validates_payload_permissions_and_review_transitions(db_session, setup_station):
    from types import SimpleNamespace

    from fastapi.testclient import TestClient

    from app.api.deps import get_current_user
    from app.core.database import get_db
    from app.core.permissions import Permission
    from app.main import app

    owner, _, _, _, assessment, composition, _ = setup_station
    grants = [SimpleNamespace(permission=SimpleNamespace(key=p.value)) for p in Permission]
    user = SimpleNamespace(
        id=owner.id, roles=[SimpleNamespace(role=SimpleNamespace(permissions=grants))]
    )
    original = dict(app.dependency_overrides)
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: db_session
    try:
        client = TestClient(app)
        base = f"/api/v1/risk-assessments/{assessment.id}"
        assert client.get(f"{base}/system/options").status_code == 200
        saved = client.put(
            f"{base}/system", json={"composition": composition.model_dump(mode="json")}
        )
        assert saved.status_code == 200
        assert saved.json()["candidates"]
        preview = client.post(
            f"{base}/system/analyze", json={"composition": composition.model_dump(mode="json")}
        )
        assert preview.status_code == 200
        assert "information_completeness_pct" in preview.json()["metrics"]
        assert client.get(f"{base}/system").json()["digest"] == saved.json()["digest"]
        invalid_simulation = client.post(
            f"{base}/system/analyze",
            json={
                "composition": composition.model_dump(mode="json"),
                "disabled_interface_keys": ["missing"],
            },
        )
        assert invalid_simulation.status_code == 422
        assert (
            client.put(
                f"{base}/system", json={"composition": composition.model_dump(mode="json")}
            ).status_code
            == 409
        )
        assert client.post(f"{base}/approve", json={}).status_code == 409
        assert client.patch(base, json={"status": "approved"}).status_code == 409
        invalid = composition.model_dump(mode="json")
        invalid["interfaces"][0]["target"] = "unknown"
        assert client.put(f"{base}/system", json={"composition": invalid}).status_code == 422
        user.roles = []
        assert client.get(f"{base}/system").status_code == 403
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original)


def test_new_exploitable_vulnerability_reopens_system_review(db_session, setup_station):
    from app.models.vulnerability_report import VulnerabilityReport

    owner, _, _, release, assessment, composition, _ = setup_station
    _, previous = ready_system(db_session, setup_station)
    report = VulnerabilityReport(
        product_release_id=release.id, title="New command injection", is_exploitable=True
    )
    db_session.add(report)
    db_session.commit()
    service = SystemRiskService(db_session)
    changed = service.get(assessment.id)
    assert changed["sources_stale"]
    assert any("Known exploitable" in b for b in changed["blockers"])
    refreshed = service.save(
        assessment.id,
        CompositionSave(composition=composition, expected_digest=previous["digest"]),
        owner.id,
    )
    assert refreshed["composition"]["coverage"] == []
    assert any(c["key"] == f"vulnerability:{report.id}" for c in refreshed["candidates"])


def test_diagram_layout_preserves_verification_but_security_edits_reopen_it(
    db_session, setup_station
):
    from app.schemas.system_risk import ModelPoint

    owner, _, _, _, assessment, composition, _ = setup_station
    risk, state = ready_system(db_session, setup_station)
    composition.components[0].position = ModelPoint(x=200, y=300)
    service = SystemRiskService(db_session)
    saved = service.save(
        assessment.id,
        CompositionSave(composition=composition, expected_digest=state["digest"]),
        owner.id,
    )
    assert saved["composition"]["coverage"]
    assert RiskItemService(db_session).get(risk.id).system_review["controls_verified"]
    composition.interfaces[0].authorized = "yes"
    changed = service.save(
        assessment.id,
        CompositionSave(composition=composition, expected_digest=saved["digest"]),
        owner.id,
    )
    assert not changed["composition"]["coverage"]
    assert not RiskItemService(db_session).get(risk.id).system_review["controls_verified"]


def test_removed_assets_reconcile_risk_scope_without_deleting_the_risk(db_session, setup_station):
    owner, _, _, _, assessment, composition, _ = setup_station
    risk, state = ready_system(db_session, setup_station)
    composition.components = [node for node in composition.components if node.key != "IPC"]
    composition.interfaces = []
    saved = SystemRiskService(db_session).save(
        assessment.id,
        CompositionSave(composition=composition, expected_digest=state["digest"]),
        owner.id,
    )
    retained = RiskItemService(db_session).get(risk.id)
    assert retained.system_review["instance_keys"] == ["PLC"]
    assert retained.system_review["interface_keys"] == []
    assert not retained.system_review["controls_verified"]
    assert retained.residual_risk_level is None
    assert saved["blockers"]
