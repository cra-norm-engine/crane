from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.system_risk import ComponentClaim, CoverageDecision, SystemComposition
from app.services.system_risk_rules import candidates, coverage_blockers, digest


def station():
    return SystemComposition.model_validate(
        {
            "intended_purpose": "Sort parts",
            "boundary": "Marketed station",
            "deployment_conditions": "Industrial cell",
            "modes": ["normal", "maintenance"],
            "components": [
                {
                    "key": "IPC",
                    "name": "Mini PC",
                    "kind": "computer",
                    "version": "1",
                    "configuration": "Hardened",
                    "zone": "supervision",
                },
                {
                    "key": "PLC",
                    "name": "PLC",
                    "kind": "plc",
                    "version": "2",
                    "configuration": "Write protected",
                    "zone": "control",
                },
            ],
            "interfaces": [
                {
                    "key": "commands",
                    "source": "IPC",
                    "target": "PLC",
                    "kind": "control",
                    "protocol": "Industrial Ethernet",
                    "purpose": "Runtime commands",
                    "modes": ["normal"],
                }
            ],
        }
    )


def test_candidates_are_deterministic_unrated_and_cover_system_interactions():
    model = station()
    generated = candidates(model)
    assert generated == candidates(model)
    assert len({c["key"] for c in generated}) == len(generated)
    assert {"system:process", "system:shared", "system:safety", "system:lifecycle"}.issubset(
        {c["key"] for c in generated}
    )
    assert any(c["key"] == "interface:commands:normal:commands" for c in generated)
    assert all("risk_level" not in c and "likelihood" not in c for c in generated)
    model.interfaces[0].modes.append("maintenance")
    assert any(":maintenance:" in c["key"] for c in candidates(model))


@pytest.mark.parametrize("change", ["duplicate", "endpoint", "cycle", "unknown_host", "mode"])
def test_architecture_validation(change):
    data = station().model_dump()
    if change == "duplicate":
        data["components"].append(data["components"][0])
    elif change == "endpoint":
        data["interfaces"][0]["source"] = "missing"
    elif change == "cycle":
        data["components"][0]["host_key"] = "PLC"
        data["components"][1]["host_key"] = "IPC"
    elif change == "unknown_host":
        data["components"][0]["host_key"] = "missing"
    else:
        data["interfaces"][0]["modes"] = ["shutdown"]
    with pytest.raises(ValidationError):
        SystemComposition.model_validate(data)


def test_missing_topology_and_unknown_assumptions_do_not_establish_coverage():
    model = station()
    model.interfaces = []
    model.claims = [
        ComponentClaim(
            key="trust",
            component_key="PLC",
            claim="Trusted network",
            source_revision_id=uuid4(),
            source_locator="Section 3",
            assumptions="Isolated network",
        )
    ]
    blockers = coverage_blockers(model, {})
    assert any("trust" in b for b in blockers)
    assert any("interfaces" in b.lower() for b in blockers)
    assert any("Process sequencing" in b for b in blockers)


def test_exclusions_require_reasons_and_assessed_entries_require_existing_risks():
    model = station()
    model.inventory_reviewed = model.interfaces_reviewed = True
    model.residual_conclusion = "Reviewed"
    model.coverage = [
        CoverageDecision(
            key=c["key"],
            disposition="excluded",
            rationale="Not relevant to this documented configuration",
        )
        for c in candidates(model)
    ]
    assert coverage_blockers(model, {}) == []
    model.coverage[0].rationale = ""
    assert coverage_blockers(model, {})
    model.coverage[0].rationale = "Reviewed"
    model.coverage[0].disposition = "assessed"
    model.coverage[0].risk_item_ids = [uuid4()]
    assert any("Link assessed" in b for b in coverage_blockers(model, {}))


def test_residual_risk_and_evidence_are_reviewed_separately_from_source_scores():
    risk_id = str(uuid4())
    model = station()
    risk = {
        "title": "Unexpected movement",
        "status": "accepted",
        "residual_risk_level": "critical",
        "system_review": {"controls_verified": True, "verification_revision_ids": []},
    }
    blockers = coverage_blockers(model, {risk_id: risk})
    assert any("verification evidence" in b for b in blockers)
    assert any("critical residual" in b for b in blockers)


def test_digest_is_key_order_independent_but_sensitive_to_configuration():
    assert digest({"a": 1, "b": 2}) == digest({"b": 2, "a": 1})
    changed = station().model_dump(mode="json")
    before = digest(changed)
    changed["components"][0]["version"] = "new"
    assert digest(changed) != before


def test_journey_requires_explicit_selection_of_the_approved_baseline():
    from types import SimpleNamespace

    from app.models.enums import RiskAssessmentStatus
    from app.services.release_journey_service import _release_steps

    assessment = SimpleNamespace(id=uuid4(), status=RiskAssessmentStatus.approved)
    release = SimpleNamespace(
        id=uuid4(),
        product_id=uuid4(),
        risk_assessments=[assessment],
        release_gate=None,
        eu_doc_date=None,
        eu_doc_number=None,
        has_known_exploitable_vulnerabilities=False,
        placed_on_market_date=None,
    )

    def risk_step():
        return next(
            step
            for step in _release_steps(
                release, annex_total=0, annex_undecided=0, out_of_scope=False
            )
            if step.id == "risk_assessment"
        )

    assert risk_step().status == "in_progress"
    assert "Select approved" in risk_step().next_action
    release.release_gate = SimpleNamespace(
        risk_assessment_id=assessment.id, items=[], status="draft"
    )
    assert risk_step().status == "complete"
