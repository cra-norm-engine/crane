"""Deterministic review obligations; candidates are never assigned risk scores."""

from __future__ import annotations

import hashlib
import json

from app.schemas.system_risk import SystemComposition
from app.services.system_architecture_analysis import analyze_architecture

CATALOG_VERSION = "system-architecture-2"


def digest(value) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, default=str, separators=(",", ":")).encode()
    ).hexdigest()


def candidates(composition: SystemComposition, sources: dict | None = None) -> list[dict]:
    rows = []
    for component in composition.components:
        rows.append(
            {
                "key": f"component:{component.key}",
                "title": f"Component and evidence applicability: {component.name}",
                "scenario": "Review local threats, version/configuration compatibility, supplier assumptions and missing evidence.",
                "instance_keys": [component.key],
                "interface_keys": [],
                "rule_version": CATALOG_VERSION,
            }
        )
    for component in composition.components:
        profile = component.profile_snapshot
        if not profile:
            continue
        for scenario in profile.definition.scenarios:
            live_source = (sources or {}).get("component_assessments", {}).get(component.key, {})
            if any(
                scenario.key == f"risk_{risk['id'].replace('-', '')}"
                or scenario.threat_scenario.replace("{component}", component.name)
                == risk["threat_scenario"]
                for risk in live_source.get("risk_items", [])
            ):
                continue  # The linked assessment already supplies this same scenario with live provenance.
            rows.append(
                {
                    "key": f"profile:{component.key}:{scenario.key}",
                    "title": scenario.title.replace("{component}", component.name),
                    "scenario": scenario.threat_scenario.replace("{component}", component.name),
                    "mitigation_suggestion": scenario.mitigation_guidance.replace(
                        "{component}", component.name
                    ),
                    "instance_keys": [component.key],
                    "interface_keys": [],
                    "rule_version": f"profile:{profile.profile_id}@{profile.revision}",
                    "profile_id": profile.profile_id,
                    "profile_revision": profile.revision,
                }
            )
        for index, assumption in enumerate(profile.definition.assumptions):
            rows.append(
                {
                    "key": f"profile-assumption:{component.key}:{index}",
                    "title": f"Profile assumption: {component.name} ({index + 1})",
                    "scenario": assumption.replace("{component}", component.name),
                    "mitigation_suggestion": "Verify this assumption in the deployed system, or assess and address the consequences if it does not hold.",
                    "instance_keys": [component.key],
                    "interface_keys": [],
                    "rule_version": f"profile:{profile.profile_id}@{profile.revision}",
                }
            )
    from app.services.component_risk_analysis import component_risk_suggestions

    rows.extend(component_risk_suggestions(composition, sources or {})["suggestions"])
    for claim in composition.claims:
        source = (sources or {}).get("claims", {}).get(claim.key, {})
        for risk in source.get("risk_items", []):
            rows.append(
                {
                    "key": f"source:{claim.key}:{risk['id']}",
                    "title": f"Component scenario: {risk['title']}",
                    "scenario": risk["threat_scenario"],
                    "mitigation_suggestion": risk["mitigation_plan"],
                    "source_assessment_id": source.get("assessment_id"),
                    "source_risk_id": risk["id"],
                    "instance_keys": [claim.component_key],
                    "interface_keys": [],
                    "rule_version": CATALOG_VERSION,
                }
            )
    for report in (sources or {}).get("vulnerabilities", []):
        rows.append(
            {
                "key": f"vulnerability:{report['id']}",
                "title": f"Vulnerability applicability: {report['title']}",
                "scenario": "Review exploitability and system consequences of this reported vulnerability in the assembled configuration.",
                "instance_keys": [],
                "interface_keys": [],
                "rule_version": CATALOG_VERSION,
            }
        )
    for finding in (sources or {}).get("findings", []):
        rows.append(
            {
                "key": f"finding:{finding['id']}",
                "title": f"Dependency finding: {finding['vuln_id']} ({finding['component_name']})",
                "scenario": "Assess the reported dependency finding in the station context; a scanner severity is not a station risk rating.",
                "instance_keys": [],
                "interface_keys": [],
                "rule_version": CATALOG_VERSION,
            }
        )
    for interface in composition.interfaces:
        threats = [
            (
                "availability",
                "Loss, delay or resource exhaustion",
                "Loss or delay of this dependency disrupts control, operator view or safe recovery.",
            )
        ]
        if interface.kind in {"control", "management"}:
            threats.append(
                (
                    "commands",
                    "Unauthorized or abusive commands",
                    "A compromised or overprivileged source sends commands or changes configuration, including valid but dangerous requests.",
                )
            )
        if interface.kind in {"data", "control"}:
            threats.append(
                (
                    "integrity",
                    "Forged, replayed or stale data",
                    "Altered, replayed or stale messages lead to incorrect process decisions or misleading operator information.",
                )
            )
        if interface.kind == "update":
            threats.append(
                (
                    "update",
                    "Untrusted or incompatible update",
                    "An untrusted, rolled-back or partially applied update leaves the system compromised or incompatible.",
                )
            )
        for mode in interface.modes:
            for code, title, scenario in threats:
                rows.append(
                    {
                        "key": f"interface:{interface.key}:{mode}:{code}",
                        "title": f"{title}: {interface.key} ({mode})",
                        "scenario": scenario,
                        "instance_keys": [interface.source, interface.target],
                        "interface_keys": [interface.key],
                        "rule_version": CATALOG_VERSION,
                    }
                )
    for code, title, scenario in (
        (
            "process",
            "Process sequencing and legitimate command abuse",
            "Individually correct components interact to create incorrect sorting, unsafe motion or unexpected restart.",
        ),
        (
            "shared",
            "Shared dependencies and trust",
            "Shared credentials, management, power, time or network dependencies defeat multiple controls together.",
        ),
        (
            "safety",
            "Cybersecurity and protective functions",
            "Cyber-induced faults or common dependencies undermine protective functions; link the machine hazard analysis.",
        ),
        (
            "lifecycle",
            "Updates, recovery and end of support",
            "Mixed versions, interrupted updates, recovery or supplier end of support undermine system security.",
        ),
    ):
        rows.append(
            {
                "key": f"system:{code}",
                "title": title,
                "scenario": scenario,
                "instance_keys": [],
                "interface_keys": [],
                "rule_version": CATALOG_VERSION,
            }
        )
    for item in analyze_architecture(composition)["findings"]:
        rows.append(
            {
                "key": f"analysis:{item['key']}",
                "title": item["title"],
                "scenario": item["explanation"],
                "mitigation_suggestion": item["recommendation"],
                "instance_keys": item["instance_keys"],
                "interface_keys": item["interface_keys"],
                "rule_version": f"{item['analysis_version']}:{item['rule']}",
            }
        )
    return rows


def coverage_blockers(
    composition: SystemComposition, risks: dict[str, dict], sources: dict | None = None
) -> list[str]:
    blockers = []
    if not composition.inventory_reviewed:
        blockers.append("Confirm the component inventory and external dependencies are complete.")
    if not composition.interfaces_reviewed:
        blockers.append(
            "Confirm interfaces and lifecycle modes are complete, including physical and management access."
        )
    if not composition.residual_conclusion.strip():
        blockers.append("Record the system residual-risk conclusion.")
    for instance_key, source in (sources or {}).get("component_assessments", {}).items():
        if source["status"] != "approved":
            blockers.append(
                f"Component {instance_key}: source assessment '{source['title']}' is {source['status']}; complete its review before relying on it for approval."
            )
    for claim in composition.claims:
        if claim.disposition == "excluded":
            if not claim.rationale.strip():
                blockers.append(f"Claim {claim.key}: justify exclusion.")
        elif (
            claim.disposition != "verified"
            or claim.assumption_status != "satisfied"
            or not claim.rationale.strip()
            or not claim.verification_revision_ids
        ):
            blockers.append(
                f"Claim {claim.key}: verify applicability, assumptions and supporting evidence."
            )
    decisions = {review.key: review for review in composition.coverage}
    for candidate in candidates(composition, sources):
        review = decisions.get(candidate["key"])
        if not review or review.disposition == "pending" or not review.rationale.strip():
            blockers.append(f"Review required: {candidate['title']}")
        elif review.disposition == "assessed" and (
            not review.risk_item_ids
            or any(str(risk_id) not in risks for risk_id in review.risk_item_ids)
        ):
            blockers.append(f"Link assessed risks: {candidate['title']}")
    for risk in risks.values():
        review = risk.get("system_review") or {}
        if (
            not review
            or not review.get("controls_verified")
            or not review.get("verification_revision_ids")
        ):
            blockers.append(
                f"Risk {risk['title']}: record system consequences and control verification evidence."
            )
        if not risk.get("residual_risk_level") or risk.get("status") not in {
            "mitigated",
            "accepted",
            "closed",
        }:
            blockers.append(f"Risk {risk['title']}: complete treatment and residual-risk review.")
        if risk.get("residual_risk_level") in {"high", "critical"}:
            blockers.append(f"Risk {risk['title']}: unresolved high or critical residual risk.")
    return blockers
