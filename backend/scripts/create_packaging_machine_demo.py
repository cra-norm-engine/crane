"""Create the requested four-component illustration in the local CRANE development app.

Run inside the backend container: python scripts/create_packaging_machine_demo.py
Uses the existing server-side maintenance pattern; never logs or persists tokens.
Only creates or refines this dedicated DEMO case. A checkpoint makes reruns resumable.
"""

from __future__ import annotations

import json
from pathlib import Path

import httpx
from sqlalchemy import select

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.permissions import Permission, get_permissions_from_user
from app.core.security import create_access_token
from app.models.user import User
from app.schemas.system_risk import SystemComposition

OUT = Path(__file__).resolve().parents[1] / "demo-output/packaging-machine-demo"
METHOD = "PROVISIONAL DESIGN RATINGS. Hybrid: system purpose → component risks → integration risks. Illustrative ordinal scoring: low=1, medium=2, high=3, critical=4; likelihood × impact: 1–3 low, 4–6 medium, 8–9 high, 12–16 critical. Likelihood anchors: low=restricted physical/privileged access; medium=plausible access but protections unconfirmed; high=demonstrated reachable weakness; critical=demonstrated readily repeatable compromise. Impact anchors: low=minor local effect; medium=component disruption; high=extended machine outage/integrity loss; critical=credible severe-injury consequence requiring hazard review. Medium likelihood here is a placeholder for unconfirmed access, not an observed frequency. No averaging or inheritance of component scores."
ASSUMPTIONS = "Based on the supplied 111.jpeg illustration only. Versions, protocols, wiring, access restrictions and support periods are assumptions to confirm. Planned controls have not been tested; no residual-risk acceptance, machinery safety or CRA conformity is established."
# key, name, graphical type, local scenario, treatment, local impact
COMPONENTS = [
    (
        "CTRL",
        "Control software",
        "software",
        "An attacker changes a packaging recipe or control program.",
        "Restrict recipe/program changes to authorised roles; validate and log changes.",
        "high",
    ),
    (
        "DRIVE",
        "Drive unit",
        "drive",
        "An attacker changes drive speed, torque or restart parameters.",
        "Lock parameter writes and enforce local speed/torque limits.",
        "medium",
    ),
    (
        "SAFE",
        "Safety sensor",
        "sensor",
        "Sensor configuration or status is altered to indicate a clear area.",
        "Restrict configuration; detect stale/fault status; validate protective behaviour.",
        "high",
    ),
    (
        "COMM",
        "Communication module",
        "network",
        "Exposed management services allow unauthorised network configuration.",
        "Disable unused services; separate maintenance access; use individual credentials.",
        "medium",
    ),
]
# ref, title, scenario, affected components, connections, impact, requirement, annex code, test
RISKS = [
    (
        "S1",
        "Wrong commands cause unexpected motion",
        "A changed recipe sends valid but dangerous commands from control software to the drive.",
        ["CTRL", "DRIVE"],
        ["commands"],
        "critical",
        "R1 · Control software validates sequence and limits; drive enforces independent motion bounds.",
        "ANNEX-I-PART-I-7",
        "Attempt out-of-range and replayed commands; confirm limits and no automatic restart.",
    ),
    (
        "S2",
        "A cyber fault defeats the protective stop",
        "Altered sensor configuration, stale status or shared maintenance access defeats the protective stop while the drive remains enabled.",
        ["SAFE", "DRIVE", "COMM"],
        ["protective_stop", "sensor_setup"],
        "critical",
        "R2 · Sensor faults trigger the defined safe response; the drive stop cannot be bypassed by normal control software.",
        "ANNEX-I-PART-I-12",
        "Test sensor loss, stale status, tampered configuration and stop behaviour against the machine hazard analysis.",
    ),
    (
        "S3",
        "Maintenance access reaches motion control",
        "A compromised maintenance workstation enters through the communication module and changes control or drive settings.",
        ["COMM", "CTRL", "DRIVE", "MAINT"],
        ["remote_access", "control_link", "drive_setup"],
        "critical",
        "R3 · Communication module allows only authorised maintenance flows; control software and drive use separate least-privilege roles.",
        "ANNEX-I-PART-I-5",
        "Try unauthorised logins and cross-zone writes; confirm rejected access and useful logs.",
    ),
    (
        "S4",
        "Network faults disrupt control and recovery",
        "If control or maintenance traffic shares the assumed network, flooding or loss disrupts supervision, command delivery or recovery. Whether loss of COMM affects the direct CTRL→DRIVE or SAFE→DRIVE paths is unconfirmed.",
        ["COMM", "CTRL", "DRIVE", "SAFE"],
        ["control_link", "commands", "protective_stop"],
        "high",
        "R4 · Bound network load; define communication-loss behaviour and preserve protective independence.",
        "ANNEX-I-PART-I-9",
        "Flood and disconnect each interface; verify timeout, defined stop and controlled recovery.",
    ),
    (
        "S5",
        "Mixed or malicious updates break integration",
        "A tampered or incompatible update changes component behaviour or leaves control, drive and sensor versions incompatible.",
        ["CTRL", "DRIVE", "SAFE", "COMM"],
        ["control_link", "drive_setup", "sensor_setup"],
        "critical",
        "R5 · Each component validates authorised updates; the integrator maintains a tested version matrix and staged rollback procedure.",
        "ANNEX-I-PART-I-4",
        "Reject a tampered image; interrupt update; test approved version combinations and rollback.",
    ),
    (
        "S6",
        "Recovery restores an unsafe configuration",
        "During maintenance recovery, an old backup restores obsolete credentials, drive limits or sensor settings. Returning to normal mode permits unexpected motion unless restart is deliberately inhibited.",
        ["CTRL", "DRIVE", "SAFE", "COMM"],
        ["control_link", "drive_setup", "sensor_setup"],
        "critical",
        "R6 · Restore only approved configurations; require consistency checks and deliberate restart after recovery.",
        "ANNEX-I-PART-I-3",
        "Restore an obsolete backup; confirm configuration checks, credential handling and inhibited automatic restart.",
    ),
]


# Each condition is a hypothesis; pass limits come from the actual machine specification.
DETAILS = {
    "S1": {
        "precondition": "Normal mode; an attacker can change a recipe/program or replay commands on the assumed CTRL→DRIVE interface.",
        "consequence": "Unexpected motion could expose an operator to severe injury. Credibility and severity require the machine hazard analysis; no injury probability is asserted.",
        "likelihood": "Provisional medium: recipe-write access and command replay resistance are unknown. Confirm privileges, command validation and whether the software has a direct drive-control role.",
        "owner": "Machine integrator; control-software and drive teams",
        "pass": "PKG-T1: exercise out-of-range values, forbidden sequences and stale/replayed commands. Pass only if the approved motion bounds and sequence rules are enforced, rejected writes are logged, and faults cannot trigger automatic restart. Motion limits are not supplied.",
    },
    "S2": {
        "precondition": "Normal/maintenance mode; sensor settings or a protective-stop signal can be altered. A direct SAFE→DRIVE stop is an assumed functional dependency, not verified safety wiring.",
        "consequence": "Loss or bypass of the protective function during hazardous motion could cause severe injury. No safety controller, SIL/PL or stop-time performance is established by the image.",
        "likelihood": "Provisional medium: configurability and attack access to the sensor are unknown. Confirm its actual interface, safety logic and independent stop path; remove sensor_setup if no such interface exists.",
        "owner": "Machine integrator and functional-safety lead; sensor/drive suppliers",
        "pass": "PKG-T2: test sensor loss, stale status, tampered configuration and attempted bypass. Pass only if the defined safe state occurs within the stop-time limit from the approved hazard analysis and normal control cannot override it. Stop-time limit is not supplied; this test cannot yet be closed.",
    },
    "S3": {
        "precondition": "Maintenance/update mode; the assumed workstation has a permitted route through COMM to control or drive management. Neither remote Internet access nor that routing is shown in the image.",
        "consequence": "Unauthorised parameter/program changes could enable hazardous motion after service. Network reachability alone does not demonstrate a privilege escalation or successful attack.",
        "likelihood": "Provisional medium: service access, credentials, routing and least-privilege enforcement are unconfirmed. Verify physical/local access and actual maintenance rules before revising likelihood.",
        "owner": "Machine integrator and service-access owner; communication-module team",
        "pass": "PKG-T3: try unauthenticated, wrong-role and cross-zone configuration writes in maintenance/update modes. Pass only if each forbidden write is denied and logged, intended service still works, and service access is disabled outside its approved window.",
    },
    "S4": {
        "precondition": "Normal mode or service recovery; affected traffic shares a network/resource. COMM is a management-path bottleneck in this model; common dependence of both motion and protection is unproven.",
        "consequence": "Loss of supervision, production interruption, rejected packages or extended recovery. A protective-function failure is assessed separately in S2 rather than inferred from a network outage.",
        "likelihood": "Provisional medium: bandwidth/resource limits and fault behaviour are unknown. Confirm which traffic physically shares COMM and whether the independent functional links survive its loss.",
        "owner": "Machine integrator and network/control teams",
        "pass": "PKG-T4: overload the actual shared network, disconnect COMM, then disconnect command and protective links separately. Pass only if each response matches its approved fault specification, protection remains effective, and deliberate recovery meets agreed timeout/recovery bounds. Bounds are not supplied.",
    },
    "S5": {
        "precondition": "Update mode with motion inhibited; component firmware/software is writable using an assumed delivery path. Authenticity, compatibility, support and interruption handling are unconfirmed.",
        "consequence": "An incompatible or tampered update could disable limits/protection and allow hazardous motion when operation resumes. No such vulnerable update mechanism is demonstrated.",
        "likelihood": "Provisional medium: update permissions, trust anchors and version compatibility are unknown. Confirm actual mechanisms, including locally loaded updates and non-networked components.",
        "owner": "Machine integrator and each component supplier",
        "pass": "PKG-T5: attempt a modified image, an unsupported version combination, and an interrupted update while motion is inhibited. Pass only if unauthorised/incompatible content is rejected, interruption reaches a defined recoverable state, rollback obeys the approved security policy, and motion stays inhibited until version/configuration checks pass. Retain the version and support register.",
    },
    "S6": {
        "precondition": "Maintenance recovery then return to normal mode; a backup can restore security-relevant settings or credentials across components.",
        "consequence": "Restored obsolete drive limits or sensor settings followed by unintended restart could cause severe injury. Impact is critical provisionally, consistently with S1/S2, pending hazard analysis.",
        "likelihood": "Provisional medium: backup provenance, configuration consistency checks and restart interlocks are unknown. Verify what each restore actually changes.",
        "owner": "Machine integrator and recovery/service owner",
        "pass": "PKG-T6: restore an obsolete but authentic backup and interrupt restoration. Pass only if incompatible/unsafe configurations block return to operation, restored credentials follow the approved policy, and explicit authorised restart is required after consistency checks. Retain backup identity and approved configuration baseline.",
    },
}


def main():
    assert settings.environment.lower() in {
        "development",
        "dev",
        "local",
        "test",
    }, "Local development case only"
    OUT.mkdir(parents=True, exist_ok=True)
    checkpoint = OUT / "records.json"
    records = json.loads(checkpoint.read_text()) if checkpoint.exists() else {}
    required = {
        Permission.product_write,
        Permission.release_write,
        Permission.risk_assessment_write,
        Permission.risk_item_write,
        Permission.requirement_mapping_write,
    }
    with SessionLocal() as db:
        actor = next(
            u
            for u in db.scalars(
                select(User).where(User.is_active.is_(True)).order_by(User.created_at)
            )
            if "admin" in u.role_names
            and not u.must_change_password
            and required.issubset(get_permissions_from_user(u))
        )
        actor_id = str(actor.id)
        token = create_access_token(actor_id, extra_claims={"ver": actor.token_version})
    client = httpx.Client(
        base_url="http://127.0.0.1:8000/api/v1",
        headers={"Authorization": f"Bearer {token}"},
        timeout=90,
    )

    def api(method, path, **kwargs):
        response = client.request(method, path, **kwargs)
        if response.is_error:
            raise RuntimeError(f"{method} {path}: {response.status_code}: {response.text[:600]}")
        return response.json()

    def remember(key, path, payload):
        if key not in records:
            records[key] = api("POST", path, json=payload)
            checkpoint.write_text(json.dumps(records, indent=2))
        return records[key]

    def refine(key, path, fields):
        record = records[key]
        if any(record.get(field) != value for field, value in fields.items()):
            record = api("PATCH", f"{path}/{record['id']}", json=fields)
            records[key] = record
            checkpoint.write_text(json.dumps(records, indent=2))
        return record

    def product(key, name, parent=None):
        return remember(
            key,
            "/products/",
            {
                "product_code": f"DEMO-PACK-{key.upper()}-20261207",
                "name": f"DEMO · {name}",
                "description": ASSUMPTIONS,
                "manufacturer_name": "Illustrative machine integrator",
                "intended_use": "Package products using controlled drive motion and a protective sensor."
                if not parent
                else name,
                "product_type": "Packaging machine" if not parent else "Digital component",
                "parent_product_id": parent,
                "is_embedded_product": key != "ctrl",
                "system_profile_json": {
                    "sold_as_product": True,
                    "who_integrates_system": "Illustrative integrator",
                    "marketed_as_product": True,
                    "core_minimum_products_combination": "Control software, drive unit, safety sensor and communication module",
                }
                if not parent
                else None,
            },
        )

    def baseline(key, item, title):
        release = remember(
            key + "_release",
            "/product-releases/",
            {
                "product_id": item["id"],
                "user_version": "Illustration 1.0",
                "release_notes": ASSUMPTIONS,
            },
        )
        assessment = remember(
            key + "_assessment",
            "/risk-assessments",
            {
                "product_id": item["id"],
                "product_release_id": release["id"],
                "title": title,
                "methodology": METHOD,
                "summary": ASSUMPTIONS,
                "owner_user_id": actor_id,
            },
        )
        assert (
            api("GET", f"/risk-assessments/{assessment['id']}")["status"] == "draft"
        ), "Do not modify a reviewed case"
        assessment = refine(
            key + "_assessment",
            "/risk-assessments",
            {"methodology": METHOD, "summary": ASSUMPTIONS},
        )
        return release, assessment

    machine = product("machine", "Packaging machine")
    assert machine["product_code"] == "DEMO-PACK-MACHINE-20261207"
    release, assessment = baseline("machine", machine, "Packaging machine · system risks")
    aid = assessment["id"]
    component_records = {}
    for key, name, kind, scenario, treatment, impact in COMPONENTS:
        item = product(key.lower(), name, machine["id"])
        child_release, child_assessment = baseline(key.lower(), item, f"{name} · component risks")
        local = remember(
            key + "_risk",
            "/risk-items",
            {
                "risk_assessment_id": child_assessment["id"],
                "title": {
                    "CTRL": "Recipe or program tampering",
                    "DRIVE": "Unauthorised parameter change",
                    "SAFE": "False clear or stale sensor status",
                    "COMM": "Unauthorised management access",
                }[key],
                "description": "Bottom-up component scenario. Reassess consequences in the machine; this local rating is not a system rating.",
                "threat_scenario": scenario,
                "asset_affected": name,
                "likelihood": "medium",
                "impact": impact,
                "risk_level": "medium",
                "mitigation_plan": treatment,
                "owner_user_id": actor_id,
            },
        )
        profile = remember(
            key + "_profile",
            "/component-profiles",
            {
                "name": f"Packaging demo · {name}",
                "category": "Packaging illustration",
                "description": "Unverified reusable component guidance",
                "source_assessment_id": child_assessment["id"],
                "definition": {
                    "properties": {
                        "name": name,
                        "kind": kind,
                        "configuration": "Illustrative configuration; confirm actual settings",
                        "criticality": "critical" if key in {"SAFE", "DRIVE"} else "high",
                        "safety_related": "yes" if key in {"SAFE", "DRIVE"} else "unknown",
                    },
                    "reference_component_release_id": child_release["id"],
                    "scenarios": [
                        {
                            "key": "risk_" + local["id"].replace("-", ""),
                            "title": local["title"],
                            "threat_scenario": scenario,
                            "mitigation_guidance": treatment,
                        }
                    ],
                    "assumptions": [
                        "Confirm version, configuration, interfaces and support period before relying on this assessment."
                    ],
                    "evidence_expectations": [
                        "Supplier security guidance and support information",
                        "Configuration and integration test results",
                    ],
                },
            },
        )
        component_records[key] = (child_release, child_assessment, profile)

    positions = {"COMM": (40, 100), "CTRL": (320, 100), "DRIVE": (600, 100), "SAFE": (600, 300)}
    components = []
    for key, *_ in COMPONENTS:
        child_release, child_assessment, profile = component_records[key]
        components.append(
            {
                **profile["definition"]["properties"],
                "key": key,
                "zone": "MACHINE",
                "position": {"x": positions[key][0], "y": positions[key][1]},
                "security_notes": {
                    "CTRL": "A1: Image names control software but does not identify its host, controller runtime or exact command authority. Confirm these dependencies.",
                    "DRIVE": "A2: Speed/torque limits, restart logic and protective-stop terminals are unconfirmed. No safety performance is claimed.",
                    "SAFE": "A3: Image identifies a safety sensor only. Network configuration, safety logic and a direct stop-to-drive path are assumptions; remove unsupported interfaces.",
                    "COMM": "A4: Management routing and shared traffic are assumed. No Internet exposure, VPN, segmentation or enforcement is demonstrated.",
                }[key],
                "component_release_id": child_release["id"],
                "assessment_source_id": child_assessment["id"],
                "profile_snapshot": {
                    k: profile[k]
                    for k in (
                        "family_id",
                        "revision",
                        "name",
                        "category",
                        "description",
                        "definition",
                    )
                }
                | {"profile_id": profile["id"]},
            }
        )
    components.append(
        {
            "key": "MAINT",
            "name": "Maintenance workstation (assumed)",
            "kind": "external",
            "zone": "EXTERNAL",
            "position": {"x": -320, "y": 100},
            "criticality": "medium",
            "internet_exposed": "unknown",
            "configuration": "Assumed external service workstation; remote connectivity must be confirmed",
        }
    )

    def edge(key, source, target, kind, purpose, modes):
        return {
            "key": key,
            "source": source,
            "target": target,
            "kind": kind,
            "protocol": "Unspecified in supplied image",
            "purpose": purpose,
            "modes": modes,
        }

    model = SystemComposition.model_validate(
        {
            "intended_purpose": "Illustrative packaging machine: control software commands a drive; a safety sensor requests a protective stop.",
            "boundary": "The image identifies four component categories only. Software hosting/controller runtime and safety logic are not shown. Topology and the external maintenance workstation are modelling assumptions, not an as-built inventory. The integrator owns combined-behaviour review; component approval is not inherited.",
            "deployment_conditions": "Assumed industrial site with normal, maintenance and update modes. Versions, topology, protocols, protective wiring and expected service life are to be confirmed. See 111.jpeg for conceptual components only.",
            "modes": ["normal", "maintenance", "update"],
            "components": components,
            "interfaces": [
                edge(
                    "remote_access",
                    "MAINT",
                    "COMM",
                    "management",
                    "Assumed service access; confirm whether remote connectivity exists.",
                    ["maintenance", "update"],
                ),
                edge(
                    "control_link",
                    "COMM",
                    "CTRL",
                    "management",
                    "Authorised control configuration and software transfer.",
                    ["normal", "maintenance", "update"],
                ),
                edge(
                    "commands",
                    "CTRL",
                    "DRIVE",
                    "control",
                    "Motion commands; enforce speed, sequence and restart limits.",
                    ["normal"],
                ),
                edge(
                    "protective_stop",
                    "SAFE",
                    "DRIVE",
                    "dependency",
                    "Assumed protective-stop path. Actual independence and stop behaviour require hazard analysis and testing.",
                    ["normal", "maintenance"],
                ),
                edge(
                    "drive_setup",
                    "COMM",
                    "DRIVE",
                    "management",
                    "Assumed drive setup/update channel; confirm actual update mechanism.",
                    ["maintenance", "update"],
                ),
                edge(
                    "sensor_setup",
                    "COMM",
                    "SAFE",
                    "management",
                    "Assumed sensor setup/update channel; confirm whether sensor has a programmable network interface.",
                    ["maintenance", "update"],
                ),
            ],
            "zones": [
                {
                    "key": "EXTERNAL",
                    "name": "Assumed service access",
                    "x": -350,
                    "y": 25,
                    "width": 280,
                    "height": 240,
                    "color": "#dc2626",
                    "trust_level": "untrusted",
                },
                {
                    "key": "MACHINE",
                    "name": "Packaging machine · assumed connections",
                    "x": 0,
                    "y": 25,
                    "width": 870,
                    "height": 440,
                    "color": "#2563eb",
                    "trust_level": "unknown",
                },
            ],
            "trust_boundaries": [
                {
                    "key": "PRODUCT",
                    "name": "Illustrative product boundary",
                    "x": -20,
                    "y": -20,
                    "width": 910,
                    "height": 510,
                    "color": "#d97706",
                    "zone_keys": ["MACHINE"],
                }
            ],
            "inventory_reviewed": False,
            "interfaces_reviewed": False,
            "residual_conclusion": "Draft illustration. Component details and system consequences have been assessed as hypotheses. Confirm the physical inventory, interfaces, supplier support, protective independence, and planned tests before independent review or release. Residual risk is not yet assessed.",
        }
    ).model_dump(mode="json")
    state = api("GET", f"/risk-assessments/{aid}/system")
    state = api(
        "PUT",
        f"/risk-assessments/{aid}/system",
        json={"composition": model, "expected_digest": state["digest"]},
    )
    annex = {r["code"]: r["id"] for r in api("GET", "/annex-requirements")}
    system_risks = {}
    for ref, title, scenario, nodes, edges, impact, requirement, code, test in RISKS:
        detail = DETAILS[ref]
        risk = remember(
            ref,
            "/risk-items",
            {
                "risk_assessment_id": aid,
                "title": f"{ref} · {title}",
                "description": "Top-down integration assessment; includes component-local threats, without inheriting their scores.",
                "threat_scenario": scenario,
                "asset_affected": ", ".join(nodes),
                "likelihood": "medium",
                "impact": impact,
                "risk_level": "high" if impact == "critical" else "medium",
                "mitigation_plan": requirement + " Test: " + test,
                "owner_user_id": actor_id,
                "system_review": {
                    "instance_keys": nodes,
                    "interface_keys": edges,
                    "likelihood_reason": "Plausible under the assumed access paths; authentication and configuration are not established. This is a reasoned illustration, not a measured frequency.",
                    "consequence": "Potential injury from unexpected motion or impaired protection; coordinate with machinery hazard analysis."
                    if impact == "critical"
                    else "Machine outage, rejected packages or extended recovery.",
                    "residual_reason": "Not assessed: requirements are planned and no verification evidence has been supplied.",
                    "confidence": "low",
                    "controls_verified": False,
                },
            },
        )
        risk = refine(
            ref,
            "/risk-items",
            {
                "title": f"{ref} · {title}",
                "description": "Design hypothesis. " + detail["precondition"],
                "threat_scenario": scenario,
                "impact": impact,
                "risk_level": "high" if impact == "critical" else "medium",
                "mitigation_plan": requirement
                + " Owner: "
                + detail["owner"]
                + ". Pass criteria: "
                + detail["pass"],
                "system_review": {
                    "instance_keys": nodes,
                    "interface_keys": edges,
                    "likelihood_reason": detail["likelihood"],
                    "consequence": detail["consequence"],
                    "residual_reason": "Not assessed: requirements are planned. Test limits, supplier evidence and actual control effectiveness must be confirmed before rating residual risk.",
                    "confidence": "low",
                    "controls_verified": False,
                    "verification_revision_ids": [],
                },
            },
        )
        system_risks[ref] = risk
        remember(
            ref + "_mapping",
            "/requirement-mappings",
            {
                "product_release_id": release["id"],
                "risk_item_id": risk["id"],
                "annex_requirement_id": annex[code],
                "engineering_requirement_ref": requirement,
                "sdl_activity": "requirements",
                "implementation_status": "planned",
                "evidence_summary": "Allocated to "
                + ", ".join(nodes)
                + ". Acceptance test: "
                + test
                + " No result available.",
            },
        )
        refine(
            ref + "_mapping",
            "/requirement-mappings",
            {
                "engineering_requirement_ref": "PKG-R" + ref[1:],
                "evidence_summary": requirement
                + " Owner: "
                + detail["owner"]
                + ". Allocated to "
                + ", ".join(nodes)
                + ". "
                + detail["pass"]
                + " Status: planned; no test result available. Annex mapping is illustrative and does not establish conformity.",
            },
        )

    # Group model-generated hypotheses under the six human-readable system
    # risks. "Assessed" records reasoning, not satisfied assumptions or tests.
    links = {
        "CTRL": ["S1", "S5", "S6"],
        "DRIVE": ["S1", "S2", "S6"],
        "SAFE": ["S2", "S5", "S6"],
        "COMM": ["S3", "S4", "S5"],
        "MAINT": ["S3"],
    }
    state = api("GET", f"/risk-assessments/{aid}/system")
    coverage = []
    for candidate in state["candidates"]:
        key = candidate["key"]
        if key.startswith(("component:", "assessment:", "profile-assumption:")):
            instance = candidate["instance_keys"][0]
            refs = links[instance]
            reason = f"Component {instance}: local scenario and unconfirmed version/configuration/support assumptions are considered in the allocated system consequences and requirements. Confirm supplier evidence before relying on them."
        elif key.startswith("propagation:"):
            source = candidate["instance_keys"][0]
            refs = (
                ["S2"] if source == "SAFE" else ["S1"] if source == "CTRL" else ["S3", "S4", "S5"]
            )
            if "SAFE" in candidate["instance_keys"] and "S2" not in refs:
                refs.append("S2")
            reason = (
                "The component scenario may propagate along "
                + " → ".join(candidate["instance_keys"])
                + " in "
                + candidate["mode"]
                + ". Validate privileges, protective independence and receiving-component behaviour; a reachable path is not a proven exploit."
            )
        elif key.startswith("interface:"):
            _, edge_key, mode, threat = key.split(":")
            refs = (
                ["S4"] if threat == "availability" else ["S1"] if edge_key == "commands" else ["S3"]
            )
            if edge_key in {"protective_stop", "sensor_setup"}:
                refs.append("S2")
            if mode == "update":
                refs.append("S5")
            if mode == "maintenance":
                refs.append("S6")
            reason = f"Interface {edge_key}, mode {mode}: {threat} is covered by the linked system scenarios and their explicit acceptance tests. Protocol and enforcement assumptions still require confirmation."
        elif key in {"system:process", "system:shared", "system:safety", "system:lifecycle"}:
            refs = {
                "system:process": ["S1", "S6"],
                "system:shared": ["S3", "S4"],
                "system:safety": ["S2"],
                "system:lifecycle": ["S5", "S6"],
            }[key]
            reason = "System-level interactions are assessed separately from component ratings; the linked requirements address the combined consequence."
        elif key.startswith("analysis:"):
            rule = candidate["rule_version"].split(":")[-1]
            if rule in {"ARC-03", "ARC-04"}:
                refs = links[candidate["instance_keys"][0]]
                reason = "Incomplete asset and supplier assurance data is an explicit evidence gap. Confirm versions, configuration, intended interfaces and support; the linked requirements remain planned."
            elif rule == "ARC-14":
                refs = ["S4"]
                reason = "The communication module is a shared dependency; loss and overload tests in R4 must demonstrate defined behaviour and protective independence."
            elif rule in {"ARC-02", "ARC-05", "ARC-06", "ARC-12"}:
                refs = ["S3", "S4"]
                if "SAFE" in candidate["instance_keys"]:
                    refs.append("S2")
                reason = "The declared boundary/path identifies maintenance access and shared network exposure. R3 requires authorised flows and R4 checks loss/overload effects; zone outlines alone do not prove isolation."
            elif rule == "ARC-07":
                refs = ["S1"] if "commands" in candidate["interface_keys"] else ["S3", "S5"]
                if "sensor_setup" in candidate["interface_keys"]:
                    refs.append("S2")
                reason = "Command or update protection is unknown. The linked requirements demand bounded commands, controlled configuration or authenticated compatible updates; effectiveness is unverified."
            else:
                raise AssertionError(f"Review new architecture finding explicitly: {key}")
        else:
            raise AssertionError(f"Review new candidate explicitly: {key}")
        refs = list(dict.fromkeys(refs))
        coverage.append(
            {
                "key": key,
                "disposition": "assessed",
                "risk_item_ids": [system_risks[r]["id"] for r in refs],
                "rationale": reason
                + " Assessed in "
                + ", ".join(refs)
                + ". Requirement/test traceability: "
                + ", ".join(f"PKG-R{r[1:]} / PKG-T{r[1:]}" for r in refs)
                + ". Component scores are not transferred. Controls remain unverified.",
            }
        )
    assert len(coverage) == len(state["candidates"])
    model["coverage"] = coverage
    state = api(
        "PUT",
        f"/risk-assessments/{aid}/system",
        json={"composition": model, "expected_digest": state["digest"]},
    )
    analysis = api("POST", f"/risk-assessments/{aid}/system/analyze", json={"composition": model})
    exported = api("GET", f"/risk-assessments/{aid}/system/export")
    current = api("GET", f"/risk-assessments/{aid}")
    assert current["status"] == "draft" and len(current["risk_items"]) == 6
    assert current["approved_at"] is None and state["approved_snapshot"] is None
    assert all(
        r["residual_risk_level"] is None and not r["system_review"]["controls_verified"]
        for r in current["risk_items"]
    )
    actual_risks = {r["title"].split(" · ")[0]: r for r in current["risk_items"]}
    assert actual_risks["S6"]["impact"] == "critical"
    assert actual_risks["S6"]["risk_level"] == "high"
    assert all(
        r["system_review"]["likelihood_reason"].startswith("Provisional medium:")
        for r in actual_risks.values()
    )
    actual_mappings = api("GET", "/requirement-mappings", params={"release_id": release["id"]})
    assert {m["engineering_requirement_ref"] for m in actual_mappings} == {
        f"PKG-R{i}" for i in range(1, 7)
    }
    assert all(m["implementation_status"] == "planned" for m in actual_mappings)
    assert len(state["composition"]["components"]) == 5
    assert len(state["sources"]["component_assessments"]) == 4
    assert (
        len(
            [
                r
                for r in analysis["component_risks"]["suggestions"]
                if r["origin"] == "component_assessment"
            ]
        )
        == 4
    )
    assert not state["sources_stale"] and state["blockers"]
    assert analysis["coverage"]["reviewed"] == analysis["coverage"]["candidates"]
    assert not any(b.startswith("Review required:") for b in state["blockers"])
    for filename, data in [
        ("system-model.json", model),
        ("assessment-export.json", exported),
        ("analysis.json", analysis),
        ("risk-register.json", current["risk_items"]),
        ("requirement-traceability.json", actual_mappings),
    ]:
        (OUT / filename).write_text(json.dumps(data, indent=2))
    verification = {
        "product_id": machine["id"],
        "assessment_id": aid,
        "diagram_url": f"http://localhost:5173/risk-assessments/{aid}/model",
        "assessment_url": f"http://localhost:5173/risk-assessments/{aid}",
        "component_assessments": len(state["sources"]["component_assessments"]),
        "system_risks": len(current["risk_items"]),
        "planned_requirements": len(actual_mappings),
        "ratings_provisional": True,
        "explicitly_reviewed_scenarios": len(coverage),
        "remaining_approval_gaps": len(state["blockers"]),
        "status": current["status"],
        "controls_verified": False,
        "source_image": "/home/ali/Desktop/111.jpeg",
        "basis": "Illustration only; confirm actual topology and component characteristics",
    }
    (OUT / "verification.json").write_text(json.dumps(verification, indent=2))
    print(json.dumps(verification, indent=2))  # noqa: T201 - CLI summary contains record IDs only.
    client.close()


if __name__ == "__main__":
    main()
