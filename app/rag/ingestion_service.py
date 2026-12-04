
import hashlib
import json

from pathlib import Path
from datetime import date
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import (
    Client,
    KnowledgeDocument,
    KnowledgeChunk,
)

from app.rag.document_parser import DocumentParser
from app.rag.chunking_service import ChunkingService
from app.rag.embedding_service import EmbeddingService


ROOT_DIR = Path(__file__).resolve().parents[2]

KNOWLEDGE_BASE_DIR = ROOT_DIR / "knowledge_base"


@dataclass
class PreparedDocument:

    client_id: int
    metadata: dict
    content_hash: str
    effective_from: date
    effective_to: date | None
    chunks: list


class KnowledgeIngestionService:

    ALLOWED_DOCUMENT_TYPES = {
        "SLA_POLICY",
        "SUPPLIER_DISTRIBUTION_SOP",
        "RECRUITMENT_SCREENING_SOP",
        "INTERVIEW_MANAGEMENT_SOP",
        "CORRECTIVE_ACTION_POLICY",
    }

    def __init__(self, session: Session):

        self.session = session

        self.parser = DocumentParser()

        self.chunker = ChunkingService(
            chunk_size=500,
            chunk_overlap=75,
        )

        self.embedding_service = EmbeddingService()

    def ingest_all(self) -> dict:

        try:
            result = self._ingest_all()

            self.session.commit()

            return result

        except Exception:

            self.session.rollback()

            raise

    def _ingest_all(self) -> dict:

        manifest_path = (
            KNOWLEDGE_BASE_DIR / "manifest.json"
        )

        if not manifest_path.is_file():
            raise FileNotFoundError(
                "Knowledge base manifest not found."
            )

        manifest = json.loads(
            manifest_path.read_text(encoding="utf-8")
        )

        if not isinstance(manifest, list) or not manifest:
            raise ValueError(
                "Manifest must contain a non-empty list."
            )

        prepared_documents = []

        skipped_documents = 0

        seen_documents = set()

        for metadata in manifest:

            prepared = self._prepare_document(
                metadata,
                seen_documents,
                prepared_documents,
            )

            if prepared is None:

                skipped_documents += 1

            else:

                prepared_documents.append(prepared)

        all_texts = [
            chunk.chunk_text
            for document in prepared_documents
            for chunk in document.chunks
        ]

        print(
            f"Documents to ingest: "
            f"{len(prepared_documents)}"
        )

        print(
            f"Documents skipped: {skipped_documents}"
        )

        print(
            f"Chunks to embed: {len(all_texts)}"
        )

        if all_texts:

            print("Generating vector embeddings...")

            embeddings = (
                self.embedding_service.embed_texts(
                    all_texts
                )
            )

        else:

            embeddings = []

        if len(embeddings) != len(all_texts):
            raise ValueError(
                "Embedding count does not match "
                "document chunk count."
            )

        embedding_index = 0

        for prepared in prepared_documents:

            metadata = prepared.metadata

            document = KnowledgeDocument(
                client_id=prepared.client_id,
                document_code=metadata["document_code"],
                document_title=metadata["document_title"],
                document_type=metadata["document_type"],
                version=metadata["version"],
                effective_from=prepared.effective_from,
                effective_to=prepared.effective_to,
                source_filename=metadata["source_filename"],
                content_hash=prepared.content_hash,
                is_active=True,
            )

            self.session.add(document)

            self.session.flush()

            for chunk in prepared.chunks:

                knowledge_chunk = KnowledgeChunk(
                    document_id=document.document_id,
                    chunk_index=chunk.chunk_index,
                    section_title=chunk.section_title,
                    page_number=chunk.page_number,
                    chunk_text=chunk.chunk_text,
                    token_count=chunk.token_count,
                    embedding_model=self.embedding_service.model,
                    embedding=embeddings[embedding_index],
                )

                self.session.add(knowledge_chunk)

                embedding_index += 1

            print(
                f"Prepared: {metadata['client_code']} | "
                f"{metadata['document_code']} | "
                f"{len(prepared.chunks)} chunks"
            )

        self.session.flush()

        return {
            "manifest_documents": len(manifest),
            "inserted_documents": len(prepared_documents),
            "skipped_documents": skipped_documents,
            "inserted_chunks": embedding_index,
            "embedding_model": self.embedding_service.model,
            "embedding_dimensions": (
                self.embedding_service.dimensions
            ),
        }

    def _prepare_document(
        self,
        metadata: dict,
        seen_documents: set,
        prepared_documents: list,
    ) -> PreparedDocument | None:

        required_fields = (
            "client_code",
            "document_code",
            "document_title",
            "document_type",
            "version",
            "effective_from",
            "source_filename",
            "relative_path",
        )

        for field in required_fields:

            value = metadata.get(field)

            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    f"Missing or invalid manifest field: {field}"
                )

        if (
            metadata["document_type"]
            not in self.ALLOWED_DOCUMENT_TYPES
        ):
            raise ValueError(
                "Unsupported document type: "
                f"{metadata['document_type']}"
            )

        client = self.session.scalar(
            select(Client).where(
                Client.client_code == metadata["client_code"],
                Client.is_active.is_(True),
            )
        )

        if client is None:
            raise ValueError(
                f"Active client not found: "
                f"{metadata['client_code']}"
            )

        document_key = (
            client.client_id,
            metadata["document_code"],
            metadata["version"],
        )

        if document_key in seen_documents:
            raise ValueError(
                f"Duplicate manifest entry: {document_key}"
            )

        seen_documents.add(document_key)

        base_directory = KNOWLEDGE_BASE_DIR.resolve()

        file_path = (
            base_directory / metadata["relative_path"]
        ).resolve()

        if not file_path.is_relative_to(base_directory):
            raise ValueError(
                "Document path is outside knowledge base."
            )

        client_directory = (
            base_directory / metadata["client_code"]
        ).resolve()

        if not file_path.is_relative_to(client_directory):
            raise ValueError(
                "Document path does not belong to its client."
            )

        if not file_path.is_file():
            raise FileNotFoundError(
                f"Document not found: {file_path}"
            )

        if file_path.name != metadata["source_filename"]:
            raise ValueError(
                "Source filename does not match file path."
            )

        effective_from = date.fromisoformat(
            metadata["effective_from"]
        )

        effective_to = (
            date.fromisoformat(metadata["effective_to"])
            if metadata.get("effective_to")
            else None
        )

        if (
            effective_to is not None
            and effective_to < effective_from
        ):
            raise ValueError(
                "Invalid document effective date range."
            )

        content_hash = hashlib.sha256(
            file_path.read_bytes()
        ).hexdigest()

        existing_document = self.session.scalar(
            select(KnowledgeDocument).where(
                KnowledgeDocument.client_id == client.client_id,
                KnowledgeDocument.document_code
                == metadata["document_code"],
                KnowledgeDocument.version == metadata["version"],
            )
        )

        if existing_document is not None:

            if existing_document.content_hash != content_hash:
                raise ValueError(
                    "Document content changed without "
                    "a new version: "
                    f"{document_key}"
                )

            if (
                existing_document.document_title
                != metadata["document_title"]
                or existing_document.document_type
                != metadata["document_type"]
                or existing_document.effective_from
                != effective_from
                or existing_document.effective_to
                != effective_to
                or existing_document.source_filename
                != metadata["source_filename"]
            ):
                raise ValueError(
                    f"Document metadata changed: {document_key}"
                )

        sections = self.parser.parse(file_path)

        chunks = self.chunker.create_chunks(sections)

        if not chunks:
            raise ValueError(
                f"No chunks generated: {file_path.name}"
            )

        if existing_document is not None:

            existing_chunks = self.session.scalars(
                select(KnowledgeChunk)
                .where(
                    KnowledgeChunk.document_id
                    == existing_document.document_id
                )
                .order_by(KnowledgeChunk.chunk_index)
            ).all()

            if len(existing_chunks) != len(chunks):
                raise ValueError(
                    f"Existing chunk count mismatch: "
                    f"{document_key}"
                )

            for stored, expected in zip(
                existing_chunks,
                chunks,
                strict=True,
            ):

                if (
                    stored.embedding_model
                    != self.embedding_service.model
                    or stored.chunk_index
                    != expected.chunk_index
                    or stored.chunk_text
                    != expected.chunk_text
                    or stored.section_title
                    != expected.section_title
                    or stored.page_number
                    != expected.page_number
                    or stored.token_count
                    != expected.token_count
                ):
                    raise ValueError(
                        "Existing chunk configuration "
                        f"does not match: {document_key}"
                    )

            print(
                f"Skipped unchanged document: "
                f"{document_key}"
            )

            return None

        active_versions = self.session.scalars(
            select(KnowledgeDocument).where(
                KnowledgeDocument.client_id == client.client_id,
                KnowledgeDocument.document_code
                == metadata["document_code"],
                KnowledgeDocument.is_active.is_(True),
            )
        ).all()

        for version in active_versions:

            if self._dates_overlap(
                effective_from,
                effective_to,
                version.effective_from,
                version.effective_to,
            ):
                raise ValueError(
                    "Overlapping active document versions: "
                    f"{document_key}"
                )

        for prepared in prepared_documents:

            if (
                prepared.client_id == client.client_id
                and prepared.metadata["document_code"]
                == metadata["document_code"]
                and self._dates_overlap(
                    effective_from,
                    effective_to,
                    prepared.effective_from,
                    prepared.effective_to,
                )
            ):
                raise ValueError(
                    "Overlapping manifest document versions: "
                    f"{document_key}"
                )

        return PreparedDocument(
            client_id=client.client_id,
            metadata=metadata,
            content_hash=content_hash,
            effective_from=effective_from,
            effective_to=effective_to,
            chunks=chunks,
        )

    @staticmethod
    def _dates_overlap(
        first_start: date,
        first_end: date | None,
        second_start: date,
        second_end: date | None,
    ) -> bool:

        return (
            first_start <= (second_end or date.max)
            and second_start <= (first_end or date.max)
        )
