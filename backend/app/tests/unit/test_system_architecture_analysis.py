from copy import deepcopy

import pytest
from pydantic import ValidationError

from app.schemas.system_risk import ArchitecturePreview, SystemComposition
from app.services.system_architecture_analysis import analyze_architecture, semantic_model


def architecture():
    return SystemComposition.model_validate(
        {
            "intended_purpose": "Sort parts",
            "boundary": "Station",
            "deployment_conditions": "Industrial cell",
            "modes": ["normal", "maintenance"],
            "zones": [
                {"key": "IT", "name": "External", "trust_level": "untrusted"},
                {
                    "key": "OT",
                    "name": "Control",
                    "trust_level": "restricted",
                    "target_security_level": "SL2",
                },
            ],
            "trust_boundaries": [{"key": "PRODUCT", "name": "Product", "zone_keys": ["OT"]}],
            "components": [
                {
                    "key": "MES",
                    "name": "MES",
                    "kind": "external",
                    "version": "1",
                    "configuration": "Managed",
                    "zone": "IT",
                    "internet_exposed": "yes",
                },
                {
                    "key": "IPC",
                    "name": "Mini PC",
                    "kind": "computer",
                    "version": "1",
                    "configuration": "Hardened",
                    "zone": "OT",
                },
                {
                    "key": "APP",
                    "name": "Sorting software",
                    "kind": "software",
                    "version": "1",
                    "configuration": "Hardened",
                    "zone": "OT",
                    "host_key": "IPC",
                },
                {
                    "key": "PLC",
                    "name": "PLC",
                    "kind": "plc",
                    "version": "2",
                    "configuration": "Local limits",
                    "zone": "OT",
                    "criticality": "critical",
                },
            ],
            "interfaces": [
                {
                    "key": "remote",
                    "source": "MES",
                    "target": "IPC",
                    "kind": "management",
                    "protocol": "HTTPS",
                    "purpose": "Maintenance",
                    "modes": ["maintenance"],
                },
                {
                    "key": "commands",
                    "source": "APP",
                    "target": "PLC",
                    "kind": "control",
                    "protocol": "Ethernet",
                    "purpose": "Sorting commands",
                    "modes": ["normal", "maintenance"],
                },
            ],
        }
    )


def test_paths_include_hosting_direction_and_lifecycle_mode():
    model = architecture()
    normal = analyze_architecture(model, mode="normal")
    assert normal["metrics"]["exposure_paths"] == 0
    maintenance = analyze_architecture(model, mode="maintenance")
    path = next(p for p in maintenance["paths"] if p["target"] == "PLC")
    assert path["instance_keys"] == ["MES", "IPC", "APP", "PLC"]
    assert path["interface_keys"] == ["remote", "commands"]
    assert "MES" not in maintenance["reachability"]["PLC"]
    assert maintenance["metrics"]["boundary_crossings"] == 1
    assert maintenance["crossings"][0]["boundary_keys"] == ["PRODUCT"]


def test_isolation_is_non_mutating_and_never_credits_controls():
    model = architecture()
    before = model.model_dump()
    simulation = analyze_architecture(model, disabled_interface_keys=["remote"])
    assert simulation["simulation"]
    assert simulation["metrics"]["exposure_paths"] == 0
    assert model.model_dump() == before
    model.interfaces[0].authenticated = "yes"
    assert analyze_architecture(model)["metrics"]["exposure_paths"] == 1


def test_unknown_properties_and_declared_controls_are_not_low_risk():
    result = analyze_architecture(architecture())
    assert result["metrics"]["information_completeness_pct"] < 100
    assert any(f["rule"] == "ARC-03" for f in result["findings"])
    assert any(f["rule"] == "ARC-06" and "unknown" in f["explanation"] for f in result["findings"])
    assert all(
        "risk_level" not in finding and "probability" not in finding
        for finding in result["findings"]
    )


def test_bidirectional_connections_and_structural_bottlenecks():
    model = architecture()
    model.interfaces[0].bidirectional = True
    result = analyze_architecture(model)
    assert "MES" in result["reachability"]["IPC"]
    assert "IPC" in result["structural_bottlenecks"]


def test_graph_validation_rejects_dangling_and_mismatched_security_elements():
    model = architecture().model_dump()
    model["conduits"] = [
        {"key": "BAD", "name": "Invalid", "source_zone": "IT", "target_zone": "MISSING"}
    ]
    with pytest.raises(ValidationError):
        SystemComposition.model_validate(model)
    model["conduits"] = [
        {"key": "GOOD", "name": "Conduit", "source_zone": "IT", "target_zone": "OT"}
    ]
    model["interfaces"][1]["conduit_key"] = "GOOD"
    with pytest.raises(ValidationError):
        SystemComposition.model_validate(model)
    with pytest.raises(ValidationError):
        ArchitecturePreview(composition=architecture(), disabled_interface_keys=["missing"])


def test_layout_and_color_do_not_change_security_semantics():
    model = architecture()
    changed = deepcopy(model)
    changed.zones[0].x += 200
    changed.zones[0].color = "#ffffff"
    assert semantic_model(model) == semantic_model(changed)
    changed.interfaces[0].authenticated = "yes"
    assert semantic_model(model) != semantic_model(changed)


def test_path_truncation_discloses_the_full_pair_count():
    model = architecture()
    source = model.components[0]
    model.components = [source]
    model.interfaces = []
    for index in range(110):
        node = architecture().components[-1].model_copy(update={"key": f"PLC{index}"})
        model.components.append(node)
        model.interfaces.append(
            architecture()
            .interfaces[0]
            .model_copy(
                update={
                    "key": f"LINK{index}",
                    "source": source.key,
                    "target": node.key,
                    "modes": ["normal"],
                }
            )
        )
    result = analyze_architecture(model)
    assert result["metrics"]["exposure_paths"] == 110
    assert len(result["paths"]) == 100
    assert result["paths_truncated"]
