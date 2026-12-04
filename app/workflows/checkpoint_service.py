
import os

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from dotenv import load_dotenv

from psycopg import Connection
from psycopg.rows import dict_row

from langgraph.checkpoint.postgres import (
    PostgresSaver,
)


ROOT_DIR = Path(__file__).resolve().parents[2]

load_dotenv(ROOT_DIR / ".env")

CHECKPOINT_SCHEMA = "langgraph"


def get_checkpoint_database_url() -> str:

    database_url = os.getenv(
        "LANGGRAPH_CHECKPOINT_DB_URL"
    )

    if not database_url:

        raise ValueError(
            "LANGGRAPH_CHECKPOINT_DB_URL "
            "is not configured."
        )

    if not database_url.startswith(
        ("postgresql://", "postgres://")
    ):

        raise ValueError(
            "Invalid PostgreSQL connection URL."
        )

    return database_url


@contextmanager
def get_checkpointer() -> Iterator[PostgresSaver]:

    database_url = get_checkpoint_database_url()

    with Connection.connect(
        database_url,
        autocommit=True,
        prepare_threshold=0,
        row_factory=dict_row,
    ) as connection:

        schema_result = connection.execute(
            "SELECT current_schema() AS schema_name"
        ).fetchone()

        current_schema = (
            schema_result["schema_name"]
            if schema_result
            else None
        )

        if current_schema != CHECKPOINT_SCHEMA:

            raise RuntimeError(
                "Invalid checkpoint schema. "
                f"Expected: {CHECKPOINT_SCHEMA}. "
                f"Actual: {current_schema}."
            )

        checkpointer = PostgresSaver(
            connection
        )

        yield checkpointer


def initialize_checkpoint_database() -> None:

    with get_checkpointer() as checkpointer:

        checkpointer.setup()
