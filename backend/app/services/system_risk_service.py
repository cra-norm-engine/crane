"""System assessment composition, source freshness and immutable approval evidence."""

from __future__ import annotations

from pathlib import Path
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import create_audit_event, snapshot_model
from app.core.exceptions import ConflictException, NotFoundException, ValidationException
from app.models.artifact import ArtifactProductLink, ArtifactRevision
from app.models.enums import RiskAssessmentStatus, RiskItemStatus
from app.models.product import Product, ProductRelease
from app.models.release_gate import ReleaseGate
from app.models.risk_assessment import RiskAssessment
from app.models.risk_item import RiskItem
from app.models.sbom_record import SbomRecord
from app.models.sbom_vulnerability_finding import SbomVulnerabilityFinding
from app.models.supplier_assessment import ProductComponentLink, ThirdPartyComponent
from app.models.support_period_record import SupportPeriodRecord
from app.models.vulnerability_report import VulnerabilityReport
from app.repositories.risk_assessment_repository import RiskAssessmentRepository
from app.schemas.system_risk import CompositionSave, SystemComposition, SystemRiskReview
from app.services.system_architecture_analysis import analyze_architecture, semantic_model
from app.services.system_risk_rules import CATALOG_VERSION, candidates, coverage_blockers, digest


def lock_assessment(
    db: Session, assessment_id: UUID, *, draft: bool = False, actor_id: UUID | None = None
) -> RiskAssessment:
    record = db.scalar(
        select(RiskAssessment)
        .where(RiskAssessment.id == assessment_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if record is None:
        raise NotFoundException("Risk assessment not found")
    if draft and record.status != RiskAssessmentStatus.draft:
        raise ConflictException(
            "Only draft assessments can be changed. Duplicate an approved assessment or return a review to draft."
        )
    if draft and actor_id:
        record.contributors_json = sorted(set(record.contributors_json or []) | {str(actor_id)})
    return record


def guard_risk_evidence(db: Session, *, assessment_id=None, mapping_id=None, actor_id=None):
    if mapping_id:
        from app.models.requirement_mapping import RequirementMapping

        mapping = db.get(RequirementMapping, mapping_id)
        if mapping:
            item = db.get(RiskItem, mapping.risk_item_id)
            if item:
                lock_assessment(db, item.risk_assessment_id, draft=True, actor_id=actor_id)
    if assessment_id:
        lock_assessment(db, assessment_id, draft=True, actor_id=actor_id)


def risk_snapshot(db: Session, assessment_id: UUID) -> list[dict]:
    return [
        snapshot_model(item)
        for item in db.scalars(
            select(RiskItem)
            .where(RiskItem.risk_assessment_id == assessment_id)
            .order_by(RiskItem.id)
        )
    ]


def assessment_snapshot(db: Session, assessment: RiskAssessment) -> dict:
    from app.models.evidence_item import EvidenceItem
    from app.models.requirement_mapping import RequirementMapping

    risks = risk_snapshot(db, assessment.id)
    ids = [UUID(risk["id"]) for risk in risks]
    mappings = (
        [
            snapshot_model(item)
            for item in db.scalars(
                select(RequirementMapping)
                .where(RequirementMapping.risk_item_id.in_(ids))
                .order_by(RequirementMapping.id)
            )
        ]
        if ids
        else []
    )
    evidence = []
    mapping_ids = [UUID(mapping["id"]) for mapping in mappings]
    for item in db.scalars(
        select(EvidenceItem)
        .where(
            (EvidenceItem.risk_assessment_id == assessment.id)
            | EvidenceItem.requirement_mapping_id.in_(mapping_ids)
        )
        .order_by(EvidenceItem.id)
    ):
        row = snapshot_model(item)
        row.pop("file_path", None)
        evidence.append(row)
    return {
        "assessment_id": str(assessment.id),
        "product_id": str(assessment.product_id),
        "product_release_id": str(assessment.product_release_id)
        if assessment.product_release_id
        else None,
        "title": assessment.title,
        "system_version": assessment.system_version,
        "methodology": assessment.methodology,
        "workflow_json": assessment.workflow_json,
        "summary": assessment.summary,
        "risk_items": risks,
        "requirement_mappings": mappings,
        "evidence": evidence,
        "architecture_analysis": analyze_architecture(
            SystemComposition.model_validate(assessment.composition_json)
        )
        if assessment.composition_json
        else None,
        "catalog_version": CATALOG_VERSION,
        "candidate_scenarios": candidates(
            SystemComposition.model_validate(assessment.composition_json),
            assessment.composition_sources_json,
        )
        if assessment.composition_json
        else [],
        "composition": assessment.composition_json,
        "sources": assessment.composition_sources_json,
    }


class SystemRiskService:
    def __init__(self, db: Session):
        self.db = db

    def _revision(
        self, revision_id: UUID, product_id: UUID, *, verify_integrity: bool = True
    ) -> dict:
        revision = self.db.get(ArtifactRevision, revision_id)
        if revision is None:
            raise ValidationException(f"Document revision {revision_id} does not exist.")
        link = self.db.scalar(
            select(ArtifactProductLink).where(
                ArtifactProductLink.artifact_id == revision.artifact_id,
                ArtifactProductLink.product_id == product_id,
            )
        )
        if link is None:
            raise ValidationException(
                "Verification/source documents must be linked to the relevant product."
            )
        row = snapshot_model(revision)
        if revision.source_type == "upload" and verify_integrity:
            from app.services.artifact_service import ArtifactService

            try:
                row["integrity_status"] = (
                    "verified"
                    if revision.storage_path
                    and revision.sha256
                    and ArtifactService._hash_file(Path(revision.storage_path)) == revision.sha256
                    else "failed"
                )
            except OSError:
                row["integrity_status"] = "missing"
        row.pop("storage_path", None)
        row.pop("last_verified_at", None)
        row.pop("updated_at", None)
        return row

    def context(
        self,
        assessment: RiskAssessment,
        composition: SystemComposition,
        *,
        strict_scope: bool = True,
        verify_integrity: bool = True,
    ) -> dict:
        release = (
            self.db.get(ProductRelease, assessment.product_release_id)
            if assessment.product_release_id
            else None
        )
        if release is None or release.product_id != assessment.product_id:
            raise ValidationException(
                "System assessments require a release belonging to the assessment product."
            )
        product = self.db.get(Product, assessment.product_id)
        links = list(
            self.db.scalars(
                select(ProductComponentLink)
                .where(ProductComponentLink.product_release_id == release.id)
                .order_by(ProductComponentLink.id)
            )
        )
        suppliers = {
            link.component_id: self.db.get(ThirdPartyComponent, link.component_id) for link in links
        }
        sources = {
            "release": {
                key: str(getattr(release, key, None))
                for key in ("id", "hardware_version", "software_version", "user_version")
            },
            "product": {
                key: getattr(product, key, None)
                for key in ("intended_use", "description", "system_profile_json")
            },
            "inventory": [
                {
                    "link": snapshot_model(link),
                    "component": snapshot_model(suppliers[link.component_id]),
                }
                for link in links
            ],
            "claims": {},
            "verification": {},
        }
        for component in composition.components:
            if component.assessment_source_id:
                source = self.db.get(RiskAssessment, component.assessment_source_id)
                if source is None or source.id == assessment.id:
                    raise ValidationException(
                        f"{component.key}: select a different existing component assessment."
                    )
                if (
                    component.component_release_id
                    and source.product_release_id != component.component_release_id
                ):
                    raise ValidationException(
                        f"{component.key}: component assessment must match the selected component release."
                    )
                source_risks = risk_snapshot(self.db, source.id)
                sources.setdefault("component_assessments", {})[component.key] = {
                    "assessment_id": str(source.id),
                    "title": source.title,
                    "product_id": str(source.product_id),
                    "product_release_id": str(source.product_release_id)
                    if source.product_release_id
                    else None,
                    "status": str(source.status),
                    "system_version": source.system_version,
                    "risk_items": [
                        {
                            key: row.get(key)
                            for key in (
                                "id",
                                "title",
                                "threat_scenario",
                                "mitigation_plan",
                                "updated_at",
                            )
                        }
                        for row in source_risks
                    ],
                }
            if component.profile_snapshot:
                from app.services.component_profile_service import (
                    ComponentProfileService,
                    profile_snapshot,
                )

                supplied = component.profile_snapshot.model_dump(mode="json")
                actual = profile_snapshot(
                    ComponentProfileService(self.db).get(component.profile_snapshot.profile_id)
                )
                if supplied != actual:
                    raise ValidationException(
                        f"{component.key}: profile snapshot differs from its pinned revision. Select the profile again or create a new revision."
                    )
                sources.setdefault("component_profiles", {})[component.key] = actual
            if component.supplier_component_id and component.supplier_component_id not in suppliers:
                raise ValidationException(
                    f"{component.key}: supplier component must be linked to this release."
                )
            if component.component_release_id:
                source_release = self.db.get(ProductRelease, component.component_release_id)
                if source_release is None or source_release.id == release.id:
                    raise ValidationException(
                        f"{component.key}: choose a different existing component release."
                    )
                # Frozen approved sources can only refer to already reviewed baselines.
                sources.setdefault("component_releases", {})[component.key] = {
                    key: str(getattr(source_release, key, None))
                    for key in (
                        "id",
                        "product_id",
                        "hardware_version",
                        "software_version",
                        "user_version",
                    )
                }
        release_ids = {release.id} | {
            component.component_release_id
            for component in composition.components
            if component.component_release_id
        }
        sources["vulnerabilities"] = [
            {
                key: value
                for key, value in snapshot_model(record).items()
                if key
                in {
                    "id",
                    "product_release_id",
                    "title",
                    "status",
                    "vex_status",
                    "is_exploitable",
                    "exploitability_rationale",
                    "updated_at",
                }
            }
            for record in self.db.scalars(
                select(VulnerabilityReport)
                .where(VulnerabilityReport.product_release_id.in_(release_ids))
                .order_by(VulnerabilityReport.id)
            )
        ]
        sboms = list(
            self.db.scalars(
                select(SbomRecord)
                .where(SbomRecord.product_release_id.in_(release_ids))
                .order_by(SbomRecord.id)
            )
        )
        sources["sboms"] = [
            {
                key: value
                for key, value in snapshot_model(record).items()
                if key
                in {
                    "id",
                    "product_release_id",
                    "format",
                    "spec_version",
                    "components_json",
                    "generated_at",
                }
            }
            for record in sboms
        ]
        sources["findings"] = [
            {
                key: value
                for key, value in snapshot_model(record).items()
                if key
                in {
                    "id",
                    "vuln_id",
                    "component_name",
                    "component_version",
                    "component_id",
                    "severity",
                    "cvss_score",
                    "linked_report_id",
                    "updated_at",
                }
            }
            for record in self.db.scalars(
                select(SbomVulnerabilityFinding)
                .where(SbomVulnerabilityFinding.sbom_record_id.in_([record.id for record in sboms]))
                .order_by(SbomVulnerabilityFinding.id)
            )
        ]
        sources["support_periods"] = [
            snapshot_model(record)
            for record in self.db.scalars(
                select(SupportPeriodRecord)
                .where(
                    SupportPeriodRecord.product_id == assessment.product_id,
                    (SupportPeriodRecord.product_release_id == release.id)
                    | SupportPeriodRecord.product_release_id.is_(None),
                )
                .order_by(SupportPeriodRecord.id)
            )
        ]
        managed = [
            component for component in composition.components if component.component_release_id
        ]
        if managed:
            baselines = {}
            for baseline in self.db.scalars(
                select(RiskAssessment)
                .where(RiskAssessment.composition_json.is_not(None))
                .order_by(RiskAssessment.system_version.desc())
            ):
                baselines.setdefault(str(baseline.product_release_id), baseline.composition_json)
            graph = {
                release_id: [
                    c["component_release_id"]
                    for c in model.get("components", [])
                    if c.get("component_release_id")
                ]
                for release_id, model in baselines.items()
            }
            graph[str(release.id)] = [str(c.component_release_id) for c in managed]
            visited = set()

            def visit(node, path):
                if node in path:
                    raise ValidationException(
                        "Managed component releases must not form a containment cycle."
                    )
                if len(path) > 100:
                    raise ValidationException(
                        "Component containment exceeds the supported nesting depth."
                    )
                if node in visited:
                    return
                for child in graph.get(node, []):
                    visit(child, path | {node})
                visited.add(node)

            visit(str(release.id), set())
        component_map = {component.key: component for component in composition.components}
        for claim in composition.claims:
            component = component_map[claim.component_key]
            if claim.source_assessment_id:
                source = self.db.get(RiskAssessment, claim.source_assessment_id)
                if (
                    source is None
                    or source.id == assessment.id
                    or source.status != RiskAssessmentStatus.approved
                ):
                    raise ValidationException(
                        f"{claim.key}: source assessment must be an approved component assessment."
                    )
                if (
                    not component.component_release_id
                    or source.product_release_id != component.component_release_id
                ):
                    raise ValidationException(
                        f"{claim.key}: source assessment must cover the selected component release."
                    )
                source_snapshot = source.approval_snapshot_json or assessment_snapshot(
                    self.db, source
                )
                sources["claims"][claim.key] = {
                    key: source_snapshot.get(key)
                    for key in (
                        "assessment_id",
                        "product_id",
                        "product_release_id",
                        "title",
                        "system_version",
                        "methodology",
                        "workflow_json",
                        "summary",
                        "risk_items",
                        "requirement_mappings",
                        "evidence",
                    )
                }
                sources["claims"][claim.key]["approval_digest"] = digest(source_snapshot)
            else:
                source_product = assessment.product_id
                if component.component_release_id:
                    source_product = self.db.get(
                        ProductRelease, component.component_release_id
                    ).product_id
                sources["claims"][claim.key] = self._revision(
                    claim.source_revision_id, source_product, verify_integrity=verify_integrity
                )
            for revision_id in claim.verification_revision_ids:
                sources["verification"][str(revision_id)] = self._revision(
                    revision_id, assessment.product_id, verify_integrity=verify_integrity
                )
        for conduit in composition.conduits:
            for revision_id in conduit.verification_revision_ids:
                sources["verification"][str(revision_id)] = self._revision(
                    revision_id, assessment.product_id, verify_integrity=verify_integrity
                )
        for risk in risk_snapshot(self.db, assessment.id):
            review_data = risk.get("system_review")
            if review_data:
                review = SystemRiskReview.model_validate(review_data)
                if strict_scope and (
                    not set(review.instance_keys).issubset(component_map)
                    or not set(review.interface_keys).issubset(
                        {i.key for i in composition.interfaces}
                    )
                ):
                    raise ValidationException(
                        f"Risk {risk['title']}: scope references an unknown component or interface."
                    )
                for revision_id in review.verification_revision_ids:
                    sources["verification"][str(revision_id)] = self._revision(
                        revision_id, assessment.product_id, verify_integrity=verify_integrity
                    )
        return sources

    def get(self, assessment_id: UUID) -> dict:
        assessment = RiskAssessmentRepository(self.db).get_or_404(assessment_id)
        composition = (
            SystemComposition.model_validate(assessment.composition_json)
            if assessment.composition_json
            else None
        )
        rows = candidates(composition, assessment.composition_sources_json) if composition else []
        blockers = []
        stale = False
        current_sources = None
        if composition:
            risks = {item["id"]: item for item in risk_snapshot(self.db, assessment.id)}
            blockers = coverage_blockers(composition, risks, assessment.composition_sources_json)
            try:
                current_sources = self.context(assessment, composition)
                stale = digest(current_sources) != digest(assessment.composition_sources_json)
            except ValidationException as exc:
                stale = True
                blockers.append(str(exc))
            for revision in (current_sources or {}).get("verification", {}).values():
                if not revision.get("sha256") or revision.get("integrity_status") in {
                    "failed",
                    "missing",
                    "external",
                }:
                    blockers.append(
                        "Verification requires retained uploaded document revisions with valid integrity, not external links."
                    )
            for claim in composition.claims:
                source = (current_sources or {}).get("claims", {}).get(claim.key, {})
                if (
                    claim.disposition == "verified"
                    and claim.source_revision_id
                    and (
                        not source.get("sha256")
                        or source.get("integrity_status") in {"failed", "missing", "external"}
                    )
                ):
                    blockers.append(
                        f"Claim {claim.key}: retain a hashed source document before claiming verification."
                    )
            for vulnerability in (current_sources or {}).get("vulnerabilities", []):
                if (
                    vulnerability["product_release_id"] == str(assessment.product_release_id)
                    and vulnerability.get("is_exploitable")
                    and vulnerability.get("vex_status") not in {"fixed", "not_affected"}
                ):
                    blockers.append(
                        f"Known exploitable vulnerability requires remediation: {vulnerability['title']}"
                    )
            if (
                assessment.approval_snapshot_json
                and assessment.approval_snapshot_json.get("catalog_version") != CATALOG_VERSION
            ):
                blockers.append(
                    "The integration catalogue changed. Review a successor assessment before a new release decision."
                )
            if stale:
                blockers.append(
                    "Source context changed or is unavailable. Review changes and save a current draft baseline."
                )
        return {
            "analysis": analyze_architecture(composition) if composition else None,
            "composition": assessment.composition_json,
            "digest": digest(assessment.composition_json) if composition else None,
            "catalog_version": CATALOG_VERSION,
            "candidates": rows,
            "blockers": blockers,
            "sources_stale": stale,
            "source_digest": digest(current_sources) if current_sources else None,
            "changed_sources": [
                key.replace("_", " ")
                for key in sorted(
                    set(current_sources or {}) | set(assessment.composition_sources_json or {})
                )
                if digest((current_sources or {}).get(key))
                != digest((assessment.composition_sources_json or {}).get(key))
            ],
            "source_summary": [
                {
                    "claim_key": key,
                    "title": source.get("title")
                    or source.get("original_filename")
                    or "Source document",
                    "assessment_id": source.get("assessment_id"),
                    "revision_id": source.get("id"),
                    "sha256": source.get("sha256"),
                    "risk_count": len(source.get("risk_items", [])),
                }
                for key, source in (assessment.composition_sources_json or {})
                .get("claims", {})
                .items()
            ],
            "sources": assessment.composition_sources_json,
            "approved_snapshot": assessment.approval_snapshot_json,
        }

    def save(self, assessment_id: UUID, payload: CompositionSave, actor_id: UUID) -> dict:
        assessment = lock_assessment(self.db, assessment_id, draft=True, actor_id=actor_id)
        old_digest = digest(assessment.composition_json) if assessment.composition_json else None
        if payload.expected_digest != old_digest:
            raise ConflictException("The system baseline changed. Reload before saving.")
        composition = payload.composition
        instance_keys = {node.key for node in composition.components}
        interface_keys = {edge.key for edge in composition.interfaces}
        reconciled = []
        for item in self.db.scalars(
            select(RiskItem).where(RiskItem.risk_assessment_id == assessment.id)
        ):
            if item.system_review:
                before = item.system_review
                removed_nodes = sorted(set(before.get("instance_keys", [])) - instance_keys)
                removed_edges = sorted(set(before.get("interface_keys", [])) - interface_keys)
                if removed_nodes or removed_edges:
                    item.system_review = {
                        **before,
                        "instance_keys": [
                            key for key in before.get("instance_keys", []) if key in instance_keys
                        ],
                        "interface_keys": [
                            key for key in before.get("interface_keys", []) if key in interface_keys
                        ],
                        "controls_verified": False,
                    }
                    item.residual_risk_level = None
                    item.status = RiskItemStatus.in_progress
                    reconciled.append(
                        {
                            "risk_item_id": str(item.id),
                            "removed_instances": removed_nodes,
                            "removed_interfaces": removed_edges,
                        }
                    )
        context = self.context(assessment, composition)
        allowed = {row["key"] for row in candidates(composition, context)}
        risks = {
            str(item.id)
            for item in self.db.scalars(
                select(RiskItem).where(RiskItem.risk_assessment_id == assessment_id)
            )
        }
        composition.coverage = [review for review in composition.coverage if review.key in allowed]
        for review in composition.coverage:
            if any(str(item_id) not in risks for item_id in review.risk_item_ids):
                raise ValidationException(
                    "Coverage must reference current candidates and risks in this assessment."
                )
        previous = assessment.composition_json
        if previous:
            architecture_changed = semantic_model(
                SystemComposition.model_validate(previous)
            ) != semantic_model(composition)
            baseline_keys = (
                "release",
                "product",
                "inventory",
                "component_releases",
                "component_profiles",
                "component_assessments",
                "vulnerabilities",
                "sboms",
                "findings",
                "support_periods",
            )
            previous_context = assessment.composition_sources_json or {}
            context_changed = any(
                digest(previous_context.get(key)) != digest(context.get(key))
                for key in baseline_keys
            )
            if architecture_changed or context_changed:
                for risk in self.db.scalars(
                    select(RiskItem).where(RiskItem.risk_assessment_id == assessment.id)
                ):
                    if risk.system_review:
                        risk.system_review = {**risk.system_review, "controls_verified": False}
                        risk.residual_risk_level = None
                        risk.status = RiskItemStatus.in_progress
                composition.coverage = []
                composition.inventory_reviewed = False
                composition.interfaces_reviewed = False
                composition.residual_conclusion = ""
            old_claims = {claim["key"]: claim for claim in previous.get("claims", [])}
            old_sources = (assessment.composition_sources_json or {}).get("claims", {})
            for claim in composition.claims:
                old_claim = old_claims.get(claim.key)
                content_fields = (
                    "component_key",
                    "claim",
                    "source_assessment_id",
                    "source_revision_id",
                    "source_locator",
                    "assumptions",
                )
                if old_claim and (
                    architecture_changed
                    or context_changed
                    or any(
                        old_claim.get(key) != claim.model_dump(mode="json")[key]
                        for key in content_fields
                    )
                    or digest(old_sources.get(claim.key))
                    != digest(context["claims"].get(claim.key))
                ):
                    claim.disposition = "pending"
                    claim.assumption_status = "unknown"
        assessment.composition_json = composition.model_dump(mode="json")
        assessment.composition_sources_json = context
        create_audit_event(
            self.db,
            actor_user_id=actor_id,
            action_type="risk_assessment.system_saved",
            entity_type="risk_assessment",
            entity_id=assessment.id,
            status="success",
            details_json={
                "scope_reconciliations": reconciled,
                "before_digest": old_digest,
                "after_digest": digest(assessment.composition_json),
                "source_digest": digest(context),
            },
        )
        self.db.commit()
        return self.get(assessment_id)

    def validate_approval(self, assessment: RiskAssessment):
        if assessment.composition_json:
            self.db.scalar(
                select(Product)
                .where(Product.id == assessment.product_id)
                .with_for_update()
                .execution_options(populate_existing=True)
            )
            self.db.scalar(
                select(ProductRelease)
                .where(ProductRelease.id == assessment.product_release_id)
                .with_for_update()
                .execution_options(populate_existing=True)
            )
            list(
                self.db.scalars(
                    select(ProductComponentLink)
                    .where(ProductComponentLink.product_release_id == assessment.product_release_id)
                    .with_for_update()
                    .execution_options(populate_existing=True)
                )
            )
            source_context = assessment.composition_sources_json or {}
            for item in source_context.get("inventory", []):
                self.db.scalar(
                    select(ThirdPartyComponent)
                    .where(ThirdPartyComponent.id == UUID(item["component"]["id"]))
                    .with_for_update()
                    .execution_options(populate_existing=True)
                )
            retained_revisions = dict(source_context.get("verification", {}))
            retained_revisions.update(
                {
                    record["id"]: record
                    for record in source_context.get("claims", {}).values()
                    if record.get("artifact_id")
                }
            )
            for revision in sorted(retained_revisions.values(), key=lambda row: row["id"]):
                self.db.scalar(
                    select(ArtifactRevision)
                    .where(ArtifactRevision.id == UUID(revision["id"]))
                    .with_for_update()
                    .execution_options(populate_existing=True)
                )
            for model, records in (
                (ProductRelease, source_context.get("component_releases", {}).values()),
                (SbomRecord, source_context.get("sboms", [])),
                (SbomVulnerabilityFinding, source_context.get("findings", [])),
                (VulnerabilityReport, source_context.get("vulnerabilities", [])),
                (SupportPeriodRecord, source_context.get("support_periods", [])),
            ):
                for record in sorted(records, key=lambda row: row["id"]):
                    self.db.scalar(
                        select(model)
                        .where(model.id == UUID(record["id"]))
                        .with_for_update()
                        .execution_options(populate_existing=True)
                    )
            review = self.get(assessment.id)
            if review["blockers"]:
                raise ConflictException(
                    "System assessment is incomplete: " + "; ".join(review["blockers"][:8])
                )

    def select_for_release(self, assessment_id: UUID, actor_id: UUID):
        assessment = RiskAssessmentRepository(self.db).get_or_404(assessment_id)
        if not assessment.product_release_id or assessment.status != RiskAssessmentStatus.approved:
            raise ConflictException("Select an approved assessment linked to this release.")
        # Lock the release even before a gate exists to serialize selection and gate creation.
        self.db.scalar(
            select(ProductRelease)
            .where(ProductRelease.id == assessment.product_release_id)
            .with_for_update()
        )
        from app.services.release_gate_service import ReleaseGateService

        service = ReleaseGateService(self.db)
        gate = self.db.scalar(
            select(ReleaseGate)
            .where(ReleaseGate.product_release_id == assessment.product_release_id)
            .with_for_update()
        )
        if gate is None:
            gate = service._create_gate(self.db.get(ProductRelease, assessment.product_release_id))
        assessment = lock_assessment(self.db, assessment_id)
        if gate.status == "approved":
            raise ConflictException(
                "The approved gate is frozen. Its assessment cannot be changed."
            )
        self.validate_approval(assessment)
        gate.risk_assessment_id = assessment.id
        create_audit_event(
            self.db,
            actor_user_id=actor_id,
            action_type="risk_assessment.selected_for_release",
            entity_type="risk_assessment",
            entity_id=assessment.id,
            status="success",
            details_json={"product_release_id": str(assessment.product_release_id)},
        )
        self.db.commit()
        return {"assessment_id": assessment.id, "product_release_id": assessment.product_release_id}
