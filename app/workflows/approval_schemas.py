
from enum import StrEnum

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


class ApprovalDecision(StrEnum):

    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class RecommendationDecision(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    recommendation_id: str = Field(
        min_length=1,
        max_length=100,
    )

    decision: ApprovalDecision

    comments: str = Field(
        default="",
        max_length=2000,
    )

    @model_validator(mode="after")
    def validate_rejection_comments(self):

        if (
            self.decision == ApprovalDecision.REJECTED
            and not self.comments.strip()
        ):

            raise ValueError(
                "Rejection comments are required."
            )

        return self


class ApprovalSubmission(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    decisions: list[RecommendationDecision] = Field(
        min_length=1,
    )

    @model_validator(mode="after")
    def validate_unique_recommendations(self):

        recommendation_ids = [
            item.recommendation_id
            for item in self.decisions
        ]

        if len(recommendation_ids) != len(
            set(recommendation_ids)
        ):

            raise ValueError(
                "Duplicate recommendation decisions "
                "are not allowed."
            )

        return self
