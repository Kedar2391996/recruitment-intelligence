
import json

from app.database.connection import SessionLocal

from app.rag.ingestion_service import (
    KnowledgeIngestionService,
)

from app.rag.embedding_service import (
    EmbeddingServiceError,
)


def main():

    print("=" * 70)
    print("KNOWLEDGE BASE INGESTION")
    print("=" * 70)

    try:

        with SessionLocal() as session:

            service = KnowledgeIngestionService(
                session
            )

            result = service.ingest_all()

        print("\n" + "=" * 70)
        print("INGESTION SUMMARY")
        print("=" * 70)

        print(
            json.dumps(
                result,
                indent=4,
            )
        )

        print("\nKNOWLEDGE BASE INGESTION COMPLETED")

    except EmbeddingServiceError as exc:

        print(f"\nERROR CODE: {exc.code}")
        print(f"MESSAGE: {exc}")
        print(f"RETRYABLE: {exc.retryable}")

        print("INGESTION FAILED")

        raise SystemExit(1)

    except Exception as exc:

        print(
            f"\nERROR TYPE: {type(exc).__name__}"
        )

        print(f"MESSAGE: {exc}")

        print("INGESTION FAILED")

        raise SystemExit(1)


if __name__ == "__main__":
    main()
