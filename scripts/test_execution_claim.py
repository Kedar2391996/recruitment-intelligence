from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
from unittest.mock import patch
from uuid import UUID, uuid4

from sqlalchemy import select, func

from app.database.connection import SessionLocal

from app.database.models import (
    CorrectiveActionExecution,
    CorrectiveActionExecutionAttempt,
)

from app.services.corrective_action_execution_service import (
    CorrectiveActionExecutionService,
)


service = CorrectiveActionExecutionService()


def create_test_execution(
    session,
    execution_status="NOT_STARTED",
):

    reference = session.scalar(
        select(CorrectiveActionExecution)
        .where(
            CorrectiveActionExecution.action_type
            == "BROADCAST_ADDITIONAL_SUPPLIER"
        )
        .order_by(
            CorrectiveActionExecution.execution_id
        )
        .limit(1)
    )

    assert reference is not None, (
        "A supplier broadcast execution is required "
        "as reference data."
    )

    recommendation_id = uuid4()

    now = datetime.now(timezone.utc)

    approved_at = now - timedelta(minutes=5)

    snapshot = dict(
        reference.recommendation_snapshot
    )

    snapshot["recommendation_id"] = str(
        recommendation_id
    )

    execution = CorrectiveActionExecution(
        recommendation_id=recommendation_id,
        workflow_id=uuid4(),
        client_id=reference.client_id,
        requisition_id=reference.requisition_id,
        action_type="BROADCAST_ADDITIONAL_SUPPLIER",
        target_supplier_id=reference.target_supplier_id,
        target_user_id=None,
        approved_by=reference.approved_by,
        approved_at=approved_at,
        approval_comments="Temporary regression test",
        recommendation_snapshot=snapshot,
        idempotency_key=recommendation_id,
        execution_status=execution_status,
        attempt_count=0,
        max_attempts=3,
    )

    if execution_status == "SUCCEEDED":

        execution.attempt_count = 1

        execution.started_at = (
            now - timedelta(minutes=1)
        )

        execution.completed_at = now

        execution.execution_result = {
            "success": True,
            "test_record": True,
        }

    session.add(execution)

    session.flush()

    return execution.execution_id


def verify_rollback(execution_id):

    with SessionLocal() as session:

        execution = session.get(
            CorrectiveActionExecution,
            execution_id,
        )

        assert execution is None

        attempt_count = session.scalar(
            select(func.count())
            .select_from(
                CorrectiveActionExecutionAttempt
            )
            .where(
                CorrectiveActionExecutionAttempt.execution_id
                == execution_id
            )
        )

        assert attempt_count == 0


def test_claim_with_rollback():

    with SessionLocal() as session:

        try:

            execution_id = create_test_execution(
                session
            )

            @contextmanager
            def transactional_session():

                yield session

            with patch(
                "app.services."
                "corrective_action_execution_service."
                "SessionLocal.begin",
                side_effect=transactional_session,
            ):

                first = service._claim(
                    execution_id
                )

                assert first["claimed"] is True

                assert (
                    first["execution"]["execution_status"]
                    == "IN_PROGRESS"
                )

                assert (
                    first["execution"]["attempt_count"]
                    == 1
                )

                assert first["recovering"] is False

                UUID(first["claim_token"])

                print(
                    "PASS - Initial execution claim"
                )

                second = service._claim(
                    execution_id
                )

                assert second["claimed"] is False

                assert (
                    second["execution"]["execution_status"]
                    == "IN_PROGRESS"
                )

                assert (
                    second["execution"]["attempt_count"]
                    == 1
                )

                print(
                    "PASS - Duplicate claim prevented"
                )

                attempt = session.get(
                    CorrectiveActionExecutionAttempt,
                    first["attempt_id"],
                )

                assert attempt is not None

                assert attempt.attempt_number == 1

                assert (
                    attempt.attempt_status
                    == "IN_PROGRESS"
                )

                assert (
                    attempt.api_operation
                    == "CREATE_BROADCAST"
                )

                assert attempt.request_payload is None

                print(
                    "PASS - Execution attempt created"
                )

                execution = session.get(
                    CorrectiveActionExecution,
                    execution_id,
                )

                assert execution.claim_token == UUID(
                    first["claim_token"]
                )

                assert (
                    execution.claim_expires_at
                    is not None
                )

                assert (
                    execution.claim_expires_at
                    > datetime.now(timezone.utc)
                )

                print(
                    "PASS - Claim ownership and expiry"
                )

                attempt_count = session.scalar(
                    select(func.count())
                    .select_from(
                        CorrectiveActionExecutionAttempt
                    )
                    .where(
                        CorrectiveActionExecutionAttempt.execution_id
                        == execution_id
                    )
                )

                assert attempt_count == 1

                print(
                    "PASS - No duplicate attempt created"
                )

        finally:

            session.rollback()

    verify_rollback(execution_id)

    print(
        "PASS - Temporary execution and attempt rolled back"
    )


def test_successful_execution_cannot_be_claimed():

    with SessionLocal() as session:

        try:

            execution_id = create_test_execution(
                session,
                execution_status="SUCCEEDED",
            )

            @contextmanager
            def transactional_session():

                yield session

            with patch(
                "app.services."
                "corrective_action_execution_service."
                "SessionLocal.begin",
                side_effect=transactional_session,
            ):

                result = service._claim(
                    execution_id
                )

                assert result["claimed"] is False

                assert (
                    result["execution"]["execution_status"]
                    == "SUCCEEDED"
                )

                assert (
                    result["execution"]["attempt_count"]
                    == 1
                )

                execution = session.get(
                    CorrectiveActionExecution,
                    execution_id,
                )

                assert execution.claim_token is None

                assert execution.claim_expires_at is None

                attempt_count = session.scalar(
                    select(func.count())
                    .select_from(
                        CorrectiveActionExecutionAttempt
                    )
                    .where(
                        CorrectiveActionExecutionAttempt.execution_id
                        == execution_id
                    )
                )

                assert attempt_count == 0

                print(
                    "PASS - Successful execution cannot be reclaimed"
                )

        finally:

            session.rollback()

    verify_rollback(execution_id)

    print(
        "PASS - Temporary successful execution rolled back"
    )


if __name__ == "__main__":

    test_claim_with_rollback()

    test_successful_execution_cannot_be_claimed()

    print()

    print("ALL 8 CLAIM LIFECYCLE CHECKS PASSED")