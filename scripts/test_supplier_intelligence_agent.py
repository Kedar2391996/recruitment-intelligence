
import json

from copy import deepcopy
from unittest.mock import Mock, patch

from app.agents.supplier_intelligence_agent import (
    SupplierIntelligenceAgent,
)

from app.workflows.recruitment_graph import (
    recruitment_graph,
)


def main():

    print("=" * 70)
    print("SUPPLIER INTELLIGENCE AGENT TESTING")
    print("=" * 70)

    state = recruitment_graph.invoke({
        "client_id": 2,
        "requisition_code": "REQ0004",
        "trigger_type": "MANUAL",
    })

    assert state["bottleneck_count"] > 0

    print("PASS - Recruitment evidence loaded")

    agent = SupplierIntelligenceAgent()

    inputs = {
        "client_id": 2,
        "requisition_details": state[
            "requisition_details"
        ],
        "candidate_pipeline": state[
            "candidate_pipeline"
        ],
        "bottlenecks": state["bottlenecks"],
    }

    # Live supplier tools and LLM inference

    result = agent.analyze(**inputs)

    assert result["success"], result

    print("PASS - Supplier intelligence generated")

    evidence = result["evidence"]

    assert set(
        evidence["affected_supplier_ids"]
    ) == {2, 4}

    print("PASS - Affected suppliers identified")

    assert (
        evidence["additional_eligible_supplier_ids"]
        == [5]
    )

    print("PASS - Additional eligible supplier identified")

    suppliers = {
        item["supplier_id"]: item
        for item in evidence["suppliers"]
    }

    assert set(suppliers) == {2, 4, 5}

    assert all(
        item["historical_performance"] is not None
        for item in suppliers.values()
    )

    print("PASS - Historical performance retrieved")

    expected_availability = {
        2: (0, 48),
        4: (1, 24),
        5: (6, 8),
    }

    for supplier_id, expected in (
        expected_availability.items()
    ):

        availability = suppliers[supplier_id][
            "external_availability"
        ]

        assert availability["success"], availability

        data = availability["data"]

        assert (
            data["available_candidates"],
            data["estimated_submission_hours"],
        ) == expected

    print("PASS - External availability retrieved")

    assert result["potential_supplier_ids"] == [5]

    print("PASS - Deterministic supplier filtering")

    print("\nSupplier evidence:")

    print(
        json.dumps(
            evidence,
            indent=2,
            ensure_ascii=False,
        )
    )

    print("\nModel:", result["model"])
    print("Fallback used:", result["fallback_used"])
    print("Token usage:", result["usage"])
    print("Model attempts:", result["attempts"])

    print("\nSupplier intelligence analysis:")

    print(
        json.dumps(
            result["analysis"],
            indent=2,
            ensure_ascii=False,
        )
    )

    # Mock LLM responses for validation tests

    mock_llm = Mock()

    mock_agent = SupplierIntelligenceAgent(
        llm_service=mock_llm
    )

    # Test unknown supplier assessment

    invalid_analysis = deepcopy(
        result["analysis"]
    )

    invalid_analysis[
        "supplier_assessments"
    ][0]["supplier_id"] = 999

    mock_llm.generate.return_value = {
        "success": True,
        "parsed_data": invalid_analysis,
    }

    with patch.object(
        mock_agent,
        "collect_evidence",
        return_value=evidence,
    ):

        invalid = mock_agent.analyze(**inputs)

    assert not invalid["success"]

    assert (
        invalid["error"]["code"]
        == "INVALID_SUPPLIER_ASSESSMENT"
    )

    print("\nPASS - Unknown supplier rejected")

    # Test existing supplier suggested as additional

    invalid_analysis = deepcopy(
        result["analysis"]
    )

    invalid_analysis[
        "potential_additional_supplier_ids"
    ] = [2]

    mock_llm.generate.return_value = {
        "success": True,
        "parsed_data": invalid_analysis,
    }

    with patch.object(
        mock_agent,
        "collect_evidence",
        return_value=evidence,
    ):

        invalid = mock_agent.analyze(**inputs)

    assert not invalid["success"]

    assert (
        invalid["error"]["code"]
        == "INVALID_ADDITIONAL_SUPPLIER"
    )

    print("PASS - Invalid additional supplier rejected")

    # Test simulated external VMS outage

    unavailable_response = {
        "success": False,
        "data": None,
        "error": {
            "code": "VMS_HTTP_503",
            "message": "Simulated VMS outage.",
            "retryable": True,
        },
    }

    with patch(
        "app.agents.supplier_intelligence_agent."
        "get_external_supplier_availability",
        return_value=unavailable_response,
    ):

        outage_evidence = agent.collect_evidence(
            client_id=2,
            requisition_details=inputs[
                "requisition_details"
            ],
            bottlenecks=inputs["bottlenecks"],
        )

    assert len(
        outage_evidence["suppliers"]
    ) == 3

    assert all(
        not item["external_availability"]["success"]
        for item in outage_evidence["suppliers"]
    )

    assert all(
        item["historical_performance"] is not None
        for item in outage_evidence["suppliers"]
    )

    assert all(
        item["warnings"]
        for item in outage_evidence["suppliers"]
    )

    print("PASS - External outage evidence handling")

    assert (
        agent._get_potential_supplier_ids(
            outage_evidence
        ) == []
    )

    print("PASS - Unknown availability excluded")

    print("\n" + "=" * 70)
    print("ALL 11 SUPPLIER INTELLIGENCE CHECKS PASSED")
    print("=" * 70)


if __name__ == "__main__":
    main()
