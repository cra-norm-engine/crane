"""Portable component defaults and unverified assessment guidance."""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ProfileInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ComponentDefaults(ProfileInput):
    name: str = Field(min_length=1, max_length=255)
    kind: Literal[
        "plc",
        "sensor",
        "drive",
        "computer",
        "software",
        "network",
        "safety",
        "external",
        "other",
        "datastore",
        "actuator",
        "service",
        "identity",
        "operator",
        "power",
    ]
    version: str = Field(default="Unknown", min_length=1, max_length=255)
    configuration: str = Field(default="Unknown", min_length=1, max_length=4000)
    criticality: Literal["unknown", "low", "medium", "high", "critical"] = "unknown"
    internet_exposed: Literal["yes", "no", "unknown"] = "unknown"
    safety_related: Literal["yes", "no", "unknown"] = "unknown"
    identity_domain: str = Field(default="", max_length=255)
    update_domain: str = Field(default="", max_length=255)
    owner: str = Field(default="", max_length=255)
    security_notes: str = Field(default="", max_length=4000)
    data_classes: list[
        Literal["public", "internal", "confidential", "restricted", "personal", "control"]
    ] = Field(default_factory=list, max_length=6)


class ProfileInterface(ProfileInput):
    key: str = Field(min_length=1, max_length=80, pattern=r"^[a-zA-Z0-9_-]+$")
    name: str = Field(min_length=1, max_length=255)
    kind: Literal["data", "control", "management", "update", "dependency"] = "data"
    direction: Literal["in", "out", "bidirectional"] = "bidirectional"
    protocol: str = Field(default="Unknown", min_length=1, max_length=255)
    purpose: str = Field(min_length=1, max_length=2000)
    protection_requirements: str = Field(default="", max_length=4000)


class ProfileScenario(ProfileInput):
    key: str = Field(min_length=1, max_length=80, pattern=r"^[a-zA-Z0-9_-]+$")
    title: str = Field(min_length=1, max_length=255)
    threat_scenario: str = Field(min_length=1, max_length=4000)
    mitigation_guidance: str = Field(min_length=1, max_length=4000)


class ComponentProfileDefinition(ProfileInput):
    properties: ComponentDefaults
    tags: list[str] = Field(default_factory=list, max_length=30)
    assumptions: list[str] = Field(default_factory=list, max_length=30)
    scenarios: list[ProfileScenario] = Field(default_factory=list, max_length=40)
    interfaces: list[ProfileInterface] = Field(default_factory=list, max_length=30)
    evidence_expectations: list[str] = Field(default_factory=list, max_length=30)
    reference_component_release_id: UUID | None = None

    @classmethod
    def _unique(cls, items):
        return len({item.key for item in items}) == len(items)

    @model_validator(mode="after")
    def validate_content(self):
        if not self._unique(self.scenarios) or not self._unique(self.interfaces):
            raise ValueError("Scenario and interface keys must be unique within the profile")
        for values in (self.tags, self.assumptions, self.evidence_expectations):
            if any(not value or len(value) > 2000 for value in values):
                raise ValueError("Profile guidance entries must contain 1–2000 characters")
        return self


class ComponentProfileSnapshot(ProfileInput):
    profile_id: str = Field(min_length=1, max_length=120)
    family_id: str = Field(min_length=1, max_length=120)
    revision: int = Field(ge=1)
    name: str = Field(min_length=1, max_length=255)
    category: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=4000)
    definition: ComponentProfileDefinition


class ComponentProfileWrite(ProfileInput):
    name: str = Field(min_length=1, max_length=255)
    category: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=4000)
    definition: ComponentProfileDefinition
    source_assessment_id: UUID | None = None
