
from datetime import date
from unittest.mock import patch

from app.rag.embedding_service import (
    EmbeddingService,
    EmbeddingServiceError,
)

from app.tools.knowledge_tools import (
    search_knowledge_base,
)


def main():

    print("=" * 70)
    print("KNOWLEDGE RETRIEVAL FALLBACK TEST")
    print("=" * 70)

    simulated_error = EmbeddingServiceError(
        code="EMBEDDING_TIMEOUT",
        message="Simulated embedding API timeout.",
        retryable=True,
    )

    with patch.object(
        EmbeddingService,
        "embed_text",
        side_effect=simulated_error,
    ):

        response = search_knowledge_base(
            client_id=2,
            query=(
                "When should additional suppliers be "
                "considered after candidate submission "
                "SLA breach?"
            ),
            effective_date=date(2026, 12, 1),
        )

    assert (
        response["retrieval_mode"]
        == "KEYWORD_FALLBACK"
    )

    print("PASS - Keyword fallback activated")

    assert response["semantic_candidate_count"] == 0

    print("PASS - Semantic failure handled")

    assert response["keyword_candidate_count"] > 0
    assert response["result_count"] > 0

    print("PASS - Keyword results returned")

    assert response["warnings"]

    assert any(
        "EMBEDDING_TIMEOUT" in warning
        for warning in response["warnings"]
    )

    print("PASS - Failure warning returned")

    assert all(
        item["client_id"] == 2
        for item in response["results"]
    )

    print("PASS - Client isolation preserved")

    assert any(
        item["source"]["document_code"] == "SUP001"
        for item in response["results"]
    )

    print("PASS - Relevant supplier policy retrieved")

    print(
        f"\nRetrieval mode: "
        f"{response['retrieval_mode']}"
    )

    print(
        f"Keyword candidates: "
        f"{response['keyword_candidate_count']}"
    )

    for item in response["results"]:

        print(
            f"Rank {item['rank']}: "
            f"{item['source']['section_title']}"
        )

    print("\n" + "=" * 70)
    print("ALL 6 RETRIEVAL FALLBACK CHECKS PASSED")
    print("=" * 70)


if __name__ == "__main__":
    main()
