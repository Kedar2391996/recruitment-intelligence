
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class PolicyFinding(BaseModel):

    model_config = ConfigDict(extra="forbid")

    policy_statement: str = Field(min_length=1)

    applicability: Literal[
        "APPLICABLE",
        "CONDITIONAL",
        "NOT_APPLICABLE",
        "UNCERTAIN",
    ]

    business_implication: str = Field(min_length=1)

    source_chunk_ids: list[int] = Field(
        min_length=1
    )


class PolicyIntelligenceAnalysis(BaseModel):

    model_config = ConfigDict(extra="forbid")

    requisition_code: str

    executive_summary: str = Field(min_length=1)

    policy_findings: list[PolicyFinding] = Field(
        min_length=1
    )

    approval_requirements: list[str]

    restrictions: list[str]

    information_gaps: list[str]
