"""Industrial and workspace component profile library."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.permissions import Permission, require_permissions
from app.models.user import User
from app.schemas.component_profile import ComponentProfileWrite
from app.services.component_profile_service import ComponentProfileService, profile_snapshot

router = APIRouter()


@router.get("")
def list_profiles(
    *,
    query: str = Query(default="", max_length=255),
    category: str | None = None,
    source: str | None = None,
    include_archived: bool = False,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
):
    require_permissions(user, {Permission.risk_assessment_read})
    return ComponentProfileService(db).list(
        query=query, category=category, source=source, include_archived=include_archived
    )


@router.get("/from-assessment/{assessment_id}")
def component_from_assessment(
    assessment_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
):
    require_permissions(user, {Permission.risk_assessment_read})
    return ComponentProfileService(db).assessment_template(assessment_id)


@router.get("/{profile_id}/usage")
def profile_usage(
    profile_id: str,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
):
    require_permissions(user, {Permission.risk_assessment_read})
    return ComponentProfileService(db).usage(profile_id)


@router.get("/{profile_id}")
def get_profile(
    profile_id: str,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
):
    require_permissions(user, {Permission.risk_assessment_read})
    profile = ComponentProfileService(db).get(profile_id)
    return {**profile, "snapshot": profile_snapshot(profile)}


@router.post("")
def create_profile(
    payload: ComponentProfileWrite,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
):
    require_permissions(user, {Permission.risk_assessment_write})
    return ComponentProfileService(db).create(payload, user.id)


@router.post("/{profile_id}/revise")
def revise_profile(
    profile_id: str,
    payload: ComponentProfileWrite,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
):
    require_permissions(user, {Permission.risk_assessment_write})
    return ComponentProfileService(db).create(payload, user.id, previous_id=profile_id)


@router.post("/{profile_id}/archive")
def archive_profile(
    profile_id: str,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
):
    require_permissions(user, {Permission.risk_assessment_write})
    return ComponentProfileService(db).set_archived(profile_id, True, user.id)


@router.post("/{profile_id}/restore")
def restore_profile(
    profile_id: str,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
):
    require_permissions(user, {Permission.risk_assessment_write})
    return ComponentProfileService(db).set_archived(profile_id, False, user.id)
