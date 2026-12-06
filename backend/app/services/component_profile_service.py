"""Workspace profile revisions and the vendor-neutral industrial catalogue."""

from copy import deepcopy
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import create_audit_event
from app.core.exceptions import ConflictException, NotFoundException, ValidationException
from app.models.component_profile import ComponentProfile
from app.models.product import Product, ProductRelease
from app.models.risk_assessment import RiskAssessment
from app.models.risk_item import RiskItem
from app.schemas.component_profile import (
    ComponentDefaults,
    ComponentProfileDefinition,
    ComponentProfileSnapshot,
    ComponentProfileWrite,
)
from app.services.industrial_component_catalog import builtin_profiles


def _read(row: ComponentProfile) -> dict:
    return {
        "id": str(row.id),
        "family_id": str(row.family_id),
        "revision": row.revision,
        "name": row.name,
        "category": row.category,
        "description": row.description,
        "definition": row.definition_json,
        "status": row.status,
        "source": "workspace",
        "source_assessment_id": str(row.source_assessment_id) if row.source_assessment_id else None,
        "created_by_user_id": str(row.created_by_user_id),
        "created_at": row.created_at.isoformat(),
    }


def profile_snapshot(profile: dict) -> dict:
    return ComponentProfileSnapshot.model_validate(
        {
            "profile_id": profile["id"],
            **{
                field: profile[field]
                for field in (
                    "family_id",
                    "revision",
                    "name",
                    "category",
                    "description",
                    "definition",
                )
            },
        }
    ).model_dump(mode="json")


class ComponentProfileService:
    def __init__(self, db: Session):
        self.db = db

    def _with_assessments(self, profiles):
        ids = {UUID(p["source_assessment_id"]) for p in profiles if p.get("source_assessment_id")}
        assessments = (
            {
                str(a.id): a
                for a in self.db.scalars(select(RiskAssessment).where(RiskAssessment.id.in_(ids)))
            }
            if ids
            else {}
        )
        for profile in profiles:
            source = assessments.get(profile.get("source_assessment_id"))
            profile["assessment"] = (
                {
                    "id": str(source.id),
                    "title": source.title,
                    "status": str(source.status),
                    "release_id": str(source.product_release_id)
                    if source.product_release_id
                    else None,
                }
                if source
                else None
            )
        return profiles

    def assessment_template(self, assessment_id: UUID):
        source = self.db.get(RiskAssessment, assessment_id)
        if source is None:
            raise NotFoundException("Component assessment not found")
        product = self.db.get(Product, source.product_id)
        risks = list(
            self.db.scalars(
                select(RiskItem)
                .where(RiskItem.risk_assessment_id == source.id)
                .order_by(RiskItem.id)
            )
        )
        definition = ComponentProfileDefinition(
            properties=ComponentDefaults(name=product.name, kind="other"),
            scenarios=[
                {
                    "key": f"risk_{risk.id.hex}",
                    "title": risk.title,
                    "threat_scenario": risk.threat_scenario,
                    "mitigation_guidance": risk.mitigation_plan,
                }
                for risk in risks[:40]
            ],
            assumptions=[
                "Confirm the exact version, configuration, interfaces and operating conditions for each system instance."
            ],
            evidence_expectations=[
                "Component assessment applicability and integration test results"
            ],
            reference_component_release_id=source.product_release_id,
        )
        return {
            "name": product.name,
            "category": "My components",
            "description": f"Reusable component model linked to {source.title}. Source risks are analyzed for each instance and its integration; approvals are not transferred.",
            "source_assessment_id": str(source.id),
            "definition": definition.model_dump(mode="json"),
            "source": {
                "title": source.title,
                "status": str(source.status),
                "risk_count": len(risks),
                "preview_count": min(len(risks), 40),
            },
        }

    def usage(self, profile_id):
        profile = self.get(profile_id)
        rows = self.db.scalars(
            select(RiskAssessment).where(
                RiskAssessment.composition_json.contains(
                    {"components": [{"profile_snapshot": {"family_id": profile["family_id"]}}]}
                )
            )
        )
        return [
            {
                "assessment_id": str(row.id),
                "title": row.title,
                "status": str(row.status),
                "instance_keys": [
                    node["key"]
                    for node in row.composition_json.get("components", [])
                    if (node.get("profile_snapshot") or {}).get("family_id") == profile["family_id"]
                ],
            }
            for row in rows
            if any(
                (node.get("profile_snapshot") or {}).get("family_id") == profile["family_id"]
                for node in row.composition_json.get("components", [])
            )
        ]

    def list(self, *, query="", category=None, source=None, include_archived=False):
        # DISTINCT ON keeps one current revision per family without an N+1 lookup.
        rows = list(
            self.db.scalars(
                select(ComponentProfile)
                .distinct(ComponentProfile.family_id)
                .order_by(ComponentProfile.family_id, ComponentProfile.revision.desc())
            )
        )
        profiles = [deepcopy(profile) for profile in builtin_profiles()] + [
            _read(row) for row in rows
        ]
        if not include_archived:
            profiles = [profile for profile in profiles if profile["status"] == "active"]
        categories = sorted({profile["category"] for profile in profiles})
        tokens = query.casefold().split()
        selected = []
        for profile in profiles:
            text = " ".join(
                [
                    profile["name"],
                    profile["description"],
                    profile["category"],
                    *profile["definition"]["tags"],
                ]
            ).casefold()
            if (
                (not category or profile["category"] == category)
                and (not source or profile["source"] == source)
                and all(token in text for token in tokens)
            ):
                selected.append(profile)
        selected.sort(key=lambda profile: (profile["category"], profile["name"].casefold()))
        return {
            "profiles": self._with_assessments(selected),
            "categories": categories,
            "builtin_count": len(builtin_profiles()),
            "workspace_count": len(rows),
        }

    def get(self, profile_id: str):
        if profile_id.startswith("builtin:"):
            profile = next(
                (profile for profile in builtin_profiles() if profile["id"] == profile_id), None
            )
            if profile is None:
                raise NotFoundException("Industrial profile not found")
            return deepcopy(profile)
        try:
            profile_uuid = UUID(profile_id)
        except ValueError as exc:
            raise NotFoundException("Component profile not found") from exc
        row = self.db.get(ComponentProfile, profile_uuid)
        if row is None:
            raise NotFoundException("Component profile not found")
        return self._with_assessments([_read(row)])[0]

    def _validate_references(self, payload):
        if (
            payload.source_assessment_id
            and self.db.get(RiskAssessment, payload.source_assessment_id) is None
        ):
            raise ValidationException("Source assessment does not exist")
        release_id = payload.definition.reference_component_release_id
        if release_id and self.db.get(ProductRelease, release_id) is None:
            raise ValidationException("Referenced component release does not exist")

    def create(
        self, payload: ComponentProfileWrite, actor_id: UUID, *, previous_id: str | None = None
    ):
        self._validate_references(payload)
        family_id, revision = uuid4(), 1
        if previous_id:
            previous = self.get(previous_id)
            if previous["source"] == "builtin":
                raise ConflictException(
                    "Create a workspace copy to customize an industrial profile"
                )
            latest = self.db.scalar(
                select(ComponentProfile)
                .where(ComponentProfile.family_id == UUID(previous["family_id"]))
                .order_by(ComponentProfile.revision.desc())
                .limit(1)
                .with_for_update()
            )
            if str(latest.id) != previous_id:
                raise ConflictException(
                    "This profile has a newer revision. Reload it before revising."
                )
            if latest.status != "active":
                raise ConflictException("Restore the archived profile before revising it")
            family_id, revision = latest.family_id, latest.revision + 1
        row = ComponentProfile(
            family_id=family_id,
            revision=revision,
            name=payload.name,
            category=payload.category,
            description=payload.description,
            definition_json=payload.definition.model_dump(mode="json"),
            source_assessment_id=payload.source_assessment_id,
            created_by_user_id=actor_id,
            status="active",
        )
        self.db.add(row)
        try:
            self.db.flush()
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictException(
                "The profile changed concurrently. Reload the library and retry."
            ) from exc
        create_audit_event(
            self.db,
            actor_user_id=actor_id,
            action_type="component_profile.revised" if previous_id else "component_profile.created",
            entity_type="component_profile",
            entity_id=row.id,
            status="success",
            details_json={
                "family_id": str(family_id),
                "revision": revision,
                "previous_revision_id": previous_id,
                "definition": row.definition_json,
                "name": row.name,
            },
        )
        self.db.commit()
        return {**self._with_assessments([_read(row)])[0], "snapshot": profile_snapshot(_read(row))}

    def set_archived(self, profile_id: str, archived: bool, actor_id: UUID):
        profile = self.get(profile_id)
        if profile["source"] != "workspace":
            raise ConflictException("Industrial catalogue entries cannot be archived")
        row = self.db.scalar(
            select(ComponentProfile)
            .where(ComponentProfile.family_id == UUID(profile["family_id"]))
            .order_by(ComponentProfile.revision.desc())
            .limit(1)
            .with_for_update()
        )
        if str(row.id) != profile_id:
            raise ConflictException("Archive or restore the current profile revision")
        row.status = "archived" if archived else "active"
        create_audit_event(
            self.db,
            actor_user_id=actor_id,
            action_type="component_profile.archived" if archived else "component_profile.restored",
            entity_type="component_profile",
            entity_id=row.id,
            status="success",
            details_json={"family_id": str(row.family_id), "revision": row.revision},
        )
        self.db.commit()
        return _read(row)
