
from datetime import date, datetime

from pydantic import BaseModel, Field


class RequisitionRequest(BaseModel):
    client_id: int = Field(gt=0)

    requisition_code: str = Field(
        min_length=1,
        max_length=50,
    )


class PositionSummary(BaseModel):
    total: int = 0
    open: int = 0
    filled: int = 0
    cancelled: int = 0


class RequisitionDetails(BaseModel):
    requisition_id: int
    requisition_code: str
    client_id: int

    job_title: str
    job_description: str
    required_skills: str
    preferred_skills: str | None = None
    required_qualification: str | None = None

    specialization_id: int
    specialization_name: str

    min_experience_years: float
    max_experience_years: float | None = None

    priority: str
    requisition_status: str
    number_of_positions: int

    work_city: str | None = None
    work_state: str | None = None
    work_mode: str

    start_date: date
    end_date: date

    hiring_manager_id: int
    msp_recruiter_id: int | None = None

    released_at: datetime | None = None
    assigned_at: datetime | None = None

    positions: PositionSummary


class EligibleSupplier(BaseModel):
    supplier_id: int
    supplier_code: str
    supplier_name: str
    client_supplier_id: int


class EligibleSuppliersResponse(BaseModel):
    client_id: int
    requisition_code: str
    eligible_supplier_count: int
    eligible_suppliers: list[EligibleSupplier]
    message: str


class CandidatePipelineResponse(BaseModel):
    client_id: int
    requisition_code: str
    total_bids: int
    pending_msp_screening: int
    pending_hm_review: int
    pending_interview: int
    interview_in_progress: int
    selected: int
    rejected: int
    withdrawn: int
    cancelled: int
    status_breakdown: dict[str, int]


class BottleneckDetails(BaseModel):
    bottleneck_key: str
    client_id: int
    requisition_id: int
    requisition_code: str

    bottleneck_type: str
    severity: str
    monitoring_type: str
    responsible_party: str

    responsible_user_id: int | None = None
    responsible_supplier_id: int | None = None

    detected_at: datetime
    description: str

    affected_count: int
    breached_count: int
    at_risk_count: int

    max_overdue_minutes: float
    max_utilization_percentage: float

    evidence: list[dict]


class RequisitionBottlenecksResponse(BaseModel):
    client_id: int
    requisition_code: str
    evaluated_at: datetime
    bottleneck_count: int
    bottlenecks: list[BottleneckDetails]
