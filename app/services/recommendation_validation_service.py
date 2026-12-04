
from uuid import uuid4

from app.agents.recommendation_schemas import (
    ActionType,
    AUTOMATED_ACTIONS,
    CorrectiveAction,
)


class RecommendationValidationService:

    def validate(
        self,
        recommendations: list[dict],
        requisition_details: dict,
        candidate_pipeline: dict,
        bottlenecks: list[dict],
        supplier_intelligence: dict,
        policy_intelligence: dict,
    ) -> dict:

        valid_recommendations = []
        rejected_recommendations = []

        seen_actions = set()

        for raw_action in recommendations:

            try:

                action = CorrectiveAction.model_validate(
                    raw_action
                ).model_dump(mode="json")

            except Exception:

                rejected_recommendations.append({
                    "recommendation": raw_action,
                    "errors": [
                        "Invalid corrective action schema."
                    ],
                })

                continue

            errors = self._validate_action(
                action=action,
                requisition_details=(
                    requisition_details
                ),
                candidate_pipeline=candidate_pipeline,
                bottlenecks=bottlenecks,
                supplier_intelligence=(
                    supplier_intelligence
                ),
                policy_intelligence=(
                    policy_intelligence
                ),
            )

            signature = (
                action["action_type"],
                action["target_supplier_id"],
                action["target_user_id"],
            )

            if signature in seen_actions:

                errors.append(
                    "Duplicate corrective action."
                )

            if errors:

                rejected_recommendations.append({
                    "recommendation": action,
                    "errors": errors,
                })

                continue

            seen_actions.add(signature)

            automated = (
                ActionType(action["action_type"])
                in AUTOMATED_ACTIONS
            )

            valid_recommendations.append({
                **action,
                "recommendation_id": str(uuid4()),
                "client_id": requisition_details[
                    "client_id"
                ],
                "requisition_code": (
                    requisition_details[
                        "requisition_code"
                    ]
                ),
                "execution_mode": (
                    "AUTOMATED"
                    if automated
                    else "MANUAL"
                ),
                "approval_required": automated,
                "approval_status": (
                    "PENDING"
                    if automated
                    else "NOT_REQUIRED"
                ),
                "execution_status": (
                    "NOT_STARTED"
                    if automated
                    else "MANUAL_REQUIRED"
                ),
                "validation_status": "VALIDATED",
            })

        return {
            "valid_count": len(
                valid_recommendations
            ),
            "rejected_count": len(
                rejected_recommendations
            ),
            "valid_recommendations": (
                valid_recommendations
            ),
            "rejected_recommendations": (
                rejected_recommendations
            ),
        }

    def _validate_action(
        self,
        action: dict,
        requisition_details: dict,
        candidate_pipeline: dict,
        bottlenecks: list[dict],
        supplier_intelligence: dict,
        policy_intelligence: dict,
    ) -> list[str]:

        errors = []

        action_type = ActionType(
            action["action_type"]
        )

        supplier_id = action[
            "target_supplier_id"
        ]

        user_id = action["target_user_id"]

        client_id = requisition_details["client_id"]

        requisition_code = requisition_details[
            "requisition_code"
        ]

        if (
            requisition_details["requisition_status"]
            != "OPEN"
        ):

            errors.append(
                "Requisition is not open."
            )

        if any(
            item["client_id"] != client_id
            or item["requisition_code"]
            != requisition_code
            for item in bottlenecks
        ):

            errors.append(
                "Bottleneck scope mismatch."
            )

        bottleneck_lookup = {
            item["bottleneck_key"]: item
            for item in bottlenecks
        }

        requested_keys = set(
            action["bottleneck_keys"]
        )

        if not requested_keys.issubset(
            bottleneck_lookup
        ):

            errors.append(
                "Unknown bottleneck reference."
            )

        linked_bottlenecks = [
            bottleneck_lookup[key]
            for key in requested_keys
            if key in bottleneck_lookup
        ]

        policy_evidence = (
            policy_intelligence.get("evidence")
            or {}
        )

        if (
            policy_evidence.get("client_id")
            != client_id
            or policy_evidence.get(
                "requisition_code"
            ) != requisition_code
        ):

            errors.append(
                "Policy evidence scope mismatch."
            )

        valid_source_ids = {
            item["chunk_id"]
            for item in policy_intelligence.get(
                "sources", []
            )
        }

        if not set(
            action["source_chunk_ids"]
        ).issubset(valid_source_ids):

            errors.append(
                "Unknown policy source reference."
            )

        if action_type in AUTOMATED_ACTIONS:

            if not policy_intelligence.get(
                "success"
            ):

                errors.append(
                    "Successful policy analysis required."
                )

            if policy_evidence.get("warnings"):

                errors.append(
                    "Policy retrieval warnings require "
                    "manual investigation."
                )

        if action_type == (
            ActionType.BROADCAST_ADDITIONAL_SUPPLIER
        ):

            errors.extend(
                self._validate_additional_broadcast(
                    supplier_id=supplier_id,
                    user_id=user_id,
                    requisition_details=(
                        requisition_details
                    ),
                    candidate_pipeline=(
                        candidate_pipeline
                    ),
                    bottlenecks=bottlenecks,
                    linked_bottlenecks=(
                        linked_bottlenecks
                    ),
                    supplier_intelligence=(
                        supplier_intelligence
                    ),
                )
            )

        elif action_type == (
            ActionType.SEND_SUPPLIER_REMINDER
        ):

            if user_id is not None:

                errors.append(
                    "Supplier reminder cannot target "
                    "a user ID."
                )

            affected_suppliers = {
                item.get("responsible_supplier_id")
                for item in linked_bottlenecks
                if item["responsible_party"]
                == "SUPPLIER"
            }

            if (
                supplier_id is None
                or supplier_id
                not in affected_suppliers
            ):

                errors.append(
                    "Supplier is not responsible "
                    "for a linked bottleneck."
                )

        elif action_type in {
            ActionType.SEND_MSP_RECRUITER_REMINDER,
            ActionType.SEND_HIRING_MANAGER_REMINDER,
        }:

            expected_party = (
                "MSP_RECRUITER"
                if action_type == (
                    ActionType
                    .SEND_MSP_RECRUITER_REMINDER
                )
                else "HIRING_MANAGER"
            )

            responsible_users = {
                item.get("responsible_user_id")
                for item in linked_bottlenecks
                if item["responsible_party"]
                == expected_party
            }

            if (
                user_id is None
                or user_id not in responsible_users
            ):

                errors.append(
                    "User is not responsible "
                    "for a linked bottleneck."
                )

            if supplier_id is not None:

                errors.append(
                    "User reminder cannot target "
                    "a supplier ID."
                )

        elif action_type == (
            ActionType.RETRY_BROADCAST_DELIVERY
        ):

            if not any(
                item["bottleneck_type"]
                == "BROADCAST_DELIVERY_FAILURE"
                and item.get(
                    "responsible_supplier_id"
                ) == supplier_id
                for item in linked_bottlenecks
            ) or supplier_id is None:

                errors.append(
                    "No matching failed broadcast."
                )

        elif action_type == (
            ActionType.REASSIGN_MSP_RECRUITER
        ):

            if not any(
                item["responsible_party"]
                == "MSP_RECRUITER"
                for item in linked_bottlenecks
            ):

                errors.append(
                    "No linked recruiter bottleneck."
                )

            if (
                user_id is not None
                or supplier_id is not None
            ):

                errors.append(
                    "Manual reassignment must not "
                    "preselect a replacement."
                )

        else:

            if (
                supplier_id is not None
                or user_id is not None
            ):

                errors.append(
                    "Manual escalation or investigation "
                    "must not contain an execution target."
                )

        return errors

    def _validate_additional_broadcast(
        self,
        supplier_id: int | None,
        user_id: int | None,
        requisition_details: dict,
        candidate_pipeline: dict,
        bottlenecks: list[dict],
        linked_bottlenecks: list[dict],
        supplier_intelligence: dict,
    ) -> list[str]:

        errors = []

        if user_id is not None:

            errors.append(
                "Additional broadcast must target "
                "a supplier, not a user."
            )

        if (
            requisition_details["positions"]["open"]
            <= 0
        ):

            errors.append(
                "No open positions available."
            )

        if not any(
            item["bottleneck_type"]
            == "CANDIDATE_SUBMISSION_DELAY"
            and item.get("breached_count", 0) > 0
            for item in linked_bottlenecks
        ):

            errors.append(
                "No linked candidate submission "
                "SLA breach."
            )

        if not any(
            item["bottleneck_type"]
            == "INSUFFICIENT_SUITABLE_CANDIDATES"
            for item in bottlenecks
        ):

            errors.append(
                "Insufficient candidate coverage "
                "has not been established."
            )

        if (
            candidate_pipeline.get(
                "pending_msp_screening", 1
            ) > 0
            or candidate_pipeline.get(
                "pending_hm_review", 1
            ) > 0
        ):

            errors.append(
                "Pending internal reviews require "
                "investigation before additional broadcast."
            )

        evidence = (
            supplier_intelligence.get("evidence")
            or {}
        )

        if (
            evidence.get("client_id")
            != requisition_details["client_id"]
            or evidence.get("requisition_code")
            != requisition_details[
                "requisition_code"
            ]
        ):

            errors.append(
                "Supplier evidence scope mismatch."
            )

        if not supplier_intelligence.get("success"):

            errors.append(
                "Successful supplier intelligence required."
            )

        eligible_ids = evidence.get(
            "additional_eligible_supplier_ids",
            [],
        )

        potential_ids = supplier_intelligence.get(
            "potential_supplier_ids",
            [],
        )

        if (
            supplier_id is None
            or supplier_id not in eligible_ids
            or supplier_id not in potential_ids
        ):

            errors.append(
                "Supplier is not an eligible "
                "additional option."
            )

        supplier = next(
            (
                item
                for item in evidence.get(
                    "suppliers", []
                )
                if item["supplier_id"] == supplier_id
            ),
            None,
        )

        if supplier is None:

            errors.append(
                "Supplier evidence is missing."
            )

        else:

            availability = supplier.get(
                "external_availability", {}
            )

            data = availability.get("data") or {}

            if (
                not supplier.get("is_active")
                or supplier.get("supplier_category")
                != "ADDITIONAL_ELIGIBLE"
                or not availability.get("success")
                or data.get("accepting_new_requests")
                is not True
                or data.get("available_candidates", 0)
                <= 0
            ):

                errors.append(
                    "Supplier availability or eligibility "
                    "conditions are not satisfied."
                )

        return errors
