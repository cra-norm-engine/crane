# CRANE — CRA Norm Engine
# Copyright (C) 2026 Ali Mohammad Hosseini
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# This file is part of CRANE, free software under the GNU Affero General Public
# License v3.0 or later. See <https://www.gnu.org/licenses/>.

from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, APIRouter, Depends, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.exceptions import ConflictException, NotFoundException
from app.core.permissions import Permission, require_permissions
from app.models.user import User
from app.schemas.risk_assessment import (
    RiskAssessmentApproveRequest,
    RiskAssessmentCreate,
    RiskAssessmentDetailRead,
    RiskAssessmentDuplicateVersionRequest,
    RiskAssessmentRead,
    RiskAssessmentRejectRequest,
    RiskAssessmentUpdate,
)
from app.services.risk_assessment_service import RiskAssessmentService
from app.schemas.system_risk import ArchitecturePreview, CompositionSave
from app.services.system_risk_service import SystemRiskService

router = APIRouter()


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get("", response_model=list[RiskAssessmentRead])
def list_risk_assessments(
    product_id: UUID | None = Query(default=None),
    product_release_id: UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[RiskAssessmentRead]:
    require_permissions(current_user, {Permission.risk_assessment_read})

    service = RiskAssessmentService(db)
    try:
        return service.list(product_id=product_id, product_release_id=product_release_id)
    except ConflictException as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/{assessment_id}", response_model=RiskAssessmentDetailRead)
def get_risk_assessment(
    assessment_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RiskAssessmentDetailRead:
    require_permissions(current_user, {Permission.risk_assessment_read})

    service = RiskAssessmentService(db)
    try:
        return service.get(assessment_id)
    except NotFoundException as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("", response_model=RiskAssessmentRead, status_code=status.HTTP_201_CREATED)
def create_risk_assessment(
    payload: RiskAssessmentCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RiskAssessmentRead:
    require_permissions(current_user, {Permission.risk_assessment_write})

    service = RiskAssessmentService(db)
    try:
        return service.create(
            payload,
            actor_user_id=current_user.id,
            ip_address=_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
    except NotFoundException as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ConflictException as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.patch("/{assessment_id}", response_model=RiskAssessmentRead)
def update_risk_assessment(
    assessment_id: UUID,
    payload: RiskAssessmentUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RiskAssessmentRead:
    require_permissions(current_user, {Permission.risk_assessment_write})

    service = RiskAssessmentService(db)
    try:
        return service.update(
            assessment_id,
            payload,
            actor_user_id=current_user.id,
            ip_address=_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
    except NotFoundException as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ConflictException as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/{assessment_id}/approve", response_model=RiskAssessmentRead)
def approve_risk_assessment(
    assessment_id: UUID,
    payload: RiskAssessmentApproveRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RiskAssessmentRead:
    require_permissions(current_user, {Permission.risk_assessment_write})

    service = RiskAssessmentService(db)
    try:
        return service.approve(
            assessment_id,
            payload,
            actor_user_id=current_user.id,
            ip_address=_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
    except NotFoundException as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/{assessment_id}/submit", response_model=RiskAssessmentRead)
def submit_risk_assessment_for_review(
    assessment_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RiskAssessmentRead:
    """
    Transition a risk assessment from draft → in_review.

    The calling user must have risk_assessment_write permission.
    Returns 409 if the assessment is not currently in draft status.
    """
    require_permissions(current_user, {Permission.risk_assessment_write})

    service = RiskAssessmentService(db)
    try:
        return service.submit_for_review(
            assessment_id,
            actor_user_id=current_user.id,
            ip_address=_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
    except NotFoundException as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ConflictException as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/{assessment_id}/reject", response_model=RiskAssessmentRead)
def reject_risk_assessment(
    assessment_id: UUID,
    payload: RiskAssessmentRejectRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RiskAssessmentRead:
    """
    Transition a risk assessment from in_review → draft with a rejection reason.

    The calling user must have risk_assessment_write permission.
    Returns 409 if the assessment is not currently in in_review status.
    """
    require_permissions(current_user, {Permission.risk_assessment_write})

    service = RiskAssessmentService(db)
    try:
        return service.reject_assessment(
            assessment_id,
            payload.rejection_reason,
            actor_user_id=current_user.id,
            ip_address=_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
    except NotFoundException as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ConflictException as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post(
    "/{assessment_id}/duplicate-version",
    response_model=RiskAssessmentRead,
    status_code=status.HTTP_201_CREATED,
)
def duplicate_risk_assessment_version(
    assessment_id: UUID,
    payload: RiskAssessmentDuplicateVersionRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RiskAssessmentRead:
    require_permissions(current_user, {Permission.risk_assessment_write})

    service = RiskAssessmentService(db)
    try:
        return service.duplicate_version(
            assessment_id,
            payload,
            actor_user_id=current_user.id,
            ip_address=_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
    except NotFoundException as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ConflictException as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.delete("/{assessment_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def delete_risk_assessment(
    assessment_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    require_permissions(current_user, {Permission.risk_assessment_write})

    service = RiskAssessmentService(db)
    try:
        service.delete(
            assessment_id,
            actor_user_id=current_user.id,
            ip_address=_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
    except NotFoundException as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{assessment_id}/system")
def get_system_assessment(assessment_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    require_permissions(current_user, {Permission.risk_assessment_read})
    return SystemRiskService(db).get(assessment_id)


@router.put("/{assessment_id}/system")
def save_system_assessment(assessment_id: UUID, payload: CompositionSave, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    require_permissions(current_user, {Permission.risk_assessment_write})
    return SystemRiskService(db).save(assessment_id, payload, current_user.id)


@router.post("/{assessment_id}/select-for-release")
def select_release_assessment(assessment_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    require_permissions(current_user, {Permission.risk_assessment_read, Permission.release_write})
    return SystemRiskService(db).select_for_release(assessment_id, current_user.id)


@router.get("/{assessment_id}/system/export")
def export_system_assessment(assessment_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    require_permissions(current_user, {Permission.risk_assessment_read})
    review = SystemRiskService(db).get(assessment_id)
    return {"review": review, "assessment": RiskAssessmentService(db).get(assessment_id)}


@router.get("/{assessment_id}/system/options")
def system_assessment_options(assessment_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    require_permissions(current_user, {Permission.risk_assessment_read})
    from sqlalchemy import select
    from app.models.artifact import Artifact, ArtifactRevision, ArtifactProductLink
    from app.models.product import Product, ProductRelease
    from app.models.risk_assessment import RiskAssessment
    from app.models.supplier_assessment import ProductComponentLink, ThirdPartyComponent
    assessment = RiskAssessmentService(db).get(assessment_id)
    releases = db.execute(select(ProductRelease, Product.name).join(Product, ProductRelease.product_id == Product.id).order_by(Product.name, ProductRelease.system_version.desc())).all()
    sources = db.scalars(select(RiskAssessment).where(RiskAssessment.status == "approved").order_by(RiskAssessment.created_at.desc())).all()
    documents = db.execute(select(ArtifactRevision, Artifact.title, ArtifactProductLink.product_id).join(Artifact, ArtifactRevision.artifact_id == Artifact.id).join(ArtifactProductLink, ArtifactProductLink.artifact_id == Artifact.id).order_by(Artifact.title, ArtifactRevision.revision_number.desc())).all()
    supplier_components = db.scalars(select(ThirdPartyComponent).join(ProductComponentLink, ProductComponentLink.component_id == ThirdPartyComponent.id).where(ProductComponentLink.product_release_id == assessment.product_release_id)).all()
    return {"releases": [{"id": r.id, "product_id": r.product_id, "label": f"{name} — {r.user_version or r.system_version}"} for r, name in releases],
            "assessments": [{"id": r.id, "release_id": r.product_release_id, "label": f"{r.title} (v{r.system_version})"} for r in sources],
            "documents": [{"id": r.id, "product_id": product_id, "label": f"{title} — revision {r.revision_number}" + (" (external link)" if not r.sha256 else "")} for r, title, product_id in documents],
            "supplier_components": [{"id": c.id, "label": f"{c.name} {c.version or ''}"} for c in supplier_components]}


@router.post("/{assessment_id}/system/analyze")
def analyze_system_model(assessment_id: UUID, payload: ArchitecturePreview, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    require_permissions(current_user, {Permission.risk_assessment_read})
    from app.repositories.risk_assessment_repository import RiskAssessmentRepository
    from app.services.system_architecture_analysis import analyze_architecture
    from app.services.system_risk_rules import candidates, coverage_blockers
    from app.services.system_risk_service import risk_snapshot
    assessment = RiskAssessmentRepository(db).get_or_404(assessment_id)
    sources = SystemRiskService(db).context(assessment, payload.composition, strict_scope=False, verify_integrity=False)
    analysis = analyze_architecture(payload.composition, mode=payload.mode, disabled_interface_keys=payload.disabled_interface_keys)
    analysis["limits"].append("This read-only preview uses stored evidence metadata; approval separately rechecks retained file integrity.")
    from app.services.component_risk_analysis import component_risk_suggestions
    analysis["component_risks"] = component_risk_suggestions(payload.composition, sources, mode=payload.mode, disabled=payload.disabled_interface_keys)
    analysis["component_assessments"] = [{"instance_key": key, "assessment_id": value["assessment_id"], "title": value["title"], "status": value["status"], "risk_count": len(value["risk_items"])} for key, value in sources.get("component_assessments", {}).items()]
    analysis["candidates"] = candidates(payload.composition, sources)
    risks = {risk["id"]: risk for risk in risk_snapshot(db, assessment_id)}
    from app.services.system_architecture_analysis import semantic_model
    from app.schemas.system_risk import SystemComposition
    changed = bool(assessment.composition_json and semantic_model(SystemComposition.model_validate(assessment.composition_json)) != semantic_model(payload.composition))
    from app.services.system_risk_rules import digest
    source_changed = digest(sources) != digest(assessment.composition_sources_json) if assessment.composition_json else False
    changed = changed or source_changed
    analysis["sources_changed"] = source_changed
    analysis["baseline_changed"] = changed
    if changed:
        payload.composition.coverage = []
        payload.composition.inventory_reviewed = False
        payload.composition.interfaces_reviewed = False
        for risk in risks.values():
            if risk.get("system_review"):
                risk["system_review"]["controls_verified"] = False

    analysis["coverage"] = {"candidates": len(analysis["candidates"]), "reviewed": sum(review.key in {candidate["key"] for candidate in analysis["candidates"]} and review.disposition != "pending" and bool(review.rationale.strip()) for review in payload.composition.coverage), "blockers": coverage_blockers(payload.composition, risks, sources), "risk_items": len(risks)}
    return analysis
