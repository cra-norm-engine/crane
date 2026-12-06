"""Explainable architecture analysis. Graph paths do not establish exploitability."""

from collections import defaultdict, deque

from app.schemas.system_risk import SystemComposition

ANALYSIS_VERSION = "architecture-1"
PATH_LIMIT = 100


def semantic_model(model: SystemComposition) -> dict:
    data = model.model_dump(mode="json")
    fields = (
        "intended_purpose",
        "boundary",
        "deployment_conditions",
        "modes",
        "components",
        "interfaces",
        "zones",
        "conduits",
        "trust_boundaries",
    )
    result = {key: data[key] for key in fields}
    for component in result["components"]:
        component.pop("position", None)
    for region in result["zones"] + result["trust_boundaries"]:
        for field in ("x", "y", "width", "height", "color"):
            region.pop(field, None)
    return result


def _known(value: str) -> bool:
    return bool(value.strip()) and not value.lower().startswith(
        ("unknown", "confirm", "not specified", "to assess")
    )


def _articulation_points(nodes, adjacency):
    graph = {key: set() for key in nodes}
    for source, edges in adjacency.items():
        for target, _ in edges:
            graph[source].add(target)
            graph[target].add(source)
    discovery, low, parent, points = {}, {}, {}, set()

    def visit(node):
        discovery[node] = low[node] = len(discovery)
        children = 0
        for neighbor in sorted(graph[node]):
            if neighbor not in discovery:
                parent[neighbor] = node
                children += 1
                visit(neighbor)
                low[node] = min(low[node], low[neighbor])
                if node not in parent and children > 1:
                    points.add(node)
                if node in parent and low[neighbor] >= discovery[node]:
                    points.add(node)
            elif parent.get(node) != neighbor:
                low[node] = min(low[node], discovery[neighbor])

    for node in sorted(nodes):
        if node not in discovery:
            visit(node)
    return sorted(points)


def analyze_architecture(
    model: SystemComposition, *, mode=None, disabled_interface_keys=()
) -> dict:
    nodes = {node.key: node for node in model.components}
    zones = {zone.key: zone for zone in model.zones}
    disabled = set(disabled_interface_keys)
    edges = [
        edge
        for edge in model.interfaces
        if edge.key not in disabled and (not mode or mode in edge.modes)
    ]
    adjacency = defaultdict(list)
    for edge in edges:
        adjacency[edge.source].append((edge.target, edge.key))
        if edge.bidirectional:
            adjacency[edge.target].append((edge.source, edge.key))
    # Hosting is an explicit dependency: host compromise may affect hosted software.
    for node in model.components:
        if node.host_key:
            adjacency[node.host_key].append((node.key, None))
    for outgoing in adjacency.values():
        outgoing.sort(key=lambda pair: (pair[0], pair[1] or ""))
    critical = {
        node.key
        for node in model.components
        if node.criticality in {"high", "critical"}
        or node.safety_related == "yes"
        or node.kind in {"plc", "drive", "actuator", "safety"}
    }
    entries = {
        node.key
        for node in model.components
        if node.kind == "external"
        or node.internet_exposed == "yes"
        or (node.zone in zones and zones[node.zone].trust_level == "untrusted")
    }
    boundary_members = {
        boundary.key: set(boundary.component_keys)
        | {node.key for node in model.components if node.zone in boundary.zone_keys}
        for boundary in model.trust_boundaries
    }
    findings = []

    def finding(
        key,
        title,
        severity,
        explanation,
        recommendation,
        *,
        instances=(),
        interfaces=(),
        zone_keys=(),
        boundary_keys=(),
        rule="",
    ):
        findings.append(
            {
                "key": key,
                "title": title,
                "severity": severity,
                "explanation": explanation,
                "recommendation": recommendation,
                "instance_keys": sorted(set(instances)),
                "interface_keys": sorted(set(interfaces)),
                "zone_keys": sorted(set(zone_keys)),
                "boundary_keys": sorted(set(boundary_keys)),
                "rule": rule,
                "analysis_version": ANALYSIS_VERSION,
            }
        )

    if not zones:
        finding(
            "zones",
            "Security zones are not defined",
            "medium",
            "Components have labels but no explicit zone security requirements.",
            "Define zones and their trust and target security requirements.",
            rule="ARC-01",
        )
    for zone in model.zones:
        if zone.trust_level == "unknown" or zone.target_security_level == "unknown":
            finding(
                f"zone:{zone.key}",
                f"Zone requirements incomplete: {zone.name}",
                "medium",
                "Trust or target security level has not been specified. A diagram does not establish segregation.",
                "Document zone requirements using the system risk assessment; verify enforcement separately.",
                zone_keys=[zone.key],
                rule="ARC-02",
            )
    for node in model.components:
        missing = [
            label
            for label, value in (
                ("version", node.version),
                ("configuration", node.configuration),
                ("criticality", node.criticality),
                ("internet exposure", node.internet_exposed),
                ("safety relevance", node.safety_related),
            )
            if not _known(value)
        ]
        if missing:
            finding(
                f"asset:{node.key}:unknown",
                f"Asset information incomplete: {node.name}",
                "medium",
                "Unknown: "
                + ", ".join(missing)
                + ". Unknown properties do not establish low risk.",
                "Capture the missing properties and link the relevant supplier and station evidence.",
                instances=[node.key],
                rule="ARC-03",
            )
        if not any(
            claim.component_key == node.key
            and claim.disposition == "verified"
            and claim.assumption_status == "satisfied"
            and claim.verification_revision_ids
            for claim in model.claims
        ):
            finding(
                f"asset:{node.key}:evidence",
                f"Component assurance needs review: {node.name}",
                "info",
                "No verified applicability claim with evidence has been recorded for this instance.",
                "Review component evidence or document proportionate alternative verification.",
                instances=[node.key],
                rule="ARC-04",
            )
    crossings = []
    for edge in edges:
        source, target = nodes[edge.source], nodes[edge.target]
        crossed = sorted(
            key
            for key, members in boundary_members.items()
            if (source.key in members) != (target.key in members)
        )
        cross_zone = source.zone != target.zone
        if cross_zone or crossed:
            crossings.append(
                {
                    "interface_key": edge.key,
                    "source_zone": source.zone,
                    "target_zone": target.zone,
                    "boundary_keys": crossed,
                    "conduit_key": edge.conduit_key,
                }
            )
        if cross_zone and not edge.conduit_key:
            finding(
                f"interface:{edge.key}:conduit",
                f"Unassigned cross-zone interface: {edge.key}",
                "medium",
                f"{source.zone} communicates with {target.zone} without a declared conduit.",
                "Assign an appropriate conduit and identify permitted traffic and enforcement controls.",
                instances=[source.key, target.key],
                interfaces=[edge.key],
                zone_keys=[source.zone, target.zone],
                rule="ARC-05",
            )
        if (cross_zone or crossed) and edge.authenticated != "yes":
            finding(
                f"interface:{edge.key}:authentication",
                f"Boundary authentication needs review: {edge.key}",
                "high" if edge.kind in {"control", "management", "update"} else "medium",
                f"Authentication is {edge.authenticated} on a trust or zone crossing.",
                "Assess sender authentication and command authorization, with evidence for the deployed configuration.",
                instances=[source.key, target.key],
                interfaces=[edge.key],
                boundary_keys=crossed,
                rule="ARC-06",
            )
        if edge.kind in {"control", "management", "update"} and (
            edge.integrity_protected != "yes" or edge.authorized != "yes"
        ):
            finding(
                f"interface:{edge.key}:commands",
                f"Command or update protection incomplete: {edge.key}",
                "high",
                f"Integrity protection is {edge.integrity_protected}; authorization is {edge.authorized}. Valid command abuse also needs assessment.",
                "Define authorization, integrity/freshness checks and local process limits; verify them in the system.",
                instances=[source.key, target.key],
                interfaces=[edge.key],
                rule="ARC-07",
            )
        if edge.data_classification in {"confidential", "restricted"} and edge.encrypted != "yes":
            finding(
                f"interface:{edge.key}:confidentiality",
                f"Sensitive data protection incomplete: {edge.key}",
                "high",
                f"{edge.data_classification.title()} data uses an interface with encryption {edge.encrypted}.",
                "Assess confidentiality and key management across the complete data path.",
                instances=[source.key, target.key],
                interfaces=[edge.key],
                rule="ARC-08",
            )
    for conduit in model.conduits:
        if not conduit.permitted_traffic.strip() or not conduit.enforcement_keys:
            finding(
                f"conduit:{conduit.key}:controls",
                f"Conduit enforcement unspecified: {conduit.name}",
                "medium",
                "Permitted traffic or enforcing components have not been identified.",
                "Describe allowed traffic and the components that enforce these requirements.",
                instances=conduit.enforcement_keys,
                zone_keys=[conduit.source_zone, conduit.target_zone],
                rule="ARC-09",
            )
        elif not conduit.verification_revision_ids:
            finding(
                f"conduit:{conduit.key}:evidence",
                f"Conduit enforcement lacks verification: {conduit.name}",
                "medium",
                "Controls are declared but no retained verification revisions are referenced.",
                "Attach configuration and integration-test evidence; declared controls are not verified protection.",
                instances=conduit.enforcement_keys,
                zone_keys=[conduit.source_zone, conduit.target_zone],
                rule="ARC-10",
            )
    for boundary in model.trust_boundaries:
        if not boundary_members[boundary.key]:
            finding(
                f"boundary:{boundary.key}:empty",
                f"Trust boundary has no members: {boundary.name}",
                "medium",
                "Its outline has no declared component or zone membership.",
                "Specify which zones or components are inside the boundary.",
                boundary_keys=[boundary.key],
                rule="ARC-11",
            )
    reachability, predecessors = {}, {}
    for start in sorted(nodes):
        previous = {start: None}
        queue = deque([start])
        while queue:
            source = queue.popleft()
            for target, edge_key in adjacency[source]:
                if target not in previous:
                    previous[target] = (source, edge_key)
                    queue.append(target)
        reachability[start] = sorted(set(previous) - {start})
        if start in entries:
            predecessors[start] = previous
    paths, total_paths = [], 0
    for start in sorted(entries):
        for target in sorted(critical & set(reachability[start])):
            total_paths += 1
            if len(paths) >= PATH_LIMIT:
                continue
            path_nodes, path_edges = [target], []
            current = target
            while current != start:
                parent, edge_key = predecessors[start][current]
                path_nodes.append(parent)
                if edge_key:
                    path_edges.append(edge_key)
                current = parent
            path = {
                "source": start,
                "target": target,
                "instance_keys": list(reversed(path_nodes)),
                "interface_keys": list(reversed(path_edges)),
            }
            paths.append(path)
            finding(
                f"path:{start}:{target}",
                f"Exposure path: {nodes[start].name} → {nodes[target].name}",
                "high",
                "A directed communication/dependency path exists from an external or untrusted entry to a critical/control asset. Controls are not assumed defeated or effective.",
                "Review this complete path, its privilege boundaries and local protective measures; determine exploitability from evidence.",
                instances=path["instance_keys"],
                interfaces=path["interface_keys"],
                rule="ARC-12",
            )
    if total_paths > PATH_LIMIT:
        finding(
            "paths:truncated",
            "Additional exposure paths require review",
            "medium",
            f"{total_paths} entry-to-critical pairs are reachable; only {PATH_LIMIT} shortest paths are returned.",
            "Partition the model by lifecycle mode or review the remaining entry/target pairs explicitly. The displayed paths are not exhaustive.",
            instances=sorted(entries | critical),
            rule="ARC-15",
        )
    for attribute, label in (("identity_domain", "identity"), ("update_domain", "update trust")):
        domains = defaultdict(list)
        for node in model.components:
            if getattr(node, attribute).strip():
                domains[getattr(node, attribute)].append(node.key)
        for domain, members in sorted(domains.items()):
            if len(members) > 1:
                # Use member keys rather than free text to keep stable bounded finding identifiers.
                import hashlib

                group_key = hashlib.sha256(domain.encode()).hexdigest()[:16]
                finding(
                    f"shared:{attribute}:{group_key}",
                    f"Shared {label} dependency: {domain}",
                    "medium",
                    f"{len(members)} assets declare the same {label} domain. This is a common-cause review candidate, not proof of shared credentials.",
                    "Assess trust scope, key/credential compromise, revocation and recovery across these assets.",
                    instances=members,
                    rule="ARC-13",
                )
    bottlenecks = _articulation_points(nodes, adjacency)
    influences = [
        {
            "instance_key": key,
            "reachable_count": len(reachability[key]),
            "critical_reachable_count": len(set(reachability[key]) & critical),
            "structural_bottleneck": key in bottlenecks,
        }
        for key in nodes
    ]
    influences.sort(
        key=lambda item: (
            -item["critical_reachable_count"],
            -item["reachable_count"],
            item["instance_key"],
        )
    )
    for key in bottlenecks:
        if set(reachability[key]) & critical:
            finding(
                f"bottleneck:{key}",
                f"Structural bottleneck candidate: {nodes[key].name}",
                "medium",
                "Removing this vertex splits the undirected connectivity model. Actual redundancy and functional dependencies require engineering review.",
                "Review redundancy, common dependencies and safe failure/recovery behavior.",
                instances=[key],
                rule="ARC-14",
            )
    property_total = len(nodes) * 5 + len(edges) * 4
    property_known = sum(
        sum(
            _known(value)
            for value in (
                node.version,
                node.configuration,
                node.criticality,
                node.internet_exposed,
                node.safety_related,
            )
        )
        for node in nodes.values()
    ) + sum(
        sum(
            getattr(edge, field) != "unknown"
            for field in ("authenticated", "encrypted", "integrity_protected", "authorized")
        )
        for edge in edges
    )
    severity_order = {"high": 0, "medium": 1, "info": 2}
    findings.sort(key=lambda item: (severity_order[item["severity"]], item["key"]))
    return {
        "analysis_version": ANALYSIS_VERSION,
        "mode": mode,
        "disabled_interface_keys": sorted(disabled),
        "simulation": bool(disabled) or mode is not None,
        "metrics": {
            "components": len(nodes),
            "interfaces": len(edges),
            "zones": len(zones),
            "conduits": len(model.conduits),
            "trust_boundaries": len(model.trust_boundaries),
            "boundary_crossings": len(crossings),
            "entry_points": len(entries),
            "critical_assets": len(critical),
            "exposure_paths": total_paths,
            "paths_returned": len(paths),
            "captured_properties": property_known,
            "expected_properties": property_total,
            "information_completeness_pct": round(property_known * 100 / property_total)
            if property_total
            else 0,
            "findings_high": sum(f["severity"] == "high" for f in findings),
            "findings_medium": sum(f["severity"] == "medium" for f in findings),
            "findings_info": sum(f["severity"] == "info" for f in findings),
        },
        "findings": findings,
        "paths": paths,
        "paths_truncated": total_paths > PATH_LIMIT,
        "crossings": crossings,
        "reachability": reachability,
        "influences": influences,
        "structural_bottlenecks": bottlenecks,
        "limits": [
            "Paths show structural reachability, not verified exploit chains or probabilities.",
            "All-modes analysis unions available connections; inspect individual modes before treating a path as simultaneously available.",
            "Protection properties are declarations; verification remains evidence-based.",
            "Bottlenecks are topology candidates, not proven single points of failure.",
            f"At most {PATH_LIMIT} shortest entry-to-critical paths are returned; totals disclose truncation.",
        ],
    }
