
from app.workflows.checkpoint_service import (
    CHECKPOINT_SCHEMA,
    initialize_checkpoint_database,
)


def main():

    print("=" * 70)

    print("LANGGRAPH CHECKPOINT SETUP")

    print("=" * 70)

    initialize_checkpoint_database()

    print(
        "PASS - PostgreSQL connection established"
    )

    print(
        f"PASS - Checkpoint schema: "
        f"{CHECKPOINT_SCHEMA}"
    )

    print(
        "PASS - LangGraph checkpoint "
        "tables initialized"
    )

    print("=" * 70)


if __name__ == "__main__":

    main()
