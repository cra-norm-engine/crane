"""Create the authorized sorting-line design case through the running CRANE API.

Run inside the backend container. Auth material stays in memory. A checkpoint
makes an interrupted run resumable without duplicating created case records.
This case intentionally contains no claims of physical control verification.
"""

from __future__ import annotations

# ruff: noqa: T201 - command-line case creation reports progress and record IDs.
import json
from collections import Counter
from copy import deepcopy
from pathlib import Path

import httpx
from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.permissions import Permission, get_permissions_from_user
from app.core.security import create_access_token
from app.models.user import User
from app.schemas.system_risk import SystemComposition

OUT = Path("/workspace/backend/demo-output/sorting-line-20261206")
OUT.mkdir(parents=True, exist_ok=True)
checkpoint = OUT / "records.json"
records = json.loads(checkpoint.read_text()) if checkpoint.exists() else {}
with SessionLocal() as db:
    required = {
        Permission.product_write,
        Permission.release_write,
        Permission.risk_assessment_write,
        Permission.risk_item_write,
        Permission.evidence_item_write,
    }
    actor = next(
        u
        for u in db.scalars(select(User).where(User.is_active.is_(True)))
        if not u.must_change_password and required.issubset(get_permissions_from_user(u))
    )
    actor_id = str(actor.id)
    token = create_access_token(actor_id, extra_claims={"ver": actor.token_version})
client = httpx.Client(
    base_url="http://127.0.0.1:8000/api/v1",
    headers={"Authorization": f"Bearer {token}"},
    timeout=180,
)


def api(method, path, **kwargs):
    response = client.request(method, path, **kwargs)
    if response.is_error:
        raise RuntimeError(f"{method} {path}: HTTP {response.status_code}: {response.text[:1500]}")
    return response.json()


def remember(key, create):
    if key not in records:
        records[key] = create()
        checkpoint.write_text(json.dumps(records, indent=2))
    return records[key]


def artifact(
    key,
    title,
    filename,
    content,
    product_id,
    assessment_id=None,
    release_id=None,
    mime="text/plain",
):
    def create():
        existing = api("GET", "/artifacts", params={"product_id": product_id, "query": title})
        existing = [item for item in existing if item["title"] == title]
        if existing:
            data = api("GET", "/artifacts/" + existing[0]["id"])
        else:
            uploaded = api(
                "POST",
                "/artifacts/upload",
                data={
                    "title": title,
                    "artifact_type": "document",
                    "description": "Illustrative design-case documentation. This is not a physical test result or conformity approval.",
                    "product_id": product_id,
                    "change_summary": "Initial design case",
                },
                files={"upload": (filename, content, mime)},
            )
            data = api("GET", "/artifacts/" + uploaded["id"])
        assert data["revisions"], "Uploaded artifact must have a persisted revision"
        if assessment_id:
            revision = data["revisions"][-1]
            api(
                "POST",
                "/evidence-items",
                json={
                    "product_release_id": release_id,
                    "risk_assessment_id": assessment_id,
                    "title": title,
                    "description": f"Design-case documentation; artifact {data['id']}, immutable revision {revision['id']}, SHA-256 {revision['sha256']}. Not verification of deployed controls.",
                    "evidence_type": "document",
                    "file_path": revision["storage_path"],
                    "uploaded_by_user_id": actor_id,
                },
            )
        return data

    return remember(key, create)


methodology = "Design-case scenario assessment: identify assets and dependencies; reuse component profile scenarios; assess each interface in its applicable lifecycle modes; assess cross-zone paths, shared identity/update/power/time, process command abuse and protective functions; record treatment and verification criteria; disposition every generated coverage obligation; submit for independent review. Four-level likelihood and impact use ordinal indices 1..4. Product scores 1..3 low, 4..6 medium, 8..9 high, 12..16 critical. Highest credible consequence governs aggregated local component scenarios. Ratings are reasoned design assumptions, not measured frequencies. Residual risk remains unset until tests and independent acceptance."
product = remember(
    "system_product",
    lambda: api(
        "POST",
        "/products/",
        json={
            "product_code": "DEMO-SORT-LINE-20261206",
            "name": "DEMO - Orion sorting and robotic packaging line",
            "description": "Illustrative complex industrial design case created at user request. Not a real deployed line, supplier certification or conformity decision.",
            "manufacturer_name": "Illustrative integrator - design case only",
            "intended_use": "Inspect, identify, weigh, sort and robotically package mixed parcels using a PLC-controlled conveyor line.",
            "product_type": "Industrial sorting and packaging system",
            "is_embedded_product": True,
            "system_profile_json": {
                "sold_as_product": True,
                "who_integrates_system": "Illustrative integrator",
                "marketed_as_product": True,
                "core_minimum_products_combination": "PLC, remote I/O, sensors, drives, vision, industrial PC/software and protective controls",
            },
        },
    ),
)
release = remember(
    "system_release",
    lambda: api(
        "POST",
        "/product-releases/",
        json={
            "product_id": product["id"],
            "user_version": "Design-case baseline 1.0",
            "hardware_version": "Illustrative BOM A - unverified",
            "software_version": "Illustrative integration 1.0 - unverified",
            "release_notes": "Not for deployment. Assessment and evidence gaps must be closed before release.",
        },
    ),
)
assessment = remember(
    "system_assessment",
    lambda: api(
        "POST",
        "/risk-assessments",
        json={
            "product_id": product["id"],
            "product_release_id": release["id"],
            "title": "Orion line - end-to-end system cybersecurity design assessment",
            "methodology": methodology,
            "summary": "Illustrative design case. Complete model-based assessment with component reuse, integration risk treatment and evidence plan. No deployed hardware, supplier evidence or control-effectiveness tests have been supplied; no residual acceptance or compliance approval is claimed.",
            "owner_user_id": actor_id,
            "user_version": "Design review 2026-12-06",
        },
    ),
)
aid = assessment["id"]
current_assessment = api("GET", f"/risk-assessments/{aid}")
if current_assessment["status"] != "draft":
    print(
        f"Existing case is {current_assessment['status']}; refusing to change its reviewed baseline. Run finalize_sorting_line_assessment_demo.py for read-back verification."
    )
    raise SystemExit(0)
profiles = {p["id"]: p for p in api("GET", "/component-profiles")["profiles"]}


def snapshot(profile):
    return {
        "profile_id": profile["id"],
        **{
            k: deepcopy(profile[k])
            for k in ["family_id", "revision", "name", "category", "description", "definition"]
        },
    }


# Three granular PDE records demonstrate reuse without inventing approval.
component_specs = [
    (
        "PLC",
        "modular-plc",
        "Programmable line controller",
        [
            (
                "Unauthorized program or parameter changes",
                "Attacker changes sorting sequences, actuator timing or restart conditions.",
                "Require role-limited programming, signed backups, physical maintenance enable and baseline comparison.",
            ),
            (
                "Forged field inputs or abusive legitimate commands",
                "A compromised peer manipulates the process image or sends permitted but dangerous setpoints.",
                "Validate freshness, bounds, state transitions and process invariants locally.",
            ),
            (
                "Controller resource exhaustion or interrupted update",
                "Malformed traffic or a partial firmware change removes deterministic control.",
                "Rate limit, validate watchdog behavior, use compatible signed updates and test recovery to a stopped state.",
            ),
        ],
    ),
    (
        "DRIVE",
        "vfd",
        "Conveyor variable-frequency drive",
        [
            (
                "Unauthorized speed or direction change",
                "Parameter or command manipulation creates overspeed, reverse travel or unintended restart.",
                "Enforce speed envelopes, parameter write controls and restart interlocks.",
            ),
            (
                "Loss of command or stale speed reference",
                "Network delay or replay sustains unsafe motion or stops sorting unexpectedly.",
                "Test timeout-to-stop behavior and reject stale commands.",
            ),
            (
                "Compromised drive firmware or recovery",
                "Untrusted firmware or restored unsafe parameters undermine motion constraints.",
                "Use verified packages, controlled rollback and post-restore parameter validation.",
            ),
        ],
    ),
    (
        "IPC",
        "edge-ipc",
        "Industrial PC for vision and orchestration",
        [
            (
                "Host compromise and software tampering",
                "An attacker replaces the sorting application or abuses its service account.",
                "Harden the host, separate service privileges and validate application artifacts.",
            ),
            (
                "Untrusted input and inspection pipeline abuse",
                "Crafted images, labels or messages trigger code execution or incorrect classifications.",
                "Sandbox parsers, validate inputs and enforce physical quality checks.",
            ),
            (
                "Failed update, disk exhaustion or ransomware",
                "Storage exhaustion or a failed update disables sorting and recovery.",
                "Bound resource use, retain offline images and demonstrate time-bounded restoration.",
            ),
        ],
    ),
]
# Catalogue slugs vary by template name; fail early rather than substituting an unrelated type.
for prefix, slug, name, scenarios in component_specs:
    matches = [p for p in profiles.values() if p["id"] == "builtin:" + slug]
    if not matches:
        wanted = {"DRIVE": "drive", "IPC": "computer", "PLC": "plc"}[prefix]
        matches = [p for p in profiles.values() if p["definition"]["properties"]["kind"] == wanted]
    base = deepcopy(matches[0])
    p = remember(
        f"{prefix}_product",
        lambda prefix=prefix, name=name: api(
            "POST",
            "/products/",
            json={
                "product_code": f"DEMO-ORION-{prefix}-20261206",
                "name": f"DEMO - {name}",
                "description": "Illustrative component PDE design case; unapproved supplier-independent assumptions.",
                "parent_product_id": product["id"],
                "manufacturer_name": "Illustrative component manufacturer",
                "intended_use": name,
                "product_type": "Industrial digital component",
                "is_embedded_product": True,
            },
        ),
    )
    r = remember(
        f"{prefix}_release",
        lambda p=p: api(
            "POST",
            "/product-releases/",
            json={
                "product_id": p["id"],
                "user_version": "Illustrative component 1.0",
                "release_notes": "Unverified design-case component baseline.",
            },
        ),
    )
    a = remember(
        f"{prefix}_assessment",
        lambda p=p, r=r, name=name: api(
            "POST",
            "/risk-assessments",
            json={
                "product_id": p["id"],
                "product_release_id": r["id"],
                "title": f"{name} - granular design assessment",
                "methodology": methodology,
                "summary": "Illustrative local component scenarios only. Integration assumptions must be validated in the parent system. No supplier approval or control verification.",
                "owner_user_id": actor_id,
            },
        ),
    )
    for i, (title, threat, treatment) in enumerate(scenarios):
        remember(
            f"{prefix}_risk_{i}",
            lambda title=title, threat=threat, treatment=treatment, a=a, name=name: api(
                "POST",
                "/risk-items",
                json={
                    "risk_assessment_id": a["id"],
                    "title": title,
                    "description": "Component-local illustrative design scenario; system consequence and applicability require separate review.",
                    "threat_scenario": threat,
                    "asset_affected": name,
                    "likelihood": "high",
                    "impact": "high",
                    "risk_level": "high",
                    "mitigation_plan": treatment
                    + " Test criteria must be met before residual risk can be rated.",
                    "status": "open",
                    "owner_user_id": actor_id,
                },
            ),
        )
    definition = deepcopy(base["definition"])
    definition["properties"].update(
        {
            "name": name,
            "configuration": "Illustrative design defaults; deployed configuration and version not yet established.",
        }
    )
    definition["reference_component_release_id"] = r["id"]
    definition["scenarios"] = [
        {
            "key": f"local_{i+1}",
            "title": "{component}: " + title,
            "threat_scenario": threat,
            "mitigation_guidance": treatment,
        }
        for i, (title, threat, treatment) in enumerate(scenarios)
    ]
    custom = remember(
        f"{prefix}_profile",
        lambda definition=definition, a=a, name=name: api(
            "POST",
            "/component-profiles",
            json={
                "name": f"Orion - {name} assessment profile",
                "category": "Orion design-case components",
                "description": "Reusable granular assessment guidance. Unverified illustrative design assumptions; no inherited approval or residual risk.",
                "definition": definition,
                "source_assessment_id": a["id"],
            },
        ),
    )
    profiles[custom["id"]] = custom
    contract = f"""ORION COMPONENT INTERFACE AND ASSUMPTION RECORD - {name}
Design case dated 2026-12-06. NOT a supplier attestation or test report.
Component release: {r['id']}; local assessment: {a['id']}; profile revision: {custom['revision']}.
Assume local programming is restricted to maintenance; firmware versions and interface behavior remain unverified.
System integrator must establish authorization, message freshness, input bounds, safe communications loss and recovery compatibility.
Open evidence: exact BOM/firmware, signed configuration, supplier support lifecycle, SBOM, device security manual, vulnerability review and fault-injection results.
Local scenarios:\n""" + "\n".join(f"{t}: {s}\nTreatment: {m}" for t, s, m in scenarios)
    artifact(
        f"{prefix}_contract",
        f"{name} - illustrative interface assumptions",
        f"{prefix.lower()}-interface-assumptions.txt",
        contract.encode(),
        p["id"],
        a["id"],
        r["id"],
    )

zones = []
zone_specs = [
    ("ENTERPRISE", "Enterprise and vendor services", "#dc2626"),
    ("DMZ", "Industrial perimeter and transfer", "#d97706"),
    ("SERVICES", "Shared OT services", "#7c3aed"),
    ("SUPERVISION", "Line supervision and compute", "#2563eb"),
    ("CONTROL", "Machine control and instrumentation", "#0891b2"),
    ("MOTION", "Motion and robotic handling", "#059669"),
    ("SAFETY", "Protective functions", "#db2777"),
    ("FACILITY", "Power and facility dependencies", "#64748b"),
]
for i, (key, name, color) in enumerate(zone_specs):
    zones.append(
        {
            "key": key,
            "name": name,
            "description": "Design-case logical security zone; physical and network separation remain to be verified.",
            "x": (i % 4) * 720,
            "y": (i // 4) * 730,
            "width": 660,
            "height": 650,
            "color": color,
            "target_security_level": "unknown",
            "trust_level": "untrusted" if key == "ENTERPRISE" else "restricted",
        }
    )
node_specs = [
    ("ERP", "ENTERPRISE", "external", "ERP order service"),
    ("MES", "ENTERPRISE", "software", "MES scheduling service"),
    ("CLOUD", "ENTERPRISE", "service", "Cloud fleet telemetry"),
    ("VENDOR", "ENTERPRISE", "external", "Vendor maintenance endpoint"),
    ("FW", "DMZ", "network", "Industrial firewall"),
    ("VPN", "DMZ", "network", "Remote access gateway"),
    ("JUMP", "DMZ", "computer", "Maintenance jump host"),
    ("REPO", "DMZ", "service", "Update staging repository"),
    ("BROKER", "DMZ", "service", "Telemetry relay"),
    ("IDP", "SERVICES", "identity", "OT identity service"),
    ("NTP", "SERVICES", "service", "OT time source"),
    ("BACKUP", "SERVICES", "datastore", "Offline-capable backup store"),
    ("LOG", "SERVICES", "service", "Central audit collector"),
    ("UPS", "SERVICES", "power", "OT UPS controller"),
    ("IPC", "SUPERVISION", "computer", "Vision industrial PC"),
    ("APP", "SUPERVISION", "software", "Sorting orchestration application"),
    ("HMI", "SUPERVISION", "computer", "Line operator HMI"),
    ("HIST", "SUPERVISION", "datastore", "Line historian"),
    ("ENG", "SUPERVISION", "computer", "Engineering workstation"),
    ("PLC", "CONTROL", "plc", "Line sequencing PLC"),
    ("IO", "CONTROL", "plc", "Distributed remote I/O"),
    ("SW", "CONTROL", "network", "Managed field switch"),
    ("CAM", "CONTROL", "sensor", "Vision inspection camera"),
    ("BAR", "CONTROL", "sensor", "Barcode reader"),
    ("RFID", "CONTROL", "sensor", "RFID tracking reader"),
    ("WEIGH", "CONTROL", "sensor", "Checkweigher terminal"),
    ("DRV1", "MOTION", "drive", "Infeed conveyor drive"),
    ("DRV2", "MOTION", "drive", "Sorting conveyor drive"),
    ("ROBOT", "MOTION", "actuator", "Robotic packing cell"),
    ("PNEU", "MOTION", "actuator", "Pneumatic diverter bank"),
    ("BELT", "MOTION", "actuator", "Conveyor transport assembly"),
    ("SPLC", "SAFETY", "safety", "Safety controller"),
    ("LIGHT", "SAFETY", "safety", "Light curtain"),
    ("ESTOP", "SAFETY", "safety", "Emergency-stop circuit"),
    ("GATE", "SAFETY", "safety", "Interlocked access gate"),
    ("STO", "SAFETY", "safety", "Safe torque-off relay"),
    ("AIR", "FACILITY", "other", "Compressed-air supply"),
    ("PWR", "FACILITY", "power", "Facility power distribution"),
    ("HVAC", "FACILITY", "other", "Cabinet cooling system"),
]
slug_map = {
    "ERP": "enterprise-erp",
    "MES": "mes",
    "CLOUD": "cloud-analytics",
    "VENDOR": "supplier-service",
    "FW": "firewall",
    "VPN": "remote-access",
    "JUMP": "jump-host",
    "REPO": "update-server",
    "BROKER": "mqtt",
    "IDP": "identity",
    "NTP": "ntp-service",
    "BACKUP": "backup-server",
    "LOG": "network-monitor",
    "UPS": "ups",
    "APP": "scada-server",
    "HMI": "panel-hmi",
    "HIST": "historian",
    "ENG": "engineering-station",
    "CAM": "vision-camera",
    "BAR": "barcode",
    "RFID": "rfid",
    "WEIGH": "load-cell",
    "IO": "remote-io",
    "SW": "managed-switch",
    "ROBOT": "robot-arm",
    "PNEU": "pneumatic",
    "BELT": "conveyor",
    "LIGHT": "light-curtain",
    "SPLC": "safety-plc",
    "ESTOP": "emergency-stop",
    "GATE": "guard-interlock",
    "STO": "safe-motion",
    "AIR": "compressor",
    "PWR": "pdu",
    "HVAC": "hvac",
}
nodes = []
counts = Counter()
for key, zone, kind, name in node_specs:
    custom_prefix = {"PLC": "PLC", "DRV1": "DRIVE", "DRV2": "DRIVE", "IPC": "IPC"}.get(key)
    if custom_prefix:
        p = records[f"{custom_prefix}_profile"]
    else:
        p = profiles.get("builtin:" + slug_map.get(key, ""))
        if not p:
            p = next(
                p
                for p in profiles.values()
                if p["source"] == "builtin"
                and p["definition"]["properties"]["kind"] == ("plc" if kind == "other" else kind)
            )
    index = counts[zone]
    counts[zone] += 1
    z = next(z for z in zones if z["key"] == zone)
    node = {
        **deepcopy(p["definition"]["properties"]),
        "key": key,
        "name": name,
        "kind": kind,
        "zone": zone,
        "position": {"x": z["x"] + 34 + (index % 2) * 305, "y": z["y"] + 95 + (index // 2) * 125},
        "criticality": "critical" if zone in {"CONTROL", "MOTION", "SAFETY"} else "high",
        "internet_exposed": "yes" if key in {"CLOUD", "VENDOR", "VPN"} else "unknown",
        "safety_related": "yes"
        if zone in {"CONTROL", "MOTION", "SAFETY"} or key in {"UPS", "AIR", "PWR", "HVAC"}
        else "unknown",
        "configuration": "Illustrative baseline: exact hardware, firmware, interface security and deployed configuration are not verified.",
        "identity_domain": "shared-ot-admin"
        if key in {"PLC", "IPC", "HMI", "ENG", "JUMP", "SPLC", "REPO"}
        else "",
        "update_domain": "ot-update-chain"
        if key in {"PLC", "IPC", "HMI", "ENG", "SPLC", "REPO", "DRV1", "DRV2"}
        else "",
        "owner": "Design-case engineering team",
        "security_notes": "Controls described in the risk register are planned and unverified.",
        "host_key": "IPC" if key == "APP" else None,
        "component_release_id": records[f"{custom_prefix}_release"]["id"]
        if custom_prefix
        else None,
        "supplier_component_id": None,
        "profile_snapshot": snapshot(p),
    }
    nodes.append(node)
bykey = {n["key"]: n for n in nodes}
edges = []
conduits = {}


def edge(source, target, kind, protocol, purpose, modes=("normal", "maintenance"), bi=False):
    key = f"L{len(edges)+1:03d}"
    a, b = bykey[source]["zone"], bykey[target]["zone"]
    ck = None
    if a != b:
        pair = tuple(sorted((a, b)))
        ck = "C_" + "_".join(pair)
        conduits.setdefault(
            ck,
            {
                "key": ck,
                "name": f"{pair[0]} / {pair[1]} conduit",
                "source_zone": pair[0],
                "target_zone": pair[1],
                "description": "Design-case cross-zone flow; actual enforcement must be demonstrated.",
                "permitted_traffic": "Only the individually documented purposes, sources, destinations and lifecycle modes. Default deny is a required treatment, not a verified control.",
                "enforcement_keys": ["FW"] if "DMZ" in pair or "ENTERPRISE" in pair else [],
                "verification_revision_ids": [],
            },
        )
    edges.append(
        {
            "key": key,
            "source": source,
            "target": target,
            "kind": kind,
            "protocol": protocol,
            "purpose": purpose,
            "modes": list(modes),
            "bidirectional": bi,
            "conduit_key": ck,
            "authenticated": "unknown",
            "encrypted": "unknown",
            "integrity_protected": "unknown",
            "authorized": "unknown",
            "data_classification": "confidential"
            if source in {"ERP", "MES", "IDP"}
            else "restricted",
            "security_notes": "Illustrative protocol selection; support, protections and loss behavior require validation.",
        }
    )


edge(
    "ERP", "MES", "data", "HTTPS - assumed", "Release production orders and parcel routing", bi=True
)
edge("MES", "FW", "data", "HTTPS - assumed", "Broker order transfer across industrial perimeter")
edge(
    "FW", "APP", "data", "HTTPS API - assumed", "Deliver validated orders to orchestration", bi=True
)
edge(
    "VENDOR",
    "VPN",
    "management",
    "VPN - implementation unspecified",
    "Request remote maintenance",
    ("maintenance",),
    True,
)
edge(
    "VPN",
    "JUMP",
    "management",
    "Remote desktop proxy - assumed",
    "Privileged maintenance session",
    ("maintenance",),
    True,
)
edge(
    "JUMP",
    "ENG",
    "management",
    "Session proxy - assumed",
    "Time-limited engineering access",
    ("maintenance",),
    True,
)
edge(
    "ENG",
    "PLC",
    "management",
    "Vendor programming protocol - unspecified",
    "Controller programming and diagnostics",
    ("maintenance", "update"),
    True,
)
edge(
    "ENG",
    "SPLC",
    "management",
    "Safety programming protocol - unspecified",
    "Protective logic maintenance",
    ("maintenance",),
    True,
)
edge(
    "ENG",
    "DRV1",
    "management",
    "Drive parameter interface - unspecified",
    "Parameter maintenance",
    ("maintenance",),
    True,
)
edge(
    "ENG",
    "DRV2",
    "management",
    "Drive parameter interface - unspecified",
    "Parameter maintenance",
    ("maintenance",),
    True,
)
edge(
    "CLOUD",
    "REPO",
    "update",
    "HTTPS package retrieval - assumed",
    "Stage signed supplier updates",
    ("update",),
    True,
)
for target in ["PLC", "IPC", "HMI", "SPLC", "DRV1", "DRV2"]:
    edge(
        "REPO",
        target,
        "update",
        "Package transfer - device specific",
        "Deliver compatible update with recovery plan",
        ("update",),
    )
edge(
    "APP",
    "PLC",
    "control",
    "OPC UA - assumed",
    "Sorting recipe, start/stop and route commands",
    bi=True,
)
edge("HMI", "PLC", "control", "OPC UA - assumed", "Operator commands and machine state", bi=True)
edge(
    "PLC",
    "IO",
    "control",
    "Industrial Ethernet - unspecified",
    "Cyclic process image and output commands",
    bi=True,
)
for source in ["BAR", "RFID", "WEIGH"]:
    edge(
        source,
        "IO",
        "data",
        "Industrial sensor interface - unspecified",
        "Report item identity or measurement",
    )
edge("CAM", "IPC", "data", "GigE vision - assumed", "Inspection image acquisition")
edge(
    "APP",
    "CAM",
    "management",
    "Camera configuration API - assumed",
    "Set exposure, calibration and inspection parameters",
    ("maintenance",),
)
edge(
    "APP",
    "HIST",
    "data",
    "Database client - unspecified",
    "Record classification, route and quality outcomes",
)
edge("PLC", "HIST", "data", "Telemetry protocol - unspecified", "Record control state and alarms")
edge("HIST", "BROKER", "data", "HTTPS relay - assumed", "Export selected operational telemetry")
edge(
    "BROKER",
    "CLOUD",
    "data",
    "TLS telemetry - assumed",
    "Cloud diagnostic transfer; no control authority",
    bi=True,
)
for target in ["DRV1", "DRV2", "ROBOT", "PNEU"]:
    edge(
        "PLC",
        target,
        "control",
        "Industrial fieldbus - unspecified",
        "Coordinate speed, pick sequence or diverter state",
        bi=True,
    )
edge("DRV1", "BELT", "dependency", "Motor and mechanical coupling", "Infeed transport motion")
edge("DRV2", "BELT", "dependency", "Motor and mechanical coupling", "Sorting transport motion")
edge(
    "PNEU", "BELT", "dependency", "Mechanical material transfer", "Divert parcels at route decision"
)
for source in ["LIGHT", "ESTOP", "GATE"]:
    edge(
        source,
        "SPLC",
        "control",
        "Safety input circuit - implementation unspecified",
        "Protective input status",
    )
edge(
    "SPLC",
    "STO",
    "control",
    "Safety output circuit - implementation unspecified",
    "Demand removal of hazardous motion",
)
for target in ["DRV1", "DRV2", "ROBOT"]:
    edge(
        "STO",
        target,
        "dependency",
        "STO / protective stop wiring - assumed",
        "Independent protective stop demand",
    )
edge(
    "PLC",
    "SPLC",
    "data",
    "Status interface - unspecified",
    "Non-safety diagnostics; must not bypass protection",
    bi=True,
)
for target in ["JUMP", "ENG", "IPC", "HMI", "REPO"]:
    edge(
        "IDP",
        target,
        "dependency",
        "Directory / certificate service - unspecified",
        "Authentication, service identity and authorization",
        ("normal", "maintenance", "update", "recovery"),
        True,
    )
for target in ["PLC", "IPC", "HMI", "LOG"]:
    edge(
        "NTP",
        target,
        "dependency",
        "Time synchronization - implementation unspecified",
        "Event time and freshness dependencies",
        ("normal", "maintenance", "recovery"),
    )
for source in ["FW", "VPN", "JUMP", "ENG", "IPC", "PLC"]:
    edge(
        source,
        "LOG",
        "data",
        "Audit forwarding - unspecified",
        "Security events and operational traceability",
        ("normal", "maintenance", "update", "recovery"),
    )
for target in ["ENG", "IPC", "PLC", "HMI", "REPO"]:
    edge(
        "BACKUP",
        target,
        "update",
        "Controlled offline restore - assumed",
        "Restore configuration and application baseline",
        ("recovery",),
    )
edge(
    "PWR",
    "UPS",
    "dependency",
    "Electrical supply",
    "Feed shared OT UPS",
    ("normal", "maintenance", "update", "recovery"),
)
for target in ["PLC", "IPC", "SPLC", "SW", "IDP"]:
    edge(
        "UPS",
        target,
        "dependency",
        "Electrical supply",
        "Common upstream power dependency",
        ("normal", "maintenance", "update", "recovery"),
    )
edge(
    "AIR",
    "PNEU",
    "dependency",
    "Pneumatic supply",
    "Diverter actuation pressure",
    ("normal", "maintenance", "recovery"),
)
for target in ["PLC", "IPC", "SPLC"]:
    edge(
        "HVAC",
        target,
        "dependency",
        "Cabinet thermal environment",
        "Cooling dependency",
        ("normal", "maintenance", "update", "recovery"),
    )
for target in ["PLC", "IO", "IPC", "CAM", "DRV1", "DRV2"]:
    edge(
        "SW",
        target,
        "dependency",
        "Ethernet switching",
        "Shared layer-two transport",
        ("normal", "maintenance", "update", "recovery"),
        True,
    )

claims = []
for key, prefix in [("PLC", "PLC"), ("DRV1", "DRIVE"), ("DRV2", "DRIVE"), ("IPC", "IPC")]:
    art = records[f"{prefix}_contract"]
    revision = art["revisions"][-1]
    claims.append(
        {
            "key": f"CLAIM_{key}",
            "component_key": key,
            "claim": "Component-local scenarios and integration assumptions are available as design guidance; actual applicability and control effectiveness are not demonstrated.",
            "source_revision_id": revision["id"],
            "source_locator": f"Design-case interface record, revision {revision['revision_number']}; granular assessment {records[f'{prefix}_assessment']['id']}",
            "assumptions": "Exact firmware and configuration, programming access, interface security, timeout behavior, safety independence and restore compatibility need physical validation.",
            "assumption_status": "unknown",
            "disposition": "insufficient",
            "rationale": "Illustrative design documentation is not supplier evidence or a completed integration test. Treat the component risk scenarios as reusable prompts only.",
            "verification_revision_ids": [],
        }
    )
model = SystemComposition.model_validate(
    {
        "intended_purpose": "ILLUSTRATIVE DESIGN CASE: inspect, identify, weigh, sort and robotically package mixed parcels. Scope includes cyber-induced wrong routing, unplanned motion, loss of traceability and recovery; this is not a machinery hazard assessment.",
        "boundary": "Integrated line includes DMZ, shared OT services, supervision, control, motion, protective controls and facility dependencies. Enterprise/vendor/cloud are external trust domains. Four managed component PDE releases and three granular assessments feed this system; no supplier conformity is inherited.",
        "deployment_conditions": "Indoor industrial facility; remote access intended only during controlled maintenance, updates during stopped production, and restoration under supervised recovery. Network, firmware, wiring and protective-function assumptions are unverified. All graph properties describe a hypothetical design, not an installed plant.",
        "modes": ["normal", "maintenance", "update", "recovery"],
        "components": nodes,
        "interfaces": edges,
        "zones": zones,
        "conduits": list(conduits.values()),
        "trust_boundaries": [
            {
                "key": "PRODUCT",
                "name": "Integrated line product boundary",
                "zone_keys": [z["key"] for z in zones if z["key"] != "ENTERPRISE"],
                "component_keys": [],
                "x": -20,
                "y": -25,
                "width": 2880,
                "height": 1450,
                "color": "#475569",
            },
            {
                "key": "REMOTE",
                "name": "Remote maintenance trust domain",
                "zone_keys": ["ENTERPRISE", "DMZ"],
                "component_keys": [],
                "x": -10,
                "y": -10,
                "width": 1390,
                "height": 680,
                "color": "#f59e0b",
            },
            {
                "key": "SAFETY_INDEPENDENCE",
                "name": "Protective-function independence assumption",
                "zone_keys": ["SAFETY"],
                "component_keys": [],
                "x": 1420,
                "y": 710,
                "width": 700,
                "height": 690,
                "color": "#db2777",
            },
            {
                "key": "PRIVILEGE",
                "name": "Shared privileged administration boundary",
                "zone_keys": [],
                "component_keys": ["JUMP", "ENG", "PLC", "IPC", "SPLC", "REPO"],
                "x": 700,
                "y": -15,
                "width": 1420,
                "height": 1420,
                "color": "#7c3aed",
            },
        ],
        "claims": claims,
    }
).model_dump(mode="json")
state = api("GET", f"/risk-assessments/{aid}/system")
if not state["composition"]:
    state = api(
        "PUT",
        f"/risk-assessments/{aid}/system",
        json={"expected_digest": None, "composition": model},
    )
else:
    if state["composition"]["components"] != model["components"]:
        state = api(
            "PUT",
            f"/risk-assessments/{aid}/system",
            json={"expected_digest": state["digest"], "composition": model},
        )
    model = state["composition"]
print(
    "Model saved:",
    len(nodes),
    "components,",
    len(edges),
    "interfaces,",
    len(conduits),
    "conduits",
    flush=True,
)

# One local component risk per asset, plus explicit integration risks. Each local
# scenario bundle uses the worst credible consequence for the asset's function.
risks = []
level_index = {"low": 1, "medium": 2, "high": 3, "critical": 4}


def rating(likelihood, impact):
    score = level_index[likelihood] * level_index[impact]
    return "low" if score <= 3 else "medium" if score <= 6 else "high" if score <= 9 else "critical"


def risk(
    code,
    title,
    threat,
    consequence,
    treatment,
    instances,
    interfaces,
    likelihood="high",
    impact="high",
    reason=None,
):
    payload = {
        "risk_assessment_id": aid,
        "title": f"{code} - {title}",
        "description": "Illustrative design assessment. "
        + threat
        + " Ratings are provisional design judgements; no physical effectiveness evidence exists.",
        "threat_scenario": threat,
        "asset_affected": ", ".join(instances)[:255] or "Integrated line",
        "likelihood": likelihood,
        "impact": impact,
        "risk_level": rating(likelihood, impact),
        "mitigation_plan": treatment,
        "status": "open",
        "owner_user_id": actor_id,
        "due_date": "2027-01-15",
        "system_review": {
            "instance_keys": sorted(set(instances)),
            "interface_keys": sorted(set(interfaces)),
            "likelihood_reason": reason
            or "Credible attacker access or common dependency failure exists in the declared architecture. Relevant enforcement and device behavior are unverified; assume no reduction from planned controls.",
            "consequence": consequence,
            "residual_reason": "Not rated. Complete the stated device and integration tests, attach immutable results and obtain independent review before residual acceptance.",
            "confidence": "low",
            "verification_revision_ids": [],
            "controls_verified": False,
        },
    }
    result = remember("risk_" + code, lambda: api("POST", "/risk-items", json=payload))
    if any(result.get(key) != value for key, value in payload.items()):
        patch = {key: value for key, value in payload.items() if key != "risk_assessment_id"}
        result = api("PATCH", "/risk-items/" + result["id"], json=patch)
        records["risk_" + code] = result
        checkpoint.write_text(json.dumps(records, indent=2))
    risks.append(result)
    return result


for node in nodes:
    scenarios = node["profile_snapshot"]["definition"]["scenarios"]
    local = "; ".join(s["threat_scenario"].replace("{component}", node["name"]) for s in scenarios)
    treatment = " ".join(
        s["mitigation_guidance"].replace("{component}", node["name"]) for s in scenarios
    )
    interfaces = [e["key"] for e in edges if node["key"] in {e["source"], e["target"]}]
    critical = node["zone"] in {"CONTROL", "MOTION", "SAFETY"}
    risk(
        "COMP_" + node["key"],
        node["name"] + " local compromise and applicability",
        local,
        "Incorrect sorting, loss of availability or traceability"
        + (
            "; unintended motion or defeated protective function may cause injury. Independent machine hazard analysis is required."
            if critical
            else "; recovery may disrupt multiple production shifts."
        ),
        treatment
        + " Establish the exact device version/configuration, supplier support and vulnerability status. Exercise malformed inputs, privilege boundaries, communications loss and clean restoration; retain signed results and configuration hashes.",
        [node["key"]],
        interfaces,
        "high" if critical or node["internet_exposed"] == "yes" else "medium",
        "critical" if critical else "high",
    )

integration_specs = [
    (
        "INT_REMOTE",
        "Remote maintenance pivot into control",
        "Vendor endpoint compromise reaches VPN, jump host, engineering workstation and controller programming channels. A valid session can alter both process and protective logic.",
        "Controller tampering, common compromise and unsafe restart.",
        "Require phishing-resistant MFA, per-session approval, recording, isolated engineering accounts, deny direct routing, physical maintenance enable and expiring grants. Test compromised vendor credentials, session timeout, unauthorized destinations and prohibition outside maintenance.",
        ["VENDOR", "VPN", "JUMP", "ENG", "PLC", "SPLC"],
        "management",
        "high",
        "critical",
    ),
    (
        "INT_SEGMENT",
        "Cross-zone lateral movement and overbroad conduits",
        "A compromised enterprise, DMZ or supervision peer exploits broad cross-zone paths and implicit return traffic.",
        "Business compromise propagates into sorting and motion control.",
        "Specify default-deny flow matrix, stateful return behavior, protocol-aware allowlists and management separation. Validate every permitted and prohibited source/destination/mode pair from independent probes.",
        ["FW", "VPN", "APP", "PLC", "SW"],
        "cross",
        "high",
        "critical",
    ),
    (
        "INT_SEQUENCE",
        "Valid command abuse and unsafe sequencing",
        "Authentic but dangerous recipes, out-of-order start signals or stale machine state produce unintended actuator sequences.",
        "Wrong routing, collisions, jams or hazardous motion.",
        "Enforce local process invariants, bounded speed/position, recipe approval, sequence numbers and restart acknowledgements. Inject syntactically valid out-of-envelope commands and verify reject-to-stopped behavior.",
        ["APP", "HMI", "PLC", "DRV1", "DRV2", "ROBOT", "PNEU"],
        "control",
        "high",
        "critical",
    ),
    (
        "INT_SENSOR",
        "Forged inspection, identity and measurement data",
        "Images, barcode/RFID observations or weights are replayed, substituted or associated with the wrong parcel as it crosses timing windows.",
        "Incorrect routing and packaging; loss of batch traceability and potential downstream hazards.",
        "Bind readings to parcel identity, encoder position and bounded freshness; reject ambiguous or missing observations. Test duplicate IDs, delayed images, spoofed weights, parser fuzzing and belt-speed changes.",
        ["CAM", "BAR", "RFID", "WEIGH", "IO", "IPC", "APP", "PLC"],
        "data",
        "high",
        "high",
    ),
    (
        "INT_SAFETY",
        "Loss of protective-function independence",
        "Shared administration, power, network or maintenance paths permit one cyber event to defeat control and protection together.",
        "Protective stops fail during hazardous motion; injury is plausible.",
        "Separate safety programming and credentials, validate fail-safe wiring and restart interlocks, and link a qualified machinery hazard analysis. Inject loss of PLC/network/power while testing light curtain, gate and emergency stop response with measured stopping times.",
        ["PLC", "SPLC", "STO", "LIGHT", "ESTOP", "GATE", "DRV1", "DRV2", "ROBOT", "UPS"],
        "safety",
        "high",
        "critical",
    ),
    (
        "INT_IDENTITY",
        "Shared credentials and privileged identity cascade",
        "One administrator or identity-service compromise unlocks multiple control, compute and safety assets; directory outage may block recovery.",
        "Common compromise defeats segregation and prevents operator recovery.",
        "Separate human/service/safety roles, rotate per-device secrets, restrict directory trust and maintain supervised offline emergency access. Demonstrate denial of cross-role programming and logged break-glass recovery without directory availability.",
        ["IDP", "JUMP", "ENG", "PLC", "SPLC", "IPC", "HMI", "REPO"],
        "identity",
        "high",
        "critical",
    ),
    (
        "INT_UPDATE",
        "Mixed-version, malicious or interrupted updates",
        "A compromised repository, signing process or interrupted update distributes untrusted or incompatible packages across dependent PDEs.",
        "Line-wide compromise, unsafe parameter reset or unrecoverable version mismatch.",
        "Pin compatible version matrix, verify signatures and anti-rollback requirements, stage a canary, retain offline recovery and perform coordinated stopped-state updates. Interrupt each update stage and verify rollback compatibility and safety configuration preservation.",
        ["REPO", "CLOUD", "PLC", "IPC", "HMI", "SPLC", "DRV1", "DRV2"],
        "update",
        "high",
        "critical",
    ),
    (
        "INT_RECOVERY",
        "Ransomware or contaminated recovery baseline",
        "Shared online backups or unsigned restored configurations reintroduce compromise and unsafe recipes after a disruption.",
        "Extended downtime and unexpected motion after apparent restoration.",
        "Keep segregated immutable/offline backups, trusted recovery media, hardware/firmware inventory and reviewed configuration hashes. Restore a clean full line in isolation within an agreed 4-hour design target and verify protective functions before restart.",
        ["BACKUP", "ENG", "IPC", "PLC", "HMI", "REPO"],
        "recovery",
        "high",
        "high",
    ),
    (
        "INT_POWER",
        "Common power, air and thermal dependency",
        "UPS, upstream power, cooling or compressed air failure defeats multiple components simultaneously; staggered restoration creates unsafe restart.",
        "Loss of control and protection, thermal shutdown, diverter failure or unexpected restart.",
        "Identify independent supplies and energy states, monitor pressure/temperature, define fail-safe output states and require supervised restart. Test brownout, UPS depletion, cooling loss, low air pressure and restoration in all lifecycle modes.",
        ["PWR", "UPS", "HVAC", "AIR", "PLC", "IPC", "SPLC", "PNEU"],
        "dependency",
        "medium",
        "critical",
    ),
    (
        "INT_TIME",
        "Clock manipulation, stale data and misleading audit order",
        "Time-source compromise or drift defeats freshness decisions, certificate checks and incident reconstruction.",
        "Accepted stale commands and inability to reconstruct an incident.",
        "Use authenticated time where supported, bounded clock-change policy and monotonic control deadlines. Test forward/backward jumps, loss of NTP and expiry behavior without weakening protective control.",
        ["NTP", "PLC", "IPC", "HMI", "LOG"],
        "time",
        "medium",
        "high",
    ),
    (
        "INT_RESOURCE",
        "Network, compute and storage resource exhaustion",
        "Traffic floods, oversized vision streams or log/database growth saturate shared switching, hosts or storage.",
        "Missed control deadlines, blind operator view and stopped production.",
        "Separate real-time/control traffic, enforce rate and storage quotas, reserve compute, use watchdogs and bounded queues. Load test at 150% expected peak and inject malformed traffic while checking control deadlines and stopped-state transitions.",
        ["SW", "IO", "PLC", "CAM", "IPC", "HIST", "LOG"],
        "availability",
        "high",
        "high",
    ),
    (
        "INT_LOG",
        "Tampered telemetry, evidence loss and delayed detection",
        "A compromised collector or telemetry relay hides changes, exfiltrates process data or sends misleading diagnostics.",
        "Delayed response, disclosure of production information and invalid traceability.",
        "Use outbound-only telemetry where feasible, data minimization, protected remote audit storage, alerts on missing sequence numbers and bounded retention. Test log loss/tampering, broker takeover and blocked unsolicited inbound control.",
        ["HIST", "BROKER", "CLOUD", "LOG", "APP", "FW"],
        "data",
        "medium",
        "high",
    ),
    (
        "INT_PHYSICAL",
        "Physical, removable-media and service-port bypass",
        "A technician or intruder uses USB, exposed ports, debug access or cabinet access to bypass network controls.",
        "Malicious engineering code or unauthorized parameter changes reach the line.",
        "Inventory USB/debug/serial interfaces, lock cabinets, restrict removable media and enforce supervised engineering workflows. Perform an access survey and test untrusted media/device attachment during normal and maintenance operation.",
        ["ENG", "IPC", "PLC", "SPLC", "HMI"],
        "management",
        "high",
        "critical",
    ),
    (
        "INT_LIFECYCLE",
        "Unsupported PDE and vulnerability-response failure",
        "A component becomes unsupported or a reported dependency vulnerability is incorrectly considered covered by another PDE assessment.",
        "Known exploitable weakness persists throughout product support and replacement.",
        "Obtain component SBOMs and support dates, assess system exploitability, track advisories, agree update SLAs and replacement plans. Rehearse a high-severity advisory from triage through compatible patch, verification and notification decision; no clean vulnerability status is inferred from absent data.",
        ["PLC", "IPC", "DRV1", "DRV2", "REPO", "APP"],
        "update",
        "medium",
        "high",
    ),
    (
        "INT_HUMAN",
        "Misleading HMI state and unsafe manual override",
        "Stale displays, shared operator credentials or maintenance bypasses cause operators to restart a line that is not safe or correctly configured.",
        "Unexpected motion and wrong routing under apparently valid operator control.",
        "Display freshness and override state, separate command roles, require local confirmation and prohibit hidden persistent bypass. Test stale HMI state, operator handover, maintenance exit and power-cycle reset.",
        ["HMI", "PLC", "APP", "ENG", "SPLC"],
        "control",
        "high",
        "critical",
    ),
    (
        "INT_COVERAGE",
        "Unknown component properties and incomplete evidence",
        "Illustrative profiles and interface contracts are mistaken for verified device behavior, supplier assurance or a complete deployed inventory.",
        "The system risk decision underestimates attack paths and protective-function gaps.",
        "Reconcile physical BOM, firmware, network captures, port inventory, supplier manuals, SBOMs and signed configurations. Have an independent integrator witness inventory and interface walkthrough, and resolve every profile assumption and document claim before approval.",
        "ALL",
        "all",
        "high",
        "high",
    ),
]
integration = {}
for (
    code,
    title,
    threat,
    consequence,
    treatment,
    instances,
    _selector,
    likelihood,
    impact,
) in integration_specs:
    instances = list(bykey) if instances == "ALL" else instances
    selected = [e["key"] for e in edges if (e["source"] in instances or e["target"] in instances)]
    integration[code] = risk(
        code, title, threat, consequence, treatment, instances, selected, likelihood, impact
    )

# Explicitly map every generated obligation. Broad local bundles retain the
# individual candidate title/scenario in each rationale for review traceability.
state = api("GET", f"/risk-assessments/{aid}/system")
local_by_key = {
    r["title"].split(" - ")[0].removeprefix("COMP_"): r
    for r in risks
    if r["title"].startswith("COMP_")
}
edge_by_key = {e["key"]: e for e in edges}
coverage = []
for candidate in state["candidates"]:
    key = candidate["key"]
    assigned = []
    scope = candidate["instance_keys"]
    is_assumption = key.startswith("profile-assumption:")
    if key.startswith(("component:", "profile:")):
        assigned = [local_by_key[scope[0]]]
        assigned += [integration["INT_COVERAGE"]]
    elif is_assumption:
        assigned = [local_by_key[scope[0]], integration["INT_COVERAGE"]]
    elif key.startswith("system:"):
        assigned = [
            integration[
                {
                    "process": "INT_SEQUENCE",
                    "shared": "INT_IDENTITY",
                    "safety": "INT_SAFETY",
                    "lifecycle": "INT_LIFECYCLE",
                }[key.split(":")[1]]
            ]
        ]
    elif key.startswith("interface:"):
        e = edge_by_key[candidate["interface_keys"][0]]
        code = key.rsplit(":", 1)[1]
        assignment = (
            "INT_RESOURCE"
            if code == "availability"
            else "INT_SENSOR"
            if code == "integrity"
            else "INT_UPDATE"
            if code == "update"
            else "INT_SEQUENCE"
        )
        if e["kind"] == "management":
            assignment = (
                "INT_REMOTE" if e["source"] in {"VENDOR", "VPN", "JUMP", "ENG"} else "INT_PHYSICAL"
            )
        if "recovery" in key:
            assignment = "INT_RECOVERY"
        if e["source"] in {"PWR", "UPS", "HVAC", "AIR"}:
            assignment = "INT_POWER"
        if e["source"] == "NTP":
            assignment = "INT_TIME"
        if e["source"] == "IDP":
            assignment = "INT_IDENTITY"
        if set(scope) & {"SPLC", "STO", "LIGHT", "ESTOP", "GATE"}:
            assignment = "INT_SAFETY"
        assigned = [integration[assignment], local_by_key[e["source"]], local_by_key[e["target"]]]
    else:
        text = (candidate["title"] + " " + candidate["scenario"]).lower()
        assignment = "INT_SEGMENT"
        for words, code in [
            (["safety", "protective"], "INT_SAFETY"),
            (["identity", "credential"], "INT_IDENTITY"),
            (["update", "support"], "INT_UPDATE"),
            (["power", "thermal"], "INT_POWER"),
            (["time source", "clock"], "INT_TIME"),
            (["unknown", "missing", "completeness", "unassigned"], "INT_COVERAGE"),
            (["resource", "bottleneck", "availability"], "INT_RESOURCE"),
        ]:
            if any(w in text for w in words):
                assignment = code
                break
        assigned = [integration[assignment], integration["INT_COVERAGE"]] + [
            local_by_key[k] for k in scope if k in local_by_key
        ]
    assigned = list({r["id"]: r for r in assigned}.values())
    coverage.append(
        {
            "key": key,
            "disposition": "assessed",
            "rationale": f"Design-case review: {candidate['title']}. {candidate['scenario']} Addressed by "
            + ", ".join(r["title"].split(" - ")[0] for r in assigned)
            + ". This is scenario assessment and treatment planning, not confirmation that assumptions hold or controls are effective. "
            + (
                "Applicability remains an evidence gap until the stated assumption is demonstrated. "
                if is_assumption
                else ""
            )
            + "Validate in the candidate lifecycle mode and affected instances/interfaces before residual acceptance.",
            "risk_item_ids": [r["id"] for r in assigned],
        }
    )
model = state["composition"]
model["coverage"] = coverage
model["inventory_reviewed"] = True
model["interfaces_reviewed"] = True
model["residual_conclusion"] = (
    "DESIGN REVIEW COMPLETE; NOT ACCEPTABLE FOR RELEASE. All generated scenario obligations are dispositioned against explicit local or integration risks, but no deployed-device testing or supplier evidence has been provided. All risk controls are unverified and residual ratings are unset. Four component claims remain insufficient with unknown assumptions. Obtain firmware/BOM/SBOM/support evidence, test segmentation/privilege boundaries, verify process invariants and protective independence, exercise updates/recovery/common dependencies, reconcile the physical inventory, and obtain an independent assessor decision. This hypothetical design assessment does not establish CRA conformity or machinery safety."
)
state = api(
    "PUT",
    f"/risk-assessments/{aid}/system",
    json={"expected_digest": state["digest"], "composition": model},
)
assert len(state["composition"]["coverage"]) == len(
    state["candidates"]
), "Coverage was invalidated; inspect semantic baseline changes"
assert not any(
    b.startswith(("Review required:", "Link assessed risks:")) for b in state["blockers"]
)
scenarios = {}
for mode in ["normal", "maintenance", "update", "recovery"]:
    scenarios[mode] = api(
        "POST",
        f"/risk-assessments/{aid}/system/analyze",
        json={"composition": state["composition"], "mode": mode, "disabled_interface_keys": []},
    )
remote_keys = [
    e["key"]
    for e in edges
    if e["source"] in {"VENDOR", "VPN", "JUMP"} and e["kind"] == "management"
]
scenarios["maintenance_remote_isolated"] = api(
    "POST",
    f"/risk-assessments/{aid}/system/analyze",
    json={
        "composition": state["composition"],
        "mode": "maintenance",
        "disabled_interface_keys": remote_keys,
    },
)
scenarios["all_modes"] = api(
    "POST",
    f"/risk-assessments/{aid}/system/analyze",
    json={"composition": state["composition"], "disabled_interface_keys": []},
)
assert len(remote_keys) == 3
assert (
    scenarios["maintenance_remote_isolated"]["metrics"]["interfaces"]
    == scenarios["maintenance"]["metrics"]["interfaces"] - 3
)
export = api("GET", f"/risk-assessments/{aid}/system/export")
(OUT / "assessment-export.json").write_text(json.dumps(export, indent=2))
(OUT / "simulations.json").write_text(json.dumps(scenarios, indent=2))
(OUT / "risk-register.json").write_text(json.dumps(risks, indent=2))
(OUT / "coverage.json").write_text(json.dumps(coverage, indent=2))
print(
    json.dumps(
        {
            "assessment_id": aid,
            "components": len(nodes),
            "interfaces": len(edges),
            "risks": len(risks),
            "coverage": len(coverage),
            "approval_blockers": len(state["blockers"]),
            "levels": dict(Counter(r["risk_level"] for r in risks)),
            "modes": {k: v["metrics"]["exposure_paths"] for k, v in scenarios.items()},
        },
        indent=2,
    ),
    flush=True,
)
