from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.recruitment import (
    RequisitionDetails,
    BottleneckDetails,
)


class ClientRequisitionsResponse(BaseModel):

    client_id: int = Field(gt=0)

    requisition_count: int = Field(ge=0)

    open_requisition_count: int = Field(ge=0)

    on_hold_requisition_count: int = Field(ge=0)

    open_position_count: int = Field(ge=0)

    status_breakdown: dict[str, int]

    requisitions: list[RequisitionDetails]


class ClientBottlenecksResponse(BaseModel):

    client_id: int = Field(gt=0)

    evaluated_at: datetime

    bottleneck_count: int = Field(ge=0)

    affected_requisition_count: int = Field(ge=0)

    critical_count: int = Field(ge=0)

    high_count: int = Field(ge=0)

    medium_count: int = Field(ge=0)

    low_count: int = Field(ge=0)

    reactive_count: int = Field(ge=0)

    proactive_count: int = Field(ge=0)

    breached_activity_count: int = Field(ge=0)

    at_risk_activity_count: int = Field(ge=0)

    bottlenecks: list[BottleneckDetails]