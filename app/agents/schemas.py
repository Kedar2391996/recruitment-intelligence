
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class AgentBaseModel(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )


class RootCauseFinding(AgentBaseModel):

    bottleneck_keys: list[str] = Field(
        min_length=1
    )

    finding: str = Field(
        min_length=1
    )

    cause_type: Literal[
        "CONFIRMED",
        "SUSPECTED",
        "UNKNOWN",
    ]

    supporting_evidence: list[str] = Field(
        min_length=1
    )

    business_impact: str = Field(
        min_length=1
    )


class InvestigationRequirement(AgentBaseModel):

    investigation_type: Literal[
        "SUPPLIER",
        "RECRUITER",
        "HIRING_MANAGER",
        "INTERVIEW",
        "POLICY",
    ]

    reason: str = Field(
        min_length=1
    )


class RootCauseAnalysis(AgentBaseModel):

    requisition_code: str

    executive_summary: str = Field(
        min_length=1
    )

    findings: list[RootCauseFinding] = Field(
        min_length=1
    )

    investigations: list[
        InvestigationRequirement
    ]

    information_gaps: list[str]
