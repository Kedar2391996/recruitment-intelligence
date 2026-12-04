
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field

from app.database.connection import SessionLocal

from app.repositories.workforce_repository import (
    WorkforceRepository,
)
from app.repositories.intelligence_repository import (
    IntelligenceRepository,
)

from app.schemas.recruitment import RequisitionRequest

from app.services.intelligence_service import (
    RequisitionNotFoundError,
)


class ClientRequest(BaseModel):
    client_id: int = Field(gt=0)


class RecruiterRequest(ClientRequest):
    recruiter_id: int = Field(gt=0)


def get_recruiter_workload(
    client_id: int,
    recruiter_id: int,
) -> dict:
    """Retrieve an eligible MSP recruiter's current
    workload for the specified client.
    """

    request = RecruiterRequest(
        client_id=client_id,
        recruiter_id=recruiter_id,
    )

    with SessionLocal() as session:

        repository = WorkforceRepository(session)

        eligible = repository.get_users_by_role(
            request.client_id,
            "MSP_RECRUITER",
        )

        if not any(
            user["user_id"] == request.recruiter_id
            for user in eligible
        ):
            raise ValueError(
                "Recruiter is not eligible for this client."
            )

        return repository.get_recruiter_workload(
            request.client_id,
            request.recruiter_id,
        )


def get_eligible_recruiters(
    client_id: int,
) -> dict:
    """Identify active MSP recruiters assigned to
    the client and retrieve their client-level workloads.
    """

    request = ClientRequest(client_id=client_id)

    with SessionLocal() as session:

        repository = WorkforceRepository(session)

        users = repository.get_users_by_role(
            request.client_id,
            "MSP_RECRUITER",
        )

        results = []

        for user in users:

            workload = repository.get_recruiter_workload(
                request.client_id,
                user["user_id"],
            )

            results.append({
                **user,
                "workload": workload,
            })

        return {
            "client_id": request.client_id,
            "eligible_recruiter_count": len(results),
            "eligible_recruiters": results,
        }


def get_authorized_approvers(
    client_id: int,
) -> dict:
    """Identify active MSP Operations Managers
    assigned to the specified client.
    """

    request = ClientRequest(client_id=client_id)

    with SessionLocal() as session:

        repository = WorkforceRepository(session)

        approvers = repository.get_users_by_role(
            request.client_id,
            "MSP_MANAGER",
        )

        return {
            "client_id": request.client_id,
            "authorized_approver_count": len(approvers),
            "authorized_approvers": approvers,
        }


def get_interview_history(
    client_id: int,
    requisition_code: str,
) -> dict:
    """Retrieve interview scheduling history,
    status changes and reasons for rescheduling.
    """

    request = RequisitionRequest(
        client_id=client_id,
        requisition_code=requisition_code,
    )

    with SessionLocal() as session:

        intelligence = IntelligenceRepository(session)

        req = intelligence.get_requisition(
            request.client_id,
            request.requisition_code,
        )

        if req is None:
            raise RequisitionNotFoundError(
                "Requisition not found for this client."
            )

        repository = WorkforceRepository(session)

        interviews = repository.get_interview_history(
            request.client_id,
            req.requisition_id,
        )

        return jsonable_encoder({
            "client_id": request.client_id,
            "requisition_code":
                request.requisition_code,
            "interview_count": len(interviews),
            "interviews": interviews,
        })
