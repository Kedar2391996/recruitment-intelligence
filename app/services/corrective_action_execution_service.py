
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.database.connection import SessionLocal

from app.database.models import (
    Requisition,
    CorrectiveActionExecution,
    CorrectiveActionExecutionAttempt,
)

from app.integrations.vms.client import VMSClient

from app.services.pre_execution_validation_service import (
    PreExecutionValidationService,
)


TERMINAL_STATUSES = {
    "SUCCEEDED",
    "FAILED",
    "BLOCKED",
    "OUTCOME_UNKNOWN",
}

NOTIFICATION_TYPES = {
    "SEND_SUPPLIER_REMINDER": "SUPPLIER_REMINDER",
    "SEND_MSP_RECRUITER_REMINDER": "MSP_RECRUITER_REMINDER",
    "SEND_HIRING_MANAGER_REMINDER": "HIRING_MANAGER_REMINDER",
}

SUPPORTED_ACTIONS = {
    "BROADCAST_ADDITIONAL_SUPPLIER",
    *NOTIFICATION_TYPES,
}


def utc_now():
    return datetime.now(timezone.utc)


class CorrectiveActionExecutionService:

    MAX_ATTEMPTS = 3
    CLAIM_SECONDS = 120

    def __init__(
        self,
        vms_client=None,
        validation_service=None,
    ):
        self.vms_client = vms_client or VMSClient()

        self.validation_service = (
            validation_service
            or PreExecutionValidationService()
        )

    # --------------------------------------------------
    # Serialize persistent execution record
    # --------------------------------------------------

    @staticmethod
    def _serialize(execution):

        return {
            "execution_id": execution.execution_id,
            "workflow_id": str(execution.workflow_id),
            "recommendation_id": str(
                execution.recommendation_id
            ),
            "idempotency_key": str(
                execution.idempotency_key
            ),
            "client_id": execution.client_id,
            "requisition_id": execution.requisition_id,
            "action_type": execution.action_type,
            "target_supplier_id": (
                execution.target_supplier_id
            ),
            "target_user_id": execution.target_user_id,
            "approved_by": execution.approved_by,
            "execution_status": (
                execution.execution_status
            ),
            "attempt_count": execution.attempt_count,
            "max_attempts": execution.max_attempts,
            "execution_result": execution.execution_result,
            "last_error_code": execution.last_error_code,
            "last_error_message": (
                execution.last_error_message
            ),
            "next_retry_at": (
                execution.next_retry_at.isoformat()
                if execution.next_retry_at
                else None
            ),
            "started_at": (
                execution.started_at.isoformat()
                if execution.started_at
                else None
            ),
            "completed_at": (
                execution.completed_at.isoformat()
                if execution.completed_at
                else None
            ),
        }

    # --------------------------------------------------
    # Register approved corrective action
    # --------------------------------------------------

    def register_execution(
        self,
        state: dict,
        recommendation: dict,
    ) -> dict:

        recommendation_id = UUID(
            recommendation["recommendation_id"]
        )

        workflow_id = UUID(state["workflow_id"])

        client_id = state["client_id"]

        approved_by = recommendation.get(
            "approval_decided_by"
        )

        matching = [
            item
            for item in state.get("recommendations", [])
            if item.get("recommendation_id")
            == str(recommendation_id)
        ]

        if (
            len(matching) != 1
            or matching[0] != recommendation
            or recommendation.get("approval_status")
            != "APPROVED"
            or recommendation.get("validation_status")
            != "VALIDATED"
            or recommendation.get("execution_mode")
            != "AUTOMATED"
            or recommendation.get("approval_required")
            is not True
            or recommendation.get("action_type")
            not in SUPPORTED_ACTIONS
            or recommendation.get("client_id")
            != client_id
            or recommendation.get("requisition_code")
            != state["requisition_code"]
            or str(recommendation_id)
            not in state.get(
                "approved_recommendation_ids", []
            )
            or str(recommendation_id)
            in state.get(
                "rejected_recommendation_ids", []
            )
            or state.get("approval_status")
            not in {"APPROVED", "PARTIALLY_APPROVED"}
            or type(approved_by) is not int
            or approved_by <= 0
            or approved_by != state.get("approved_by")
        ):
            raise ValueError(
                "Only validated approved automated "
                "recommendations can be registered."
            )

        approved_at = datetime.fromisoformat(
            recommendation["approval_decided_at"]
        )

        if (
            approved_at.tzinfo is None
            or approved_at.utcoffset() is None
            or approved_at > utc_now()
        ):
            raise ValueError(
                "Invalid approval timestamp."
            )

        decisions = [
            item
            for item in state.get("approval_decisions", [])
            if item.get("recommendation_id")
            == str(recommendation_id)
        ]

        if (
            len(decisions) != 1
            or decisions[0].get("decision") != "APPROVED"
            or decisions[0].get("decided_by") != approved_by
            or decisions[0].get("decided_at")
            != recommendation["approval_decided_at"]
            or decisions[0].get("comments")
            != recommendation.get("approval_comments")
        ):
            raise ValueError(
                "Approval decision mismatch."
            )

        with SessionLocal.begin() as session:

            requisition_id = session.scalar(
                select(Requisition.requisition_id).where(
                    Requisition.client_id == client_id,
                    Requisition.requisition_code
                    == state["requisition_code"],
                )
            )

            if requisition_id is None:
                raise ValueError(
                    "Requisition not found."
                )

            statement = (
                insert(CorrectiveActionExecution)
                .values(
                    recommendation_id=recommendation_id,
                    workflow_id=workflow_id,
                    client_id=client_id,
                    requisition_id=requisition_id,
                    action_type=recommendation["action_type"],
                    target_supplier_id=recommendation.get(
                        "target_supplier_id"
                    ),
                    target_user_id=recommendation.get(
                        "target_user_id"
                    ),
                    approved_by=approved_by,
                    approved_at=approved_at,
                    approval_comments=recommendation.get(
                        "approval_comments"
                    ),
                    recommendation_snapshot=recommendation,
                    idempotency_key=recommendation_id,
                    execution_status="NOT_STARTED",
                    attempt_count=0,
                    max_attempts=self.MAX_ATTEMPTS,
                )
                .on_conflict_do_nothing(
                    index_elements=["recommendation_id"]
                )
            )

            session.execute(statement)

            execution = session.scalar(
                select(CorrectiveActionExecution)
                .where(
                    CorrectiveActionExecution
                    .recommendation_id
                    == recommendation_id
                )
                .with_for_update()
            )

            if (
                execution.workflow_id != workflow_id
                or execution.client_id != client_id
                or execution.requisition_id != requisition_id
                or execution.recommendation_snapshot
                != recommendation
            ):
                raise ValueError(
                    "Existing execution scope or "
                    "recommendation snapshot mismatch."
                )

            return self._serialize(execution)

    # --------------------------------------------------
    # Read execution status
    # --------------------------------------------------

    def get_execution(
        self,
        client_id: int,
        recommendation_id: str,
    ) -> dict | None:

        with SessionLocal() as session:

            execution = session.scalar(
                select(CorrectiveActionExecution).where(
                    CorrectiveActionExecution.client_id
                    == client_id,
                    CorrectiveActionExecution
                    .recommendation_id
                    == UUID(str(recommendation_id)),
                )
            )

            if execution is None:
                return None

            return self._serialize(execution)

    # --------------------------------------------------
    # Acquire atomic execution claim
    # --------------------------------------------------

    def _claim(self, execution_id: int) -> dict:

        now = utc_now()

        with SessionLocal.begin() as session:

            execution = session.scalar(
                select(CorrectiveActionExecution)
                .where(
                    CorrectiveActionExecution.execution_id
                    == execution_id
                )
                .with_for_update()
            )

            if execution is None:
                raise ValueError("Execution not found.")

            if (
                execution.execution_status
                in TERMINAL_STATUSES
            ):
                return {
                    "claimed": False,
                    "execution": self._serialize(execution),
                }

            recovering = False

            if execution.execution_status == "IN_PROGRESS":

                if execution.claim_expires_at > now:

                    return {
                        "claimed": False,
                        "execution": self._serialize(
                            execution
                        ),
                    }

                # An expired claim may represent a crash
                # after an external transaction committed.
                # Recover the existing attempt first.

                recovering = True

            if (
                execution.execution_status == "RETRY_PENDING"
                and execution.next_retry_at > now
            ):
                return {
                    "claimed": False,
                    "execution": self._serialize(execution),
                }

            token = uuid4()

            if recovering:

                attempt = session.scalar(
                    select(CorrectiveActionExecutionAttempt)
                    .where(
                        CorrectiveActionExecutionAttempt
                        .execution_id == execution_id,
                        CorrectiveActionExecutionAttempt
                        .attempt_status == "IN_PROGRESS",
                    )
                    .with_for_update()
                )

                if attempt is None:
                    raise RuntimeError(
                        "Expired claim has no active attempt."
                    )

            else:

                if (
                    execution.attempt_count
                    >= execution.max_attempts
                ):
                    raise RuntimeError(
                        "Execution attempt limit exceeded."
                    )

                execution.attempt_count += 1

                operation = (
                    "CREATE_BROADCAST"
                    if execution.action_type
                    == "BROADCAST_ADDITIONAL_SUPPLIER"
                    else "CREATE_NOTIFICATION"
                )

                attempt = CorrectiveActionExecutionAttempt(
                    execution_id=execution_id,
                    attempt_number=execution.attempt_count,
                    attempt_status="IN_PROGRESS",
                    api_operation=operation,
                    started_at=now,
                )

                session.add(attempt)

            execution.execution_status = "IN_PROGRESS"
            execution.claim_token = token

            execution.claim_expires_at = (
                now + timedelta(seconds=self.CLAIM_SECONDS)
            )

            execution.next_retry_at = None

            if execution.started_at is None:
                execution.started_at = now

            session.flush()

            return {
                "claimed": True,
                "claim_token": str(token),
                "attempt_id": attempt.attempt_id,
                "recovering": recovering,
                "execution": self._serialize(execution),
                "snapshot": execution.recommendation_snapshot,
            }

    # --------------------------------------------------
    # Build deterministic external request
    # --------------------------------------------------

    @staticmethod
    def _build_request(
        execution: dict,
        recommendation: dict,
    ) -> dict:

        payload = {
            "idempotency_key": execution["idempotency_key"],
            "client_id": execution["client_id"],
            "requisition_id": execution["requisition_id"],
            "approved_by": execution["approved_by"],
        }

        action_type = execution["action_type"]

        if action_type == "BROADCAST_ADDITIONAL_SUPPLIER":

            payload.update({
                "supplier_id": execution["target_supplier_id"],
                "broadcast_reason": recommendation[
                    "justification"
                ].strip(),
            })

        else:

            payload.update({
                "notification_type": (
                    NOTIFICATION_TYPES[action_type]
                ),
                "recipient_supplier_id": (
                    execution["target_supplier_id"]
                ),
                "recipient_user_id": (
                    execution["target_user_id"]
                ),
                "subject": recommendation["title"].strip(),
                "message": (
                    f"Requisition: "
                    f"{recommendation['requisition_code']}\n\n"
                    f"{recommendation['justification'].strip()}"
                ),
            })

        return payload

    # --------------------------------------------------
    # Persist request before external execution
    # --------------------------------------------------

    def _persist_request(
        self,
        claim: dict,
        payload: dict,
    ):

        with SessionLocal.begin() as session:

            execution = session.scalar(
                select(CorrectiveActionExecution)
                .where(
                    CorrectiveActionExecution.execution_id
                    == claim["execution"]["execution_id"]
                )
                .with_for_update()
            )

            if (
                execution.execution_status != "IN_PROGRESS"
                or execution.claim_token
                != UUID(claim["claim_token"])
                or execution.claim_expires_at <= utc_now()
            ):
                raise RuntimeError(
                    "Execution claim is no longer valid."
                )

            attempt = session.get(
                CorrectiveActionExecutionAttempt,
                claim["attempt_id"],
            )

            if attempt.attempt_status != "IN_PROGRESS":
                raise RuntimeError(
                    "Execution attempt is not active."
                )

            if (
                attempt.request_payload is not None
                and attempt.request_payload != payload
            ):
                raise RuntimeError(
                    "Persisted request payload mismatch."
                )

            attempt.request_payload = payload

            execution.claim_expires_at = (
                utc_now()
                + timedelta(seconds=self.CLAIM_SECONDS)
            )

    # --------------------------------------------------
    # Reconcile external transaction
    # --------------------------------------------------

    def _reconcile(self, execution: dict) -> dict:

        if (
            execution["action_type"]
            == "BROADCAST_ADDITIONAL_SUPPLIER"
        ):

            return self.vms_client.reconcile_broadcast(
                execution["idempotency_key"],
                execution["client_id"],
            )

        return self.vms_client.reconcile_notification(
            execution["idempotency_key"],
            execution["client_id"],
        )

    # --------------------------------------------------
    # Verify recovered transaction identity
    # --------------------------------------------------

    @staticmethod
    def _matches_execution(
        execution: dict,
        data: dict,
    ) -> bool:

        if (
            data.get("idempotency_key")
            != execution["idempotency_key"]
            or data.get("client_id")
            != execution["client_id"]
            or data.get("requisition_id")
            != execution["requisition_id"]
        ):
            return False

        if (
            execution["action_type"]
            == "BROADCAST_ADDITIONAL_SUPPLIER"
        ):

            return (
                data.get("supplier_id")
                == execution["target_supplier_id"]
                and data.get("broadcast_status")
                == "BROADCASTED"
            )

        return (
            data.get("notification_type")
            == NOTIFICATION_TYPES[execution["action_type"]]
            and data.get("recipient_supplier_id")
            == execution["target_supplier_id"]
            and data.get("recipient_user_id")
            == execution["target_user_id"]
            and data.get("delivery_status") == "DELIVERED"
        )

    # --------------------------------------------------
    # Persist attempt and execution outcome atomically
    # --------------------------------------------------

    def _finish(
        self,
        claim: dict,
        status: str,
        response: dict | None = None,
        error: dict | None = None,
        retryable: bool = False,
        outcome_unknown: bool = False,
    ) -> dict:

        now = utc_now()

        error = error or {}

        with SessionLocal.begin() as session:

            execution = session.scalar(
                select(CorrectiveActionExecution)
                .where(
                    CorrectiveActionExecution.execution_id
                    == claim["execution"]["execution_id"]
                )
                .with_for_update()
            )

            if (
                execution.execution_status != "IN_PROGRESS"
                or execution.claim_token
                != UUID(claim["claim_token"])
            ):
                # Another worker owns the execution.
                # Never overwrite its outcome.

                return self._serialize(execution)

            attempt = session.get(
                CorrectiveActionExecutionAttempt,
                claim["attempt_id"],
            )

            if attempt.attempt_status != "IN_PROGRESS":
                raise RuntimeError(
                    "Attempt has already been finalized."
                )

            if status == "SUCCEEDED":

                attempt.attempt_status = "SUCCEEDED"

            elif outcome_unknown:

                attempt.attempt_status = "OUTCOME_UNKNOWN"

            else:

                attempt.attempt_status = "FAILED"

            attempt.response_payload = response

            http_status = (
                error.get("http_status_code")
                or (response or {}).get("http_status_code")
            )

            attempt.http_status_code = http_status

            attempt.error_code = (
                str(error["code"])[:100]
                if error.get("code")
                else None
            )

            attempt.error_message = error.get("message")

            attempt.is_retryable = retryable

            attempt.completed_at = now

            attempt.duration_ms = max(
                0,
                int(
                    (
                        now - attempt.started_at
                    ).total_seconds() * 1000
                ),
            )

            execution.claim_token = None
            execution.claim_expires_at = None
            execution.next_retry_at = None

            execution.last_error_code = attempt.error_code
            execution.last_error_message = (
                attempt.error_message
            )

            if (
                retryable
                and execution.attempt_count
                < execution.max_attempts
            ):

                execution.execution_status = "RETRY_PENDING"

                delay = 2 ** execution.attempt_count

                retry_after = error.get("retry_after")

                if retry_after:

                    try:
                        delay = max(
                            delay,
                            int(retry_after),
                        )
                    except (TypeError, ValueError):
                        pass

                execution.next_retry_at = (
                    now + timedelta(seconds=delay)
                )

                execution.completed_at = None

            else:

                if status == "SUCCEEDED":

                    execution.execution_status = "SUCCEEDED"

                    execution.execution_result = (
                        response["data"]
                    )

                    execution.last_error_code = None
                    execution.last_error_message = None

                elif outcome_unknown:

                    execution.execution_status = (
                        "OUTCOME_UNKNOWN"
                    )

                elif status == "BLOCKED":

                    execution.execution_status = "BLOCKED"

                else:

                    execution.execution_status = "FAILED"

                execution.completed_at = now

            session.flush()

            return self._serialize(execution)

    # --------------------------------------------------
    # Handle successful external response
    # --------------------------------------------------

    def _confirm_success(
        self,
        claim: dict,
        response: dict,
    ) -> dict:

        if not self._matches_execution(
            claim["execution"],
            response.get("data") or {},
        ):

            return self._finish(
                claim=claim,
                status="FAILED",
                response=response,
                error={
                    "code": "EXECUTION_RESPONSE_MISMATCH",
                    "message": (
                        "External result does not match "
                        "the approved corrective action."
                    ),
                },
                retryable=False,
                outcome_unknown=True,
            )

        return self._finish(
            claim=claim,
            status="SUCCEEDED",
            response=response,
        )

    # --------------------------------------------------
    # Execute one approved corrective action
    # --------------------------------------------------

    def execute_recommendation(
        self,
        state: dict,
        recommendation: dict,
    ) -> dict:

        registered = self.register_execution(
            state,
            recommendation,
        )

        claim = self._claim(
            registered["execution_id"]
        )

        if not claim["claimed"]:
            return claim["execution"]

        execution = claim["execution"]

        request_dispatched = False

        try:

            # Reconciliation must precede fresh validation
            # because a previous successful broadcast may
            # make the supplier ineligible for another one.

            if (
                claim["recovering"]
                or execution["attempt_count"] > 1
            ):

                recovered = self._reconcile(execution)

                if recovered["success"]:

                    return self._confirm_success(
                        claim,
                        recovered,
                    )

                error = recovered.get("error") or {}

                expected_not_found = (
                    "BROADCAST_NOT_FOUND"
                    if execution["action_type"]
                    == "BROADCAST_ADDITIONAL_SUPPLIER"
                    else "NOTIFICATION_NOT_FOUND"
                )

                if error.get("code") != expected_not_found:

                    return self._finish(
                        claim=claim,
                        status="FAILED",
                        response=recovered,
                        error=error,
                        retryable=error.get(
                            "retryable", False
                        ),
                        outcome_unknown=True,
                    )

                if claim["recovering"]:

                    # Do not send another write under an
                    # expired attempt. Close it and allow
                    # a new attempt if capacity remains.

                    return self._finish(
                        claim=claim,
                        status="FAILED",
                        response=recovered,
                        error={
                            "code": "EXPIRED_EXECUTION_CLAIM",
                            "message": (
                                "Previous worker claim expired "
                                "without a confirmed outcome."
                            ),
                        },
                        retryable=True,
                        outcome_unknown=True,
                    )

            # Fresh deterministic business validation.

            validation = self.validation_service.validate(
                state,
                recommendation,
            )

            if not validation["success"]:

                return self._finish(
                    claim=claim,
                    status=validation["status"],
                    response=validation,
                    error=validation.get("error"),
                    retryable=validation.get(
                        "retryable", False
                    ),
                )

            payload = self._build_request(
                execution,
                recommendation,
            )

            self._persist_request(
                claim,
                payload,
            )

            # From this point, a lost response may mean
            # the external transaction has committed.

            request_dispatched = True

            if (
                execution["action_type"]
                == "BROADCAST_ADDITIONAL_SUPPLIER"
            ):

                response = self.vms_client.create_broadcast(
                    payload
                )

            else:

                response = self.vms_client.create_notification(
                    payload
                )

            if response["success"]:

                return self._confirm_success(
                    claim,
                    response,
                )

            error = response.get("error") or {}

            outcome_unknown = error.get(
                "outcome_unknown", False
            )

            if outcome_unknown:

                recovered = self._reconcile(execution)

                if recovered["success"]:

                    return self._confirm_success(
                        claim,
                        recovered,
                    )

                return self._finish(
                    claim=claim,
                    status="FAILED",
                    response={
                        "write_response": response,
                        "reconciliation_response": recovered,
                    },
                    error=error,
                    retryable=error.get(
                        "retryable", False
                    ),
                    outcome_unknown=True,
                )

            http_status = error.get("http_status_code")

            status = (
                "BLOCKED"
                if http_status in (403, 409)
                else "FAILED"
            )

            return self._finish(
                claim=claim,
                status=status,
                response=response,
                error=error,
                retryable=error.get(
                    "retryable", False
                ),
            )

        except Exception as exc:

            # Do not expose credentials or sensitive
            # dependency error details.

            return self._finish(
                claim=claim,
                status="FAILED",
                error={
                    "code": "EXECUTION_INTERNAL_ERROR",
                    "message": (
                        "Execution encountered "
                        f"{type(exc).__name__}."
                    ),
                },
                retryable=request_dispatched,
                outcome_unknown=request_dispatched,
            )

    # --------------------------------------------------
    # Execute independent approved actions
    # --------------------------------------------------

    def execute_approved_actions(
        self,
        state: dict,
    ) -> dict:

        results = []
        errors = []

        approved_ids = set(
            state.get("approved_recommendation_ids", [])
        )

        recommendations = [
            item
            for item in state.get("recommendations", [])
            if item.get("recommendation_id") in approved_ids
            and item.get("approval_status") == "APPROVED"
            and item.get("execution_mode") == "AUTOMATED"
        ]

        for recommendation in recommendations:

            try:

                result = self.execute_recommendation(
                    state,
                    recommendation,
                )

                results.append(result)

            except Exception as exc:

                errors.append({
                    "recommendation_id": recommendation.get(
                        "recommendation_id"
                    ),
                    "code": "EXECUTION_PROCESSING_ERROR",
                    "message": type(exc).__name__,
                })

        counts = {}

        for result in results:

            status = result["execution_status"]

            counts[status] = counts.get(status, 0) + 1

        return {
            "workflow_id": state["workflow_id"],
            "client_id": state["client_id"],
            "approved_action_count": len(recommendations),
            "succeeded_count": counts.get("SUCCEEDED", 0),
            "failed_count": counts.get("FAILED", 0),
            "blocked_count": counts.get("BLOCKED", 0),
            "retry_pending_count": counts.get(
                "RETRY_PENDING", 0
            ),
            "in_progress_count": counts.get(
                "IN_PROGRESS", 0
            ),
            "outcome_unknown_count": counts.get(
                "OUTCOME_UNKNOWN", 0
            ),
            "executions": results,
            "errors": errors,
        }
