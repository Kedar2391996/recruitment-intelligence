
import json

from copy import deepcopy

from app.agents.root_cause_agent import (
    RootCauseAgent,
)

from app.agents.supplier_intelligence_agent import (
    SupplierIntelligenceAgent,
)

from app.agents.policy_intelligence_agent import (
    PolicyIntelligenceAgent,
)

from app.agents.recommendation_agent import (
    RecommendationAgent,
)

from app.services.recommendation_validation_service import (
    RecommendationValidationService,
)

from app.workflows.recruitment_graph import (
    recruitment_graph,
)


def main():

    print("=" * 70)
    print("RECOMMENDATION AGENT TESTING")
    print("=" * 70)

    state = recruitment_graph.invoke({
        "client_id": 2,
        "requisition_code": "REQ0004",
        "trigger_type": "MANUAL",
    })

    details = state["requisition_details"]
    pipeline = state["candidate_pipeline"]
    bottlenecks = state["bottlenecks"]

    assert state["bottleneck_count"] > 0

    print("PASS - Recruitment evidence loaded")

    root_cause = RootCauseAgent().analyze(
        requisition_details=details,
        candidate_pipeline=pipeline,
        bottlenecks=bottlenecks,
    )

    assert root_cause["success"], root_cause

    print("PASS - Root cause analysis completed")

    supplier = SupplierIntelligenceAgent().analyze(
        client_id=2,
        requisition_details=details,
        candidate_pipeline=pipeline,
        bottlenecks=bottlenecks,
        root_cause_analysis=root_cause["analysis"],
    )

    assert supplier["success"], supplier

    print("PASS - Supplier intelligence completed")

    policy = PolicyIntelligenceAgent().analyze(
        client_id=2,
        requisition_details=details,
        bottlenecks=bottlenecks,
        root_cause_analysis=root_cause["analysis"],
        supplier_intelligence=supplier,
    )

    assert policy["success"], policy

    print("PASS - Policy intelligence completed")

    agent = RecommendationAgent()

    result = agent.recommend(
        requisition_details=details,
        candidate_pipeline=pipeline,
        bottlenecks=bottlenecks,
        root_cause_analysis=root_cause,
        supplier_intelligence=supplier,
        policy_intelligence=policy,
    )

    assert result["success"], result

    print("PASS - Recommendation generation completed")

    print("\nModel:", result["model"])
    print("Token usage:", result["usage"])
    print("Model attempts:", result["attempts"])

    print("\nGenerated recommendations:")

    print(
        json.dumps(
            result["recommendations"],
            indent=2,
            ensure_ascii=False,
        )
    )

    print("\nValidation result:")

    print(
        json.dumps(
            result["validation_result"],
            indent=2,
            ensure_ascii=False,
        )
    )

    assert result["recommendations"], result

    print("PASS - Valid recommendations available")

    broadcasts = [
        item
        for item in result["recommendations"]
        if item["action_type"]
        == "BROADCAST_ADDITIONAL_SUPPLIER"
    ]

    assert broadcasts, (
        "Expected additional supplier broadcast "
        "recommendation was not generated."
    )

    assert all(
        item["target_supplier_id"] == 5
        for item in broadcasts
    )

    print("PASS - Correct additional supplier selected")

    assert all(
        item["approval_required"]
        and item["approval_status"] == "PENDING"
        and item["execution_status"] == "NOT_STARTED"
        for item in broadcasts
    )

    print("PASS - Human approval enforced")

    validator = RecommendationValidationService()

    validation_inputs = {
        "requisition_details": details,
        "candidate_pipeline": pipeline,
        "bottlenecks": bottlenecks,
        "supplier_intelligence": supplier,
        "policy_intelligence": policy,
    }

    # Use original LLM action without generated
    # workflow metadata for validation tests.

    original_action = next(
        item
        for item in result["analysis"][
            "recommendations"
        ]
        if item["action_type"]
        == "BROADCAST_ADDITIONAL_SUPPLIER"
        and item["target_supplier_id"] == 5
    )

    # Existing supplier rejection

    invalid_action = deepcopy(original_action)

    invalid_action["target_supplier_id"] = 2

    invalid = validator.validate(
        recommendations=[invalid_action],
        **validation_inputs,
    )

    assert invalid["valid_count"] == 0
    assert invalid["rejected_count"] == 1

    print("PASS - Existing supplier rejected")

    # Pending internal screening

    pending_pipeline = deepcopy(pipeline)

    pending_pipeline["pending_msp_screening"] = 2

    invalid = validator.validate(
        recommendations=[original_action],
        **{
            **validation_inputs,
            "candidate_pipeline": pending_pipeline,
        },
    )

    assert invalid["valid_count"] == 0

    print("PASS - Internal review safeguard")

    # Unknown policy citation

    invalid_action = deepcopy(original_action)

    invalid_action["source_chunk_ids"] = [
        999999999
    ]

    invalid = validator.validate(
        recommendations=[invalid_action],
        **validation_inputs,
    )

    assert invalid["valid_count"] == 0

    print("PASS - Fabricated policy reference rejected")

    # Duplicate recommendations

    duplicate = validator.validate(
        recommendations=[
            original_action,
            original_action,
        ],
        **validation_inputs,
    )

    assert duplicate["valid_count"] == 1
    assert duplicate["rejected_count"] == 1

    print("PASS - Duplicate recommendation rejected")

    # Closed requisition

    closed_details = deepcopy(details)

    closed_details["requisition_status"] = "CLOSED"

    invalid = validator.validate(
        recommendations=[original_action],
        **{
            **validation_inputs,
            "requisition_details": closed_details,
        },
    )

    assert invalid["valid_count"] == 0

    print("PASS - Closed requisition safeguard")

    # Manual investigation action

    manual_action = deepcopy(original_action)

    manual_action["action_type"] = (
        "MANUAL_INVESTIGATION"
    )

    manual_action["target_supplier_id"] = None
    manual_action["target_user_id"] = None

    manual_action["title"] = (
        "Investigate supplier submission delays"
    )

    manual_action["justification"] = (
        "The underlying cause of the supplier "
        "submission delay remains unverified."
    )

    manual_action["expected_outcome"] = (
        "Identify the underlying cause."
    )

    manual = validator.validate(
        recommendations=[manual_action],
        **validation_inputs,
    )

    assert manual["valid_count"] == 1

    manual_result = manual[
        "valid_recommendations"
    ][0]

    assert manual_result["execution_mode"] == "MANUAL"

    assert (
        manual_result["execution_status"]
        == "MANUAL_REQUIRED"
    )

    print("PASS - Manual action classification")

    print("\n" + "=" * 70)
    print("ALL 14 RECOMMENDATION AGENT CHECKS PASSED")
    print("=" * 70)


if __name__ == "__main__":
    main()
