
from datetime import datetime, timezone
from uuid import UUID

from psycopg import Connection
from psycopg.rows import dict_row

from app.workflows.checkpoint_service import (
    get_checkpoint_database_url,
    get_checkpointer,
)

from app.workflows.recruitment_graph import (
    build_multi_agent_graph,
)


class WorkflowListingService:

    DEFAULT_LIMIT = 50
    MAX_LIMIT = 200

    # ----------------------------------------------
    # Discover existing workflow threads
    # ----------------------------------------------

    def _get_workflow_ids(self) -> list[str]:

        database_url = (
            get_checkpoint_database_url()
        )

        query = """
            SELECT DISTINCT thread_id
            FROM langgraph.checkpoints
            WHERE checkpoint_ns = ''
            ORDER BY thread_id
        """

        with Connection.connect(
            database_url,
            autocommit=True,
            prepare_threshold=0,
            row_factory=dict_row,
        ) as connection:

            rows = connection.execute(
                query
            ).fetchall()

        workflow_ids = []

        for row in rows:

            thread_id = row["thread_id"]

            try:

                normalized_id = str(
                    UUID(thread_id)
                )

            except (ValueError, TypeError):

                continue

            if normalized_id == thread_id:

                workflow_ids.append(
                    normalized_id
                )

        return workflow_ids

    # ----------------------------------------------
    # Construct dashboard-safe workflow summary
    # ----------------------------------------------

    @staticmethod
    def _build_summary(
        snapshot,
        client_id: int,
        workflow_id: str,
    ) -> dict | None:

        state = snapshot.values

        # Enforce client and workflow isolation.

        if (
            not state
            or type(state.get("client_id")) is not int
            or state.get("client_id") != client_id
            or state.get("workflow_id") != workflow_id
        ):

            return None

        requisition_code = state.get(
            "requisition_code"
        )

        trigger_type = state.get(
            "trigger_type"
        )

        if (
            not requisition_code
            or trigger_type not in {
                "MANUAL",
                "SCHEDULED",
                "EVENT_DRIVEN",
            }
        ):

            return None

        is_interrupted = any(
            bool(task.interrupts)
            for task in snapshot.tasks
        )

        return {
            "workflow_id": workflow_id,

            "client_id": client_id,

            "requisition_code": (
                requisition_code
            ),

            "trigger_type": trigger_type,

            "workflow_status": state.get(
                "workflow_status",
                "RUNNING",
            ),

            "current_stage": state.get(
                "current_stage",
                "INITIALIZATION",
            ),

            "approval_status": state.get(
                "approval_status",
                "NOT_REQUIRED",
            ),

            "bottleneck_count": state.get(
                "bottleneck_count",
                0,
            ),

            "recommendation_count": len(
                state.get(
                    "recommendations",
                    [],
                )
            ),

            "started_at": state.get(
                "started_at"
            ),

            "completed_at": state.get(
                "completed_at"
            ),

            "checkpoint_id": (
                snapshot.config
                .get("configurable", {})
                .get("checkpoint_id")
            ),

            "checkpoint_created_at": (
                snapshot.created_at
            ),

            "is_interrupted": is_interrupted,
        }

    # ----------------------------------------------
    # Chronological sorting
    # ----------------------------------------------

    @staticmethod
    def _sort_key(
        summary: dict,
    ) -> tuple:

        timestamp = (
            summary.get("started_at")
            or summary.get(
                "checkpoint_created_at"
            )
        )

        parsed_timestamp = datetime.min.replace(
            tzinfo=timezone.utc
        )

        if timestamp:

            if isinstance(
                timestamp,
                datetime,
            ):

                parsed_timestamp = timestamp

            else:

                parsed_timestamp = (
                    datetime.fromisoformat(
                        timestamp
                    )
                )

            if parsed_timestamp.tzinfo is None:

                parsed_timestamp = (
                    parsed_timestamp.replace(
                        tzinfo=timezone.utc
                    )
                )

        return (
            parsed_timestamp,
            summary["workflow_id"],
        )

    # ----------------------------------------------
    # List workflows for an authorized client
    # ----------------------------------------------

    def list_workflows(
        self,
        client_id: int,
        requisition_code: str | None = None,
        workflow_status: str | None = None,
        limit: int = DEFAULT_LIMIT,
    ) -> list[dict]:

        if (
            type(client_id) is not int
            or client_id <= 0
        ):

            raise ValueError(
                "Invalid client ID."
            )

        if (
            type(limit) is not int
            or not 1 <= limit <= self.MAX_LIMIT
        ):

            raise ValueError(
                "Workflow limit must be "
                "between 1 and 200."
            )

        if requisition_code is not None:

            requisition_code = (
                requisition_code.strip().upper()
            )

            if (
                not requisition_code
                or len(requisition_code) > 50
            ):

                raise ValueError(
                    "Invalid requisition code filter."
                )

        if workflow_status is not None:

            workflow_status = (
                workflow_status.strip().upper()
            )

            if (
                not workflow_status
                or len(workflow_status) > 50
            ):

                raise ValueError(
                    "Invalid workflow status filter."
                )

        workflow_ids = (
            self._get_workflow_ids()
        )

        if not workflow_ids:

            return []

        summaries = []

        with get_checkpointer() as checkpointer:

            graph = build_multi_agent_graph(
                checkpointer=checkpointer,
            )

            for workflow_id in workflow_ids:

                config = {
                    "configurable": {
                        "thread_id": workflow_id,
                        "checkpoint_ns": "",
                    }
                }

                snapshot = graph.get_state(
                    config
                )

                summary = self._build_summary(
                    snapshot=snapshot,
                    client_id=client_id,
                    workflow_id=workflow_id,
                )

                if summary is None:

                    continue

                # Optional requisition filter.

                if (
                    requisition_code is not None
                    and summary["requisition_code"].upper()
                    != requisition_code
                ):

                    continue

                # Optional workflow status filter.

                if (
                    workflow_status is not None
                    and summary["workflow_status"]
                    != workflow_status
                ):

                    continue

                summaries.append(
                    summary
                )

        # Apply sorting and limits only after
        # enforcing client isolation and filters.

        summaries.sort(
            key=self._sort_key,
            reverse=True,
        )

        return summaries[:limit]
