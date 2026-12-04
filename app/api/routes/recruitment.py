
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.tools.recruitment_tools import (
    get_requisition_details,
    get_candidate_pipeline,
    get_requisition_bottlenecks,
)

from app.tools.supplier_tools import (
    get_eligible_suppliers,
    get_supplier_performance,
)

from app.tools.workforce_tools import (
    get_recruiter_workload,
    get_eligible_recruiters,
    get_authorized_approvers,
    get_interview_history,
)

from app.services.intelligence_service import (
    RequisitionNotFoundError,
)

from app.schemas.recruitment import (
    RequisitionDetails,
    EligibleSuppliersResponse,
    CandidatePipelineResponse,
    RequisitionBottlenecksResponse,
)


router = APIRouter(
    prefix="/api/v1/clients",
    tags=["Recruitment Intelligence"],
)

PositiveID = Annotated[int, Path(gt=0)]

RequisitionCode = Annotated[
    str,
    Path(min_length=1, max_length=50),
]


def execute_tool(tool, *args):

    try:
        return tool(*args)

    except RequisitionNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except ValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail="Data validation failed.",
        ) from exc

    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=503,
            detail="Database operation failed.",
        ) from exc


@router.get(
    "/{client_id}/requisitions/{requisition_code}",
    response_model=RequisitionDetails,
)
def requisition_details(
    client_id: PositiveID,
    requisition_code: RequisitionCode,
):
    return execute_tool(
        get_requisition_details,
        client_id,
        requisition_code,
    )


@router.get(
    "/{client_id}/requisitions/{requisition_code}/suppliers",
    response_model=EligibleSuppliersResponse,
)
def eligible_suppliers(
    client_id: PositiveID,
    requisition_code: RequisitionCode,
):
    return execute_tool(
        get_eligible_suppliers,
        client_id,
        requisition_code,
    )


@router.get(
    "/{client_id}/requisitions/{requisition_code}/pipeline",
    response_model=CandidatePipelineResponse,
)
def candidate_pipeline(
    client_id: PositiveID,
    requisition_code: RequisitionCode,
):
    return execute_tool(
        get_candidate_pipeline,
        client_id,
        requisition_code,
    )


@router.get(
    "/{client_id}/requisitions/{requisition_code}/bottlenecks",
    response_model=RequisitionBottlenecksResponse,
)
def requisition_bottlenecks(
    client_id: PositiveID,
    requisition_code: RequisitionCode,
):
    return execute_tool(
        get_requisition_bottlenecks,
        client_id,
        requisition_code,
    )


@router.get(
    "/{client_id}/requisitions/{requisition_code}/interviews"
)
def interview_history(
    client_id: PositiveID,
    requisition_code: RequisitionCode,
):
    return execute_tool(
        get_interview_history,
        client_id,
        requisition_code,
    )


@router.get("/{client_id}/recruiters")
def eligible_recruiters(client_id: PositiveID):

    return execute_tool(
        get_eligible_recruiters,
        client_id,
    )


@router.get(
    "/{client_id}/recruiters/{recruiter_id}/workload"
)
def recruiter_workload(
    client_id: PositiveID,
    recruiter_id: PositiveID,
):
    try:
        return execute_tool(
            get_recruiter_workload,
            client_id,
            recruiter_id,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail="Eligible recruiter not found.",
        ) from exc


@router.get(
    "/{client_id}/suppliers/{supplier_id}/performance"
)
def supplier_performance(
    client_id: PositiveID,
    supplier_id: PositiveID,
):
    try:
        return execute_tool(
            get_supplier_performance,
            client_id,
            supplier_id,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail="Eligible supplier not found.",
        ) from exc


@router.get("/{client_id}/approvers")
def authorized_approvers(client_id: PositiveID):

    return execute_tool(
        get_authorized_approvers,
        client_id,
    )
