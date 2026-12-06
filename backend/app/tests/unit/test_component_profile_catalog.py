import pytest
from pydantic import ValidationError

from app.schemas.component_profile import ComponentProfileDefinition
from app.schemas.system_risk import ComponentInstance, SystemComposition
from app.services.component_profile_service import profile_snapshot
from app.services.industrial_component_catalog import builtin_profiles
from app.services.system_risk_rules import candidates


def test_catalogue_is_rich_unique_and_has_unverified_defaults():
    profiles = builtin_profiles()
    assert len(profiles) >= 120
    assert len({profile["id"] for profile in profiles}) == len(profiles)
    assert len({profile["category"] for profile in profiles}) >= 12
    for profile in profiles:
        definition = ComponentProfileDefinition.model_validate(profile["definition"])
        assert definition.properties.version == "Unknown"
        assert definition.properties.configuration == "Unknown"
        assert definition.properties.internet_exposed == "unknown"
        assert definition.scenarios and definition.assumptions and definition.interfaces
        assert definition.evidence_expectations
        assert all(
            "risk_level" not in item and "residual_risk_level" not in item
            for item in profile["definition"]["scenarios"]
        )


def test_profile_guidance_is_scoped_to_each_instance_without_copying_scores():
    profile = builtin_profiles()[0]
    snapshot = profile_snapshot(profile)
    nodes = [
        ComponentInstance(
            key=key,
            zone="control",
            **profile["definition"]["properties"],
            profile_snapshot=snapshot,
        )
        for key in ("PLC1", "PLC2")
    ]
    composition = SystemComposition(
        intended_purpose="Sort parts",
        boundary="Station",
        deployment_conditions="Cell",
        modes=["normal"],
        components=nodes,
    )
    generated = candidates(composition)
    guidance = [item for item in generated if item["key"].startswith("profile:")]
    assert len(guidance) == 6
    assert {tuple(item["instance_keys"]) for item in guidance} == {("PLC1",), ("PLC2",)}
    assert len({item["key"] for item in generated}) == len(generated)
    assert all("risk_level" not in item for item in guidance)
    assert any(item["key"].startswith("profile-assumption:PLC1:") for item in generated)


def test_profiles_cannot_contain_approval_or_verification_decisions():
    definition = dict(builtin_profiles()[0]["definition"])
    definition["approved"] = True
    with pytest.raises(ValidationError):
        ComponentProfileDefinition.model_validate(definition)
    definition.pop("approved")
    definition["scenarios"] = [
        {
            "key": "bad",
            "title": "Bad",
            "threat_scenario": "Threat",
            "mitigation_guidance": "Treat",
            "residual_risk_level": "low",
        }
    ]
    with pytest.raises(ValidationError):
        ComponentProfileDefinition.model_validate(definition)


def test_duplicate_template_keys_are_rejected():
    definition = dict(builtin_profiles()[0]["definition"])
    definition["interfaces"] = [definition["interfaces"][0], definition["interfaces"][0]]
    with pytest.raises(ValidationError):
        ComponentProfileDefinition.model_validate(definition)
