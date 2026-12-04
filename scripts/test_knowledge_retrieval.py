
from datetime import date

from app.tools.knowledge_tools import (
    search_knowledge_base,
)


def display_results(response):

    print(
        f"\nQuery: {response['query']}"
    )

    print(
        f"Retrieval mode: "
        f"{response['retrieval_mode']}"
    )

    print(
        f"Semantic candidates: "
        f"{response['semantic_candidate_count']}"
    )

    print(
        f"Keyword candidates: "
        f"{response['keyword_candidate_count']}"
    )

    for item in response["results"]:

        source = item["source"]

        print("-" * 70)

        print(
            f"Rank: {item['rank']} | "
            f"RRF: {item['rrf_score']}"
        )

        print(
            f"Document: "
            f"{source['document_title']}"
        )

        print(
            f"Section: {source['section_title']}"
        )

        print(
            f"Version: {source['version']}"
        )

        print(item["chunk_text"])


def main():

    print("=" * 70)
    print("KNOWLEDGE RETRIEVAL TESTING")
    print("=" * 70)

    effective_date = date(2026, 12, 1)

    response = search_knowledge_base(
        client_id=2,
        query=(
            "When should additional suppliers be "
            "considered after candidate submission "
            "SLA breach?"
        ),
        effective_date=effective_date,
    )

    display_results(response)

    assert response["retrieval_mode"] == "HYBRID"

    assert response["semantic_candidate_count"] > 0

    assert response["result_count"] == 5

    print("\nPASS - Hybrid retrieval")

    assert any(
        item["source"]["document_code"] == "SUP001"
        for item in response["results"]
    )

    print("PASS - Supplier policy relevance")

    assert all(
        item["client_id"] == 2
        for item in response["results"]
    )

    print("PASS - Client isolation")

    assert all(
        item["source"]["document_title"]
        and item["source"]["version"]
        and item["source"]["source_filename"]
        and item["source"]["section_title"]
        for item in response["results"]
    )

    print("PASS - Source attribution")

    scores = [
        item["rrf_score"]
        for item in response["results"]
    ]

    assert scores == sorted(
        scores,
        reverse=True,
    )

    assert len({
        item["chunk_id"]
        for item in response["results"]
    }) == len(response["results"])

    print("PASS - RRF ranking and deduplication")

    filtered = search_knowledge_base(
        client_id=1,
        query=(
            "Who confirms an alternative "
            "interview schedule?"
        ),
        top_k=3,
        effective_date=effective_date,
        document_types=[
            "INTERVIEW_MANAGEMENT_SOP"
        ],
    )

    display_results(filtered)

    assert filtered["result_count"] == 3

    assert all(
        item["client_id"] == 1
        and item["source"]["document_type"]
        == "INTERVIEW_MANAGEMENT_SOP"
        for item in filtered["results"]
    )

    print("\nPASS - Document type filtering")

    historical = search_knowledge_base(
        client_id=2,
        query="Candidate submission SLA",
        effective_date=date(2026, 10, 1),
    )

    assert historical["result_count"] == 0

    print("PASS - Effective date filtering")

    try:

        search_knowledge_base(
            client_id=99999,
            query="Recruitment policy",
        )

    except ValueError:

        print("PASS - Invalid client handling")

    else:

        raise AssertionError(
            "Invalid client should be rejected."
        )

    try:

        search_knowledge_base(
            client_id=2,
            query="   ",
        )

    except ValueError:

        print("PASS - Empty query handling")

    else:

        raise AssertionError(
            "Empty query should be rejected."
        )

    print("\n" + "=" * 70)
    print("ALL 9 KNOWLEDGE RETRIEVAL CHECKS PASSED")
    print("=" * 70)


if __name__ == "__main__":
    main()
