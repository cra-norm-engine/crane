"""Profile reuse retains immutable guidance, without inheriting assessment assurance."""
# ruff: noqa: F811

from copy import deepcopy
from uuid import UUID

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.core.exceptions import ConflictException, ValidationException
from app.schemas.component_profile import ComponentProfileSnapshot, ComponentProfileWrite
from app.schemas.system_risk import CompositionSave
from app.services.component_profile_service import ComponentProfileService, profile_snapshot
from app.services.industrial_component_catalog import builtin_profiles
from app.services.system_risk_service import SystemRiskService
from app.tests.integration.test_system_risk import setup_station  # noqa: F401


def payload(assessment_id=None):
    profile = builtin_profiles()[0]
    return ComponentProfileWrite(
        name="Plant PLC assessment profile",
        category="Plant profiles",
        description="Plant deployment and assessment guidance",
        definition=deepcopy(profile["definition"]),
        source_assessment_id=assessment_id,
    )


def test_create_revise_archive_and_retrieve_pinned_revision(db_session, setup_station):
    owner, _, _, _, assessment, _, _ = setup_station
    service = ComponentProfileService(db_session)
    first = service.create(payload(assessment.id), owner.id)
    updated = payload(assessment.id)
    updated.name = "Updated plant PLC profile"
    second = service.create(updated, owner.id, previous_id=first["id"])
    assert second["revision"] == 2
    assert second["family_id"] == first["family_id"]
    assert service.get(first["id"])["name"] == first["name"]
    selected = service.list(source="workspace")["profiles"]
    assert [item["id"] for item in selected] == [second["id"]]
    with pytest.raises(ConflictException):
        service.create(updated, owner.id, previous_id=first["id"])
    service.set_archived(second["id"], True, owner.id)
    assert service.list(source="workspace")["profiles"] == []
    assert service.get(first["id"])["revision"] == 1
    assert service.get(second["id"])["status"] == "archived"
    service.set_archived(second["id"], False, owner.id)
    assert len(service.list(source="workspace")["profiles"]) == 1


def test_database_rejects_rewriting_profile_guidance(db_session, setup_station):
    owner, *_ = setup_station
    profile = ComponentProfileService(db_session).create(payload(), owner.id)
    with pytest.raises(DBAPIError, match="immutable"), db_session.begin_nested():
        db_session.execute(
            text("UPDATE component_profiles SET description='silently replaced' WHERE id=:id"),
            {"id": UUID(profile["id"])},
        )
    assert (
        ComponentProfileService(db_session).get(profile["id"])["description"]
        == profile["description"]
    )


def test_profile_guidance_is_pinned_and_snapshot_tampering_rejected(db_session, setup_station):
    owner, _, _, _, assessment, composition, _ = setup_station
    library = ComponentProfileService(db_session)
    first = library.create(payload(assessment.id), owner.id)
    composition.components[0].profile_snapshot = ComponentProfileSnapshot.model_validate(
        profile_snapshot(first)
    )
    system = SystemRiskService(db_session)
    result = system.save(assessment.id, CompositionSave(composition=composition), owner.id)
    assert result["sources"]["component_profiles"]["PLC"]["revision"] == 1
    assert any(item["key"].startswith("profile:PLC:") for item in result["candidates"])
    updated = payload(assessment.id)
    updated.definition.assumptions.append("New guidance")
    library.create(updated, owner.id, previous_id=first["id"])
    assert not system.get(assessment.id)["sources_stale"]
    composition.components[0].profile_snapshot.definition.assumptions.append(
        "Forged trusted advice"
    )
    with pytest.raises(ValidationException, match="profile"):
        system.save(
            assessment.id,
            CompositionSave(composition=composition, expected_digest=result["digest"]),
            owner.id,
        )


def test_library_api_read_write_permissions(client, db_session, setup_station):
    from app.api.deps import get_current_user
    from app.core.permissions import Permission
    from app.main import app

    owner, *_ = setup_station
    original = dict(app.dependency_overrides)
    from types import SimpleNamespace

    grants = [
        SimpleNamespace(permission=SimpleNamespace(key=Permission.risk_assessment_read.value))
    ]
    user = SimpleNamespace(
        id=owner.id, roles=[SimpleNamespace(role=SimpleNamespace(permissions=grants))]
    )
    app.dependency_overrides[get_current_user] = lambda: user
    try:
        response = client.get("/api/v1/component-profiles")
        assert response.status_code == 200
        assert response.json()["builtin_count"] >= 120
        body = payload().model_dump(mode="json")
        assert client.post("/api/v1/component-profiles", json=body).status_code == 403
        grants.append(
            SimpleNamespace(permission=SimpleNamespace(key=Permission.risk_assessment_write.value))
        )
        created = client.post("/api/v1/component-profiles", json=body)
        assert created.status_code == 200
        assert client.get(f"/api/v1/component-profiles/{created.json()['id']}").status_code == 200
        grants.clear()
        assert client.get("/api/v1/component-profiles").status_code == 403
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original)


def test_from_assessment_captures_guidance_but_not_approval(db_session, setup_station):
    from app.models.enums import RiskLevel
    from app.models.risk_item import RiskItem

    owner, _, _, _, assessment, _, _ = setup_station
    risk = RiskItem(
        risk_assessment_id=assessment.id,
        title="PLC local risk",
        description="Local scenario",
        threat_scenario="Program tampering",
        asset_affected="PLC",
        likelihood=RiskLevel.high,
        impact=RiskLevel.high,
        risk_level=RiskLevel.high,
        mitigation_plan="Restrict programming",
        status="open",
    )
    db_session.add(risk)
    db_session.commit()
    service = ComponentProfileService(db_session)
    template = service.assessment_template(assessment.id)
    assert template["source"]["risk_count"] == 1
    assert template["definition"]["scenarios"][0]["title"] == "PLC local risk"
    assert "risk_level" not in template["definition"]["scenarios"][0]
    template.pop("source")
    profile = service.create(ComponentProfileWrite.model_validate(template), owner.id)
    assert profile["assessment"]["status"] == "draft"
    assert profile["definition"]["reference_component_release_id"] == str(
        assessment.product_release_id
    )


def test_linked_source_change_invalidates_system_coverage_and_never_transfers_verification(
    db_session, setup_station
):
    from app.models.risk_assessment import RiskAssessment
    from app.models.risk_item import RiskItem

    owner, _, product, _, assessment, composition, _ = setup_station
    source = RiskAssessment(
        product_id=product.id,
        title="Component assessment",
        methodology="Local scenarios",
        summary="Component design",
        owner_user_id=owner.id,
        system_version=2,
        status="draft",
    )
    db_session.add(source)
    db_session.flush()
    risk = RiskItem(
        risk_assessment_id=source.id,
        title="Local compromise",
        description="Source risk",
        threat_scenario="Program tampering",
        asset_affected="PLC",
        likelihood="high",
        impact="high",
        risk_level="high",
        mitigation_plan="Restrict programming",
        status="open",
    )
    db_session.add(risk)
    db_session.commit()
    composition.components[0].assessment_source_id = source.id
    system = SystemRiskService(db_session)
    first = system.save(assessment.id, CompositionSave(composition=composition), owner.id)
    source_candidates = [c for c in first["candidates"] if c["key"].startswith("assessment:")]
    assert len(source_candidates) == 1
    assert source_candidates[0]["source_risk_id"] == str(risk.id)
    assert any("source assessment" in b for b in first["blockers"])
    assert not system.get(assessment.id)["sources_stale"]
    risk.threat_scenario = "Updated attack and consequence"
    db_session.commit()
    assert system.get(assessment.id)["sources_stale"]
    refreshed = system.save(
        assessment.id,
        CompositionSave(composition=composition, expected_digest=first["digest"]),
        owner.id,
    )
    assert not refreshed["sources_stale"]
    assert not refreshed["composition"]["coverage"]
    assert any(c["scenario"] == "Updated attack and consequence" for c in refreshed["candidates"])
    composition.components[0].assessment_source_id = assessment.id
    with pytest.raises(ValidationException, match="different existing"):
        system.save(
            assessment.id,
            CompositionSave(composition=composition, expected_digest=refreshed["digest"]),
            owner.id,
        )


def test_component_usage_queries_all_systems_without_crossing_profile_families(
    db_session, setup_station
):
    owner, _, _, _, assessment, composition, _ = setup_station
    library = ComponentProfileService(db_session)
    selected = library.create(payload(), owner.id)
    other = library.create(payload(), owner.id)
    composition.components[0].profile_snapshot = ComponentProfileSnapshot.model_validate(
        profile_snapshot(selected)
    )
    SystemRiskService(db_session).save(
        assessment.id, CompositionSave(composition=composition), owner.id
    )
    uses = library.usage(selected["id"])
    assert len(uses) == 1
    assert uses[0]["assessment_id"] == str(assessment.id)
    assert uses[0]["instance_keys"] == ["PLC"]
    assert library.usage(other["id"]) == []
