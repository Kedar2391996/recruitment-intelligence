
import os
import secrets

from pathlib import Path
from time import sleep
from uuid import UUID

from dotenv import load_dotenv

from fastapi import (
    FastAPI,
    HTTPException,
    Query,
    Depends,
    Response,
    Header,
)

from pydantic import BaseModel, Field

from mock_vms.schemas import (
    BroadcastRequest,
    BroadcastResponse,
    NotificationRequest,
    NotificationResponse,
)

from mock_vms.write_service import (
    VMSWriteService,
    VMSWriteError,
)


# --------------------------------------------------
# Configuration
# --------------------------------------------------

load_dotenv(
    Path(__file__).resolve().parents[1] / ".env"
)

MOCK_VMS_API_KEY = os.getenv(
    "MOCK_VMS_API_KEY",
    "",
).strip()


app = FastAPI(
    title="Mock External VMS API",
    description=(
        "Synthetic supplier availability, "
        "broadcast and notification service"
    ),
    version="2.0.0",
)


write_service = VMSWriteService()


# --------------------------------------------------
# Internal API authentication
# --------------------------------------------------

def verify_api_key(
    x_api_key: str | None = Header(default=None),
):

    if not MOCK_VMS_API_KEY:

        raise HTTPException(
            status_code=503,
            detail={
                "code": "API_KEY_NOT_CONFIGURED",
                "message": (
                    "Internal API authentication "
                    "is not configured."
                ),
            },
        )

    if (
        not x_api_key
        or not secrets.compare_digest(
            x_api_key.encode("utf-8"),
            MOCK_VMS_API_KEY.encode("utf-8"),
        )
    ):

        raise HTTPException(
            status_code=401,
            detail={
                "code": "UNAUTHORIZED",
                "message": "Invalid or missing API key.",
            },
        )


# --------------------------------------------------
# Existing supplier availability schema
# --------------------------------------------------

class SupplierAvailability(BaseModel):

    supplier_code: str

    specialization_code: str

    available_candidates: int = Field(ge=0)

    estimated_submission_hours: int = Field(ge=0)

    accepting_new_requests: bool

    data_source: str = "MOCK_VMS"


# --------------------------------------------------
# Existing synthetic availability data
# --------------------------------------------------

SUPPLIER_AVAILABILITY = {
    ("SUP002", "IT"): {
        "available_candidates": 0,
        "estimated_submission_hours": 48,
        "accepting_new_requests": True,
    },
    ("SUP004", "IT"): {
        "available_candidates": 1,
        "estimated_submission_hours": 24,
        "accepting_new_requests": True,
    },
    ("SUP005", "IT"): {
        "available_candidates": 6,
        "estimated_submission_hours": 8,
        "accepting_new_requests": True,
    },
    ("SUP001", "MECH"): {
        "available_candidates": 3,
        "estimated_submission_hours": 12,
        "accepting_new_requests": True,
    },
    ("SUP003", "MECH"): {
        "available_candidates": 4,
        "estimated_submission_hours": 16,
        "accepting_new_requests": True,
    },
}


# --------------------------------------------------
# Write API error handling
# --------------------------------------------------

def raise_write_error(error: VMSWriteError):

    raise HTTPException(
        status_code=error.status_code,
        detail={
            "code": error.code,
            "message": error.message,
        },
    ) from error


# --------------------------------------------------
# Failure simulation
# --------------------------------------------------

def simulate_pre_commit_failure(
    simulate_failure: bool,
    delay_seconds: float,
):

    if delay_seconds:
        sleep(delay_seconds)

    if simulate_failure:

        raise HTTPException(
            status_code=503,
            detail={
                "code": "SIMULATED_SERVICE_UNAVAILABLE",
                "message": (
                    "Simulated temporary VMS failure "
                    "before transaction execution."
                ),
            },
        )


def simulate_post_commit_delay(
    delay_seconds: float,
):

    if delay_seconds:
        sleep(delay_seconds)


# --------------------------------------------------
# Existing health endpoint
# --------------------------------------------------

@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "service": "mock-vms",
    }


# --------------------------------------------------
# Existing supplier availability endpoint
# --------------------------------------------------

@app.get(
    "/api/v1/suppliers/{supplier_code}/availability",
    response_model=SupplierAvailability,
)
def supplier_availability(
    supplier_code: str,
    specialization_code: str,
    simulate_failure: bool = False,
    delay_seconds: float = Query(
        default=0,
        ge=0,
        le=10,
    ),
):

    if delay_seconds:
        sleep(delay_seconds)

    if simulate_failure:

        raise HTTPException(
            status_code=503,
            detail="Simulated VMS service unavailable.",
        )

    key = (
        supplier_code.upper(),
        specialization_code.upper(),
    )

    availability = SUPPLIER_AVAILABILITY.get(key)

    if availability is None:

        raise HTTPException(
            status_code=404,
            detail="Supplier availability data not found.",
        )

    return SupplierAvailability(
        supplier_code=key[0],
        specialization_code=key[1],
        **availability,
    )


# --------------------------------------------------
# Broadcast creation endpoint
# --------------------------------------------------

@app.post(
    "/api/v1/broadcasts",
    response_model=BroadcastResponse,
    status_code=201,
    dependencies=[Depends(verify_api_key)],
    tags=["Broadcasts"],
    responses={
        200: {
            "description": "Idempotent replay",
        },
        409: {
            "description": "Business or idempotency conflict",
        },
        503: {
            "description": "Temporary service failure",
        },
    },
)
def create_broadcast(
    request: BroadcastRequest,
    response: Response,
    simulate_failure: bool = False,
    delay_seconds: float = Query(
        default=0,
        ge=0,
        le=10,
    ),
    post_commit_delay_seconds: float = Query(
        default=0,
        ge=0,
        le=10,
    ),
):

    simulate_pre_commit_failure(
        simulate_failure,
        delay_seconds,
    )

    try:

        result = write_service.create_broadcast(
            request,
            SUPPLIER_AVAILABILITY,
        )

    except VMSWriteError as error:

        raise_write_error(error)

    response.status_code = (
        200 if result.idempotent_replay else 201
    )

    simulate_post_commit_delay(
        post_commit_delay_seconds
    )

    return result


# --------------------------------------------------
# Broadcast reconciliation endpoint
# --------------------------------------------------

@app.get(
    "/api/v1/broadcasts/idempotency/{key}",
    response_model=BroadcastResponse,
    dependencies=[Depends(verify_api_key)],
    tags=["Broadcasts"],
)
def reconcile_broadcast(
    key: UUID,
    client_id: int = Query(gt=0),
):

    try:

        return write_service.reconcile_broadcast(
            key,
            client_id,
        )

    except VMSWriteError as error:

        raise_write_error(error)


# --------------------------------------------------
# Notification creation endpoint
# --------------------------------------------------

@app.post(
    "/api/v1/notifications",
    response_model=NotificationResponse,
    status_code=201,
    dependencies=[Depends(verify_api_key)],
    tags=["Notifications"],
    responses={
        200: {
            "description": "Idempotent replay",
        },
        409: {
            "description": "Business or idempotency conflict",
        },
        503: {
            "description": "Temporary service failure",
        },
    },
)
def create_notification(
    request: NotificationRequest,
    response: Response,
    simulate_failure: bool = False,
    delay_seconds: float = Query(
        default=0,
        ge=0,
        le=10,
    ),
    post_commit_delay_seconds: float = Query(
        default=0,
        ge=0,
        le=10,
    ),
):

    simulate_pre_commit_failure(
        simulate_failure,
        delay_seconds,
    )

    try:

        result = write_service.create_notification(
            request,
        )

    except VMSWriteError as error:

        raise_write_error(error)

    response.status_code = (
        200 if result.idempotent_replay else 201
    )

    simulate_post_commit_delay(
        post_commit_delay_seconds
    )

    return result


# --------------------------------------------------
# Notification reconciliation endpoint
# --------------------------------------------------

@app.get(
    "/api/v1/notifications/idempotency/{key}",
    response_model=NotificationResponse,
    dependencies=[Depends(verify_api_key)],
    tags=["Notifications"],
)
def reconcile_notification(
    key: UUID,
    client_id: int = Query(gt=0),
):

    try:

        return write_service.reconcile_notification(
            key,
            client_id,
        )

    except VMSWriteError as error:

        raise_write_error(error)
