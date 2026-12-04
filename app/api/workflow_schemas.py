
from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


# --------------------------------------------------
# Workflow start request
# --------------------------------------------------

class WorkflowStartRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
    )

    requisition_code: str = Field(
        min_length=1,
        max_length=50,
    )

    @field_validator("requisition_code")
    @classmethod
    def normalize_requisition_code(
        cls,
        value: str,
    ) -> str:

        normalized = value.strip().upper()

        if not normalized:

            raise ValueError(
                "Requisition code cannot be blank."
            )

        return normalized


# --------------------------------------------------
# Human approval interrupt
# --------------------------------------------------

class WorkflowInterruptResponse(BaseModel):

    interrupt_id: str | None = None

    value: dict[str, Any]


# --------------------------------------------------
# Complete workflow response
# --------------------------------------------------

class WorkflowResponse(BaseModel):

    workflow_id: UUID

    workflow_status: str

    current_stage: str

    state: dict[str, Any]

    next_nodes: list[str] = Field(
        default_factory=list,
    )

    is_interrupted: bool = False

    interrupts: list[
        WorkflowInterruptResponse
    ] = Field(
        default_factory=list,
    )

    checkpoint_id: str | None = None

    checkpoint_created_at: datetime | None = None


# --------------------------------------------------
# Workflow history
# --------------------------------------------------

class WorkflowHistoryItem(BaseModel):

    checkpoint_id: str | None = None

    created_at: datetime | None = None

    workflow_status: str | None = None

    current_stage: str | None = None

    next_nodes: list[str] = Field(
        default_factory=list,
    )

    metadata: dict[str, Any] = Field(
        default_factory=dict,
    )


class WorkflowHistoryResponse(BaseModel):

    workflow_id: UUID

    client_id: int = Field(gt=0)

    checkpoint_count: int = Field(ge=0)

    checkpoints: list[WorkflowHistoryItem]


# --------------------------------------------------
# Workflow summary for dashboard
# --------------------------------------------------

class WorkflowSummary(BaseModel):

    workflow_id: UUID

    client_id: int = Field(gt=0)

    requisition_code: str

    trigger_type: Literal[
        "MANUAL",
        "SCHEDULED",
        "EVENT_DRIVEN",
    ]

    workflow_status: str

    current_stage: str

    approval_status: str

    bottleneck_count: int = Field(
        default=0,
        ge=0,
    )

    recommendation_count: int = Field(
        default=0,
        ge=0,
    )

    started_at: datetime | None = None

    completed_at: datetime | None = None

    checkpoint_id: str | None = None

    checkpoint_created_at: datetime | None = None

    is_interrupted: bool = False


# --------------------------------------------------
# Client workflow listing
# --------------------------------------------------

class WorkflowListResponse(BaseModel):

    client_id: int = Field(gt=0)

    workflow_count: int = Field(ge=0)

    workflows: list[WorkflowSummary]


# --------------------------------------------------
# Corrective action execution response
# --------------------------------------------------

class WorkflowExecutionsResponse(BaseModel):

    workflow_id: UUID

    client_id: int = Field(gt=0)

    workflow_status: str

    approval_status: str

    execution_result: dict[str, Any] | None = None
