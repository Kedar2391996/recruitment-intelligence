
import json

from collections import Counter
from pathlib import Path

from app.rag.document_parser import (
    DocumentParser,
    DocumentSection,
)
from app.rag.chunking_service import ChunkingService


ROOT_DIR = Path(__file__).resolve().parents[1]
KNOWLEDGE_DIR = ROOT_DIR / "knowledge_base"


def main():

    manifest = json.loads(
        (KNOWLEDGE_DIR / "manifest.json")
        .read_text(encoding="utf-8")
    )

    assert len(manifest) == 15

    parser = DocumentParser()

    chunker = ChunkingService(
        chunk_size=500,
        chunk_overlap=75,
    )

    client_counts = Counter()
    total_sections = 0
    total_chunks = 0
    total_tokens = 0

    all_chunks = []

    for item in manifest:

        path = (
            KNOWLEDGE_DIR
            / item["relative_path"]
        )

        sections = parser.parse(path)

        chunks = chunker.create_chunks(
            sections
        )

        assert sections
        assert chunks

        assert [
            chunk.chunk_index
            for chunk in chunks
        ] == list(range(len(chunks)))

        for chunk in chunks:

            assert chunk.chunk_text.strip()
            assert chunk.section_title

            assert (
                0 < chunk.token_count <= 500
            )

            assert (
                chunk.token_count
                == chunker.count_tokens(
                    chunk.chunk_text
                )
            )

        client_counts[
            item["client_code"]
        ] += 1

        total_sections += len(sections)
        total_chunks += len(chunks)

        total_tokens += sum(
            chunk.token_count
            for chunk in chunks
        )

        all_chunks.extend(chunks)

        print(
            f"PASS - {item['client_code']}/"
            f"{item['source_filename']} | "
            f"Sections: {len(sections)} | "
            f"Chunks: {len(chunks)}"
        )

    assert dict(client_counts) == {
        "CL001": 5,
        "CL002": 5,
        "CL003": 5,
    }

    # Verify oversized section handling.

    long_section = DocumentSection(
        section_title="Oversized policy section",
        text=(
            "Supplier eligibility must be validated. "
            * 300
        ),
    )

    long_chunks = chunker.create_chunks(
        [long_section]
    )

    assert len(long_chunks) > 1

    assert all(
        0 < chunk.token_count <= 500
        for chunk in long_chunks
    )

    print("PASS - Oversized section chunking")

    # Verify empty content handling.

    assert chunker.create_chunks([
        DocumentSection(
            section_title="Empty",
            text="   ",
        )
    ]) == []

    print("PASS - Empty section handling")

    print("\n" + "=" * 70)
    print("DOCUMENT PROCESSING SUMMARY")
    print("=" * 70)

    print(f"Documents: {len(manifest)}")
    print(f"Sections: {total_sections}")
    print(f"Chunks: {total_chunks}")
    print(f"Total tokens: {total_tokens}")

    print(
        "Average tokens per chunk: "
        f"{total_tokens / total_chunks:.2f}"
    )

    print(
        "Maximum chunk tokens: "
        f"{max(c.token_count for c in all_chunks)}"
    )

    sample = next(
        chunk
        for chunk in all_chunks
        if "Additional supplier distribution"
        in (chunk.section_title or "")
    )

    print("\nSAMPLE CHUNK")
    print("-" * 70)

    print(f"Section: {sample.section_title}")
    print(f"Tokens: {sample.token_count}")
    print(f"Content:\n{sample.chunk_text}")

    print("\n" + "=" * 70)
    print("ALL DOCUMENT PROCESSING CHECKS PASSED")
    print("=" * 70)


if __name__ == "__main__":
    main()
