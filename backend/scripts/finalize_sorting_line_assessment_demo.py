"""Attach reviewed design documentation, submit, and verify persisted case results."""

# ruff: noqa: T201 - command-line verification reports the execution receipt.
import json
from hashlib import sha256
from pathlib import Path

import httpx
from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.user import User

OUT = Path("/workspace/backend/demo-output/sorting-line-20261206")
records = json.loads((OUT / "records.json").read_text())
aid = records["system_assessment"]["id"]
pid = records["system_product"]["id"]
rid = records["system_release"]["id"]
owner_id = records["system_assessment"]["owner_user_id"]
with SessionLocal() as db:
    owner = next(u for u in db.scalars(select(User)) if str(u.id) == owner_id)
    token = create_access_token(owner_id, extra_claims={"ver": owner.token_version})
client = httpx.Client(
    base_url="http://127.0.0.1:8000/api/v1",
    headers={"Authorization": "Bearer " + token},
    timeout=180,
)


def api(method, path, **kwargs):
    r = client.request(method, path, **kwargs)
    assert r.is_success, (method, path, r.status_code, r.text[:800])
    return r.json()


deliveries = {}
for filename, title, mime, kind in [
    (
        "orion-system-risk-assessment.pdf",
        "Orion - end-to-end design risk assessment report",
        "application/pdf",
        "document",
    ),
    (
        "system-architecture.png",
        "Orion - complete system architecture visual",
        "image/png",
        "screenshot",
    ),
    (
        "assessment-report.html",
        "Orion - complete risk register and coverage traceability",
        "text/html",
        "document",
    ),
]:
    key = "delivery_" + filename
    if key not in records:
        content = (OUT / filename).read_bytes()
        art = api(
            "POST",
            "/artifacts/upload",
            data={
                "title": title,
                "artifact_type": kind,
                "product_id": pid,
                "description": "User-requested illustrative system design case. Not physical verification, supplier approval or conformity proof.",
                "change_summary": "Completed design-case assessment and documentation",
            },
            files={"upload": (filename, content, mime)},
        )
        art = api("GET", "/artifacts/" + art["id"])
        rev = art["revisions"][-1]
        assert rev["sha256"] == sha256(content).hexdigest()
        evidence = api(
            "POST",
            "/evidence-items",
            json={
                "product_release_id": rid,
                "risk_assessment_id": aid,
                "title": title,
                "description": f"Design-case documentation only. Immutable artifact revision {rev['id']}; SHA-256 {rev['sha256']}. No physical control effectiveness has been demonstrated.",
                "evidence_type": kind,
                "file_path": rev["storage_path"],
                "uploaded_by_user_id": owner_id,
            },
        )
        records[key] = {
            "artifact_id": art["id"],
            "revision_id": rev["id"],
            "sha256": rev["sha256"],
            "evidence_item_id": evidence["id"],
        }
        (OUT / "records.json").write_text(json.dumps(records, indent=2))
    deliveries[filename] = records[key]
current = api("GET", f"/risk-assessments/{aid}")
if current["status"] == "draft":
    current = api("POST", f"/risk-assessments/{aid}/submit")
assert current["status"] == "in_review"
export = api("GET", f"/risk-assessments/{aid}/system/export")
review = export["review"]
model = review["composition"]
assert len(model["components"]) == 39 and len(model["interfaces"]) == 80
assert len(model["coverage"]) == len(review["candidates"]) == 983
assert len(review["blockers"]) == 114 and review["approved_snapshot"] is None
assert not review["sources_stale"]
assert export["assessment"]["status"] == "in_review"
risks = export["assessment"]["risk_items"]
assert len(risks) == 55
assert all(
    not r["system_review"]["controls_verified"] and r["residual_risk_level"] is None for r in risks
)
assert len(export["assessment"]["evidence_items"]) == 3
# Read-only gate inspection may initialize the new release's draft gate; it
# never approves or selects an assessment.
gate = api("GET", f"/product-releases/{rid}/gate")["gate"]
assert gate["status"] != "approved"
assert not gate.get("risk_assessment_id")
result = {
    "assessment_id": aid,
    "product_id": pid,
    "release_id": rid,
    "status": current["status"],
    "model_digest": review["digest"],
    "components": 39,
    "interfaces": 80,
    "risks": 55,
    "coverage_obligations": 983,
    "unresolved_approval_blockers": 114,
    "evidence_items": 3,
    "release_gate_status": gate["status"],
    "deliveries": deliveries,
    "validation_scope": "Persisted API data, evidence hashes, risk scopes and deterministic model analysis only; no physical tests or human acceptance.",
}
(OUT / "assessment-export.json").write_text(json.dumps(export, indent=2))
(OUT / "execution-verification.json").write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2))
