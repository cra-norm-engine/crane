"""Component assessment reuse and explainable, mode-specific risk propagation."""

from collections import defaultdict, deque
from hashlib import sha256

from app.schemas.system_risk import SystemComposition

PROPAGATION_LIMIT = 120


def _paths(model, start, mode, disabled):
    nodes = {node.key: node for node in model.components}
    adjacency = defaultdict(list)
    for edge in model.interfaces:
        if edge.key in disabled or mode not in edge.modes:
            continue
        adjacency[edge.source].append((edge.target, edge.key))
        if edge.bidirectional:
            adjacency[edge.target].append((edge.source, edge.key))
    for node in model.components:
        if node.host_key:
            adjacency[node.host_key].append((node.key, None))
    queue = deque([(start, [start], [])])
    visited = {start}
    paths = []
    while queue:
        current, path_nodes, path_edges = queue.popleft()
        for target, edge_key in sorted(
            adjacency[current], key=lambda item: (item[0], item[1] or "")
        ):
            if target in visited:
                continue
            visited.add(target)
            next_nodes = path_nodes + [target]
            next_edges = path_edges + ([edge_key] if edge_key else [])
            queue.append((target, next_nodes, next_edges))
            node = nodes[target]
            if (
                node.criticality in {"high", "critical"}
                or node.safety_related == "yes"
                or node.kind in {"plc", "drive", "actuator", "safety"}
            ):
                paths.append(
                    {
                        "path": next_nodes,
                        "interface_keys": next_edges,
                        "mode": mode,
                        "priority": "high"
                        if node.criticality == "critical" or node.safety_related == "yes"
                        else "medium",
                    }
                )
    return paths


def _propagation_key(instance_key, risk_id, mode, target):
    key = f"propagation:{instance_key}:{risk_id}:{mode}:{target}"
    if len(key) > 255:
        key = f"propagation:{instance_key}:{risk_id}:{sha256(f'{mode}:{target}'.encode()).hexdigest()[:20]}"
    return key


def component_risk_suggestions(model: SystemComposition, sources: dict, *, mode=None, disabled=()):
    """Return review hypotheses; source scores and verification are never transferred.

    Search each source/mode once. Bound materialized propagation suggestions per
    source before globally selecting the most consequential, shortest paths.
    Counts disclose omitted combinations rather than claiming exhaustive analysis.
    """
    nodes = {node.key: node for node in model.components}
    suggestions, propagated = [], []
    eligible = 0
    for instance_key, source in sources.get("component_assessments", {}).items():
        node = nodes[instance_key]
        risks = sorted(source["risk_items"], key=lambda risk: risk["id"])
        bases = {}
        for risk in risks:
            base = {
                "source_assessment_id": source["assessment_id"],
                "source_assessment_title": source["title"],
                "source_assessment_status": source["status"],
                "source_risk_id": risk["id"],
                "rule_version": "component-risk-1",
                "instance_keys": [instance_key],
                "interface_keys": [],
                "origin": "component_assessment",
            }
            bases[risk["id"]] = base
            suggestions.append(
                {
                    **base,
                    "key": f"assessment:{instance_key}:{risk['id']}",
                    "title": f"{node.name}: {risk['title']}",
                    "scenario": risk["threat_scenario"],
                    "mitigation_suggestion": risk["mitigation_plan"],
                    "priority": "medium",
                    "explanation": "Reassess the component scenario in this instance's configuration and operating environment. Source ratings and verified controls do not establish system risk.",
                }
            )
        paths = (
            [
                path
                for lifecycle_mode in ([mode] if mode else model.modes)
                for path in _paths(model, instance_key, lifecycle_mode, set(disabled))
            ]
            if risks
            else []
        )
        eligible += len(risks) * len(paths)
        groups = sorted({(path["priority"] != "high", len(path["path"])) for path in paths})
        source_count = 0
        for priority, length in groups:
            selected = sorted(
                (
                    path
                    for path in paths
                    if (path["priority"] != "high", len(path["path"])) == (priority, length)
                ),
                key=lambda path: (path["mode"], path["path"][-1]),
            )
            for risk in risks:
                for path in selected:
                    if source_count == PROPAGATION_LIMIT:
                        break
                    target = path["path"][-1]
                    target_node = nodes[target]
                    lifecycle_mode = path["mode"]
                    propagated.append(
                        {
                            **bases[risk["id"]],
                            **path,
                            "key": _propagation_key(
                                instance_key, risk["id"], lifecycle_mode, target
                            ),
                            "title": f"{node.name} risk can affect {target_node.name}",
                            "scenario": f"In {lifecycle_mode} mode, the component scenario '{risk['title']}' ({risk['threat_scenario']}) may affect {target_node.name} through {' → '.join(path['path'])}. Validate actual privileges, data dependencies and process consequences; reachability alone does not establish an exploit.",
                            "mitigation_suggestion": f"Component treatment: {risk['mitigation_plan']} Integration review: constrain privileges and flows on this path; validate freshness, command bounds, dependency loss and safe recovery at {target_node.name} in {lifecycle_mode} mode.",
                            "origin": "component_propagation",
                            "instance_keys": path["path"],
                            "explanation": "A component risk is connected to a downstream high-impact or control asset in one simultaneously active lifecycle mode. This is a review hypothesis, not a proven attack chain or inherited risk score.",
                        }
                    )
                    source_count += 1
                if source_count == PROPAGATION_LIMIT:
                    break
            if source_count == PROPAGATION_LIMIT:
                break
    propagated.sort(
        key=lambda row: (row["priority"] != "high", len(row["instance_keys"]), row["key"])
    )
    suggestions.extend(propagated[:PROPAGATION_LIMIT])
    return {
        "suggestions": suggestions,
        "propagation_total": eligible,
        "propagation_returned": min(eligible, PROPAGATION_LIMIT),
        "truncated": eligible > PROPAGATION_LIMIT,
        "limit": PROPAGATION_LIMIT,
    }
