
from app.database.connection import SessionLocal

from app.schemas.recruitment import RequisitionRequest

from app.services.intelligence_service import (
    IntelligenceService,
)


def get_eligible_suppliers(
    client_id: int,
    requisition_code: str,
) -> dict:
    """Identify additional active suppliers associated
    with the client, matching the required specialization,
    and not previously broadcast for the requisition.
    """

    request = RequisitionRequest(
        client_id=client_id,
        requisition_code=requisition_code,
    )

    with SessionLocal() as session:
        service = IntelligenceService(session)

        result = service.get_eligible_suppliers(
            request.client_id,
            request.requisition_code,
        )

        return result.model_dump(mode="json")

from pydantic import BaseModel, Field

from app.repositories.workforce_repository import (
    WorkforceRepository,
)


class SupplierPerformanceRequest(BaseModel):
    client_id: int = Field(gt=0)
    supplier_id: int = Field(gt=0)


def get_supplier_performance(
    client_id: int,
    supplier_id: int,
) -> dict:
    """Retrieve supplier recruitment performance,
    candidate submissions and MSP screening outcomes
    for the specified client.
    """

    request = SupplierPerformanceRequest(
        client_id=client_id,
        supplier_id=supplier_id,
    )

    with SessionLocal() as session:

        repository = WorkforceRepository(session)

        result = repository.get_supplier_performance(
            request.client_id,
            request.supplier_id,
        )

        if result is None:
            raise ValueError(
                "Supplier is not eligible for this client."
            )

        return result
