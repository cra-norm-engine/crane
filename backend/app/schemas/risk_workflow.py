"""Retained process records supplement the existing baseline and risk register."""
from datetime import date
import hashlib
import json
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Note = Annotated[str, Field(max_length=8000)]


class WorkflowAsset(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=255)
    objectives: str = Field(min_length=1, max_length=2000)


class RiskWorkflow(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    schema_version: Literal[1] = 1
    foreseeable_use: Note = ""
    users: Note = ""
    functions: Note = ""
    likelihood_scale: Note = ""
    impact_scale: Note = ""
    risk_method: Note = ""
    acceptance_criteria: Note = ""
    aggregate_risk_method: Note = ""
    assets: list[WorkflowAsset] = Field(default_factory=list, max_length=200)
    aggregate_risk_conclusion: Note = ""
    communication_audience: Note = ""
    communication_instructions: Note = ""
    communication_assumptions: Note = ""
    communication_evidence: Note = ""
    review_frequency: Note = ""
    review_rationale: Note = ""
    next_review_on: date | None = None
    review_triggers: Note = ""
    review_record: Note = ""


def workflow_digest(value: dict | RiskWorkflow | None) -> str | None:
    if value is None:
        return None
    record = value if isinstance(value, RiskWorkflow) else RiskWorkflow.model_validate(value)
    return hashlib.sha256(json.dumps(record.model_dump(mode="json"), sort_keys=True, separators=(",", ":")).encode()).hexdigest()
