"""Component-derived suggestions respect direction, modes, instance identity and limits."""

from copy import deepcopy

from app.schemas.system_risk import SystemComposition
from app.services.component_risk_analysis import component_risk_suggestions


def model():
    return SystemComposition.model_validate(
        {
            "intended_purpose": "Sort parts",
            "boundary": "Line",
            "deployment_conditions": "Factory",
            "modes": ["normal", "maintenance"],
            "components": [
                {
                    "key": key,
                    "name": key,
                    "kind": "plc",
                    "zone": "control",
                    "criticality": "critical",
                }
                for key in ["A", "B", "C"]
            ],
            "interfaces": [
                {
                    "key": key,
                    "source": source,
                    "target": target,
                    "protocol": "Unknown",
                    "purpose": "Control",
                    "modes": [mode],
                }
                for key, source, target, mode in [
                    ("AB", "A", "B", "normal"),
                    ("BC", "B", "C", "maintenance"),
                ]
            ],
        }
    )


def sources():
    return {
        "component_assessments": {
            "A": {
                "assessment_id": "source",
                "title": "PLC assessment",
                "status": "draft",
                "risk_items": [
                    {
                        "id": "risk",
                        "title": "Program tampering",
                        "threat_scenario": "An attacker changes the program",
                        "mitigation_plan": "Restrict programming",
                        "risk_level": "low",
                        "controls_verified": True,
                    }
                ],
            }
        }
    }


def test_source_risk_is_scoped_without_transferring_ratings_or_verification():
    result = component_risk_suggestions(model(), sources())
    local = next(row for row in result["suggestions"] if row["origin"] == "component_assessment")
    assert local["instance_keys"] == ["A"]
    assert local["source_risk_id"] == "risk"
    assert local["source_assessment_status"] == "draft"
    assert "risk_level" not in local and "controls_verified" not in local


def test_propagation_does_not_union_incompatible_modes():
    result = component_risk_suggestions(model(), sources())
    propagated = [row for row in result["suggestions"] if row["origin"] == "component_propagation"]
    assert len(propagated) == 1
    assert propagated[0]["title"] == "Program tampering may affect B"
    assert propagated[0]["path"] == ["A", "B"]
    assert propagated[0]["mode"] == "normal"
    assert propagated[0]["interface_keys"] == ["AB"]


def test_isolation_and_direction_prevent_spurious_propagation():
    assert component_risk_suggestions(model(), sources(), disabled=["AB"])["propagation_total"] == 0
    assert (
        component_risk_suggestions(model(), sources(), mode="maintenance")["propagation_total"] == 0
    )
    reverse = sources()
    reverse["component_assessments"]["C"] = reverse["component_assessments"].pop("A")
    assert component_risk_suggestions(model(), reverse)["propagation_total"] == 0


def test_hosting_and_repeated_instances_keep_separate_provenance():
    graph = model()
    graph.components[2].host_key = "A"
    repeated = sources()
    repeated["component_assessments"]["B"] = deepcopy(repeated["component_assessments"]["A"])
    result = component_risk_suggestions(graph, repeated)
    keys = [row["key"] for row in result["suggestions"]]
    assert "assessment:A:risk" in keys and "assessment:B:risk" in keys
    assert len(keys) == len(set(keys))
    hosted = next(row for row in result["suggestions"] if row.get("path") == ["A", "C"])
    assert hosted["interface_keys"] == []


def test_cap_discloses_total_without_dropping_local_risks():
    source = sources()
    source["component_assessments"]["A"]["risk_items"] *= 130
    for i, risk in enumerate(source["component_assessments"]["A"]["risk_items"]):
        source["component_assessments"]["A"]["risk_items"][i] = {**risk, "id": f"risk{i:03}"}
    result = component_risk_suggestions(model(), source)
    assert result["propagation_total"] == 130
    assert result["propagation_returned"] == 120
    assert result["truncated"]
    assert len([r for r in result["suggestions"] if r["origin"] == "component_assessment"]) == 130
    assert result == component_risk_suggestions(model(), source)


def test_maximum_length_model_names_produce_valid_stable_coverage_keys():
    graph = model()
    graph.components[0].key = "A" * 80
    graph.components[1].key = "B" * 80
    graph.interfaces[0].source = graph.components[0].key
    graph.interfaces[0].target = graph.components[1].key
    graph.modes[0] = "n" * 80
    graph.interfaces[0].modes = [graph.modes[0]]
    source = sources()
    source["component_assessments"][graph.components[0].key] = source["component_assessments"].pop(
        "A"
    )
    source["component_assessments"][graph.components[0].key]["risk_items"][0]["id"] = "f" * 36
    result = component_risk_suggestions(graph, source)
    assert all(len(row["key"]) <= 255 for row in result["suggestions"])
    assert result == component_risk_suggestions(graph, source)


def test_control_assets_still_receive_review_hypotheses_when_criticality_is_unknown():
    graph = model()
    for node in graph.components:
        node.criticality = "unknown"
    result = component_risk_suggestions(graph, sources())
    propagated = [row for row in result["suggestions"] if row["origin"] == "component_propagation"]
    assert len(propagated) == 1
    assert propagated[0]["priority"] == "medium"
    assert propagated[0]["title"] == "Program tampering may affect B"
    assert propagated[0]["path"] == ["A", "B"]
    assert all(node.criticality == "unknown" for node in graph.components)
