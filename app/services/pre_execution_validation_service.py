
from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import ValidationError
from sqlalchemy import select, or_
from sqlalchemy.exc import OperationalError, InterfaceError

from app.database.connection import SessionLocal

from app.database.models import (
    Client,
    ClientSupplier,
    Supplier,
    Specialization,
    Requisition,
    BroadcastSupplier,
    KnowledgeDocument,
    KnowledgeChunk,
    User,
    UserRole,
    Role,
)

from app.agents.recommendation_schemas import (
    ActionType,
    AUTOMATED_ACTIONS,
    CorrectiveAction,
)

from app.tools.recruitment_tools import (
    get_requisition_details,
    get_candidate_pipeline,
    get_requisition_bottlenecks,
)

from app.tools.supplier_tools import (
    get_eligible_suppliers,
)

from app.tools.workforce_tools import (
    get_authorized_approvers,
    get_eligible_recruiters,
)

from app.tools.vms_tools import (
    get_external_supplier_availability,
)


class PreExecutionValidationService:

    # --------------------------------------------------
    # Standard validation responses
    # --------------------------------------------------

    @staticmethod
    def _blocked(
        code: str,
        message: str,
    ) -> dict:

        return {
            "success": False,
            "status": "BLOCKED",
            "retryable": False,
            "data": None,
            "error": {
                "code": code,
                "message": message,
            },
        }

    @staticmethod
    def _retryable(
        code: str,
        message: str,
    ) -> dict:

        return {
            "success": False,
            "status": "RETRYABLE",
            "retryable": True,
            "data": None,
            "error": {
                "code": code,
                "message": message,
            },
        }

    @staticmethod
    def _valid(data: dict) -> dict:

        return {
            "success": True,
            "status": "VALID",
            "retryable": False,
            "data": data,
            "error": None,
        }

    # --------------------------------------------------
    # Main validation entry point
    # --------------------------------------------------

    def validate(
        self,
        workflow_state: dict,
        recommendation: dict,
    ) -> dict:

        try:

            return self._validate(
                workflow_state,
                recommendation,
            )

        except (
            OperationalError,
            InterfaceError,
        ):

            return self._retryable(
                "DATABASE_UNAVAILABLE",
                "Unable to access current recruitment data.",
            )

        except (
            ValidationError,
            ValueError,
            KeyError,
            TypeError,
        ):

            return self._blocked(
                "INVALID_EXECUTION_CONTEXT",
                "Invalid or incomplete execution context.",
            )

    # --------------------------------------------------
    # Validate approved recommendation
    # --------------------------------------------------

    def _validate(
        self,
        state: dict,
        recommendation: dict,
    ) -> dict:

        recommendation_id = str(
            UUID(recommendation["recommendation_id"])
        )

        workflow_id = str(
            UUID(state["workflow_id"])
        )

        client_id = state["client_id"]

        requisition_code = state[
            "requisition_code"
        ]

        if (
            type(client_id) is not int
            or client_id <= 0
        ):

            return self._blocked(
                "INVALID_CLIENT",
                "Invalid workflow client.",
            )

        # The supplied recommendation must match
        # the persisted workflow recommendation.

        stored_recommendations = [
            item
            for item in state.get(
                "recommendations", []
            )
            if item.get("recommendation_id")
            == recommendation_id
        ]

        if (
            len(stored_recommendations) != 1
            or stored_recommendations[0]
            != recommendation
        ):

            return self._blocked(
                "RECOMMENDATION_MISMATCH",
                "Recommendation does not match workflow state.",
            )

        # Extract only fields belonging to the
        # original corrective action schema.

        action = CorrectiveAction.model_validate({
            field: recommendation[field]
            for field in CorrectiveAction.model_fields
            if field in recommendation
        })

        if action.action_type not in AUTOMATED_ACTIONS:

            return self._blocked(
                "MANUAL_ACTION",
                "Manual recommendations cannot be executed.",
            )

        if (
            recommendation.get("client_id")
            != client_id
            or recommendation.get("requisition_code")
            != requisition_code
        ):

            return self._blocked(
                "RECOMMENDATION_SCOPE_MISMATCH",
                "Recommendation scope does not match workflow.",
            )

        if (
            recommendation.get("execution_mode")
            != "AUTOMATED"
            or recommendation.get("validation_status")
            != "VALIDATED"
            or recommendation.get("approval_required")
            is not True
            or recommendation.get("approval_status")
            != "APPROVED"
        ):

            return self._blocked(
                "RECOMMENDATION_NOT_APPROVED",
                "A validated human-approved action is required.",
            )

        if state.get("approval_status") not in {
            "APPROVED",
            "PARTIALLY_APPROVED",
        }:

            return self._blocked(
                "WORKFLOW_NOT_APPROVED",
                "Workflow approval is incomplete.",
            )

        if recommendation_id not in state.get(
            "approved_recommendation_ids", []
        ):

            return self._blocked(
                "APPROVAL_REFERENCE_MISSING",
                "Recommendation is missing from approved actions.",
            )

        if recommendation_id in state.get(
            "rejected_recommendation_ids", []
        ):

            return self._blocked(
                "CONFLICTING_APPROVAL",
                "Recommendation has conflicting approval decisions.",
            )

        approved_by = recommendation.get(
            "approval_decided_by"
        )

        if (
            type(approved_by) is not int
            or approved_by <= 0
            or state.get("approved_by")
            != approved_by
        ):

            return self._blocked(
                "INVALID_APPROVER",
                "Invalid recommendation approver.",
            )

        approved_at = datetime.fromisoformat(
            recommendation["approval_decided_at"]
        )

        if (
            approved_at.tzinfo is None
            or approved_at.utcoffset() is None
            or approved_at > datetime.now(
                approved_at.tzinfo
            )
        ):

            return self._blocked(
                "INVALID_APPROVAL_TIMESTAMP",
                "Invalid approval timestamp.",
            )

        decisions = [
            item
            for item in state.get(
                "approval_decisions", []
            )
            if item.get("recommendation_id")
            == recommendation_id
        ]

        if len(decisions) != 1:

            return self._blocked(
                "APPROVAL_DECISION_MISSING",
                "Exactly one approval decision is required.",
            )

        decision = decisions[0]

        if (
            decision.get("decision") != "APPROVED"
            or decision.get("decided_by")
            != approved_by
            or decision.get("decided_at")
            != recommendation.get(
                "approval_decided_at"
            )
            or decision.get("comments")
            != recommendation.get(
                "approval_comments"
            )
        ):

            return self._blocked(
                "APPROVAL_DECISION_MISMATCH",
                "Approval decision does not match recommendation.",
            )

        # --------------------------------------------------
        # Fresh approver authorization
        # --------------------------------------------------

        approvers = get_authorized_approvers(
            client_id
        )

        authorized_ids = {
            item["user_id"]
            for item in approvers.get(
                "authorized_approvers", []
            )
        }

        if approved_by not in authorized_ids:

            return self._blocked(
                "APPROVER_NOT_AUTHORIZED",
                "Approver is no longer authorized for this client.",
            )

        # --------------------------------------------------
        # Current requisition and policy data
        # --------------------------------------------------

        with SessionLocal() as session:

            client = session.scalar(
                select(Client).where(
                    Client.client_id == client_id,
                    Client.is_active.is_(True),
                )
            )

            if client is None:

                return self._blocked(
                    "CLIENT_NOT_ACTIVE",
                    "Client is missing or inactive.",
                )

            requisition = session.scalar(
                select(Requisition).where(
                    Requisition.client_id
                    == client_id,
                    Requisition.requisition_code
                    == requisition_code,
                )
            )

            if requisition is None:

                return self._blocked(
                    "REQUISITION_NOT_FOUND",
                    "Requisition does not exist.",
                )

            if requisition.requisition_status != "OPEN":

                return self._blocked(
                    "REQUISITION_NOT_OPEN",
                    "Requisition is no longer open.",
                )

            requisition_id = requisition.requisition_id

            recruiter_id = requisition.msp_recruiter_id

            specialization_id = (
                requisition.specialization_id
            )

            effective_date = datetime.now(
                ZoneInfo(client.timezone)
            ).date()

            policy_result = self._validate_policy_sources(
                session=session,
                state=state,
                client_id=client_id,
                requisition_code=requisition_code,
                source_chunk_ids=action.source_chunk_ids,
                effective_date=effective_date,
            )

            if not policy_result["success"]:

                return policy_result

        # --------------------------------------------------
        # Fresh recruitment evidence
        # --------------------------------------------------

        details = get_requisition_details(
            client_id,
            requisition_code,
        )

        if (
            details["client_id"] != client_id
            or details["requisition_code"]
            != requisition_code
            or details["requisition_status"] != "OPEN"
        ):

            return self._blocked(
                "REQUISITION_STATE_CHANGED",
                "Requisition is no longer actionable.",
            )

        if details["positions"]["open"] <= 0:

            return self._blocked(
                "NO_OPEN_POSITIONS",
                "No open positions remain.",
            )

        pipeline = get_candidate_pipeline(
            client_id,
            requisition_code,
        )

        bottleneck_result = (
            get_requisition_bottlenecks(
                client_id,
                requisition_code,
            )
        )

        bottlenecks = (
            bottleneck_result
            if isinstance(bottleneck_result, list)
            else bottleneck_result["bottlenecks"]
        )

        if any(
            item["client_id"] != client_id
            or item["requisition_code"]
            != requisition_code
            for item in bottlenecks
        ):

            return self._blocked(
                "BOTTLENECK_SCOPE_MISMATCH",
                "Current bottleneck evidence has invalid scope.",
            )

        current_lookup = {
            item["bottleneck_key"]: item
            for item in bottlenecks
        }

        requested_keys = set(
            action.bottleneck_keys
        )

        if not requested_keys.issubset(
            current_lookup
        ):

            return self._blocked(
                "BOTTLENECK_STATE_CHANGED",
                "One or more linked bottlenecks no longer exist.",
            )

        linked_bottlenecks = [
            current_lookup[key]
            for key in sorted(requested_keys)
        ]

        # --------------------------------------------------
        # Action-specific validation
        # --------------------------------------------------

        if action.action_type == (
            ActionType.BROADCAST_ADDITIONAL_SUPPLIER
        ):

            action_result = self._validate_broadcast(
                action=action,
                client_id=client_id,
                requisition_code=requisition_code,
                specialization_id=specialization_id,
                pipeline=pipeline,
                bottlenecks=bottlenecks,
                linked_bottlenecks=linked_bottlenecks,
            )

        else:

            action_result = self._validate_reminder(
                action=action,
                client_id=client_id,
                requisition_id=requisition_id,
                recruiter_id=recruiter_id,
                linked_bottlenecks=linked_bottlenecks,
            )

        if not action_result["success"]:

            return action_result

        return self._valid({
            "workflow_id": workflow_id,
            "recommendation_id": recommendation_id,
            "idempotency_key": recommendation_id,
            "client_id": client_id,
            "requisition_id": requisition_id,
            "requisition_code": requisition_code,
            "action_type": action.action_type.value,
            "target_supplier_id": action.target_supplier_id,
            "target_user_id": action.target_user_id,
            "approved_by": approved_by,
            "approved_at": approved_at.isoformat(),
            "approval_comments": recommendation.get(
                "approval_comments"
            ),
            "source_chunk_ids": action.source_chunk_ids,
            "policy_sources": policy_result["data"],
            "linked_bottlenecks": linked_bottlenecks,
            "action_evidence": action_result["data"],
            "validated_at": datetime.now(
                ZoneInfo("UTC")
            ).isoformat(),
        })

    # --------------------------------------------------
    # Policy citation validation
    # --------------------------------------------------

    def _validate_policy_sources(
        self,
        session,
        state: dict,
        client_id: int,
        requisition_code: str,
        source_chunk_ids: list[int],
        effective_date,
    ) -> dict:

        policy = state.get(
            "policy_intelligence", {}
        )

        evidence = policy.get("evidence") or {}

        if (
            not policy.get("success")
            or evidence.get("client_id") != client_id
            or evidence.get("requisition_code")
            != requisition_code
            or evidence.get("warnings")
        ):

            return self._blocked(
                "INVALID_POLICY_EVIDENCE",
                "Successful scoped policy evidence is required.",
            )

        requested_ids = set(source_chunk_ids)

        original_ids = {
            item["chunk_id"]
            for item in policy.get("sources", [])
        }

        if (
            not requested_ids
            or any(
                chunk_id <= 0
                for chunk_id in requested_ids
            )
            or not requested_ids.issubset(original_ids)
        ):

            return self._blocked(
                "INVALID_POLICY_CITATION",
                "Policy citation was not part of approved evidence.",
            )

        statement = (
            select(
                KnowledgeChunk.chunk_id,
                KnowledgeDocument.document_id,
                KnowledgeDocument.document_code,
                KnowledgeDocument.document_title,
                KnowledgeDocument.version,
                KnowledgeDocument.effective_from,
                KnowledgeDocument.effective_to,
            )
            .join(
                KnowledgeDocument,
                KnowledgeChunk.document_id
                == KnowledgeDocument.document_id,
            )
            .where(
                KnowledgeChunk.chunk_id.in_(
                    requested_ids
                ),
                KnowledgeDocument.client_id
                == client_id,
                KnowledgeDocument.is_active.is_(True),
                KnowledgeDocument.effective_from
                <= effective_date,
                or_(
                    KnowledgeDocument.effective_to.is_(None),
                    KnowledgeDocument.effective_to
                    >= effective_date,
                ),
            )
        )

        rows = session.execute(
            statement
        ).mappings().all()

        valid_ids = {
            row["chunk_id"]
            for row in rows
        }

        if valid_ids != requested_ids:

            return self._blocked(
                "POLICY_SOURCE_NO_LONGER_VALID",
                "A cited policy is missing, inactive, expired "
                "or outside the client scope.",
            )

        sources = []

        for row in rows:

            # Block ambiguous policy versions.
            # Only one effective active version of a
            # document code should be applicable.

            effective_documents = session.scalars(
                select(
                    KnowledgeDocument.document_id
                ).where(
                    KnowledgeDocument.client_id
                    == client_id,
                    KnowledgeDocument.document_code
                    == row["document_code"],
                    KnowledgeDocument.is_active.is_(True),
                    KnowledgeDocument.effective_from
                    <= effective_date,
                    or_(
                        KnowledgeDocument.effective_to.is_(None),
                        KnowledgeDocument.effective_to
                        >= effective_date,
                    ),
                )
            ).all()

            if set(effective_documents) != {
                row["document_id"]
            }:

                return self._blocked(
                    "AMBIGUOUS_POLICY_VERSION",
                    "Multiple active effective policy versions exist.",
                )

            sources.append({
                "chunk_id": row["chunk_id"],
                "document_id": row["document_id"],
                "document_code": row["document_code"],
                "document_title": row["document_title"],
                "version": row["version"],
                "effective_from": (
                    row["effective_from"].isoformat()
                ),
                "effective_to": (
                    row["effective_to"].isoformat()
                    if row["effective_to"]
                    else None
                ),
            })

        return self._valid(sources)

    # --------------------------------------------------
    # Additional supplier broadcast validation
    # --------------------------------------------------

    def _validate_broadcast(
        self,
        action,
        client_id: int,
        requisition_code: str,
        specialization_id: int,
        pipeline: dict,
        bottlenecks: list[dict],
        linked_bottlenecks: list[dict],
    ) -> dict:

        supplier_id = action.target_supplier_id

        if (
            supplier_id is None
            or action.target_user_id is not None
        ):

            return self._blocked(
                "INVALID_BROADCAST_TARGET",
                "Broadcast must target a supplier.",
            )

        if not any(
            item["bottleneck_type"]
            == "CANDIDATE_SUBMISSION_DELAY"
            and item.get("breached_count", 0) > 0
            for item in linked_bottlenecks
        ):

            return self._blocked(
                "SUBMISSION_BREACH_RESOLVED",
                "No linked candidate submission SLA breach remains.",
            )

        if not any(
            item["bottleneck_type"]
            == "INSUFFICIENT_SUITABLE_CANDIDATES"
            for item in bottlenecks
        ):

            return self._blocked(
                "CANDIDATE_SHORTAGE_RESOLVED",
                "Insufficient candidate coverage no longer exists.",
            )

        if (
            pipeline.get("pending_msp_screening") != 0
            or pipeline.get("pending_hm_review") != 0
        ):

            return self._blocked(
                "INTERNAL_REVIEW_PENDING",
                "Pending internal reviews require investigation.",
            )

        eligible_result = get_eligible_suppliers(
            client_id,
            requisition_code,
        )

        eligible_supplier = next(
            (
                item
                for item in eligible_result[
                    "eligible_suppliers"
                ]
                if item["supplier_id"] == supplier_id
            ),
            None,
        )

        if eligible_supplier is None:

            return self._blocked(
                "SUPPLIER_NO_LONGER_ELIGIBLE",
                "Supplier is no longer eligible for additional distribution.",
            )

        with SessionLocal() as session:

            specialization_code = session.scalar(
                select(
                    Specialization.specialization_code
                ).where(
                    Specialization.specialization_id
                    == specialization_id,
                    Specialization.is_active.is_(True),
                )
            )

        if specialization_code is None:

            return self._blocked(
                "SPECIALIZATION_NOT_ACTIVE",
                "Requisition specialization is inactive.",
            )

        availability = (
            get_external_supplier_availability(
                client_id,
                eligible_supplier["supplier_code"],
                specialization_code,
            )
        )

        if not availability["success"]:

            error = availability.get("error") or {}

            if error.get("retryable"):

                return self._retryable(
                    error.get(
                        "code",
                        "VMS_UNAVAILABLE",
                    ),
                    error.get(
                        "message",
                        "Supplier availability check failed.",
                    ),
                )

            return self._blocked(
                error.get(
                    "code",
                    "SUPPLIER_AVAILABILITY_FAILED",
                ),
                error.get(
                    "message",
                    "Unable to confirm supplier availability.",
                ),
            )

        data = availability["data"]

        if (
            data.get("accepting_new_requests")
            is not True
            or data.get("available_candidates", 0) <= 0
        ):

            return self._blocked(
                "SUPPLIER_NOT_AVAILABLE",
                "Supplier is not currently accepting suitable requests.",
            )

        return self._valid({
            "supplier": eligible_supplier,
            "specialization_code": specialization_code,
            "external_availability": data,
        })

    # --------------------------------------------------
    # Reminder validation
    # --------------------------------------------------

    def _validate_reminder(
        self,
        action,
        client_id: int,
        requisition_id: int,
        recruiter_id: int | None,
        linked_bottlenecks: list[dict],
    ) -> dict:

        supplier_id = action.target_supplier_id

        user_id = action.target_user_id

        if action.action_type == (
            ActionType.SEND_SUPPLIER_REMINDER
        ):

            if supplier_id is None or user_id is not None:

                return self._blocked(
                    "INVALID_REMINDER_TARGET",
                    "Supplier reminder requires a supplier target.",
                )

            if not any(
                item["responsible_party"] == "SUPPLIER"
                and item.get("responsible_supplier_id")
                == supplier_id
                for item in linked_bottlenecks
            ):

                return self._blocked(
                    "SUPPLIER_NOT_RESPONSIBLE",
                    "Supplier is no longer responsible for a linked bottleneck.",
                )

            with SessionLocal() as session:

                statement = (
                    select(Supplier.supplier_id)
                    .join(
                        ClientSupplier,
                        ClientSupplier.supplier_id
                        == Supplier.supplier_id,
                    )
                    .join(
                        BroadcastSupplier,
                        BroadcastSupplier.client_supplier_id
                        == ClientSupplier.client_supplier_id,
                    )
                    .where(
                        Supplier.supplier_id == supplier_id,
                        Supplier.is_active.is_(True),
                        ClientSupplier.client_id == client_id,
                        ClientSupplier.is_active.is_(True),
                        BroadcastSupplier.requisition_id
                        == requisition_id,
                        BroadcastSupplier.broadcast_status.in_(
                            [
                                "BROADCASTED",
                                "ACKNOWLEDGED",
                            ]
                        ),
                    )
                )

                eligible_id = session.scalar(
                    statement
                )

            if eligible_id is None:

                return self._blocked(
                    "SUPPLIER_REMINDER_NOT_ELIGIBLE",
                    "Supplier association or broadcast is no longer active.",
                )

            return self._valid({
                "notification_type": "SUPPLIER_REMINDER",
                "recipient_supplier_id": supplier_id,
                "recipient_user_id": None,
            })

        if user_id is None or supplier_id is not None:

            return self._blocked(
                "INVALID_REMINDER_TARGET",
                "User reminder requires a user target.",
            )

        expected_party = (
            "MSP_RECRUITER"
            if action.action_type
            == ActionType.SEND_MSP_RECRUITER_REMINDER
            else "HIRING_MANAGER"
        )

        if not any(
            item["responsible_party"] == expected_party
            and item.get("responsible_user_id") == user_id
            for item in linked_bottlenecks
        ):

            return self._blocked(
                "USER_NOT_RESPONSIBLE",
                "User is no longer responsible for a linked bottleneck.",
            )

        if expected_party == "MSP_RECRUITER":

            recruiters = get_eligible_recruiters(
                client_id
            )

            eligible_ids = {
                item["user_id"]
                for item in recruiters[
                    "eligible_recruiters"
                ]
            }

            if (
                user_id != recruiter_id
                or user_id not in eligible_ids
            ):

                return self._blocked(
                    "RECRUITER_NOT_ELIGIBLE",
                    "Recruiter is no longer assigned or eligible.",
                )

        else:

            with SessionLocal() as session:

                statement = (
                    select(User.user_id)
                    .join(
                        UserRole,
                        UserRole.user_id == User.user_id,
                    )
                    .join(
                        Role,
                        Role.role_id == UserRole.role_id,
                    )
                    .where(
                        User.user_id == user_id,
                        User.client_id == client_id,
                        User.organization_type == "CLIENT",
                        User.is_active.is_(True),
                        Role.role_code == "HIRING_MANAGER",
                        Role.organization_type == "CLIENT",
                        Role.is_active.is_(True),
                    )
                )

                eligible_id = session.scalar(
                    statement
                )

            if eligible_id is None:

                return self._blocked(
                    "HIRING_MANAGER_NOT_ELIGIBLE",
                    "Hiring manager is no longer active or authorized.",
                )

        return self._valid({
            "notification_type": (
                f"{expected_party}_REMINDER"
            ),
            "recipient_supplier_id": None,
            "recipient_user_id": user_id,
        })
