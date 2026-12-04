
from datetime import date

from sqlalchemy import select, func, or_, text
from sqlalchemy.orm import Session

from app.database.models import (
    Client,
    KnowledgeDocument,
    KnowledgeChunk,
)


class KnowledgeRepository:

    def __init__(self, session: Session):
        self.session = session

    def client_exists(self, client_id: int) -> bool:

        result = self.session.scalar(
            select(Client.client_id).where(
                Client.client_id == client_id,
                Client.is_active.is_(True),
            )
        )

        return result is not None

    def _base_query(
        self,
        client_id: int,
        effective_date: date,
        embedding_model: str,
        document_types: list[str] | None = None,
    ):

        statement = (
            select(
                KnowledgeChunk.chunk_id,
                KnowledgeChunk.document_id,
                KnowledgeChunk.chunk_index,
                KnowledgeChunk.section_title,
                KnowledgeChunk.page_number,
                KnowledgeChunk.chunk_text,
                KnowledgeChunk.token_count,
                KnowledgeChunk.embedding_model,
                KnowledgeDocument.client_id,
                KnowledgeDocument.document_code,
                KnowledgeDocument.document_title,
                KnowledgeDocument.document_type,
                KnowledgeDocument.version,
                KnowledgeDocument.source_filename,
                KnowledgeDocument.effective_from,
                KnowledgeDocument.effective_to,
            )
            .join(
                KnowledgeDocument,
                KnowledgeChunk.document_id
                == KnowledgeDocument.document_id,
            )
            .join(
                Client,
                KnowledgeDocument.client_id
                == Client.client_id,
            )
            .where(
                KnowledgeDocument.client_id == client_id,
                Client.is_active.is_(True),
                KnowledgeDocument.is_active.is_(True),
                KnowledgeDocument.effective_from
                <= effective_date,
                or_(
                    KnowledgeDocument.effective_to.is_(None),
                    KnowledgeDocument.effective_to
                    >= effective_date,
                ),
                KnowledgeChunk.embedding_model
                == embedding_model,
            )
        )

        if document_types:

            statement = statement.where(
                KnowledgeDocument.document_type.in_(
                    document_types
                )
            )

        return statement

    def semantic_search(
        self,
        client_id: int,
        query_embedding: list[float],
        effective_date: date,
        embedding_model: str,
        limit: int = 20,
        document_types: list[str] | None = None,
    ) -> list[dict]:

        distance = (
            KnowledgeChunk.embedding.cosine_distance(
                query_embedding
            )
        )

        similarity = (
            1.0 - distance
        ).label("semantic_score")

        statement = (
            self._base_query(
                client_id,
                effective_date,
                embedding_model,
                document_types,
            )
            .add_columns(similarity)
            .order_by(
                distance.asc(),
                KnowledgeChunk.chunk_id.asc(),
            )
            .limit(limit)
        )

        rows = self.session.execute(
            statement
        ).mappings().all()

        return [dict(row) for row in rows]

    def keyword_search(
        self,
        client_id: int,
        query: str,
        effective_date: date,
        embedding_model: str,
        limit: int = 20,
        document_types: list[str] | None = None,
    ) -> list[dict]:

        strict_tsquery = func.websearch_to_tsquery(
            "english",
            query,
        )

        results = self._execute_keyword_search(
            client_id=client_id,
            tsquery=strict_tsquery,
            effective_date=effective_date,
            embedding_model=embedding_model,
            limit=limit,
            document_types=document_types,
        )

        if results:
            return results

        # Relaxed keyword search.
        # PostgreSQL handles tokenization, stemming
        # and stop-word removal.

        lexemes = self.session.execute(
            text(
                """
                SELECT unnest(
                    tsvector_to_array(
                        to_tsvector('english', :query)
                    )
                ) AS lexeme
                """
            ),
            {"query": query},
        ).scalars().all()

        if not lexemes:
            return []

        # Convert individual lexemes into safe
        # tsquery expressions and combine with OR.

        relaxed_tsquery = func.plainto_tsquery(
            "simple",
            lexemes[0],
        )

        for lexeme in lexemes[1:]:

            relaxed_tsquery = relaxed_tsquery.op("||")(
                func.plainto_tsquery(
                    "simple",
                    lexeme,
                )
            )

        return self._execute_keyword_search(
            client_id=client_id,
            tsquery=relaxed_tsquery,
            effective_date=effective_date,
            embedding_model=embedding_model,
            limit=limit,
            document_types=document_types,
        )

    def _execute_keyword_search(
        self,
        client_id: int,
        tsquery,
        effective_date: date,
        embedding_model: str,
        limit: int,
        document_types: list[str] | None = None,
    ) -> list[dict]:

        rank = func.ts_rank_cd(
            KnowledgeChunk.search_vector,
            tsquery,
        ).label("keyword_score")

        statement = (
            self._base_query(
                client_id,
                effective_date,
                embedding_model,
                document_types,
            )
            .add_columns(rank)
            .where(
                KnowledgeChunk.search_vector.op("@@")(
                    tsquery
                )
            )
            .order_by(
                rank.desc(),
                KnowledgeChunk.chunk_id.asc(),
            )
            .limit(limit)
        )

        rows = self.session.execute(
            statement
        ).mappings().all()

        return [dict(row) for row in rows]
