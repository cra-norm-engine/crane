"""Render the saved CRANE design assessment into auditable documents and visuals."""

from __future__ import annotations

# ruff: noqa: T201 - command-line document rendering reports output paths.
import csv
import html
import json
from collections import Counter
from pathlib import Path
from textwrap import wrap

import cairosvg
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "backend/demo-output/sorting-line-20261206"
OUT = ROOT / "artifacts/sorting-line-assessment-20261206"
OUT.mkdir(parents=True, exist_ok=True)
PDF = ROOT / "output/pdf/orion-system-risk-assessment.pdf"
PDF.parent.mkdir(parents=True, exist_ok=True)
export = json.loads((SOURCE / "assessment-export.json").read_text())
review = export["review"]
model = review["composition"]
risks = json.loads((SOURCE / "risk-register.json").read_text())
sims = json.loads((SOURCE / "simulations.json").read_text())
records = json.loads((SOURCE / "records.json").read_text())
aid = records["system_assessment"]["id"]
pid = records["system_product"]["id"]
rid = records["system_release"]["id"]
url = f"http://localhost:5173/risk-assessments/{aid}/model"
levels = Counter(r["risk_level"] for r in risks)
# Completeness checks concern the persisted model and documentation only.
assert len(model["components"]) == 39 and len(model["interfaces"]) == 80 and len(risks) == 55
assert {c["key"] for c in model["coverage"]} == {c["key"] for c in review["candidates"]}
assert all(
    c["disposition"] == "assessed" and c["risk_item_ids"] and c["rationale"]
    for c in model["coverage"]
)
assert all(
    not r["system_review"]["controls_verified"] and r["residual_risk_level"] is None for r in risks
)
assert len(review["blockers"]) == 114 and review["approved_snapshot"] is None
assert len({r["id"] for r in risks}) == 55
assert (
    sims["maintenance_remote_isolated"]["metrics"]["interfaces"]
    == sims["maintenance"]["metrics"]["interfaces"] - 3
)


def dump(name, data):
    (OUT / name).write_text(json.dumps(data, indent=2))


for name, data in [
    ("assessment-export.json", export),
    ("system-model.json", model),
    ("risk-register.json", risks),
    ("simulations.json", sims),
]:
    dump(name, data)


def csvfile(name, fields, rows):
    with (OUT / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    k: json.dumps(v, ensure_ascii=False) if isinstance(v, dict | list) else v
                    for k, v in row.items()
                }
            )


csvfile(
    "risk-register.csv",
    [
        "id",
        "title",
        "likelihood",
        "impact",
        "risk_level",
        "residual_risk_level",
        "status",
        "threat_scenario",
        "mitigation_plan",
        "system_review",
    ],
    risks,
)
csvfile(
    "coverage-traceability.csv",
    ["key", "disposition", "rationale", "risk_item_ids"],
    model["coverage"],
)
csvfile(
    "architecture-findings.csv",
    [
        "key",
        "severity",
        "title",
        "explanation",
        "recommendation",
        "instance_keys",
        "interface_keys",
        "rule",
    ],
    sims["all_modes"]["findings"],
)
csvfile(
    "interface-register.csv",
    [
        "key",
        "source",
        "target",
        "kind",
        "protocol",
        "purpose",
        "modes",
        "conduit_key",
        "authenticated",
        "authorized",
        "encrypted",
        "integrity_protected",
    ],
    model["interfaces"],
)


# The visual uses the exact saved graph and coordinates; security boundaries
# come from explicit membership, not the rectangular outline alone.
def esc(text):
    return html.escape(str(text), quote=True)


node_map = {n["key"]: n for n in model["components"]}
svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="2900" height="1590" viewBox="-35 -110 2900 1590"><defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="context-stroke"/></marker></defs><rect x="-35" y="-110" width="2900" height="1590" fill="#f8fafc"/><g font-family="DejaVu Sans, sans-serif">',
    '<text x="0" y="-65" font-size="30" font-weight="bold" fill="#0f172a">ORION | SORTING AND ROBOTIC PACKAGING LINE</text>',
    '<text x="0" y="-30" font-size="18" fill="#475569">Illustrative design case - 39 assets / 80 connections / 8 zones - protections and residual risk remain unverified</text>',
]
for z in model["zones"]:
    svg += [
        f'<rect x="{z["x"]}" y="{z["y"]}" width="{z["width"]}" height="{z["height"]}" rx="14" fill="{z["color"]}" fill-opacity="0.055" stroke="{z["color"]}" stroke-width="2"/>',
        f'<text x="{z["x"]+22}" y="{z["y"]+35}" font-size="23" font-weight="bold" fill="{z["color"]}">{esc(z["key"])}</text>',
        f'<text x="{z["x"]+22}" y="{z["y"]+63}" font-size="17" fill="#475569">{esc(z["name"])}</text>',
    ]
edge_colors = {
    "data": "#059669",
    "control": "#2563eb",
    "management": "#9333ea",
    "update": "#d97706",
    "dependency": "#64748b",
}
for e in sorted(model["interfaces"], key=lambda x: x["kind"] != "dependency"):
    a = node_map[e["source"]]["position"]
    b = node_map[e["target"]]["position"]
    x1, y1 = a["x"] + 125, a["y"] + 48
    x2, y2 = b["x"] + 125, b["y"] + 48
    dx, dy = x2 - x1, y2 - y1
    if abs(dx) > abs(dy):
        x1 += 125 if dx > 0 else -125
        x2 += -125 if dx > 0 else 125
    else:
        y1 += 48 if dy > 0 else -48
        y2 += -48 if dy > 0 else 48
    color = edge_colors[e["kind"]]
    dash = ' stroke-dasharray="7 5"' if e["kind"] == "dependency" else ""
    svg += [
        f'<g class="edge edge-{e["kind"]}"><path d="M {x1} {y1} L {x2} {y2}" stroke="{color}" stroke-width="2" fill="none" opacity=".55" marker-end="url(#arrow)"'
        + (' marker-start="url(#arrow)"' if e["bidirectional"] else "")
        + dash
        + f'><title>{esc(e["key"]+": "+e["source"]+" to "+e["target"]+"; "+e["purpose"]+"; modes "+", ".join(e["modes"]))}</title></path></g>'
    ]
for n in model["components"]:
    x, y = n["position"]["x"], n["position"]["y"]
    z = next(z for z in model["zones"] if z["key"] == n["zone"])
    svg += [
        f'<g><rect x="{x}" y="{y}" width="250" height="96" rx="9" fill="white" stroke="{z["color"]}" stroke-width="2"/><rect x="{x}" y="{y}" width="6" height="96" fill="{z["color"]}"/><text x="{x+16}" y="{y+25}" font-size="19" font-weight="bold" fill="#0f172a">{esc(n["key"])}</text>'
    ]
    for i, line in enumerate(wrap(n["name"], 29)[:2]):
        svg.append(
            f'<text x="{x+16}" y="{y+48+i*19}" font-size="15" fill="#334155">{esc(line)}</text>'
        )
    svg += [
        f'<text x="{x+16}" y="{y+85}" font-size="12" fill="#64748b">{esc(n["kind"])} | profile r{n["profile_snapshot"]["revision"]} | {n["criticality"]}</text></g>'
    ]
svg += [
    '<text x="0" y="1440" font-size="17" fill="#334155">Blue: control   Green: data   Purple: management   Orange: update   Dashed grey: dependency. Hover a connection for its interface record.</text>',
    '<text x="0" y="1470" font-size="16" fill="#475569">Trust domains: integrated product; remote maintenance; shared privileged administration; protective-function independence. Membership is stored in the model.</text>',
    "</g></svg>",
]
svg = "".join(svg)
(OUT / "system-architecture.svg").write_text(svg)
cairosvg.svg2png(
    bytestring=svg.encode(),
    write_to=str(OUT / "system-architecture.png"),
    output_width=2900,
    output_height=1590,
)

styles = getSampleStyleSheet()
styles.add(
    ParagraphStyle(
        name="CoverTitle",
        fontName="Helvetica-Bold",
        fontSize=30,
        leading=35,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=18,
    )
)
styles.add(
    ParagraphStyle(
        name="Subtle", fontSize=9, leading=13, textColor=colors.HexColor("#475569"), spaceAfter=9
    )
)
styles.add(ParagraphStyle(name="SmallCell", fontSize=8, leading=11, spaceAfter=3))
styles["BodyText"].fontSize = 9
styles["BodyText"].leading = 13
styles["BodyText"].spaceAfter = 8
styles["Heading1"].fontSize = 19
styles["Heading1"].leading = 24
styles["Heading1"].textColor = colors.HexColor("#1e40af")
styles["Heading1"].spaceAfter = 13
styles["Heading2"].fontSize = 12
styles["Heading2"].leading = 16
styles["Heading2"].spaceBefore = 10
styles["Heading2"].spaceAfter = 7
styles["Heading3"].fontSize = 10
styles["Heading3"].leading = 14
story = []


def p(text, style="BodyText"):
    return Paragraph(esc(text).replace("\n", "<br/>"), styles[style])


def add(text, style="BodyText"):
    story.append(p(text, style))


def heading(text):
    add(text, "Heading1")


def table(headers, rows, widths):
    data = [[p(h, "SmallCell") for h in headers]] + [
        [p(str(c), "SmallCell") for c in row] for row in rows
    ]
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ]
        )
    )
    story.append(t)
    story.append(Spacer(1, 10))


def newpage():
    story.append(PageBreak())


def zone_overview():
    d = Drawing(495, 330)
    for i, z in enumerate(model["zones"]):
        x = (i % 2) * 253
        y = 248 - (i // 2) * 80
        d.add(
            Rect(
                x,
                y,
                242,
                70,
                rx=5,
                ry=5,
                fillColor=colors.HexColor("#f8fafc"),
                strokeColor=colors.HexColor(z["color"]),
            )
        )
        d.add(
            String(
                x + 10,
                y + 51,
                z["key"],
                fontName="Helvetica-Bold",
                fontSize=11,
                fillColor=colors.HexColor(z["color"]),
            )
        )
        assets = [n["key"] for n in model["components"] if n["zone"] == z["key"]]
        for j, line in enumerate(wrap(" / ".join(assets), 37)):
            d.add(
                String(
                    x + 10, y + 34 - j * 13, line, fontSize=9, fillColor=colors.HexColor("#334155")
                )
            )
    return d


add("CRANE / DESIGN CASE / 06 DECEMBER 2026", "Subtle")
story.append(Spacer(1, 18))
add("Orion sorting and robotic packaging line", "CoverTitle")
add("End-to-end system cybersecurity risk assessment", "Heading2")
add("Decision: NOT READY FOR RELEASE", "Heading1")
add(
    "The design assessment is complete and submitted for independent review. The case is hypothetical. No deployed-device tests, supplier approvals or residual-risk acceptance are asserted."
)
table(
    ["Saved architecture", "Assessment result"],
    [
        ["39 components / 80 interfaces", "55 risks: 25 critical, 8 high, 22 medium"],
        ["8 zones / 20 conduits / 4 trust boundaries", "983 of 983 coverage obligations assessed"],
        [
            "3 granular PDE assessments / 3 workspace profiles",
            "4 insufficient component claims / 114 approval blockers",
        ],
    ],
    [248, 247],
)
add("Assessment: " + aid, "Subtle")
add("Release: " + rid, "Subtle")
add("Open model: " + url, "Subtle")
add(
    "Prepared from persisted CRANE API records, immutable component document revisions, deterministic architecture analysis and explicit design assumptions. Recorded owners identify workflow responsibility; they do not imply that a human has reviewed or endorsed these conclusions.",
    "Subtle",
)
newpage()
heading("1. Scope, evidence and decision")
add(model["intended_purpose"])
add(model["boundary"])
add(model["deployment_conditions"])
add("Evidence available", "Heading2")
add(
    "The case contains three newly authored component interface/assumption documents, three granular component assessments, three immutable workspace profiles, the saved system model, its deterministic analysis and this report. These establish what was assessed. They do not prove that a deployed device or protective control meets a requirement."
)
add("Evidence not available", "Heading2")
add(
    "Exact hardware/firmware and software BOM; supplier security manuals and support commitments; deployed configuration; SBOM and vulnerability triage; segmentation measurements; signed update-chain behavior; clean recovery results; machine hazard analysis; measured protective-stop behavior and independent acceptance."
)
add("Release conclusion", "Heading2")
add(model["residual_conclusion"])
add(
    "The 983 assessed coverage obligations indicate traceability to scenarios and treatment plans. They are not 983 passed tests. The 114 blockers comprise four unresolved component claims and two gaps for each of the 55 system risks: control-verification evidence and completed treatment/residual review. No coverage exclusions or fabricated verification results were used."
)
newpage()
heading("2. Architecture and trust domains")
story.append(zone_overview())
add(
    "The detailed visual is system-architecture.svg. It contains every saved node and interface, including direction and physical/functional dependencies. The companion HTML document lets reviewers toggle connection kinds. The CRANE studio retains editable positions, zones, conduits, membership and pinned profiles.",
    "Subtle",
)
add("Important flows", "Heading2")
add(
    "Production: ERP/MES -> perimeter -> sorting application -> PLC -> drives/robot/diverters. Inspection: camera -> industrial PC/application; barcode, RFID and weight -> remote I/O -> PLC. Protection: light curtain / emergency stop / gate -> safety controller -> STO -> drives/robot. Maintenance: vendor -> VPN -> jump host -> engineering -> process and safety programming. Lifecycle: cloud supplier channel -> staged repository -> PDE updates; backup -> controlled restore. Shared dependencies include identity, time, switching, logging, UPS/power, cooling and compressed air."
)
newpage()
heading("3. Component inventory and reuse")
for prefix in ["PLC", "DRIVE", "IPC"]:
    a = records[f"{prefix}_assessment"]
    profile = records[f"{prefix}_profile"]
    release = records[f"{prefix}_release"]
    add(profile["name"], "Heading2")
    add(
        f"Granular assessment {a['id']}; component release {release['id']}; reusable profile {profile['id']} revision {profile['revision']}.",
        "Subtle",
    )
    add(
        "Three local scenarios are reused as immutable guidance. "
        + (
            "The same drive profile and PDE release instantiate both DRV1 and DRV2; their identities, risk scopes and system conclusions remain separate."
            if prefix == "DRIVE"
            else "The system instance pins this profile revision and independently reviews its deployment assumptions."
        )
    )
add("All 39 component instances", "Heading2")
table(
    ["Key / zone", "Function", "Profile / revision"],
    [
        [
            n["key"] + " / " + n["zone"],
            n["name"],
            n["profile_snapshot"]["name"] + " / r" + str(n["profile_snapshot"]["revision"]),
        ]
        for n in model["components"]
    ],
    [112, 180, 203],
)
add(
    "No existing real product, assessment or evidence record was modified. The new design-case product and three child PDEs are explicitly labelled DEMO. Supplier approval, risk ratings, control verification and residual acceptance are not inherited from the reusable profiles."
)
newpage()
heading("4. Assessment method and workflow")
add(records["system_assessment"]["methodology"])
add("Illustrative rating rubric", "Heading2")
table(
    ["Index", "Likelihood interpretation", "Impact interpretation"],
    [
        [
            "1 / low",
            "Requires unusual access and several unsupported preconditions",
            "Minor contained operational effect",
        ],
        [
            "2 / medium",
            "Credible access or dependency failure; constraints uncertain",
            "Limited production disruption or recoverable data impact",
        ],
        [
            "3 / high",
            "Plausible reachable attacker or weak shared boundary; protections unverified",
            "Major downtime, batch loss or extended recovery",
        ],
        [
            "4 / critical",
            "Near-certain / ongoing exposure; not assigned in this case",
            "Potential injury, defeated protective functions or line-wide critical impact",
        ],
    ],
    [58, 218, 219],
)
add(
    "Risk = likelihood index x impact index. Low 1-3; medium 4-6; high 8-9; critical 12-16. Some integer products cannot occur in a 4 x 4 matrix. Ratings are qualitative judgements, not measured probabilities. Component bundles use the worst credible consequence from their listed local scenarios. Architecture finding severity is never copied as a risk rating."
)
add("Executed in CRANE", "Heading2")
steps = [
    "Created one system product/release and three child PDE products/releases; left conformity and scope decisions unresolved.",
    "Created three granular assessments with nine local risks and immutable assumption documents; saved three reusable assessment profiles.",
    "Placed 39 profile-based instances, including two independent drive instances using one profile; saved 80 directed or bidirectional interfaces across four lifecycle modes.",
    "Captured four document-based component claims as insufficient with unknown assumptions, rather than pretending draft component assessments were approved.",
    "Created 39 component-local and 16 integration risks with explicit likelihood/impact reasoning, consequences, owners, treatment and test criteria.",
    "Linked all 983 generated component, profile, assumption, interface/mode, system and analysis obligations to relevant risk records; recorded the release-blocking residual conclusion.",
    "Ran normal, maintenance, update, recovery, all-mode and remote-isolation analyses; exported registers and checked persistence, scopes and blocker counts.",
    "Attached the assessment documents as design evidence and submitted the system assessment for independent review. Approval and release selection remain blocked.",
]
for i, step in enumerate(steps, 1):
    add(f"{i}. {step}")
newpage()
heading("5. Architecture analytics and simulations")
rows = []
for key, value in sims.items():
    m = value["metrics"]
    rows.append(
        [
            key.replace("_", " "),
            m["interfaces"],
            m["exposure_paths"],
            m["paths_returned"],
            "yes" if value["paths_truncated"] else "no",
        ]
    )
table(
    ["Scenario", "Active links", "Structural paths", "Returned", "Truncated"],
    rows,
    [185, 70, 90, 75, 75],
)
add("Remote-isolation comparison", "Heading2")
add(
    "In maintenance mode, disabling L004, L005 and L006 removes the vendor/VPN/jump entry chain and reduces counted entry-to-critical reachability pairs from 101 to 50 (51 fewer). It leaves substantial internal and shared-dependency reachability. This experiment disables graph links; it does not demonstrate a firewall rule, physical isolation, successful exploit or probability reduction."
)
m = sims["all_modes"]["metrics"]
add("All-modes metrics", "Heading2")
add(
    f"{m['boundary_crossings']} boundary crossings; {m['entry_points']} entry points; {m['critical_assets']} assets considered high/critical; {m['findings_high']} high, {m['findings_medium']} medium and {m['findings_info']} informational findings. Declared security-property completeness is {m['information_completeness_pct']}% ({m['captured_properties']}/{m['expected_properties']} properties); this is a model-data metric, not a compliance or security score."
)
add("Interpretation limits", "Heading2")
for limit in sims["all_modes"]["limits"]:
    add(limit)
add(
    "The all-modes union includes paths whose connections may not be enabled simultaneously. Review the four individual-mode analyses. At most 100 shortest entry-to-critical paths are returned; all-modes total 124 and maintenance total 101 are disclosed as truncated. Recovery having only one counted entry-to-critical pair does not establish recovery security or completeness."
)
newpage()
heading("Structural influence and representative paths")
influence = sorted(
    sims["all_modes"]["influences"], key=lambda i: i["critical_reachable_count"], reverse=True
)[:10]
table(
    ["Asset", "Reachable assets", "High/critical reachable", "Topology bottleneck"],
    [
        [
            i["instance_key"],
            i["reachable_count"],
            i["critical_reachable_count"],
            str(i["structural_bottleneck"]),
        ]
        for i in influence
    ],
    [100, 130, 140, 125],
)
add("Representative shortest paths", "Heading2")
examples = []
for scenario in ["normal", "maintenance", "update", "recovery"]:
    paths = sims[scenario]["paths"]
    if paths:
        preferred = next(
            (path for path in paths if path["target"] in {"PLC", "SPLC", "DRV1", "DRV2"}), paths[0]
        )
        examples.append(
            [
                scenario,
                " -> ".join(preferred["instance_keys"]),
                ", ".join(preferred["interface_keys"]),
            ]
        )
table(["Lifecycle mode", "One structural path", "Interface references"], examples, [95, 265, 135])
add(
    "A path is a graph relation rather than a demonstrated attack chain. Hosted application transitions can appear without a network interface ID. Inspect the complete mode output and candidate risks before using a path to justify a treatment. The shared-domain and influence findings motivate INT_SEGMENT, INT_IDENTITY, INT_UPDATE and INT_POWER; they do not prove that the linked devices are exploitable."
)

newpage()
heading("6. Integration risk assessment")
add(
    "These 16 risks cover integration-specific effects that individual PDE assessments cannot settle. Every treatment is planned and unverified. Complete scenario text and instance/interface UUID traceability are included in risk-register.json and the HTML report."
)
for r in [r for r in risks if r["title"].startswith("INT_")]:
    story.append(
        KeepTogether(
            [
                p(r["title"], "Heading2"),
                p(
                    f"Inherent: {r['likelihood']} likelihood x {r['impact']} impact = {r['risk_level']}. Residual: unset. Controls verified: no.",
                    "Subtle",
                ),
            ]
        )
    )
    add("Scenario: " + r["threat_scenario"])
    add("System consequence: " + r["system_review"]["consequence"])
    add("Treatment and acceptance tests: " + r["mitigation_plan"])
    add(
        "Scope: "
        + ", ".join(r["system_review"]["instance_keys"])
        + f"; {len(r['system_review']['interface_keys'])} related interfaces.",
        "Subtle",
    )
newpage()
heading("7. Component-local risk register")
add(
    "Each local risk bundles the pinned profile scenarios for that exact instance. Its rating uses the worst credible local consequence in this line. All 39 risks remain open, with low confidence, no verified controls and no residual rating. The full scenario and treatment text is retained in the CRANE risk record and JSON/CSV/HTML registers."
)
for zone in model["zones"]:
    add(zone["name"], "Heading2")
    zone_keys = {n["key"] for n in model["components"] if n["zone"] == zone["key"]}
    selected = [
        r
        for r in risks
        if r["title"].startswith("COMP_") and r["system_review"]["instance_keys"][0] in zone_keys
    ]
    table(
        ["Risk / component", "L / I / inherent", "Required evidence focus"],
        [
            [
                r["title"],
                r["likelihood"] + " / " + r["impact"] + " / " + r["risk_level"],
                "Exact version and configuration; local privilege/input boundaries; communications loss and clean restoration; supplier support and vulnerability evidence.",
            ]
            for r in selected
        ],
        [205, 100, 190],
    )
newpage()
heading("8. Coverage, evidence gaps and closure plan")
counts = Counter(c["key"].split(":")[0] for c in model["coverage"])
table(["Coverage origin", "Assessed obligations"], sorted(counts.items()), [350, 145])
add(
    "All candidate keys have a nonempty rationale and one or more risk references in this assessment. No obligations were excluded. Profile assumptions are linked to both the local risk and INT_COVERAGE; assessed does not mean satisfied. The four component claims remain insufficient and their assumptions unknown.",
    "BodyText",
)
add("Closure sequence", "Heading2")
closure = [
    (
        "P0 / before energized operation",
        "Safety and controls engineering",
        "Validate protective independence, stopping behavior, energy states, restart interlocks and local process envelopes using qualified machinery hazard analysis and measured fault injection.",
    ),
    (
        "P0 / before remote access or update trials",
        "OT security and integration engineering",
        "Test vendor access, MFA/session approval, default-deny flow matrix, separate programming privileges and safety administration. Witness negative access tests in every mode.",
    ),
    (
        "P1 / before residual rating",
        "PDE owners and software engineering",
        "Establish exact BOM/firmware/SBOM, known vulnerability review, support commitments, compatible signed update matrix and trusted configuration hashes.",
    ),
    (
        "P1 / before acceptance",
        "Operations and incident response",
        "Demonstrate controlled full-line recovery against the proposed four-hour design target, offline backup integrity, audit continuity, time faults, power/cooling/air losses and operator handover.",
    ),
    (
        "Final / independent decision",
        "Authorized independent reviewer",
        "Review immutable test artifacts, resolve all claims and assumptions, rate residual risks with reasoning, confirm treatment status and re-evaluate the release gate. Keep high/critical residual risks unresolved until treated.",
    ),
]
table(
    ["Priority / dependency", "Responsible role", "Acceptance requirement"],
    closure,
    [118, 125, 252],
)
add(
    "All recorded risk due dates are 15 January 2027, an illustrative planning target. Role allocations above are proposed responsibilities, not messages or assignments sent to additional people. The record owner is the existing authorized account used to execute this user-requested case."
)
add("Reassessment triggers", "Heading2")
add(
    "Change of component/profile revision, firmware, configuration, interfaces, zone membership, privileges, safety assumptions, supplier support or new vulnerabilities requires a draft successor and re-evaluation. Layout-only movement is not treated as a security change. Never copy a verified residual decision from one drive instance to the other without evidence of both deployed contexts."
)
newpage()
heading("9. Reproduce and inspect the case")
add("Studio: " + url)
add("Assessment: " + f"http://localhost:5173/risk-assessments/{aid}")
add("Product ID: " + pid)
add("Release ID: " + rid)
add("Model digest: " + review["digest"], "Subtle")
add("Persistence assertions", "Heading2")
add(
    "39 unique component keys; 80 unique interface keys; valid endpoints and lifecycle memberships; 55 unique system risk IDs; every coverage key exactly matches a current generated candidate; every coverage decision links current assessment risks; no controls are verified; all residual ratings are unset; no approval snapshot exists; remote-isolation removes exactly three active maintenance links. These assertions validate the case records and deterministic analysis only."
)
add("Deliverables", "Heading2")
for name, description in [
    (
        "system-architecture.svg / .png",
        "Full visual generated from the saved CRANE node coordinates and connections.",
    ),
    (
        "assessment-report.html",
        "Searchable risk register and visual with connection-kind toggles; complete coverage and analysis tables.",
    ),
    (
        "system-model.json / assessment-export.json",
        "Saved graph, current candidate decisions, claims, source snapshots, blockers and assessment metadata.",
    ),
    (
        "risk-register.csv / .json",
        "55 scoped system risks, consequences, reasons, treatment and verification criteria.",
    ),
    ("coverage-traceability.csv", "983 individual obligations and their risk UUID mappings."),
    (
        "interface-register.csv",
        "80 connections, protocols, directions, modes, security-property gaps and conduits.",
    ),
    (
        "architecture-findings.csv / simulations.json",
        "All architecture findings, metrics and mode/isolation outputs, including path truncation disclosures.",
    ),
]:
    add(name + ": " + description)
add("Review status", "Heading2")
add(
    "Submitted for independent review. No approval was issued and no release assessment was selected. The release gate must remain blocked until the identified evidence and residual-risk requirements are met."
)
add("Local sources and limits", "Heading2")
add(
    "Source records are the authenticated CRANE product/release, component profile, risk-assessment/system, risk-item and analyze APIs. The source documents were authored for this hypothetical case on 6 December 2026. No external supplier or deployment claims were inferred from existing unrelated CRANE records. No physical testing, independent human review or browser-driven interaction was performed; the browser connection was unavailable. The SVG is a faithful export of model data rather than a screenshot of the studio."
)


def footer(canvas, doc):
    canvas.setStrokeColor(colors.HexColor("#cbd5e1"))
    canvas.line(18 * mm, 17 * mm, 192 * mm, 17 * mm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#64748b"))
    canvas.drawString(
        18 * mm, 12 * mm, "ORION / ILLUSTRATIVE DESIGN ASSESSMENT / NOT READY FOR RELEASE"
    )
    canvas.drawRightString(192 * mm, 12 * mm, str(doc.page))


SimpleDocTemplate(
    str(PDF),
    pagesize=(210 * mm, 297 * mm),
    rightMargin=18 * mm,
    leftMargin=18 * mm,
    topMargin=18 * mm,
    bottomMargin=23 * mm,
    title="Orion - End-to-end system risk assessment",
    author="CRANE design case",
).build(story, onFirstPage=footer, onLaterPages=footer)


# One self-contained, locally readable report with full traceability tables.
def htable(headers, rows):
    return (
        "<table><thead><tr>"
        + "".join("<th>" + esc(x) + "</th>" for x in headers)
        + "</tr></thead><tbody>"
        + "".join(
            "<tr>" + "".join("<td>" + esc(x) + "</td>" for x in row) + "</tr>" for row in rows
        )
        + "</tbody></table>"
    )


cards = []
for r in risks:
    sr = r["system_review"]
    cards.append(
        f'<article class="risk" data-search="{esc((r["title"]+r["threat_scenario"]).lower())}"><h3>{esc(r["title"])} <span class="{r["risk_level"]}">{r["risk_level"].upper()}</span></h3><p><b>Scenario:</b> {esc(r["threat_scenario"])}</p><p><b>Consequence:</b> {esc(sr["consequence"])}</p><p><b>Likelihood:</b> {esc(r["likelihood"])}. <b>Impact:</b> {esc(r["impact"])}. <b>Reason:</b> {esc(sr["likelihood_reason"])}</p><p><b>Treatment / test criteria:</b> {esc(r["mitigation_plan"])}</p><p><b>Residual:</b> unset; controls unverified. {esc(sr["residual_reason"])}</p><details><summary>Record and scope</summary><p>{esc(r["id"])}</p><p>Instances: {esc(", ".join(sr["instance_keys"]))}</p><p>Interfaces: {esc(", ".join(sr["interface_keys"]))}</p></details></article>'
    )
htmltext = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Orion - CRANE system risk assessment</title><style>body{margin:0;background:#f1f5f9;color:#0f172a;font:15px/1.65 system-ui,sans-serif}main{max-width:1400px;margin:auto;padding:36px}header{background:#0f172a;color:#fff;padding:32px;border-radius:16px}h1{font-size:36px;line-height:1.2}h2{margin-top:42px}a{color:#2563eb}.stats{display:flex;gap:14px;flex-wrap:wrap;margin:24px 0}.stats div{padding:18px;background:white;border-radius:10px;flex:1;min-width:170px}.stats b{font-size:27px;display:block}.visual{overflow:auto;background:white;border:1px solid #cbd5e1;border-radius:12px}.visual svg{width:1800px;height:auto;display:block}nav{display:flex;gap:18px;flex-wrap:wrap;margin:16px 0}.risk{padding:22px;background:white;border-radius:12px;margin:18px 0;border:1px solid #e2e8f0}.risk h3{margin-top:0}span.critical{background:#fee2e2;color:#991b1b}span.high{background:#ffedd5;color:#9a3412}span.medium{background:#fef9c3;color:#854d0e}.risk h3 span{font-size:12px;padding:5px 9px;border-radius:6px;white-space:nowrap}table{border-collapse:collapse;background:white;width:100%;font-size:12px;table-layout:fixed}td,th{padding:10px;text-align:left;vertical-align:top;border-bottom:1px solid #e2e8f0;overflow-wrap:anywhere}th{background:#e2e8f0}details{margin:18px 0}summary{cursor:pointer;font-weight:600}input[type=search]{padding:14px;border:1px solid #94a3b8;border-radius:8px;width:min(600px,90%);font:inherit}.note{padding:18px;background:#fff7ed;border-left:4px solid #ea580c}code{overflow-wrap:anywhere}.controls{display:flex;gap:20px;flex-wrap:wrap;margin:15px 0}@media print{main{padding:10px}.visual{overflow:visible}.visual svg{width:100%}.risk{break-inside:avoid}nav,.controls,input{display:none}}</style><main>"""
htmltext += f'<header><p>CRANE / DESIGN CASE / 06 DECEMBER 2026</p><h1>Orion sorting and robotic packaging line</h1><p>End-to-end system cybersecurity risk assessment</p><b>NOT READY FOR RELEASE - submitted for independent review</b></header><nav><a href="{url}">Open saved CRANE visual</a><a href="#architecture">Architecture</a><a href="#analytics">Analytics</a><a href="#risks">Risk register</a><a href="#traceability">Traceability</a></nav><div class="stats"><div><b>39 / 80</b>components / interfaces</div><div><b>8 / 20 / 4</b>zones / conduits / boundaries</div><div><b>55</b>risks - 25 critical, 8 high, 22 medium</div><div><b>983 / 983</b>coverage obligations assessed</div><div><b>114</b>approval blockers</div></div><p class="note">Hypothetical design case. Profiles and newly authored interface documents provide assessment guidance; no deployed controls, supplier approval, residual acceptance or conformity have been verified. This is a data-faithful visual export, not a browser screenshot.</p>'
htmltext += (
    '<h2 id="architecture">Saved architecture</h2><p>Pan by scrolling; use the browser zoom for detail. Hover connections for interface purpose and lifecycle modes. Rectangles show zones; explicit boundary membership is in system-model.json and CRANE.</p><div class="controls">'
    + "".join(
        f'<label><input type="checkbox" checked data-kind="{kind}"> {kind}</label>'
        for kind in edge_colors
    )
    + '</div><div class="visual">'
    + svg
    + "</div>"
)
htmltext += (
    '<h2 id="analytics">Lifecycle and isolation analysis</h2>'
    + htable(["Scenario", "Active links", "Structural pairs", "Returned paths", "Truncated"], rows)
    + "<p>Maintenance remote isolation removes L004-L006: 101 becomes 50 structural entry-to-critical reachability pairs. This is not a reduction in exploit probability. The all-mode union includes non-simultaneous paths; returned paths are capped at 100. Recovery having one pair does not establish recovery security.</p><p>All-mode metrics: "
    + esc(json.dumps(sims["all_modes"]["metrics"]))
    + "</p>"
)
htmltext += (
    "<h2>Assessment and closure decision</h2><p>"
    + esc(model["residual_conclusion"])
    + "</p><p>Four-level ordinal likelihood x impact: low 1-3, medium 4-6, high 8-9, critical 12-16. All ratings are provisional qualitative design judgements. Component-local bundles use the worst credible consequence. Architecture finding severity is distinct from risk.</p>"
    + htable(["Priority", "Proposed role", "Acceptance requirement"], closure)
)
htmltext += (
    '<h2 id="risks">55 scoped system risks</h2><input id="risk-search" type="search" placeholder="Filter by risk, asset or scenario" aria-label="Search risk register">'
    + "".join(cards)
)
htmltext += (
    '<h2 id="traceability">Complete traceability</h2><details><summary>983 coverage obligations and risk mappings</summary>'
    + htable(
        ["Key", "Decision", "Rationale", "Risk UUIDs"],
        [
            [c["key"], c["disposition"], c["rationale"], ", ".join(c["risk_item_ids"])]
            for c in model["coverage"]
        ],
    )
    + "</details><details><summary>395 architecture findings</summary>"
    + htable(
        ["Severity", "Finding", "Explanation / recommendation"],
        [
            [f["severity"], f["title"], f["explanation"] + " " + f["recommendation"]]
            for f in sims["all_modes"]["findings"]
        ],
    )
    + "</details><details><summary>80 interfaces</summary>"
    + htable(
        ["Interface", "Flow", "Type / modes", "Protocol / purpose"],
        [
            [
                e["key"],
                e["source"] + " -> " + e["target"],
                e["kind"] + " / " + ", ".join(e["modes"]),
                e["protocol"] + " / " + e["purpose"],
            ]
            for e in model["interfaces"]
        ],
    )
    + "</details>"
)
htmltext += (
    "<h2>Records and exports</h2><p>Assessment <code>"
    + aid
    + "</code>; release <code>"
    + rid
    + "</code>; model digest <code>"
    + review["digest"]
    + '</code>.</p><p>Sibling files: system-model.json; assessment-export.json; risk-register.json / .csv; coverage-traceability.csv; architecture-findings.csv; interface-register.csv; simulations.json; system-architecture.svg / .png.</p><p>Validation covers persisted CRANE data, UUID scopes, complete candidate disposition and deterministic simulations. No physical tests, independent human acceptance or browser-driven UI verification were performed.</p></main><script>document.querySelectorAll("[data-kind]").forEach(i=>i.addEventListener("change",()=>document.querySelectorAll(".edge-"+i.dataset.kind).forEach(e=>e.style.display=i.checked?"":"none")));document.getElementById("risk-search").addEventListener("input",e=>document.querySelectorAll(".risk").forEach(r=>r.hidden=!r.dataset.search.includes(e.target.value.toLowerCase())));</script></html>'
)
(OUT / "assessment-report.html").write_text(htmltext)
summary = f"""# Orion: end-to-end CRANE design assessment

Date: 6 December 2026. Status: submitted for independent review; **not ready for release**.

[Open the saved visual system]({url}) or [the assessment](http://localhost:5173/risk-assessments/{aid}).

This is a hypothetical design case with 39 components, 80 interfaces, 8 zones, 20 conduits and 4 trust boundaries. It includes a PLC, remote I/O, vision PC/software, barcode/RFID/weighing, two drives, robotic handling, pneumatic diversion, safety controller/light curtain/gate/emergency stop/STO, enterprise/cloud, remote maintenance and shared OT identity/time/update/backup/logging/power/cooling/air services.

## Results

- 55 system risks: 25 critical, 8 high and 22 medium; 39 component-local and 16 integration risks.
- 983/983 generated obligations assessed and mapped to explicit risk records; zero exclusions.
- 3 granular PDE assessments with 9 component risks; 3 reusable workspace profiles; 4 independently scoped PDE instances, including two drive instances reusing one profile/release.
- 4 insufficient component claims; all assumptions and controls remain unverified.
- 114 approval blockers: 4 unresolved claims plus verification and residual-review gaps for each of 55 risks. No residual risk or compliance approval is claimed.
- Normal / maintenance / update / recovery structural path totals: 50 / 101 / 16 / 1. Isolating three maintenance links reduces maintenance structural pairs to 50. All-mode union: 124; at most 100 returned paths, with truncation disclosed.
- Declared security-property completeness: 20% (102/515). This is a model-data measure, not a security or compliance score.

## Review materials

Read `assessment-report.html` for the self-contained visual, filtered risk register, all coverage rationales and architecture findings. `system-architecture.svg` and `.png` show the saved graph. The printable report is `../../output/pdf/orion-system-risk-assessment.pdf`. JSON and CSV sibling files provide the complete saved model, scopes, sources and simulations.

## Workflow and decision

The API workflow created a dedicated DEMO system and three child PDE products/releases; created granular local risk assessments, assumption documents and reusable profiles; saved the connected system graph; assessed component/profile/interface/mode and cross-system candidates; created treatment and acceptance-test criteria; linked every coverage obligation; ran mode/isolation analyses; exported documents, attached them as design evidence, and submitted for independent review. Existing products and assessments were not modified.

Likelihood and impact use ordinal indices 1..4. Their product yields low 1-3, medium 4-6, high 8-9 and critical 12-16. Ratings are qualitative design assumptions. Component bundles use the worst credible consequence. Controls must pass device/integration testing before residual ratings and independent acceptance. Priorities are protective independence/process invariants; remote access and segregation; supplier/BOM/SBOM/support/update evidence; and clean restoration, physical/common-dependency and operator tests. Proposed risk due date: 15 January 2027; no plant operation is authorized by this example.

No physical testing, independent human review or browser-based UI verification was performed. The browser connection was unavailable. The visual is generated from saved CRANE graph data. Source component documents are newly authored design assumptions, not supplier attestations or test results.

Assessment ID: `{aid}`. Release ID: `{rid}`. Model digest: `{review['digest']}`.
"""
(OUT / "README.md").write_text(summary)
print(
    json.dumps(
        {
            "pdf": str(PDF),
            "visual": str(OUT / "system-architecture.svg"),
            "html": str(OUT / "assessment-report.html"),
            "assertions": "passed",
        },
        indent=2,
    )
)
