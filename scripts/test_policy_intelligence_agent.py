
import json

from copy import deepcopy
from unittest.mock import Mock, patch

from app.agents.policy_intelligence_agent import (
    PolicyIntelligenceAgent,
)

from app.workflows.recruitment_graph import (
    recruitment_graph,
)


def main():

    print("=" * 70)
    print("POLICY INTELLIGENCE AGENT TESTING")
    print("=" * 70)

    state = recruitment_graph.invoke({
        "client_id": 2,
        "requisition_code": "REQ0004",
        "trigger_type": "MANUAL",
    })

    assert state["bottleneck_count"] > 0

    print("PASS - Recruitment evidence loaded")

    agent = PolicyIntelligenceAgent()

    inputs = {
        "client_id": 2,
        "requisition_details": state[
            "requisition_details"
        ],
        "bottlenecks": state["bottlenecks"],
    }

    queries = agent.build_search_queries(
        state["bottlenecks"]
    )

    document_types = {
        document_type
        for query in queries
        for document_type in query[
            "document_types"
        ]
    }

    assert "SUPPLIER_DISTRIBUTION_SOP" in (
        document_types
    )

    assert "CORRECTIVE_ACTION_POLICY" in (
        document_types
    )

    assert "SLA_POLICY" in document_types

    print("PASS - Relevant policy queries generated")

    # Live RAG retrieval and LLM inference

    result = agent.analyze(**inputs)

    assert result["success"], result

    print("PASS - Policy intelligence generated")

    evidence = result["evidence"]

    assert evidence["chunks"]

    print("PASS - Policy evidence retrieved")

    assert all(
        chunk["client_id"] == 2
        for chunk in evidence["chunks"]
    )

    print("PASS - Client-specific policy isolation")

    retrieved_ids = {
        chunk["chunk_id"]
        for chunk in evidence["chunks"]
    }

    assert len(retrieved_ids) == len(
        evidence["chunks"]
    )

    print("PASS - Duplicate policy chunks removed")

    assert result["sources"]

    cited_ids = {
        source["chunk_id"]
        for source in result["sources"]
    }

    assert cited_ids.issubset(retrieved_ids)

    print("PASS - Policy source references validated")

    for source in result["sources"]:

        assert source["document_code"]
        assert source["document_title"]
        assert source["version"]
        assert source["source_filename"]
        assert source["chunk_text"]

    print("PASS - Original source metadata preserved")

    print("\nRetrieval log:")

    print(
        json.dumps(
            evidence["retrieval_log"],
            indent=2,
        )
    )

    print("\nRetrieval warnings:", evidence["warnings"])

    print("\nModel:", result["model"])
    print("Fallback used:", result["fallback_used"])
    print("Token usage:", result["usage"])
    print("Model attempts:", result["attempts"])

    print("\nPolicy intelligence analysis:")

    print(
        json.dumps(
            result["analysis"],
            indent=2,
            ensure_ascii=False,
        )
    )

    print("\nCited policy sources:")

    print(
        json.dumps(
            result["sources"],
            indent=2,
            ensure_ascii=False,
        )
    )

    # Test fabricated policy references

    mock_llm = Mock()

    mock_agent = PolicyIntelligenceAgent(
        llm_service=mock_llm
    )

    invalid_analysis = deepcopy(
        result["analysis"]
    )

    invalid_analysis["policy_findings"][0][
        "source_chunk_ids"
    ] = [999999999]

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
        == "INVALID_POLICY_REFERENCE"
    )

    print("\nPASS - Fabricated policy reference rejected")

    # Test missing policy evidence

    empty_evidence = deepcopy(evidence)

    empty_evidence["chunks"] = []

    mock_llm.reset_mock()

    with patch.object(
        mock_agent,
        "collect_evidence",
        return_value=empty_evidence,
    ):

        empty = mock_agent.analyze(**inputs)

    assert not empty["success"]

    assert (
        empty["error"]["code"]
        == "NO_POLICY_EVIDENCE"
    )

    mock_llm.generate.assert_not_called()

    print("PASS - Missing policy evidence handled safely")

    # Test cross-client scope validation

    invalid_inputs = {
        **inputs,
        "client_id": 1,
    }

    invalid = mock_agent.analyze(
        **invalid_inputs
    )

    assert not invalid["success"]

    assert (
        invalid["error"]["code"]
        == "POLICY_EVIDENCE_FAILED"
    )

    print("PASS - Cross-client policy request rejected")

    # Test incorrect requisition identity

    wrong_identity = deepcopy(
        result["analysis"]
    )

    wrong_identity["requisition_code"] = (
        "REQ9999"
    )

    mock_llm.generate.return_value = {
        "success": True,
        "parsed_data": wrong_identity,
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
        == "REQUISITION_MISMATCH"
    )

    print("PASS - Incorrect requisition rejected")

    print("\n" + "=" * 70)
    print("ALL 12 POLICY INTELLIGENCE CHECKS PASSED")
    print("=" * 70)


if __name__ == "__main__":
    main()
