
from datetime import date

from pydantic import BaseModel, Field

from app.database.connection import SessionLocal

from app.rag.retrieval_service import (
    KnowledgeRetrievalService,
)


class KnowledgeSearchRequest(BaseModel):

    client_id: int = Field(gt=0)

    query: str = Field(
        min_length=1,
        max_length=2000,
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
    )

    effective_date: date | None = None

    document_types: list[str] | None = None


def search_knowledge_base(
    client_id: int,
    query: str,
    top_k: int = 5,
    effective_date: date | None = None,
    document_types: list[str] | None = None,
) -> dict:
    """
    Retrieve relevant client-specific recruitment
    policies and SOPs using hybrid search.

    Returns policy excerpts with source attribution,
    relevance rankings and retrieval warnings.
    """

    request = KnowledgeSearchRequest(
        client_id=client_id,
        query=query,
        top_k=top_k,
        effective_date=effective_date,
        document_types=document_types,
    )

    with SessionLocal() as session:

        service = KnowledgeRetrievalService(session)

        return service.retrieve(
            client_id=request.client_id,
            query=request.query,
            top_k=request.top_k,
            effective_date=request.effective_date,
            document_types=request.document_types,
        )
