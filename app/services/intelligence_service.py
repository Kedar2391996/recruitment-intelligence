
from dataclasses import asdict
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.repositories.intelligence_repository import (
    IntelligenceRepository,
)
from app.repositories.recruitment_repository import (
    RecruitmentRepository,
)
from app.repositories.sla_repository import SLARepository

from app.services.bottleneck_service import (
    BottleneckService,
)

from app.schemas.recruitment import (
    PositionSummary,
    RequisitionDetails,
    EligibleSupplier,
    EligibleSuppliersResponse,
    CandidatePipelineResponse,
    BottleneckDetails,
    RequisitionBottlenecksResponse,
)


class RequisitionNotFoundError(Exception):
    pass


class IntelligenceService:

    def __init__(self, session: Session):
        self.repository = IntelligenceRepository(session)

        self.bottleneck_service = BottleneckService(
            RecruitmentRepository(session),
            SLARepository(session),
        )

    def _get_requisition(
        self,
        client_id: int,
        requisition_code: str,
    ):
        requisition = self.repository.get_requisition(
            client_id,
            requisition_code,
        )

        if requisition is None:
            raise RequisitionNotFoundError(
                f"Requisition {requisition_code} "
                f"not found for client {client_id}."
            )

        return requisition

    def get_requisition_details(
        self,
        client_id: int,
        requisition_code: str,
    ) -> RequisitionDetails:

        req = self._get_requisition(
            client_id,
            requisition_code,
        )

        specialization = (
            self.repository.get_specialization(
                req.specialization_id
            )
        )

        if specialization is None:
            raise ValueError(
                "Requisition specialization not found."
            )

        positions = self.repository.get_position_summary(
            req.requisition_id
        )

        return RequisitionDetails(
            requisition_id=req.requisition_id,
            requisition_code=req.requisition_code,
            client_id=req.client_id,

            job_title=req.job_title,
            job_description=req.job_description,
            required_skills=req.required_skills,
            preferred_skills=req.preferred_skills,
            required_qualification=req.required_qualification,

            specialization_id=req.specialization_id,
            specialization_name=(
                specialization.specialization_name
            ),

            min_experience_years=req.min_experience_years,
            max_experience_years=req.max_experience_years,

            priority=req.priority,
            requisition_status=req.requisition_status,
            number_of_positions=req.number_of_positions,

            work_city=req.work_city,
            work_state=req.work_state,
            work_mode=req.work_mode,

            start_date=req.start_date,
            end_date=req.end_date,

            hiring_manager_id=req.hiring_manager_id,
            msp_recruiter_id=req.msp_recruiter_id,

            released_at=req.released_at,
            assigned_at=req.assigned_at,

            positions=PositionSummary(
                total=sum(positions.values()),
                open=positions.get("OPEN", 0),
                filled=positions.get("FILLED", 0),
                cancelled=positions.get("CANCELLED", 0),
            ),
        )

    def get_eligible_suppliers(
        self,
        client_id: int,
        requisition_code: str,
    ) -> EligibleSuppliersResponse:

        req = self._get_requisition(
            client_id,
            requisition_code,
        )

        positions = self.repository.get_position_summary(
            req.requisition_id
        )

        suppliers = []

        if req.requisition_status != "OPEN":
            message = (
                "Requisition is not open for distribution."
            )

        elif positions.get("OPEN", 0) == 0:
            message = "No open positions available."

        else:
            rows = self.repository.get_eligible_suppliers(req)

            suppliers = [
                EligibleSupplier(**row)
                for row in rows
            ]

            message = (
                "Additional eligible suppliers identified."
                if suppliers
                else "No additional eligible suppliers available."
            )

        return EligibleSuppliersResponse(
            client_id=client_id,
            requisition_code=requisition_code,
            eligible_supplier_count=len(suppliers),
            eligible_suppliers=suppliers,
            message=message,
        )

    def get_candidate_pipeline(
        self,
        client_id: int,
        requisition_code: str,
    ) -> CandidatePipelineResponse:

        req = self._get_requisition(
            client_id,
            requisition_code,
        )

        counts = self.repository.get_candidate_pipeline(
            req.requisition_id
        )

        return CandidatePipelineResponse(
            client_id=client_id,
            requisition_code=requisition_code,

            total_bids=sum(counts.values()),

            pending_msp_screening=counts.get(
                "SUBMITTED", 0
            ),

            pending_hm_review=counts.get(
                "HM_REVIEW_PENDING", 0
            ),

            pending_interview=counts.get(
                "INTERVIEW_PENDING", 0
            ),

            interview_in_progress=counts.get(
                "INTERVIEW_IN_PROGRESS", 0
            ),

            selected=counts.get("SELECTED", 0),

            rejected=(
                counts.get("MSP_REJECTED", 0)
                + counts.get("HM_REJECTED", 0)
                + counts.get("NOT_SELECTED", 0)
            ),

            withdrawn=counts.get("WITHDRAWN", 0),
            cancelled=counts.get("CANCELLED", 0),

            status_breakdown=counts,
        )

    def get_requisition_bottlenecks(
        self,
        client_id: int,
        requisition_code: str,
    ) -> RequisitionBottlenecksResponse:

        req = self._get_requisition(
            client_id,
            requisition_code,
        )

        as_of = datetime.now(
            ZoneInfo("Asia/Kolkata")
        )

        detected = self.bottleneck_service.detect(
            client_id=client_id,
            as_of=as_of,
        )

        bottlenecks = [
            BottleneckDetails(**asdict(item))
            for item in detected
            if item.requisition_id == req.requisition_id
        ]

        return RequisitionBottlenecksResponse(
            client_id=client_id,
            requisition_code=requisition_code,
            evaluated_at=as_of,
            bottleneck_count=len(bottlenecks),
            bottlenecks=bottlenecks,
        )
