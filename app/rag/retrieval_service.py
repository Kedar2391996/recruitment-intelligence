
from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.repositories.knowledge_repository import (
    KnowledgeRepository,
)

from app.rag.embedding_service import (
    EmbeddingService,
    EmbeddingServiceError,
)


class KnowledgeRetrievalService:

    ALLOWED_DOCUMENT_TYPES = {
        "SLA_POLICY",
        "SUPPLIER_DISTRIBUTION_SOP",
        "RECRUITMENT_SCREENING_SOP",
        "INTERVIEW_MANAGEMENT_SOP",
        "CORRECTIVE_ACTION_POLICY",
    }

    def __init__(self, session: Session):

        self.repository = KnowledgeRepository(session)

        self.embedding_service = EmbeddingService()

        self.rrf_constant = 60

    def retrieve(
        self,
        client_id: int,
        query: str,
        top_k: int = 5,
        candidate_limit: int = 20,
        effective_date: date | None = None,
        document_types: list[str] | None = None,
    ) -> dict:

        if client_id <= 0:
            raise ValueError("Invalid client ID.")

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query cannot be empty.")

        query = query.strip()

        if len(query) > 2000:
            raise ValueError(
                "Query cannot exceed 2000 characters."
            )

        if not 1 <= top_k <= 20:
            raise ValueError(
                "top_k must be between 1 and 20."
            )

        if not top_k <= candidate_limit <= 100:
            raise ValueError(
                "Invalid candidate limit."
            )

        if document_types and not set(
            document_types
        ).issubset(self.ALLOWED_DOCUMENT_TYPES):

            raise ValueError("Invalid document type.")

        if not self.repository.client_exists(client_id):
            raise ValueError(
                "Active client not found."
            )

        if effective_date is None:

            effective_date = datetime.now(
                ZoneInfo("Asia/Kolkata")
            ).date()

        model = self.embedding_service.model

        keyword_results = (
            self.repository.keyword_search(
                client_id=client_id,
                query=query,
                effective_date=effective_date,
                embedding_model=model,
                limit=candidate_limit,
                document_types=document_types,
            )
        )

        warnings = []

        try:

            query_embedding = (
                self.embedding_service.embed_text(query)
            )

            semantic_results = (
                self.repository.semantic_search(
                    client_id=client_id,
                    query_embedding=query_embedding,
                    effective_date=effective_date,
                    embedding_model=model,
                    limit=candidate_limit,
                    document_types=document_types,
                )
            )

            retrieval_mode = "HYBRID"

        except EmbeddingServiceError as exc:

            if not exc.retryable:
                raise

            semantic_results = []

            retrieval_mode = "KEYWORD_FALLBACK"

            warnings.append(
                "Semantic search unavailable: "
                f"{exc.code}"
            )

        results = self._fuse_results(
            semantic_results,
            keyword_results,
            top_k,
        )

        return {
            "client_id": client_id,
            "query": query,
            "effective_date": effective_date.isoformat(),
            "embedding_model": model,
            "retrieval_mode": retrieval_mode,
            "semantic_candidate_count": len(
                semantic_results
            ),
            "keyword_candidate_count": len(
                keyword_results
            ),
            "result_count": len(results),
            "warnings": warnings,
            "results": results,
        }

    def _fuse_results(
        self,
        semantic_results: list[dict],
        keyword_results: list[dict],
        top_k: int,
    ) -> list[dict]:

        combined = {}

        for rank, item in enumerate(
            semantic_results,
            start=1,
        ):

            chunk_id = item["chunk_id"]

            combined[chunk_id] = {
                **item,
                "semantic_rank": rank,
                "keyword_rank": None,
                "keyword_score": None,
                "rrf_score": (
                    1.0 / (self.rrf_constant + rank)
                ),
            }

        for rank, item in enumerate(
            keyword_results,
            start=1,
        ):

            chunk_id = item["chunk_id"]

            if chunk_id not in combined:

                combined[chunk_id] = {
                    **item,
                    "semantic_rank": None,
                    "semantic_score": None,
                    "keyword_rank": None,
                    "rrf_score": 0.0,
                }

            combined[chunk_id]["keyword_rank"] = rank

            combined[chunk_id]["keyword_score"] = (
                item["keyword_score"]
            )

            combined[chunk_id]["rrf_score"] += (
                1.0 / (self.rrf_constant + rank)
            )

        ranked_results = sorted(
            combined.values(),
            key=lambda item: (
                -item["rrf_score"],
                item["chunk_id"],
            ),
        )

        results = []

        for rank, item in enumerate(
            ranked_results[:top_k],
            start=1,
        ):

            results.append({
                "rank": rank,
                "chunk_id": item["chunk_id"],
                "client_id": item["client_id"],
                "chunk_text": item["chunk_text"],
                "rrf_score": round(
                    item["rrf_score"], 8
                ),
                "semantic_rank": item["semantic_rank"],
                "keyword_rank": item["keyword_rank"],
                "semantic_score": (
                    float(item["semantic_score"])
                    if item["semantic_score"] is not None
                    else None
                ),
                "keyword_score": (
                    float(item["keyword_score"])
                    if item["keyword_score"] is not None
                    else None
                ),
                "source": {
                    "document_id": item["document_id"],
                    "document_code": item["document_code"],
                    "document_title": item["document_title"],
                    "document_type": item["document_type"],
                    "version": item["version"],
                    "section_title": item["section_title"],
                    "page_number": item["page_number"],
                    "chunk_index": item["chunk_index"],
                    "source_filename": item["source_filename"],
                    "effective_from": (
                        item["effective_from"].isoformat()
                    ),
                    "effective_to": (
                        item["effective_to"].isoformat()
                        if item["effective_to"]
                        else None
                    ),
                },
            })

        return results
