
import json
from copy import deepcopy
from unittest.mock import Mock

from app.agents.root_cause_agent import (
    RootCauseAgent,
)

from app.workflows.recruitment_graph import (
    recruitment_graph,
)


def main():

    print("=" * 70)
    print("ROOT CAUSE ANALYSIS AGENT TESTING")
    print("=" * 70)

    state = recruitment_graph.invoke({
        "client_id": 2,
        "requisition_code": "REQ0004",
        "trigger_type": "MANUAL",
    })

    assert state["bottleneck_count"] > 0

    print("PASS - Recruitment evidence loaded")

    agent = RootCauseAgent()

    inputs = {
        "requisition_details": state[
            "requisition_details"
        ],
        "candidate_pipeline": state[
            "candidate_pipeline"
        ],
        "bottlenecks": state["bottlenecks"],
    }

    result = agent.analyze(**inputs)

    assert result["success"], result

    print("PASS - Root cause analysis generated")

    print("\nModel:", result["model"])
    print("Token usage:", result["usage"])

    print("\nAnalysis:")

    print(
        json.dumps(
            result["analysis"],
            indent=2,
            ensure_ascii=False,
        )
    )

    print("\nAuthoritative responsibility:")

    print(
        json.dumps(
            result["responsibility"],
            indent=2,
        )
    )

    assert (
        result["analysis"]["requisition_code"]
        == "REQ0004"
    )

    print("\nPASS - Requisition identity validated")

    expected_keys = {
        item["bottleneck_key"]
        for item in state["bottlenecks"]
    }

    actual_keys = {
        key
        for finding in result["analysis"]["findings"]
        for key in finding["bottleneck_keys"]
    }

    assert expected_keys == actual_keys

    print("PASS - All bottlenecks analyzed")

    assert len(result["responsibility"]) == len(
        state["bottlenecks"]
    )

    for source, owner in zip(
        state["bottlenecks"],
        result["responsibility"],
    ):

        assert (
            source["responsible_party"]
            == owner["responsible_party"]
        )

        assert (
            source.get("responsible_supplier_id")
            == owner["responsible_supplier_id"]
        )

        assert (
            source.get("responsible_user_id")
            == owner["responsible_user_id"]
        )

    print("PASS - Original responsibility preserved")

    # Test unknown bottleneck references

    invalid_analysis = deepcopy(
        result["analysis"]
    )

    invalid_analysis["findings"][0][
        "bottleneck_keys"
    ].append("INVALID_BOTTLENECK_KEY")

    mock_llm = Mock()

    mock_llm.generate.return_value = {
        "success": True,
        "parsed_data": invalid_analysis,
    }

    invalid_agent = RootCauseAgent(
        llm_service=mock_llm
    )

    invalid = invalid_agent.analyze(**inputs)

    assert not invalid["success"]

    assert (
        invalid["error"]["code"]
        == "INVALID_BOTTLENECK_REFERENCE"
    )

    print("PASS - Unknown bottleneck rejected")

    # Test incorrect requisition identity

    wrong_requisition = deepcopy(
        result["analysis"]
    )

    wrong_requisition[
        "requisition_code"
    ] = "REQ9999"

    mock_llm.generate.return_value = {
        "success": True,
        "parsed_data": wrong_requisition,
    }

    invalid = invalid_agent.analyze(**inputs)

    assert not invalid["success"]

    assert (
        invalid["error"]["code"]
        == "REQUISITION_MISMATCH"
    )

    print("PASS - Incorrect requisition rejected")

    # Test empty bottleneck input

    empty = agent.analyze(
        requisition_details=inputs[
            "requisition_details"
        ],
        candidate_pipeline=inputs[
            "candidate_pipeline"
        ],
        bottlenecks=[],
    )

    assert not empty["success"]

    assert (
        empty["error"]["code"]
        == "NO_BOTTLENECKS"
    )

    print("PASS - Empty bottleneck handling")

    # Test incomplete analysis

    incomplete = deepcopy(
        result["analysis"]
    )

    removed_key = next(iter(expected_keys))

    for finding in incomplete["findings"]:

        finding["bottleneck_keys"] = [
            key
            for key in finding["bottleneck_keys"]
            if key != removed_key
        ]

    incomplete["findings"] = [
        finding
        for finding in incomplete["findings"]
        if finding["bottleneck_keys"]
    ]

    mock_llm.generate.return_value = {
        "success": True,
        "parsed_data": incomplete,
    }

    invalid = invalid_agent.analyze(**inputs)

    assert not invalid["success"]

    assert (
        invalid["error"]["code"]
        == "INCOMPLETE_ANALYSIS"
    )

    print("PASS - Incomplete analysis rejected")

    print("\n" + "=" * 70)
    print("ALL 9 ROOT CAUSE AGENT CHECKS PASSED")
    print("=" * 70)


if __name__ == "__main__":
    main()
