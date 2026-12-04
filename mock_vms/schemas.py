
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


class WriteRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    idempotency_key: UUID

    client_id: int = Field(gt=0)

    requisition_id: int = Field(gt=0)

    approved_by: int = Field(gt=0)


class BroadcastRequest(WriteRequest):

    supplier_id: int = Field(gt=0)

    broadcast_reason: str = Field(
        min_length=1,
        max_length=2000
    )

    @field_validator("broadcast_reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:

        value = value.strip()

        if not value:
            raise ValueError(
                "Broadcast reason cannot be blank."
            )

        return value


class BroadcastResponse(BaseModel):

    success: bool = True

    idempotency_key: UUID

    client_id: int

    requisition_id: int

    supplier_id: int

    broadcast_id: int

    broadcast_supplier_id: int

    broadcast_round: int

    broadcast_status: Literal["BROADCASTED"]

    broadcast_at: datetime

    idempotent_replay: bool = False

    data_source: str = "MOCK_VMS"


NotificationType = Literal[
    "SUPPLIER_REMINDER",
    "MSP_RECRUITER_REMINDER",
    "HIRING_MANAGER_REMINDER",
]


class NotificationRequest(WriteRequest):

    notification_type: NotificationType

    recipient_supplier_id: int | None = Field(
        default=None,
        gt=0
    )

    recipient_user_id: int | None = Field(
        default=None,
        gt=0
    )

    subject: str = Field(
        min_length=1,
        max_length=250
    )

    message: str = Field(
        min_length=1,
        max_length=5000
    )

    @field_validator("subject", "message")
    @classmethod
    def validate_content(cls, value: str) -> str:

        value = value.strip()

        if not value:
            raise ValueError(
                "Notification content cannot be blank."
            )

        return value

    @model_validator(mode="after")
    def validate_recipient(self):

        if self.notification_type == "SUPPLIER_REMINDER":

            if (
                self.recipient_supplier_id is None
                or self.recipient_user_id is not None
            ):
                raise ValueError(
                    "Supplier reminders require only "
                    "a supplier recipient."
                )

        else:

            if (
                self.recipient_user_id is None
                or self.recipient_supplier_id is not None
            ):
                raise ValueError(
                    "User reminders require only "
                    "a user recipient."
                )

        return self


class NotificationResponse(BaseModel):

    success: bool = True

    idempotency_key: UUID

    notification_id: int

    client_id: int

    requisition_id: int

    notification_type: NotificationType

    recipient_supplier_id: int | None = None

    recipient_user_id: int | None = None

    notification_channel: Literal["MOCK"] = "MOCK"

    delivery_status: Literal["DELIVERED"]

    delivered_at: datetime

    idempotent_replay: bool = False

    data_source: str = "MOCK_VMS"
