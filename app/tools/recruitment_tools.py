
from app.database.connection import SessionLocal

from app.schemas.recruitment import RequisitionRequest

from app.services.intelligence_service import (
    IntelligenceService,
)


def get_requisition_details(
    client_id: int,
    requisition_code: str,
) -> dict:
    """Retrieve job requirements, recruitment status,
    assigned users and position counts for a requisition.
    """

    request = RequisitionRequest(
        client_id=client_id,
        requisition_code=requisition_code,
    )

    with SessionLocal() as session:
        service = IntelligenceService(session)

        result = service.get_requisition_details(
            request.client_id,
            request.requisition_code,
        )

        return result.model_dump(mode="json")


def get_candidate_pipeline(
    client_id: int,
    requisition_code: str,
) -> dict:
    """Retrieve candidate counts across recruitment
    stages to investigate pipeline bottlenecks.
    """

    request = RequisitionRequest(
        client_id=client_id,
        requisition_code=requisition_code,
    )

    with SessionLocal() as session:
        service = IntelligenceService(session)

        result = service.get_candidate_pipeline(
            request.client_id,
            request.requisition_code,
        )

        return result.model_dump(mode="json")


def get_requisition_bottlenecks(
    client_id: int,
    requisition_code: str,
) -> dict:
    """Retrieve current recruitment bottlenecks,
    SLA breaches, responsible parties and evidence.
    """

    request = RequisitionRequest(
        client_id=client_id,
        requisition_code=requisition_code,
    )

    with SessionLocal() as session:
        service = IntelligenceService(session)

        result = service.get_requisition_bottlenecks(
            request.client_id,
            request.requisition_code,
        )

        return result.model_dump(mode="json")
