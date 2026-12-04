
import os
import re

from pathlib import Path
from typing import Literal
from uuid import UUID

import httpx

from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError

from mock_vms.schemas import (
    BroadcastRequest,
    BroadcastResponse,
    NotificationRequest,
    NotificationResponse,
)


load_dotenv(
    Path(__file__).resolve().parents[3] / ".env"
)


class VMSAvailability(BaseModel):

    supplier_code: str
    specialization_code: str

    available_candidates: int = Field(ge=0)
    estimated_submission_hours: int = Field(ge=0)

    accepting_new_requests: bool

    data_source: Literal["MOCK_VMS"]


class VMSClient:

    def __init__(
        self,
        base_url: str | None = None,
        timeout: float = 3.0,
        api_key: str | None = None,
    ):

        self.base_url = (
            base_url
            or os.getenv(
                "VMS_API_BASE_URL",
                "http://127.0.0.1:8001",
            )
        ).rstrip("/")

        self.timeout = timeout

        self.api_key = (
            api_key
            if api_key is not None
            else os.getenv("MOCK_VMS_API_KEY", "")
        ).strip()

    # --------------------------------------------------
    # Existing response structure
    # --------------------------------------------------

    def _error(
        self,
        code: str,
        message: str,
        retryable: bool = False,
    ):

        return {
            "success": False,
            "data": None,
            "error": {
                "code": code,
                "message": message,
                "retryable": retryable,
            },
        }

    # --------------------------------------------------
    # Extended write operation response
    # --------------------------------------------------

    def _write_error(
        self,
        code: str,
        message: str,
        retryable: bool = False,
        outcome_unknown: bool = False,
        http_status_code: int | None = None,
        retry_after: str | None = None,
    ):

        result = self._error(
            code,
            message,
            retryable,
        )

        result["error"].update({
            "outcome_unknown": outcome_unknown,
            "http_status_code": http_status_code,
            "retry_after": retry_after,
        })

        return result

    # --------------------------------------------------
    # Existing supplier availability operation
    # --------------------------------------------------

    def get_supplier_availability(
        self,
        supplier_code: str,
        specialization_code: str,
        simulate_failure: bool = False,
        delay_seconds: float = 0,
    ) -> dict:

        supplier_code = supplier_code.upper()
        specialization_code = specialization_code.upper()

        if not re.fullmatch(
            r"[A-Z0-9_-]{1,50}",
            supplier_code,
        ):

            return self._error(
                "INVALID_INPUT",
                "Invalid supplier code.",
            )

        if not re.fullmatch(
            r"[A-Z0-9_-]{1,50}",
            specialization_code,
        ):

            return self._error(
                "INVALID_INPUT",
                "Invalid specialization code.",
            )

        try:

            with httpx.Client(
                base_url=self.base_url,
                timeout=self.timeout,
            ) as client:

                response = client.get(
                    f"/api/v1/suppliers/"
                    f"{supplier_code}/availability",
                    params={
                        "specialization_code":
                            specialization_code,
                        "simulate_failure":
                            simulate_failure,
                        "delay_seconds":
                            delay_seconds,
                    },
                )

                response.raise_for_status()

                data = VMSAvailability.model_validate(
                    response.json()
                )

                if (
                    data.supplier_code != supplier_code
                    or data.specialization_code
                    != specialization_code
                ):

                    return self._error(
                        "RESPONSE_MISMATCH",
                        "VMS returned unexpected supplier data.",
                    )

                return {
                    "success": True,
                    "data": data.model_dump(mode="json"),
                    "error": None,
                }

        except httpx.TimeoutException:

            return self._error(
                "VMS_TIMEOUT",
                "External VMS request timed out.",
                retryable=True,
            )

        except httpx.HTTPStatusError as exc:

            status = exc.response.status_code

            if status == 404:

                return self._error(
                    "DATA_NOT_FOUND",
                    "Supplier availability is unavailable.",
                )

            return self._error(
                f"VMS_HTTP_{status}",
                "External VMS returned an HTTP error.",
                retryable=status >= 500 or status == 429,
            )

        except httpx.RequestError:

            return self._error(
                "VMS_CONNECTION_ERROR",
                "Unable to communicate with external VMS.",
                retryable=True,
            )

        except (ValidationError, ValueError):

            return self._error(
                "INVALID_VMS_RESPONSE",
                "External VMS returned invalid data.",
            )

    # --------------------------------------------------
    # Write API HTTP error classification
    # --------------------------------------------------

    def _classify_http_error(
        self,
        response: httpx.Response,
        is_write: bool,
    ) -> dict:

        status = response.status_code

        code = f"VMS_HTTP_{status}"

        message = (
            "External VMS returned an HTTP error."
        )

        try:

            body = response.json()

            if isinstance(body, dict):

                detail = body.get("detail")

                if isinstance(detail, dict):

                    code = str(
                        detail.get("code") or code
                    )

                    message = str(
                        detail.get("message") or message
                    )

                elif isinstance(detail, str):

                    message = detail

        except ValueError:

            pass

        retryable = (
            status in (408, 429)
            or 500 <= status <= 599
        )

        outcome_unknown = (
            is_write
            and (
                status == 408
                or 500 <= status <= 599
            )
        )

        # Our mock API explicitly guarantees that
        # this simulated failure occurs before execution.

        if (
            status == 503
            and code == "SIMULATED_SERVICE_UNAVAILABLE"
        ):

            outcome_unknown = False

        return self._write_error(
            code=code,
            message=message,
            retryable=retryable,
            outcome_unknown=outcome_unknown,
            http_status_code=status,
            retry_after=response.headers.get(
                "Retry-After"
            ),
        )

    # --------------------------------------------------
    # Common authenticated request handler
    # --------------------------------------------------

    def _authenticated_request(
        self,
        method: str,
        path: str,
        response_model,
        expected_fields: dict,
        payload: dict | None = None,
        params: dict | None = None,
    ) -> dict:

        is_write = method.upper() == "POST"

        if not self.api_key:

            return self._write_error(
                "API_KEY_NOT_CONFIGURED",
                "Internal VMS API key is not configured.",
            )

        status = None

        try:

            with httpx.Client(
                base_url=self.base_url,
                timeout=self.timeout,
                headers={
                    "X-API-Key": self.api_key,
                    "Accept": "application/json",
                },
                follow_redirects=False,
            ) as client:

                response = client.request(
                    method=method,
                    url=path,
                    json=payload,
                    params=params,
                )

                status = response.status_code

                response.raise_for_status()

                expected_statuses = (
                    (200, 201)
                    if is_write
                    else (200,)
                )

                if status not in expected_statuses:

                    return self._write_error(
                        "UNEXPECTED_HTTP_STATUS",
                        "Unexpected successful HTTP status.",
                        retryable=is_write,
                        outcome_unknown=is_write,
                        http_status_code=status,
                    )

                data = response_model.model_validate(
                    response.json()
                )

                if (
                    data.success is not True
                    or data.data_source != "MOCK_VMS"
                ):

                    return self._write_error(
                        "INVALID_VMS_RESPONSE",
                        "VMS did not confirm successful execution.",
                        retryable=is_write,
                        outcome_unknown=is_write,
                        http_status_code=status,
                    )

                for field, expected in (
                    expected_fields.items()
                ):

                    actual = getattr(data, field, None)

                    if actual != expected:

                        return self._write_error(
                            "RESPONSE_MISMATCH",
                            f"Unexpected VMS response field: {field}.",
                            retryable=is_write,
                            outcome_unknown=is_write,
                            http_status_code=status,
                        )

                if is_write:

                    expected_replay = status == 200

                    if (
                        data.idempotent_replay
                        != expected_replay
                    ):

                        return self._write_error(
                            "RESPONSE_MISMATCH",
                            "Replay status does not match HTTP status.",
                            retryable=True,
                            outcome_unknown=True,
                            http_status_code=status,
                        )

                elif not data.idempotent_replay:

                    return self._write_error(
                        "RESPONSE_MISMATCH",
                        "Reconciliation did not return a replay.",
                        http_status_code=status,
                    )

                return {
                    "success": True,
                    "data": data.model_dump(mode="json"),
                    "error": None,
                    "http_status_code": status,
                }

        except httpx.TimeoutException:

            return self._write_error(
                "VMS_TIMEOUT",
                "External VMS request timed out.",
                retryable=True,
                outcome_unknown=is_write,
            )

        except httpx.HTTPStatusError as exc:

            return self._classify_http_error(
                exc.response,
                is_write,
            )

        except httpx.RequestError:

            return self._write_error(
                "VMS_CONNECTION_ERROR",
                "Unable to communicate with external VMS.",
                retryable=True,
                outcome_unknown=is_write,
            )

        except (ValidationError, ValueError):

            return self._write_error(
                "INVALID_VMS_RESPONSE",
                "External VMS returned invalid data.",
                retryable=is_write,
                outcome_unknown=is_write,
                http_status_code=status,
            )

    # --------------------------------------------------
    # Broadcast creation
    # --------------------------------------------------

    def create_broadcast(
        self,
        request: BroadcastRequest | dict,
        simulate_failure: bool = False,
        delay_seconds: float = 0,
        post_commit_delay_seconds: float = 0,
    ) -> dict:

        try:

            request = BroadcastRequest.model_validate(
                request
            )

        except ValidationError:

            return self._write_error(
                "INVALID_INPUT",
                "Invalid broadcast request.",
            )

        return self._authenticated_request(
            method="POST",
            path="/api/v1/broadcasts",
            response_model=BroadcastResponse,
            expected_fields={
                "idempotency_key":
                    request.idempotency_key,
                "client_id":
                    request.client_id,
                "requisition_id":
                    request.requisition_id,
                "supplier_id":
                    request.supplier_id,
            },
            payload=request.model_dump(mode="json"),
            params={
                "simulate_failure":
                    simulate_failure,
                "delay_seconds":
                    delay_seconds,
                "post_commit_delay_seconds":
                    post_commit_delay_seconds,
            },
        )

    # --------------------------------------------------
    # Notification creation
    # --------------------------------------------------

    def create_notification(
        self,
        request: NotificationRequest | dict,
        simulate_failure: bool = False,
        delay_seconds: float = 0,
        post_commit_delay_seconds: float = 0,
    ) -> dict:

        try:

            request = NotificationRequest.model_validate(
                request
            )

        except ValidationError:

            return self._write_error(
                "INVALID_INPUT",
                "Invalid notification request.",
            )

        return self._authenticated_request(
            method="POST",
            path="/api/v1/notifications",
            response_model=NotificationResponse,
            expected_fields={
                "idempotency_key":
                    request.idempotency_key,
                "client_id":
                    request.client_id,
                "requisition_id":
                    request.requisition_id,
                "notification_type":
                    request.notification_type,
                "recipient_supplier_id":
                    request.recipient_supplier_id,
                "recipient_user_id":
                    request.recipient_user_id,
            },
            payload=request.model_dump(mode="json"),
            params={
                "simulate_failure":
                    simulate_failure,
                "delay_seconds":
                    delay_seconds,
                "post_commit_delay_seconds":
                    post_commit_delay_seconds,
            },
        )

    # --------------------------------------------------
    # Reconciliation input validation
    # --------------------------------------------------

    @staticmethod
    def _validate_reconciliation_input(
        idempotency_key: UUID | str,
        client_id: int,
    ) -> UUID:

        if type(client_id) is not int or client_id <= 0:

            raise ValueError("Invalid client ID.")

        return UUID(str(idempotency_key))

    # --------------------------------------------------
    # Broadcast reconciliation
    # --------------------------------------------------

    def reconcile_broadcast(
        self,
        idempotency_key: UUID | str,
        client_id: int,
    ) -> dict:

        try:

            key = self._validate_reconciliation_input(
                idempotency_key,
                client_id,
            )

        except (ValueError, TypeError):

            return self._write_error(
                "INVALID_INPUT",
                "Invalid reconciliation request.",
            )

        return self._authenticated_request(
            method="GET",
            path=(
                "/api/v1/broadcasts/idempotency/"
                f"{key}"
            ),
            response_model=BroadcastResponse,
            expected_fields={
                "idempotency_key": key,
                "client_id": client_id,
            },
            params={
                "client_id": client_id,
            },
        )

    # --------------------------------------------------
    # Notification reconciliation
    # --------------------------------------------------

    def reconcile_notification(
        self,
        idempotency_key: UUID | str,
        client_id: int,
    ) -> dict:

        try:

            key = self._validate_reconciliation_input(
                idempotency_key,
                client_id,
            )

        except (ValueError, TypeError):

            return self._write_error(
                "INVALID_INPUT",
                "Invalid reconciliation request.",
            )

        return self._authenticated_request(
            method="GET",
            path=(
                "/api/v1/notifications/idempotency/"
                f"{key}"
            ),
            response_model=NotificationResponse,
            expected_fields={
                "idempotency_key": key,
                "client_id": client_id,
            },
            params={
                "client_id": client_id,
            },
        )
