
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class ActionType(StrEnum):

    BROADCAST_ADDITIONAL_SUPPLIER = (
        "BROADCAST_ADDITIONAL_SUPPLIER"
    )

    SEND_SUPPLIER_REMINDER = (
        "SEND_SUPPLIER_REMINDER"
    )

    SEND_MSP_RECRUITER_REMINDER = (
        "SEND_MSP_RECRUITER_REMINDER"
    )

    SEND_HIRING_MANAGER_REMINDER = (
        "SEND_HIRING_MANAGER_REMINDER"
    )

    REASSIGN_MSP_RECRUITER = (
        "REASSIGN_MSP_RECRUITER"
    )

    RETRY_BROADCAST_DELIVERY = (
        "RETRY_BROADCAST_DELIVERY"
    )

    ESCALATE_TO_MSP_MANAGER = (
        "ESCALATE_TO_MSP_MANAGER"
    )

    MANUAL_INVESTIGATION = (
        "MANUAL_INVESTIGATION"
    )


AUTOMATED_ACTIONS = frozenset({
    ActionType.BROADCAST_ADDITIONAL_SUPPLIER,
    ActionType.SEND_SUPPLIER_REMINDER,
    ActionType.SEND_MSP_RECRUITER_REMINDER,
    ActionType.SEND_HIRING_MANAGER_REMINDER,
})


class CorrectiveAction(BaseModel):

    model_config = ConfigDict(extra="forbid")

    action_type: ActionType

    title: str = Field(
        min_length=1,
        max_length=200,
    )

    justification: str = Field(
        min_length=1,
        max_length=2000,
    )

    priority: Literal[
        "LOW",
        "MEDIUM",
        "HIGH",
        "CRITICAL",
    ]

    target_supplier_id: int | None = Field(
        default=None,
        gt=0,
    )

    target_user_id: int | None = Field(
        default=None,
        gt=0,
    )

    bottleneck_keys: list[str] = Field(
        min_length=1,
    )

    source_chunk_ids: list[int] = Field(
        min_length=1,
    )

    expected_outcome: str = Field(
        min_length=1,
        max_length=1000,
    )

    risks: list[str]


class RecommendationAnalysis(BaseModel):

    model_config = ConfigDict(extra="forbid")

    requisition_code: str

    executive_summary: str = Field(
        min_length=1,
    )

    recommendations: list[CorrectiveAction] = Field(
        max_length=5,
    )

    information_gaps: list[str]
