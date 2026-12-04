
from pathlib import Path


MODEL_PATH = (
    Path(__file__).resolve().parents[1]
    / "app"
    / "database"
    / "models.py"
)


NEW_MODELS = '''

# ============================================================
# CORRECTIVE ACTION EXECUTION
# ============================================================


class CorrectiveActionExecution(Base):

    __tablename__ = "corrective_action_executions"

    execution_id: Mapped[int] = mapped_column(
        BigInteger, Identity(), primary_key=True
    )

    recommendation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), nullable=False
    )

    workflow_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), nullable=False
    )

    client_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("clients.client_id"),
        nullable=False
    )

    requisition_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False
    )

    action_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    target_supplier_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("suppliers.supplier_id"),
        nullable=True
    )

    target_user_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=True
    )

    approved_by: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=False
    )

    approved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    approval_comments: Mapped[str | None] = mapped_column(
        String(2000), nullable=True
    )

    recommendation_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False
    )

    idempotency_key: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), nullable=False
    )

    execution_status: Mapped[str] = mapped_column(
        String(30),
        server_default="NOT_STARTED",
        nullable=False
    )

    attempt_count: Mapped[int] = mapped_column(
        Integer, server_default="0", nullable=False
    )

    max_attempts: Mapped[int] = mapped_column(
        Integer, server_default="3", nullable=False
    )

    next_retry_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    claim_token: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), nullable=True
    )

    claim_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    execution_result: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )

    last_error_code: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    last_error_message: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    __table_args__ = (

        ForeignKeyConstraint(
            ["requisition_id", "client_id"],
            ["requisitions.requisition_id", "requisitions.client_id"],
            name="fk_cae_requisition_client"
        ),

        ForeignKeyConstraint(
            ["client_id", "target_supplier_id"],
            ["client_suppliers.client_id", "client_suppliers.supplier_id"],
            name="fk_cae_client_supplier"
        ),

        UniqueConstraint(
            "recommendation_id",
            name="uq_cae_recommendation"
        ),

        UniqueConstraint(
            "idempotency_key",
            name="uq_cae_idempotency"
        ),

        CheckConstraint(
            "idempotency_key = recommendation_id",
            name="ck_cae_idempotency"
        ),

        CheckConstraint(
            """
            execution_status IN (
                'NOT_STARTED',
                'IN_PROGRESS',
                'RETRY_PENDING',
                'SUCCEEDED',
                'FAILED',
                'BLOCKED',
                'OUTCOME_UNKNOWN'
            )
            """,
            name="ck_cae_status"
        ),

        CheckConstraint(
            """
            (
                action_type IN (
                    'BROADCAST_ADDITIONAL_SUPPLIER',
                    'SEND_SUPPLIER_REMINDER'
                )
                AND target_supplier_id IS NOT NULL
                AND target_user_id IS NULL
            )
            OR
            (
                action_type IN (
                    'SEND_MSP_RECRUITER_REMINDER',
                    'SEND_HIRING_MANAGER_REMINDER'
                )
                AND target_supplier_id IS NULL
                AND target_user_id IS NOT NULL
            )
            """,
            name="ck_cae_action_target"
        ),

        CheckConstraint(
            """
            max_attempts > 0
            AND attempt_count >= 0
            AND attempt_count <= max_attempts
            """,
            name="ck_cae_attempt_count"
        ),

        CheckConstraint(
            """
            jsonb_typeof(recommendation_snapshot) = 'object'
            AND recommendation_snapshot <> '{}'::jsonb
            """,
            name="ck_cae_snapshot"
        ),

        CheckConstraint(
            """
            execution_result IS NULL
            OR jsonb_typeof(execution_result) = 'object'
            """,
            name="ck_cae_result"
        ),

        CheckConstraint(
            """
            (
                execution_status = 'IN_PROGRESS'
                AND claim_token IS NOT NULL
                AND claim_expires_at IS NOT NULL
                AND started_at IS NOT NULL
            )
            OR
            (
                execution_status <> 'IN_PROGRESS'
                AND claim_token IS NULL
                AND claim_expires_at IS NULL
            )
            """,
            name="ck_cae_claim"
        ),

        CheckConstraint(
            """
            (
                execution_status = 'RETRY_PENDING'
                AND next_retry_at IS NOT NULL
                AND attempt_count < max_attempts
            )
            OR
            (
                execution_status <> 'RETRY_PENDING'
                AND next_retry_at IS NULL
            )
            """,
            name="ck_cae_retry"
        ),

        CheckConstraint(
            """
            (
                execution_status IN (
                    'SUCCEEDED', 'FAILED',
                    'BLOCKED', 'OUTCOME_UNKNOWN'
                )
                AND completed_at IS NOT NULL
            )
            OR
            (
                execution_status IN (
                    'NOT_STARTED',
                    'IN_PROGRESS',
                    'RETRY_PENDING'
                )
                AND completed_at IS NULL
            )
            """,
            name="ck_cae_completion"
        ),

        CheckConstraint(
            """
            started_at IS NULL
            OR started_at >= approved_at
            """,
            name="ck_cae_start_time"
        ),

        CheckConstraint(
            """
            completed_at IS NULL
            OR (
                completed_at >= approved_at
                AND (
                    started_at IS NULL
                    OR completed_at >= started_at
                )
            )
            """,
            name="ck_cae_completion_time"
        ),

        CheckConstraint(
            """
            execution_status <> 'SUCCEEDED'
            OR (
                execution_result IS NOT NULL
                AND attempt_count > 0
                AND started_at IS NOT NULL
            )
            """,
            name="ck_cae_success"
        ),

        Index(
            "ix_cae_workflow",
            "workflow_id"
        ),

        Index(
            "ix_cae_client_requisition",
            "client_id",
            "requisition_id"
        ),

        Index(
            "ix_cae_status_retry",
            "execution_status",
            "next_retry_at"
        ),

        Index(
            "ix_cae_status_claim",
            "execution_status",
            "claim_expires_at"
        ),

    )


class CorrectiveActionExecutionAttempt(Base):

    __tablename__ = "corrective_action_execution_attempts"

    attempt_id: Mapped[int] = mapped_column(
        BigInteger, Identity(), primary_key=True
    )

    execution_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("corrective_action_executions.execution_id"),
        nullable=False
    )

    attempt_number: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    attempt_status: Mapped[str] = mapped_column(
        String(30),
        server_default="IN_PROGRESS",
        nullable=False
    )

    api_operation: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    http_status_code: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    request_payload: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )

    response_payload: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )

    error_code: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    error_message: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    is_retryable: Mapped[bool | None] = mapped_column(
        Boolean, nullable=True
    )

    duration_ms: Mapped[int | None] = mapped_column(
        BigInteger, nullable=True
    )

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    __table_args__ = (

        UniqueConstraint(
            "execution_id",
            "attempt_number",
            name="uq_caea_execution_attempt"
        ),

        CheckConstraint(
            "attempt_number > 0",
            name="ck_caea_attempt_number"
        ),

        CheckConstraint(
            """
            attempt_status IN (
                'IN_PROGRESS',
                'SUCCEEDED',
                'FAILED',
                'OUTCOME_UNKNOWN'
            )
            """,
            name="ck_caea_status"
        ),

        CheckConstraint(
            "duration_ms IS NULL OR duration_ms >= 0",
            name="ck_caea_duration"
        ),

        CheckConstraint(
            """
            http_status_code IS NULL
            OR http_status_code BETWEEN 100 AND 599
            """,
            name="ck_caea_http_status"
        ),

        CheckConstraint(
            """
            (
                attempt_status = 'IN_PROGRESS'
                AND completed_at IS NULL
            )
            OR
            (
                attempt_status <> 'IN_PROGRESS'
                AND completed_at IS NOT NULL
                AND completed_at >= started_at
            )
            """,
            name="ck_caea_completion"
        ),

        CheckConstraint(
            """
            request_payload IS NULL
            OR jsonb_typeof(request_payload) = 'object'
            """,
            name="ck_caea_request"
        ),

        CheckConstraint(
            """
            response_payload IS NULL
            OR jsonb_typeof(response_payload) = 'object'
            """,
            name="ck_caea_response"
        ),

        Index(
            "uq_caea_active_attempt",
            "execution_id",
            unique=True,
            postgresql_where=TextClause(
                "attempt_status = 'IN_PROGRESS'"
            )
        ),

    )


class NotificationDelivery(Base):

    __tablename__ = "notification_deliveries"

    notification_id: Mapped[int] = mapped_column(
        BigInteger, Identity(), primary_key=True
    )

    idempotency_key: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), nullable=False
    )

    client_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("clients.client_id"),
        nullable=False
    )

    requisition_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False
    )

    notification_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    recipient_supplier_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("suppliers.supplier_id"),
        nullable=True
    )

    recipient_user_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=True
    )

    notification_channel: Mapped[str] = mapped_column(
        String(20),
        server_default="MOCK",
        nullable=False
    )

    subject: Mapped[str] = mapped_column(
        String(250), nullable=False
    )

    message: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    delivery_status: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    request_fingerprint: Mapped[str] = mapped_column(
        String(64), nullable=False
    )

    delivered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    __table_args__ = (

        UniqueConstraint(
            "idempotency_key",
            name="uq_notification_idempotency"
        ),

        ForeignKeyConstraint(
            ["requisition_id", "client_id"],
            ["requisitions.requisition_id", "requisitions.client_id"],
            name="fk_notification_requisition_client"
        ),

        ForeignKeyConstraint(
            ["client_id", "recipient_supplier_id"],
            ["client_suppliers.client_id", "client_suppliers.supplier_id"],
            name="fk_notification_client_supplier"
        ),

        CheckConstraint(
            """
            (
                notification_type = 'SUPPLIER_REMINDER'
                AND recipient_supplier_id IS NOT NULL
                AND recipient_user_id IS NULL
            )
            OR
            (
                notification_type IN (
                    'MSP_RECRUITER_REMINDER',
                    'HIRING_MANAGER_REMINDER'
                )
                AND recipient_supplier_id IS NULL
                AND recipient_user_id IS NOT NULL
            )
            """,
            name="ck_notification_recipient"
        ),

        CheckConstraint(
            "notification_channel = 'MOCK'",
            name="ck_notification_channel"
        ),

        CheckConstraint(
            """
            (
                delivery_status = 'DELIVERED'
                AND delivered_at IS NOT NULL
            )
            OR
            (
                delivery_status = 'FAILED'
                AND delivered_at IS NULL
            )
            """,
            name="ck_notification_delivery"
        ),

        CheckConstraint(
            "request_fingerprint ~ '^[0-9a-f]{64}$'",
            name="ck_notification_fingerprint"
        ),

        CheckConstraint(
            """
            btrim(subject) <> ''
            AND btrim(message) <> ''
            """,
            name="ck_notification_content"
        ),

        Index(
            "ix_notification_client_requisition",
            "client_id",
            "requisition_id"
        ),

    )
'''


BROADCAST_COLUMNS = '''
    # Corrective action idempotency

    idempotency_key: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), nullable=True
    )

    request_fingerprint: Mapped[str | None] = mapped_column(
        String(64), nullable=True
    )

'''


BROADCAST_CONSTRAINTS = '''
        UniqueConstraint(
            "idempotency_key",
            name="uq_broadcast_idempotency"
        ),

        CheckConstraint(
            """
            (
                idempotency_key IS NULL
                AND request_fingerprint IS NULL
            )
            OR
            (
                idempotency_key IS NOT NULL
                AND request_fingerprint IS NOT NULL
                AND request_fingerprint ~ '^[0-9a-f]{64}$'
                AND broadcast_source = 'AI_RECOMMENDED'
            )
            """,
            name="ck_broadcast_idempotency"
        ),
'''


REQUISITION_CONSTRAINT = '''
        UniqueConstraint(
            "requisition_id",
            "client_id",
            name="uq_requisition_client"
        ),
'''


def replace_once(
    content: str,
    old: str,
    new: str
) -> str:

    if content.count(old) != 1:
        raise RuntimeError(
            f"Expected exactly one occurrence of: {old}"
        )

    return content.replace(old, new, 1)


def modify_class(
    content: str,
    class_name: str,
    next_class_name: str,
    modifier
) -> str:

    start = content.index(
        f"class {class_name}(Base):"
    )

    end = content.index(
        f"class {next_class_name}(Base):",
        start
    )

    original = content[start:end]
    updated = modifier(original)

    return content[:start] + updated + content[end:]


def update_requisition(content: str) -> str:

    return replace_once(
        content,
        "    __table_args__ = (",
        "    __table_args__ = (\n"
        + REQUISITION_CONSTRAINT
    )


def update_broadcast(content: str) -> str:

    content = replace_once(
        content,
        "    # Audit columns",
        BROADCAST_COLUMNS + "    # Audit columns"
    )

    return replace_once(
        content,
        "    __table_args__ = (",
        "    __table_args__ = (\n"
        + BROADCAST_CONSTRAINTS
    )


def main():

    original = MODEL_PATH.read_text(
        encoding="utf-8"
    )

    if "class CorrectiveActionExecution(Base):" in original:
        print(
            "Execution models already exist. "
            "No changes made."
        )
        return

    updated = replace_once(
        original,
        "from typing import Any",
        "from typing import Any\n"
        "from uuid import UUID\n"
        "from sqlalchemy.dialects.postgresql "
        "import UUID as PG_UUID"
    )

    updated = modify_class(
        updated,
        "Requisition",
        "Position",
        update_requisition
    )

    updated = modify_class(
        updated,
        "Broadcast",
        "BroadcastSupplier",
        update_broadcast
    )

    updated = updated.rstrip() + "\n\n" + NEW_MODELS

    # Validate Python syntax before writing anything.
    compile(updated, str(MODEL_PATH), "exec")

    backup_path = MODEL_PATH.with_suffix(
        ".py.execution_backup"
    )

    if backup_path.exists():
        raise RuntimeError(
            "Execution backup already exists. "
            "Inspect it before running this script again."
        )

    backup_path.write_bytes(
        MODEL_PATH.read_bytes()
    )

    MODEL_PATH.write_text(
        updated,
        encoding="utf-8"
    )

    print("PASS - Existing models preserved")
    print("PASS - UUID imports added")
    print("PASS - Requisition constraint added")
    print("PASS - Broadcast idempotency added")
    print("PASS - Three execution models added")
    print("PASS - Python syntax validated")
    print(f"Backup: {backup_path}")
    print(f"Updated: {MODEL_PATH}")


if __name__ == "__main__":
    main()
