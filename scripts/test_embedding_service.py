
import math

from app.rag.embedding_service import (
    EmbeddingService,
    EmbeddingServiceError,
)


def cosine_similarity(vector_a, vector_b):

    dot_product = sum(
        a * b
        for a, b in zip(vector_a, vector_b, strict=True)
    )

    norm_a = math.sqrt(sum(a * a for a in vector_a))
    norm_b = math.sqrt(sum(b * b for b in vector_b))

    return dot_product / (norm_a * norm_b)


def main():

    try:
        service = EmbeddingService()

        print(f"Embedding model: {service.model}")
        print(f"Dimensions: {service.dimensions}")

        texts = [
            "Existing suppliers have breached candidate submission SLAs.",
            "Vendors failed to provide candidates within the recruitment deadline.",
            "The weather forecast predicts heavy rainfall tomorrow.",
        ]

        embeddings = service.embed_texts(texts)

        assert len(embeddings) == 3
        print("PASS - Batch embedding generation")

        assert all(len(v) == 1536 for v in embeddings)
        print("PASS - Embedding dimensions")

        assert all(
            math.isfinite(value)
            for vector in embeddings
            for value in vector
        )
        print("PASS - Numerical vector validation")

        related_score = cosine_similarity(
            embeddings[0], embeddings[1]
        )

        unrelated_score = cosine_similarity(
            embeddings[0], embeddings[2]
        )

        print(f"Related similarity: {related_score:.4f}")
        print(f"Unrelated similarity: {unrelated_score:.4f}")

        assert related_score > unrelated_score
        print("PASS - Semantic similarity")

        query_embedding = service.embed_text(
            "When can additional suppliers be considered?"
        )

        assert len(query_embedding) == 1536
        print("PASS - Single query embedding")

        assert service.embed_texts([]) == []
        print("PASS - Empty batch handling")

        try:
            service.embed_texts(["   "])

        except ValueError:
            print("PASS - Invalid input handling")

        else:
            raise AssertionError("Blank text should be rejected.")

        print("\n" + "=" * 70)
        print("ALL 7 EMBEDDING SERVICE CHECKS PASSED")
        print("=" * 70)

    except EmbeddingServiceError as exc:

        print(f"ERROR CODE: {exc.code}")
        print(f"MESSAGE: {exc}")
        print(f"RETRYABLE: {exc.retryable}")

        raise SystemExit(1)


if __name__ == "__main__":
    main()
