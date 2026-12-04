
import os

from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx

from dotenv import load_dotenv


load_dotenv(
    Path(__file__).resolve().parents[1] / ".env"
)


class DashboardAPIError(Exception):

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
    ):
        super().__init__(message)
        self.status_code = status_code


class DashboardAPIClient:

    DEFAULT_TIMEOUT = 30.0
    WORKFLOW_TIMEOUT = 900.0

    def __init__(
        self,
        token: str,
        base_url: str | None = None,
    ):

        self.token = token.strip()

        self.base_url = (
            base_url
            or os.getenv(
                "RECRUITMENT_API_BASE_URL",
                "http://127.0.0.1:8000",
            )
        ).rstrip("/")

    # ----------------------------------------------
    # Centralized HTTP request handling
    # ----------------------------------------------

    def _request(
        self,
        method: str,
        path: str,
        params: dict | None = None,
        payload: dict | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:

        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
        }

        try:

            with httpx.Client(
                timeout=(
                    timeout
                    or self.DEFAULT_TIMEOUT
                ),
                follow_redirects=False,
            ) as client:

                response = client.request(
                    method=method,
                    url=f"{self.base_url}{path}",
                    headers=headers,
                    params=params,
                    json=payload,
                )

        except httpx.TimeoutException as exc:

            message = (
                "The backend request timed out."
            )

            if method.upper() == "POST":

                message += (
                    " The operation may still be "
                    "running. Refresh the workflow "
                    "list before trying again."
                )

            raise DashboardAPIError(
                message
            ) from exc

        except httpx.RequestError as exc:

            message = (
                "Unable to communicate with "
                "the recruitment API."
            )

            if method.upper() == "POST":

                message += (
                    " The operation outcome may "
                    "be unknown. Check workflow "
                    "history before retrying."
                )

            raise DashboardAPIError(
                message
            ) from exc

        # ------------------------------------------
        # Handle HTTP errors
        # ------------------------------------------

        if not response.is_success:

            messages = {
                401: (
                    "Invalid or expired "
                    "authentication token."
                ),
                403: (
                    "You are not authorized "
                    "to perform this operation."
                ),
                404: (
                    "The requested resource "
                    "was not found."
                ),
                409: (
                    "The operation conflicts "
                    "with the current workflow state."
                ),
                422: (
                    "Invalid request. "
                    "Please verify the supplied values."
                ),
                429: (
                    "Too many requests. "
                    "Please try again later."
                ),
                503: (
                    "The backend service "
                    "is temporarily unavailable."
                ),
            }

            raise DashboardAPIError(
                message=messages.get(
                    response.status_code,
                    "The backend operation failed.",
                ),
                status_code=response.status_code,
            )

        # ------------------------------------------
        # Validate JSON response
        # ------------------------------------------

        try:

            data = response.json()

        except ValueError as exc:

            raise DashboardAPIError(
                "The backend returned "
                "an invalid JSON response."
            ) from exc

        if not isinstance(data, dict):

            raise DashboardAPIError(
                "Unexpected backend response format."
            )

        return data

    # ----------------------------------------------
    # Identity APIs
    # ----------------------------------------------

    def get_profile(self):

        return self._request(
            "GET",
            "/api/v1/me",
        )

    def get_authorized_clients(self):

        return self._request(
            "GET",
            "/api/v1/me/clients",
        )

    # ----------------------------------------------
    # Recruitment APIs
    # ----------------------------------------------

    def list_requisitions(self, client_id: int):
        return self._request(
            'GET',
            f'/api/v1/clients/{client_id}/requisitions',
        )

    def get_client_bottlenecks(self, client_id: int):
        return self._request(
            'GET',
            f'/api/v1/clients/{client_id}/bottlenecks',
        )

    def get_requisition(
        self,
        client_id: int,
        requisition_code: str,
    ):

        code = quote(
            requisition_code.strip().upper(),
            safe="",
        )

        return self._request(
            "GET",
            f"/api/v1/clients/{client_id}"
            f"/requisitions/{code}",
        )

    def get_candidate_pipeline(
        self,
        client_id: int,
        requisition_code: str,
    ):

        code = quote(
            requisition_code.strip().upper(),
            safe="",
        )

        return self._request(
            "GET",
            f"/api/v1/clients/{client_id}"
            f"/requisitions/{code}/pipeline",
        )

    def get_eligible_suppliers(
        self,
        client_id: int,
        requisition_code: str,
    ):

        code = quote(
            requisition_code.strip().upper(),
            safe="",
        )

        return self._request(
            "GET",
            f"/api/v1/clients/{client_id}"
            f"/requisitions/{code}/suppliers",
        )

    def get_bottlenecks(
        self,
        client_id: int,
        requisition_code: str,
    ):

        code = quote(
            requisition_code.strip().upper(),
            safe="",
        )

        return self._request(
            "GET",
            f"/api/v1/clients/{client_id}"
            f"/requisitions/{code}/bottlenecks",
        )

    def get_interviews(
        self,
        client_id: int,
        requisition_code: str,
    ):

        code = quote(
            requisition_code.strip().upper(),
            safe="",
        )

        return self._request(
            "GET",
            f"/api/v1/clients/{client_id}"
            f"/requisitions/{code}/interviews",
        )

    def get_recruiters(
        self,
        client_id: int,
    ):

        return self._request(
            "GET",
            f"/api/v1/clients/{client_id}/recruiters",
        )

    def get_recruiter_workload(
        self,
        client_id: int,
        recruiter_id: int,
    ):

        return self._request(
            "GET",
            f"/api/v1/clients/{client_id}"
            f"/recruiters/{recruiter_id}/workload",
        )

    def get_supplier_performance(
        self,
        client_id: int,
        supplier_id: int,
    ):

        return self._request(
            "GET",
            f"/api/v1/clients/{client_id}"
            f"/suppliers/{supplier_id}/performance",
        )

    def get_approvers(
        self,
        client_id: int,
    ):

        return self._request(
            "GET",
            f"/api/v1/clients/{client_id}/approvers",
        )

    # ----------------------------------------------
    # Workflow APIs
    # ----------------------------------------------

    def list_workflows(
        self,
        client_id: int,
        requisition_code: str | None = None,
        workflow_status: str | None = None,
        limit: int = 50,
    ):

        params = {
            "limit": limit,
        }

        if requisition_code:

            params["requisition_code"] = (
                requisition_code.strip().upper()
            )

        if workflow_status:

            params["workflow_status"] = (
                workflow_status.strip().upper()
            )

        return self._request(
            "GET",
            f"/api/v1/clients/{client_id}/workflows",
            params=params,
        )

    def start_workflow(
        self,
        client_id: int,
        requisition_code: str,
    ):

        return self._request(
            "POST",
            f"/api/v1/clients/{client_id}/workflows",
            payload={
                "requisition_code":
                    requisition_code.strip().upper(),
            },
            timeout=self.WORKFLOW_TIMEOUT,
        )

    def get_workflow(
        self,
        client_id: int,
        workflow_id: str,
    ):

        return self._request(
            "GET",
            f"/api/v1/clients/{client_id}"
            f"/workflows/{workflow_id}",
        )

    def submit_approval(
        self,
        client_id: int,
        workflow_id: str,
        decisions: list[dict],
    ):

        return self._request(
            "POST",
            f"/api/v1/clients/{client_id}"
            f"/workflows/{workflow_id}/approval",
            payload={
                "decisions": decisions,
            },
            timeout=self.WORKFLOW_TIMEOUT,
        )

    def get_workflow_history(
        self,
        client_id: int,
        workflow_id: str,
        limit: int = 50,
    ):

        return self._request(
            "GET",
            f"/api/v1/clients/{client_id}"
            f"/workflows/{workflow_id}/history",
            params={
                "limit": limit,
            },
        )

    def get_execution_results(
        self,
        client_id: int,
        workflow_id: str,
    ):

        return self._request(
            "GET",
            f"/api/v1/clients/{client_id}"
            f"/workflows/{workflow_id}/executions",
        )
