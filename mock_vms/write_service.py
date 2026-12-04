
import hashlib
import json

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, func, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.connection import SessionLocal

from app.database.models import (
    Broadcast,
    BroadcastSupplier,
    ClientSupplier,
    CorrectiveActionExecution,
    NotificationDelivery,
    Requisition,
    Specialization,
    Supplier,
    User,
    UserRole,
    Role,
)

from app.repositories.workforce_repository import (
    WorkforceRepository,
)

from app.services.intelligence_service import (
    IntelligenceService,
)

from mock_vms.schemas import (
    BroadcastRequest,
    BroadcastResponse,
    NotificationRequest,
    NotificationResponse,
)


class VMSWriteError(Exception):

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 409,
    ):
        super().__init__(message)

        self.code = code
        self.message = message
        self.status_code = status_code


NOTIFICATION_ACTIONS = {
    "SUPPLIER_REMINDER":
        "SEND_SUPPLIER_REMINDER",

    "MSP_RECRUITER_REMINDER":
        "SEND_MSP_RECRUITER_REMINDER",

    "HIRING_MANAGER_REMINDER":
        "SEND_HIRING_MANAGER_REMINDER",
}


def utc_now() -> datetime:

    return datetime.now(timezone.utc)


def request_fingerprint(request) -> str:

    payload = request.model_dump(mode="json")

    canonical = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )

    return hashlib.sha256(
        canonical.encode("utf-8")
    ).hexdigest()


class VMSWriteService:

    @staticmethod
    def _lock_idempotency_key(
        session: Session,
        key: UUID,
    ):

        lock_id = int.from_bytes(
            hashlib.sha256(key.bytes).digest()[:8],
            byteorder="big",
            signed=True,
        )

        session.execute(
            text(
                "SELECT pg_advisory_xact_lock(:lock_id)"
            ),
            {"lock_id": lock_id},
        )

    @staticmethod
    def _lock_requisition(
        session: Session,
        client_id: int,
        requisition_id: int,
    ):

        requisition = session.scalar(
            select(Requisition)
            .where(
                Requisition.client_id == client_id,
                Requisition.requisition_id
                == requisition_id,
            )
            .with_for_update()
        )

        if requisition is None:

            raise VMSWriteError(
                "REQUISITION_NOT_FOUND",
                "Requisition not found for this client.",
                404,
            )

        if requisition.requisition_status != "OPEN":

            raise VMSWriteError(
                "REQUISITION_NOT_OPEN",
                "Requisition is no longer open.",
            )

        return requisition

    @staticmethod
    def _validate_approval(
        session: Session,
        request,
        action_type: str,
        supplier_id: int | None = None,
        user_id: int | None = None,
    ):

        execution = session.scalar(
            select(CorrectiveActionExecution)
            .where(
                CorrectiveActionExecution.idempotency_key
                == request.idempotency_key
            )
        )

        if execution is None:

            raise VMSWriteError(
                "APPROVED_EXECUTION_NOT_FOUND",
                "No approved execution record exists.",
                403,
            )

        if (
            execution.client_id != request.client_id
            or execution.requisition_id
            != request.requisition_id
            or execution.approved_by
            != request.approved_by
            or execution.action_type != action_type
            or execution.target_supplier_id
            != supplier_id
            or execution.target_user_id != user_id
        ):

            raise VMSWriteError(
                "APPROVAL_SCOPE_MISMATCH",
                "Request does not match the approved action.",
                403,
            )

        snapshot = execution.recommendation_snapshot

        if (
            snapshot.get("approval_status") != "APPROVED"
            or snapshot.get("validation_status")
            != "VALIDATED"
            or snapshot.get("execution_mode")
            != "AUTOMATED"
        ):

            raise VMSWriteError(
                "ACTION_NOT_APPROVED",
                "Action is not approved for execution.",
                403,
            )

        if (
            execution.execution_status != "IN_PROGRESS"
            or execution.claim_expires_at is None
            or execution.claim_expires_at <= utc_now()
        ):

            raise VMSWriteError(
                "EXECUTION_NOT_CLAIMED",
                "Execution does not have an active claim.",
            )

        repository = WorkforceRepository(session)

        approvers = repository.get_users_by_role(
            request.client_id,
            "MSP_MANAGER",
        )

        if not any(
            user["user_id"] == request.approved_by
            for user in approvers
        ):

            raise VMSWriteError(
                "APPROVER_NOT_AUTHORIZED",
                "Approver is no longer authorized.",
                403,
            )

        return execution

    @staticmethod
    def _validate_fingerprint(
        existing_fingerprint: str,
        incoming_fingerprint: str,
    ):

        if existing_fingerprint != incoming_fingerprint:

            raise VMSWriteError(
                "IDEMPOTENCY_CONFLICT",
                "Idempotency key was used with a "
                "different request payload.",
            )

    @staticmethod
    def _get_broadcast(
        session: Session,
        key: UUID,
    ):

        return session.scalar(
            select(Broadcast)
            .where(Broadcast.idempotency_key == key)
        )

    @staticmethod
    def _get_notification(
        session: Session,
        key: UUID,
    ):

        return session.scalar(
            select(NotificationDelivery)
            .where(
                NotificationDelivery.idempotency_key
                == key
            )
        )

    @staticmethod
    def _broadcast_response(
        session: Session,
        broadcast,
        replay: bool,
    ) -> BroadcastResponse:

        row = session.execute(
            select(
                BroadcastSupplier,
                ClientSupplier,
            )
            .join(
                ClientSupplier,
                ClientSupplier.client_supplier_id
                == BroadcastSupplier.client_supplier_id,
            )
            .where(
                BroadcastSupplier.broadcast_id
                == broadcast.broadcast_id
            )
        ).one_or_none()

        if row is None:

            raise VMSWriteError(
                "BROADCAST_RESULT_INCOMPLETE",
                "Broadcast supplier record is missing.",
                500,
            )

        detail, association = row

        return BroadcastResponse(
            idempotency_key=broadcast.idempotency_key,
            client_id=association.client_id,
            requisition_id=broadcast.requisition_id,
            supplier_id=association.supplier_id,
            broadcast_id=broadcast.broadcast_id,
            broadcast_supplier_id=(
                detail.broadcast_supplier_id
            ),
            broadcast_round=broadcast.broadcast_round,
            broadcast_status="BROADCASTED",
            broadcast_at=broadcast.broadcast_at,
            idempotent_replay=replay,
        )

    @staticmethod
    def _notification_response(
        notification,
        replay: bool,
    ) -> NotificationResponse:

        if (
            notification.delivery_status != "DELIVERED"
            or notification.delivered_at is None
        ):

            raise VMSWriteError(
                "NOTIFICATION_NOT_DELIVERED",
                "Notification has no successful delivery.",
            )

        return NotificationResponse(
            idempotency_key=notification.idempotency_key,
            notification_id=notification.notification_id,
            client_id=notification.client_id,
            requisition_id=notification.requisition_id,
            notification_type=notification.notification_type,
            recipient_supplier_id=(
                notification.recipient_supplier_id
            ),
            recipient_user_id=(
                notification.recipient_user_id
            ),
            notification_channel="MOCK",
            delivery_status="DELIVERED",
            delivered_at=notification.delivered_at,
            idempotent_replay=replay,
        )

    @staticmethod
    def _validate_broadcast_conditions(
        session: Session,
        requisition,
        request: BroadcastRequest,
        execution,
        availability_data: dict,
    ):

        service = IntelligenceService(session)

        eligible = service.get_eligible_suppliers(
            request.client_id,
            requisition.requisition_code,
        )

        supplier = next(
            (
                item
                for item in eligible.eligible_suppliers
                if item.supplier_id == request.supplier_id
            ),
            None,
        )

        if supplier is None:

            raise VMSWriteError(
                "SUPPLIER_NOT_ELIGIBLE",
                "Supplier is no longer eligible for "
                "additional distribution.",
            )

        pipeline = service.get_candidate_pipeline(
            request.client_id,
            requisition.requisition_code,
        )

        if (
            pipeline.pending_msp_screening > 0
            or pipeline.pending_hm_review > 0
        ):

            raise VMSWriteError(
                "PENDING_CANDIDATE_REVIEWS",
                "Existing candidate reviews must be "
                "addressed before additional distribution.",
            )

        result = service.get_requisition_bottlenecks(
            request.client_id,
            requisition.requisition_code,
        )

        linked_keys = set(
            execution.recommendation_snapshot.get(
                "bottleneck_keys",
                [],
            )
        )

        submission_breach = any(
            item.bottleneck_type
            == "CANDIDATE_SUBMISSION_DELAY"
            and item.breached_count > 0
            and item.bottleneck_key in linked_keys
            for item in result.bottlenecks
        )

        insufficient_candidates = any(
            item.bottleneck_type
            == "INSUFFICIENT_SUITABLE_CANDIDATES"
            for item in result.bottlenecks
        )

        if not (
            submission_breach
            and insufficient_candidates
        ):

            raise VMSWriteError(
                "BOTTLENECK_NO_LONGER_ACTIONABLE",
                "Current bottlenecks do not justify "
                "additional supplier distribution.",
            )

        specialization = session.get(
            Specialization,
            requisition.specialization_id,
        )

        if (
            specialization is None
            or not specialization.is_active
        ):

            raise VMSWriteError(
                "SPECIALIZATION_NOT_ACTIVE",
                "Required specialization is inactive.",
            )

        availability = availability_data.get(
            (
                supplier.supplier_code,
                specialization.specialization_code,
            )
        )

        if (
            availability is None
            or not availability["accepting_new_requests"]
            or availability["available_candidates"] <= 0
        ):

            raise VMSWriteError(
                "SUPPLIER_UNAVAILABLE",
                "Supplier is not currently available.",
            )

        return supplier

    @staticmethod
    def _validate_notification_recipient(
        session: Session,
        requisition,
        request: NotificationRequest,
        execution,
    ):

        service = IntelligenceService(session)

        details = service.get_requisition_details(
            request.client_id,
            requisition.requisition_code,
        )

        if details.positions.open <= 0:

            raise VMSWriteError(
                "NO_OPEN_POSITIONS",
                "No open positions remain.",
            )

        result = service.get_requisition_bottlenecks(
            request.client_id,
            requisition.requisition_code,
        )

        linked_keys = set(
            execution.recommendation_snapshot.get(
                "bottleneck_keys",
                [],
            )
        )

        linked_bottlenecks = [
            item
            for item in result.bottlenecks
            if item.bottleneck_key in linked_keys
        ]

        if request.notification_type == "SUPPLIER_REMINDER":

            association = session.scalar(
                select(ClientSupplier)
                .join(
                    Supplier,
                    Supplier.supplier_id
                    == ClientSupplier.supplier_id,
                )
                .where(
                    ClientSupplier.client_id
                    == request.client_id,
                    ClientSupplier.supplier_id
                    == request.recipient_supplier_id,
                    ClientSupplier.is_active.is_(True),
                    Supplier.is_active.is_(True),
                )
            )

            if association is None:

                raise VMSWriteError(
                    "SUPPLIER_NOT_ACTIVE",
                    "Supplier association is inactive.",
                )

            detail = session.scalar(
                select(BroadcastSupplier)
                .where(
                    BroadcastSupplier.requisition_id
                    == requisition.requisition_id,
                    BroadcastSupplier.client_supplier_id
                    == association.client_supplier_id,
                    BroadcastSupplier.broadcast_status.in_(
                        ["BROADCASTED", "ACKNOWLEDGED"]
                    ),
                )
            )

            if detail is None:

                raise VMSWriteError(
                    "SUPPLIER_NOT_RESPONSIBLE",
                    "Supplier has no active distribution.",
                )

            responsible = any(
                item.responsible_party == "SUPPLIER"
                and item.responsible_supplier_id
                == request.recipient_supplier_id
                for item in linked_bottlenecks
            )

        elif (
            request.notification_type
            == "MSP_RECRUITER_REMINDER"
        ):

            repository = WorkforceRepository(session)

            recruiters = repository.get_users_by_role(
                request.client_id,
                "MSP_RECRUITER",
            )

            eligible = any(
                user["user_id"]
                == request.recipient_user_id
                for user in recruiters
            )

            responsible = (
                eligible
                and requisition.msp_recruiter_id
                == request.recipient_user_id
                and any(
                    item.responsible_party
                    == "MSP_RECRUITER"
                    and item.responsible_user_id
                    == request.recipient_user_id
                    for item in linked_bottlenecks
                )
            )

        else:

            manager = session.scalar(
                select(User)
                .join(
                    UserRole,
                    UserRole.user_id == User.user_id,
                )
                .join(
                    Role,
                    Role.role_id == UserRole.role_id,
                )
                .where(
                    User.user_id
                    == request.recipient_user_id,
                    User.client_id == request.client_id,
                    User.organization_type == "CLIENT",
                    User.is_active.is_(True),
                    UserRole.is_active.is_(True),
                    Role.is_active.is_(True),
                    Role.organization_type == "CLIENT",
                    Role.role_code == "HIRING_MANAGER",
                )
            )

            responsible = (
                manager is not None
                and any(
                    item.responsible_party
                    == "HIRING_MANAGER"
                    and item.responsible_user_id
                    == request.recipient_user_id
                    for item in linked_bottlenecks
                )
            )

        if not responsible:

            raise VMSWriteError(
                "RECIPIENT_NO_LONGER_RESPONSIBLE",
                "Recipient is no longer responsible "
                "for the approved bottleneck.",
            )

    def create_broadcast(
        self,
        request: BroadcastRequest,
        availability_data: dict,
    ) -> BroadcastResponse:

        fingerprint = request_fingerprint(request)

        try:

            with SessionLocal.begin() as session:

                self._lock_idempotency_key(
                    session,
                    request.idempotency_key,
                )

                existing = self._get_broadcast(
                    session,
                    request.idempotency_key,
                )

                if existing is not None:

                    self._validate_fingerprint(
                        existing.request_fingerprint,
                        fingerprint,
                    )

                    return self._broadcast_response(
                        session,
                        existing,
                        replay=True,
                    )

                if self._get_notification(
                    session,
                    request.idempotency_key,
                ) is not None:

                    raise VMSWriteError(
                        "IDEMPOTENCY_CONFLICT",
                        "Key belongs to a notification.",
                    )

                requisition = self._lock_requisition(
                    session,
                    request.client_id,
                    request.requisition_id,
                )

                execution = self._validate_approval(
                    session,
                    request,
                    action_type=(
                        "BROADCAST_ADDITIONAL_SUPPLIER"
                    ),
                    supplier_id=request.supplier_id,
                )

                supplier = (
                    self._validate_broadcast_conditions(
                        session,
                        requisition,
                        request,
                        execution,
                        availability_data,
                    )
                )

                current_round = session.scalar(
                    select(
                        func.max(Broadcast.broadcast_round)
                    )
                    .where(
                        Broadcast.requisition_id
                        == request.requisition_id
                    )
                )

                now = utc_now()

                broadcast = Broadcast(
                    requisition_id=request.requisition_id,
                    broadcast_round=(current_round or 0) + 1,
                    broadcast_source="AI_RECOMMENDED",
                    broadcast_reason=request.broadcast_reason,
                    broadcast_by=request.approved_by,
                    broadcast_at=now,
                    idempotency_key=request.idempotency_key,
                    request_fingerprint=fingerprint,
                )

                session.add(broadcast)
                session.flush()

                detail = BroadcastSupplier(
                    broadcast_id=broadcast.broadcast_id,
                    requisition_id=request.requisition_id,
                    client_supplier_id=(
                        supplier.client_supplier_id
                    ),
                    broadcast_status="BROADCASTED",
                    broadcast_at=now,
                    delivery_attempts=1,
                )

                session.add(detail)
                session.flush()

                return self._broadcast_response(
                    session,
                    broadcast,
                    replay=False,
                )

        except IntegrityError as exc:

            raise VMSWriteError(
                "BROADCAST_INTEGRITY_CONFLICT",
                "Broadcast transaction conflicted "
                "with existing database records.",
            ) from exc

    def create_notification(
        self,
        request: NotificationRequest,
    ) -> NotificationResponse:

        fingerprint = request_fingerprint(request)

        try:

            with SessionLocal.begin() as session:

                self._lock_idempotency_key(
                    session,
                    request.idempotency_key,
                )

                existing = self._get_notification(
                    session,
                    request.idempotency_key,
                )

                if existing is not None:

                    self._validate_fingerprint(
                        existing.request_fingerprint,
                        fingerprint,
                    )

                    return self._notification_response(
                        existing,
                        replay=True,
                    )

                if self._get_broadcast(
                    session,
                    request.idempotency_key,
                ) is not None:

                    raise VMSWriteError(
                        "IDEMPOTENCY_CONFLICT",
                        "Key belongs to a broadcast.",
                    )

                requisition = self._lock_requisition(
                    session,
                    request.client_id,
                    request.requisition_id,
                )

                execution = self._validate_approval(
                    session,
                    request,
                    action_type=NOTIFICATION_ACTIONS[
                        request.notification_type
                    ],
                    supplier_id=(
                        request.recipient_supplier_id
                    ),
                    user_id=request.recipient_user_id,
                )

                self._validate_notification_recipient(
                    session,
                    requisition,
                    request,
                    execution,
                )

                notification = NotificationDelivery(
                    idempotency_key=request.idempotency_key,
                    client_id=request.client_id,
                    requisition_id=request.requisition_id,
                    notification_type=request.notification_type,
                    recipient_supplier_id=(
                        request.recipient_supplier_id
                    ),
                    recipient_user_id=(
                        request.recipient_user_id
                    ),
                    notification_channel="MOCK",
                    subject=request.subject,
                    message=request.message,
                    delivery_status="DELIVERED",
                    request_fingerprint=fingerprint,
                    delivered_at=utc_now(),
                )

                session.add(notification)
                session.flush()

                return self._notification_response(
                    notification,
                    replay=False,
                )

        except IntegrityError as exc:

            raise VMSWriteError(
                "NOTIFICATION_INTEGRITY_CONFLICT",
                "Notification transaction conflicted "
                "with existing database records.",
            ) from exc

    def reconcile_broadcast(
        self,
        key: UUID,
        client_id: int,
    ) -> BroadcastResponse:

        with SessionLocal() as session:

            broadcast = self._get_broadcast(
                session,
                key,
            )

            if broadcast is not None:

                result = self._broadcast_response(
                    session,
                    broadcast,
                    replay=True,
                )

                if result.client_id == client_id:

                    return result

            raise VMSWriteError(
                "BROADCAST_NOT_FOUND",
                "No completed broadcast found.",
                404,
            )

    def reconcile_notification(
        self,
        key: UUID,
        client_id: int,
    ) -> NotificationResponse:

        with SessionLocal() as session:

            notification = self._get_notification(
                session,
                key,
            )

            if (
                notification is None
                or notification.client_id != client_id
            ):

                raise VMSWriteError(
                    "NOTIFICATION_NOT_FOUND",
                    "No completed notification found.",
                    404,
                )

            return self._notification_response(
                notification,
                replay=True,
            )
