from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Path,
)

from sqlalchemy.exc import SQLAlchemyError

from app.api.dependencies import (
    ClientAccess,
    require_client_access,
)

from app.database.connection import SessionLocal

from app.services.client_monitoring_service import (
    ClientMonitoringService,
)

from app.api.monitoring_schemas import (
    ClientRequisitionsResponse,
    ClientBottlenecksResponse,
)


router = APIRouter(

    prefix="/api/v1/clients",

    tags=["Recruitment Monitoring"],
)


PositiveID = Annotated[
    int,
    Path(gt=0),
]


AuthorizedAccess = Annotated[
    ClientAccess,
    Depends(require_client_access),
]


def execute_monitoring_operation(
    operation_name: str,
    client_id: int,
):

    try:

        with SessionLocal() as session:

            service = ClientMonitoringService(
                session
            )

            operation = getattr(
                service,
                operation_name,
            )

            return operation(client_id)

    except SQLAlchemyError as exc:

        raise HTTPException(

            status_code=503,

            detail=(
                "Recruitment monitoring database "
                "is temporarily unavailable."
            ),

        ) from exc

    except ValueError as exc:

        raise HTTPException(

            status_code=500,

            detail=(
                "Recruitment monitoring could not "
                "evaluate the current data."
            ),

        ) from exc


@router.get(

    "/{client_id}/requisitions",

    response_model=ClientRequisitionsResponse,
)
def list_client_requisitions(

    client_id: PositiveID,

    access: AuthorizedAccess,
):

    return execute_monitoring_operation(

        "list_requisitions",

        access.client_id,
    )


@router.get(

    "/{client_id}/bottlenecks",

    response_model=ClientBottlenecksResponse,
)
def client_bottlenecks(

    client_id: PositiveID,

    access: AuthorizedAccess,
):

    return execute_monitoring_operation(

        "get_client_bottlenecks",

        access.client_id,
    )