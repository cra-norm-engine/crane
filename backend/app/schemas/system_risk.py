"""Validated architecture and review inputs for a versioned system assessment."""

from __future__ import annotations

from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.component_profile import ComponentDefaults, ComponentProfileSnapshot

LifecycleMode = Annotated[str, Field(min_length=1, max_length=80)]


class SystemInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ModelPoint(SystemInput):
    x: float = Field(ge=-100000, le=100000, allow_inf_nan=False)
    y: float = Field(ge=-100000, le=100000, allow_inf_nan=False)


class ModelRegion(SystemInput):
    key: str = Field(min_length=1, max_length=80, pattern=r"^[a-zA-Z0-9_-]+$")
    name: str = Field(min_length=1, max_length=255)
    description: str = Field(default="", max_length=4000)
    x: float = Field(default=0, ge=-100000, le=100000, allow_inf_nan=False)
    y: float = Field(default=0, ge=-100000, le=100000, allow_inf_nan=False)
    width: float = Field(default=500, ge=240, le=20000, allow_inf_nan=False)
    height: float = Field(default=340, ge=160, le=20000, allow_inf_nan=False)
    color: str = Field(default="#3b82f6", pattern=r"^#[0-9a-fA-F]{6}$")


class SecurityZone(ModelRegion):
    target_security_level: Literal["unknown", "SL0", "SL1", "SL2", "SL3", "SL4"] = "unknown"
    trust_level: Literal["unknown", "untrusted", "restricted", "trusted"] = "unknown"


class TrustBoundary(ModelRegion):
    zone_keys: list[str] = Field(default_factory=list, max_length=100)
    component_keys: list[str] = Field(default_factory=list, max_length=200)


class SecurityConduit(SystemInput):
    key: str = Field(min_length=1, max_length=80, pattern=r"^[a-zA-Z0-9_-]+$")
    name: str = Field(min_length=1, max_length=255)
    source_zone: str
    target_zone: str
    description: str = Field(default="", max_length=4000)
    permitted_traffic: str = Field(default="", max_length=4000)
    enforcement_keys: list[str] = Field(default_factory=list, max_length=200)
    verification_revision_ids: list[UUID] = Field(default_factory=list, max_length=30)


class ComponentInstance(ComponentDefaults):
    assessment_source_id: UUID | None = None
    key: str = Field(min_length=1, max_length=80, pattern=r"^[a-zA-Z0-9_-]+$")
    zone: str = Field(min_length=1, max_length=100)
    position: ModelPoint | None = None
    host_key: str | None = None
    supplier_component_id: UUID | None = None
    component_release_id: UUID | None = None
    profile_snapshot: ComponentProfileSnapshot | None = None


class SystemInterface(SystemInput):
    key: str = Field(min_length=1, max_length=80, pattern=r"^[a-zA-Z0-9_-]+$")
    source: str
    target: str
    protocol: str = Field(min_length=1, max_length=255)
    purpose: str = Field(min_length=1, max_length=2000)
    kind: Literal["data", "control", "management", "update", "dependency"] = "data"
    authenticated: Literal["yes", "no", "unknown"] = "unknown"
    encrypted: Literal["yes", "no", "unknown"] = "unknown"
    integrity_protected: Literal["yes", "no", "unknown"] = "unknown"
    authorized: Literal["yes", "no", "unknown"] = "unknown"
    bidirectional: bool = False
    conduit_key: str | None = None
    security_notes: str = Field(default="", max_length=4000)
    profile_template_ref: str = Field(default="", max_length=255)
    data_classification: Literal["unknown", "public", "internal", "confidential", "restricted"] = (
        "unknown"
    )
    modes: list[LifecycleMode] = Field(min_length=1, max_length=12)


class ComponentClaim(SystemInput):
    key: str = Field(min_length=1, max_length=80, pattern=r"^[a-zA-Z0-9_-]+$")
    component_key: str
    claim: str = Field(min_length=1, max_length=4000)
    source_assessment_id: UUID | None = None
    source_revision_id: UUID | None = None
    source_locator: str = Field(min_length=1, max_length=1000)
    assumptions: str = Field(min_length=1, max_length=4000)
    assumption_status: Literal["unknown", "satisfied", "contradicted"] = "unknown"
    disposition: Literal["pending", "verified", "adaptation", "excluded", "insufficient"] = (
        "pending"
    )
    rationale: str = Field(default="", max_length=4000)
    verification_revision_ids: list[UUID] = Field(default_factory=list, max_length=30)

    @model_validator(mode="after")
    def one_source(self):
        if bool(self.source_assessment_id) == bool(self.source_revision_id):
            raise ValueError("Choose exactly one source assessment or document revision per claim")
        return self


class CoverageDecision(SystemInput):
    key: str = Field(min_length=1, max_length=255)
    disposition: Literal["pending", "assessed", "excluded"] = "pending"
    rationale: str = Field(default="", max_length=4000)
    risk_item_ids: list[UUID] = Field(default_factory=list, max_length=100)


class SystemComposition(SystemInput):
    schema_version: Literal[1] = 1
    intended_purpose: str = Field(min_length=1, max_length=4000)
    boundary: str = Field(min_length=1, max_length=4000)
    deployment_conditions: str = Field(min_length=1, max_length=4000)
    modes: list[LifecycleMode] = Field(min_length=1, max_length=12)
    components: list[ComponentInstance] = Field(min_length=1, max_length=200)
    interfaces: list[SystemInterface] = Field(default_factory=list, max_length=500)
    zones: list[SecurityZone] = Field(default_factory=list, max_length=100)
    conduits: list[SecurityConduit] = Field(default_factory=list, max_length=300)
    trust_boundaries: list[TrustBoundary] = Field(default_factory=list, max_length=100)
    claims: list[ComponentClaim] = Field(default_factory=list, max_length=500)
    coverage: list[CoverageDecision] = Field(default_factory=list, max_length=25000)
    inventory_reviewed: bool = False
    interfaces_reviewed: bool = False
    residual_conclusion: str = Field(default="", max_length=8000)

    @model_validator(mode="after")
    def validate_graph(self):
        for collection in (
            self.components,
            self.interfaces,
            self.claims,
            self.coverage,
            self.zones,
            self.conduits,
            self.trust_boundaries,
        ):
            keys = [item.key for item in collection]
            if len(keys) != len(set(keys)):
                raise ValueError("Keys must be unique within each collection")
        if any(not mode.strip() for mode in self.modes) or len(self.modes) != len(set(self.modes)):
            raise ValueError("Lifecycle modes must be nonempty and unique")
        components = {component.key: component for component in self.components}
        zones = {zone.key for zone in self.zones}
        conduits = {conduit.key: conduit for conduit in self.conduits}
        for conduit in self.conduits:
            if (
                conduit.source_zone not in zones
                or conduit.target_zone not in zones
                or conduit.source_zone == conduit.target_zone
            ):
                raise ValueError("Conduits must connect two different declared zones")
            if not set(conduit.enforcement_keys).issubset(components):
                raise ValueError("Conduit enforcement must reference existing components")
        for boundary in self.trust_boundaries:
            if not set(boundary.zone_keys).issubset(zones) or not set(
                boundary.component_keys
            ).issubset(components):
                raise ValueError("Trust boundaries must reference declared zones or components")
        for component in self.components:
            if zones and component.zone not in zones:
                raise ValueError("Assign each component to a declared zone")
            visited = {component.key}
            host = component.host_key
            while host:
                if host not in components or host in visited:
                    raise ValueError("Hosting references must exist and must not form a cycle")
                visited.add(host)
                host = components[host].host_key
        for interface in self.interfaces:
            if interface.source not in components or interface.target not in components:
                raise ValueError("Interface endpoints must reference existing instances")
            if interface.conduit_key:
                conduit = conduits.get(interface.conduit_key)
                endpoints = {components[interface.source].zone, components[interface.target].zone}
                if not conduit or endpoints != {conduit.source_zone, conduit.target_zone}:
                    raise ValueError("Interface conduit must match its endpoint zones")
            if not set(interface.modes).issubset(self.modes):
                raise ValueError("Interface modes must belong to the system modes")
            if len(interface.modes) != len(set(interface.modes)):
                raise ValueError("Interface modes must be unique")
        for claim in self.claims:
            if claim.component_key not in components:
                raise ValueError("Claims must reference existing instances")
        return self


class CompositionSave(SystemInput):
    expected_digest: str | None = None
    composition: SystemComposition


class SystemRiskReview(SystemInput):
    instance_keys: list[str] = Field(default_factory=list, max_length=200)
    interface_keys: list[str] = Field(default_factory=list, max_length=500)
    likelihood_reason: str = Field(min_length=1, max_length=4000)
    consequence: str = Field(min_length=1, max_length=4000)
    residual_reason: str = Field(min_length=1, max_length=4000)
    confidence: Literal["low", "medium", "high"] = "low"
    verification_revision_ids: list[UUID] = Field(default_factory=list, max_length=30)
    controls_verified: bool = False


class ArchitecturePreview(SystemInput):
    composition: SystemComposition
    mode: LifecycleMode | None = None
    disabled_interface_keys: list[str] = Field(default_factory=list, max_length=500)

    @model_validator(mode="after")
    def validate_simulation(self):
        if self.mode and self.mode not in self.composition.modes:
            raise ValueError("Simulation mode must belong to the system modes")
        if not set(self.disabled_interface_keys).issubset(
            {edge.key for edge in self.composition.interfaces}
        ):
            raise ValueError("Simulation references an unknown interface")
        return self
