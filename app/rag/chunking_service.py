
from dataclasses import dataclass

import tiktoken

from app.rag.document_parser import DocumentSection


@dataclass(frozen=True)
class DocumentChunk:
    chunk_index: int
    section_title: str | None
    page_number: int | None
    chunk_text: str
    token_count: int


class ChunkingService:

    def __init__(
        self,
        chunk_size: int = 500,
        chunk_overlap: int = 75,
        encoding_name: str = "cl100k_base",
    ):

        if chunk_size <= 0:
            raise ValueError(
                "Chunk size must be positive."
            )

        if not 0 <= chunk_overlap < chunk_size:
            raise ValueError(
                "Invalid chunk overlap."
            )

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

        self.encoding = tiktoken.get_encoding(
            encoding_name
        )

    def count_tokens(
        self,
        text: str,
    ) -> int:

        return len(
            self.encoding.encode_ordinary(text)
        )

    def create_chunks(
        self,
        sections: list[DocumentSection],
    ) -> list[DocumentChunk]:

        chunks = []

        for section in sections:

            text = section.text.strip()

            if not text:
                continue

            prefix = (
                f"{section.section_title}\n\n"
                if section.section_title
                else ""
            )

            prefix_tokens = self.count_tokens(
                prefix
            )

            available_tokens = (
                self.chunk_size - prefix_tokens
            )

            if available_tokens <= self.chunk_overlap:
                raise ValueError(
                    "Section heading is too long "
                    "for the configured chunk size."
                )

            tokens = self.encoding.encode_ordinary(
                text
            )

            start = 0

            while start < len(tokens):

                end = min(
                    start + available_tokens,
                    len(tokens),
                )

                while end > start:

                    try:
                        body = self.encoding.decode(
                            tokens[start:end],
                            errors="strict",
                        ).strip()

                    except UnicodeDecodeError:
                        end -= 1
                        continue

                    chunk_text = (
                        prefix + body
                    ).strip()

                    token_count = self.count_tokens(
                        chunk_text
                    )

                    if token_count <= self.chunk_size:
                        break

                    end -= 1

                if end <= start:
                    raise ValueError(
                        "Unable to create a valid chunk."
                    )

                if body:

                    chunks.append(
                        DocumentChunk(
                            chunk_index=len(chunks),
                            section_title=section.section_title,
                            page_number=section.page_number,
                            chunk_text=chunk_text,
                            token_count=token_count,
                        )
                    )

                if end >= len(tokens):
                    break

                next_start = max(
                    start + 1,
                    end - self.chunk_overlap,
                )

                while next_start < end:

                    try:
                        self.encoding.decode(
                            tokens[next_start:end],
                            errors="strict",
                        )
                        break

                    except UnicodeDecodeError:
                        next_start += 1

                start = next_start

        return chunks
