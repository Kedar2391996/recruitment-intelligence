
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class SupplierAssessment(BaseModel):

    model_config = ConfigDict(extra="forbid")

    supplier_id: int = Field(gt=0)

    assessment: str = Field(min_length=1)

    potential_constraints: list[str]

    strengths: list[str]

    limitations: list[str]

    suitability: Literal[
        "PROMISING",
        "LIMITED",
        "UNKNOWN",
    ]


class SupplierIntelligenceAnalysis(BaseModel):

    model_config = ConfigDict(extra="forbid")

    requisition_code: str

    executive_summary: str = Field(min_length=1)

    supplier_assessments: list[
        SupplierAssessment
    ]

    potential_additional_supplier_ids: list[int]

    information_gaps: list[str]
