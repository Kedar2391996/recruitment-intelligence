
from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Path,
    Query,
    status,
)

from psycopg import Error as PsycopgError
from sqlalchemy.exc import SQLAlchemyError

from app.api.dependencies import (
    ClientAccess,
    require_client_access,
    require_msp_manager,
)

from app.api.workflow_schemas import (
    WorkflowStartRequest,
    WorkflowResponse,
    WorkflowHistoryResponse,
    WorkflowListResponse,
    WorkflowExecutionsResponse,
)

from app.workflows.approval_schemas import (
    ApprovalSubmission,
)

from app.workflows.workflow_service import (
    WorkflowService,
    WorkflowNotFoundError,
)

from app.workflows.workflow_listing_service import (
    WorkflowListingService,
)


router = APIRouter(
    prefix="/api/v1/clients",
    tags=["Workflow Intelligence"],
)


PositiveID = Annotated[
    int,
    Path(gt=0),
]

AuthorizedAccess = Annotated[
    ClientAccess,
    Depends(require_client_access),
]

ManagerAccess = Annotated[
    ClientAccess,
    Depends(require_msp_manager),
]


# --------------------------------------------------
# Common workflow error handling
# --------------------------------------------------

def execute_workflow_operation(
    operation,
    *args,
    **kwargs,
):

    try:

        return operation(
            *args,
            **kwargs,
        )

    except WorkflowNotFoundError as exc:

        raise HTTPException(
            status_code=404,
            detail=(
                "Workflow not found "
                "for this client."
            ),
        ) from exc

    except PermissionError as exc:

        raise HTTPException(
            status_code=403,
            detail=(
                "You are not authorized "
                "to perform this operation."
            ),
        ) from exc

    except ValueError as exc:

        raise HTTPException(
            status_code=409,
            detail=(
                "Invalid workflow operation "
                "or workflow state."
            ),
        ) from exc

    except (
        PsycopgError,
        SQLAlchemyError,
    ) as exc:

        raise HTTPException(
            status_code=503,
            detail=(
                "Workflow persistence service "
                "is temporarily unavailable."
            ),
        ) from exc


# --------------------------------------------------
# Start recruitment investigation
# --------------------------------------------------

@router.post(
    "/{client_id}/workflows",
    response_model=WorkflowResponse,
    status_code=status.HTTP_201_CREATED,
)
def start_workflow(
    client_id: PositiveID,
    request: WorkflowStartRequest,
    access: AuthorizedAccess,
):

    return execute_workflow_operation(
        WorkflowService().start_workflow,
        client_id=access.client_id,
        requisition_code=(
            request.requisition_code
        ),
        trigger_type="MANUAL",
    )


# --------------------------------------------------
# List client workflows
# --------------------------------------------------

@router.get(
    "/{client_id}/workflows",
    response_model=WorkflowListResponse,
)
def list_workflows(
    client_id: PositiveID,
    access: AuthorizedAccess,
    requisition_code: Annotated[
        str | None,
        Query(
            min_length=1,
            max_length=50,
        ),
    ] = None,
    workflow_status: Annotated[
        str | None,
        Query(
            min_length=1,
            max_length=50,
        ),
    ] = None,
    limit: Annotated[
        int,
        Query(ge=1, le=200),
    ] = 50,
):

    workflows = execute_workflow_operation(
        WorkflowListingService().list_workflows,
        client_id=access.client_id,
        requisition_code=requisition_code,
        workflow_status=workflow_status,
        limit=limit,
    )

    return {
        "client_id": access.client_id,
        "workflow_count": len(workflows),
        "workflows": workflows,
    }


# --------------------------------------------------
# Retrieve workflow details
# --------------------------------------------------

@router.get(
    "/{client_id}/workflows/{workflow_id}",
    response_model=WorkflowResponse,
)
def get_workflow(
    client_id: PositiveID,
    workflow_id: UUID,
    access: AuthorizedAccess,
):

    return execute_workflow_operation(
        WorkflowService().get_workflow,
        client_id=access.client_id,
        workflow_id=str(workflow_id),
    )


# --------------------------------------------------
# Submit authorized human approval
# --------------------------------------------------

@router.post(
    "/{client_id}/workflows/{workflow_id}/approval",
    response_model=WorkflowResponse,
)
def submit_workflow_approval(
    client_id: PositiveID,
    workflow_id: UUID,
    submission: ApprovalSubmission,
    access: ManagerAccess,
):

    return execute_workflow_operation(
        WorkflowService().submit_approval,
        client_id=access.client_id,
        workflow_id=str(workflow_id),
        actor_user_id=access.user.user_id,
        submission=submission,
    )


# --------------------------------------------------
# Retrieve durable checkpoint history
# --------------------------------------------------

@router.get(
    "/{client_id}/workflows/{workflow_id}/history",
    response_model=WorkflowHistoryResponse,
)
def get_workflow_history(
    client_id: PositiveID,
    workflow_id: UUID,
    access: AuthorizedAccess,
    limit: Annotated[
        int,
        Query(ge=1, le=200),
    ] = 50,
):

    checkpoints = execute_workflow_operation(
        WorkflowService().get_workflow_history,
        client_id=access.client_id,
        workflow_id=str(workflow_id),
        limit=limit,
    )

    # Do not expose raw checkpoint metadata.

    safe_checkpoints = [
        {
            "checkpoint_id": item.get(
                "checkpoint_id"
            ),
            "created_at": item.get(
                "created_at"
            ),
            "workflow_status": item.get(
                "workflow_status"
            ),
            "current_stage": item.get(
                "current_stage"
            ),
            "next_nodes": item.get(
                "next_nodes",
                [],
            ),
            "metadata": {},
        }
        for item in checkpoints
    ]

    return {
        "workflow_id": str(workflow_id),
        "client_id": access.client_id,
        "checkpoint_count": len(
            safe_checkpoints
        ),
        "checkpoints": safe_checkpoints,
    }


# --------------------------------------------------
# Retrieve corrective execution outcomes
# --------------------------------------------------

@router.get(
    "/{client_id}/workflows/{workflow_id}/executions",
    response_model=WorkflowExecutionsResponse,
)
def get_workflow_executions(
    client_id: PositiveID,
    workflow_id: UUID,
    access: AuthorizedAccess,
):

    workflow = execute_workflow_operation(
        WorkflowService().get_workflow,
        client_id=access.client_id,
        workflow_id=str(workflow_id),
    )

    state = workflow["state"]

    return {
        "workflow_id": workflow["workflow_id"],
        "client_id": access.client_id,
        "workflow_status": (
            workflow["workflow_status"]
        ),
        "approval_status": state.get(
            "approval_status",
            "NOT_REQUIRED",
        ),
        "execution_result": state.get(
            "execution_result"
        ),
    }
