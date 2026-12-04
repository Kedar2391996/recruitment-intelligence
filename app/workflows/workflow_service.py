
from uuid import UUID, uuid4
from typing import Literal

from langgraph.types import Command

from app.workflows.checkpoint_service import (
    get_checkpointer,
)

from app.workflows.recruitment_graph import (
    build_multi_agent_graph,
)

from app.workflows.approval_schemas import (
    ApprovalSubmission,
)

from app.workflows.approval_nodes import (
    validate_approval_submission,
)

from app.workflows.nodes import audit_event


class WorkflowNotFoundError(Exception):
    pass


class WorkflowService:

    EXECUTION_NODES = {
        "ready_for_execution",
        "execute_approved_actions",
        "evaluate_execution_results",
        "finalize_execution_workflow",
    }

    TERMINAL_EXECUTION_STATUSES = {
        "COMPLETED",
        "PARTIALLY_COMPLETED",
        "EXECUTION_FAILED",
    }

    # ----------------------------------------------
    # Workflow configuration
    # ----------------------------------------------

    @staticmethod
    def _build_config(
        workflow_id: str,
    ) -> dict:

        normalized_id = str(
            UUID(workflow_id)
        )

        return {
            "configurable": {
                "thread_id": normalized_id,
            }
        }

    @staticmethod
    def _validate_scope(
        state: dict,
        client_id: int,
        workflow_id: str,
    ) -> None:

        if (
            type(client_id) is not int
            or client_id <= 0
            or not state
            or state.get("client_id") != client_id
            or state.get("workflow_id") != workflow_id
        ):

            raise WorkflowNotFoundError(
                "Workflow not found for this client."
            )

    # ----------------------------------------------
    # Serialize durable checkpoint
    # ----------------------------------------------

    @staticmethod
    def _serialize_snapshot(
        snapshot,
    ) -> dict:

        interrupts = []

        for task in snapshot.tasks:

            for item in task.interrupts:

                interrupts.append({
                    "interrupt_id": getattr(
                        item, "id", None
                    ),
                    "value": item.value,
                })

        return {
            "workflow_id": snapshot.values.get(
                "workflow_id"
            ),

            "workflow_status": snapshot.values.get(
                "workflow_status"
            ),

            "current_stage": snapshot.values.get(
                "current_stage"
            ),

            "state": dict(snapshot.values),

            "next_nodes": list(snapshot.next),

            "is_interrupted": bool(interrupts),

            "interrupts": interrupts,

            "checkpoint_id": (
                snapshot.config
                .get("configurable", {})
                .get("checkpoint_id")
            ),

            "checkpoint_created_at": (
                snapshot.created_at
            ),
        }

    # ----------------------------------------------
    # Start recruitment intelligence workflow
    # ----------------------------------------------

    def start_workflow(
        self,
        client_id: int,
        requisition_code: str,
        trigger_type: Literal[
            "MANUAL",
            "SCHEDULED",
            "EVENT_DRIVEN",
        ] = "MANUAL",
    ) -> dict:

        if type(client_id) is not int or client_id <= 0:

            raise ValueError(
                "Invalid client ID."
            )

        if not requisition_code.strip():

            raise ValueError(
                "Requisition code is required."
            )

        if trigger_type not in {
            "MANUAL",
            "SCHEDULED",
            "EVENT_DRIVEN",
        }:

            raise ValueError(
                "Invalid trigger type."
            )

        workflow_id = str(uuid4())

        config = self._build_config(
            workflow_id
        )

        initial_state = {
            "workflow_id": workflow_id,

            "client_id": client_id,

            "requisition_code": (
                requisition_code.strip()
            ),

            "trigger_type": trigger_type,
        }

        with get_checkpointer() as checkpointer:

            graph = build_multi_agent_graph(
                checkpointer=checkpointer,
            )

            graph.invoke(
                initial_state,
                config=config,
            )

            snapshot = graph.get_state(
                config
            )

            return self._serialize_snapshot(
                snapshot
            )

    # ----------------------------------------------
    # Retrieve existing workflow
    # ----------------------------------------------

    def get_workflow(
        self,
        client_id: int,
        workflow_id: str,
    ) -> dict:

        config = self._build_config(
            workflow_id
        )

        workflow_id = config[
            "configurable"
        ]["thread_id"]

        with get_checkpointer() as checkpointer:

            graph = build_multi_agent_graph(
                checkpointer=checkpointer,
            )

            snapshot = graph.get_state(
                config
            )

            self._validate_scope(
                state=snapshot.values,
                client_id=client_id,
                workflow_id=workflow_id,
            )

            return self._serialize_snapshot(
                snapshot
            )

    # ----------------------------------------------
    # Submit human approval
    # ----------------------------------------------

    def submit_approval(
        self,
        client_id: int,
        workflow_id: str,
        actor_user_id: int,
        submission: ApprovalSubmission,
    ) -> dict:

        if (
            type(actor_user_id) is not int
            or actor_user_id <= 0
        ):

            raise ValueError(
                "Invalid approval actor."
            )

        submission = (
            ApprovalSubmission.model_validate(
                submission
            )
        )

        config = self._build_config(
            workflow_id
        )

        workflow_id = config[
            "configurable"
        ]["thread_id"]

        with get_checkpointer() as checkpointer:

            graph = build_multi_agent_graph(
                checkpointer=checkpointer,
            )

            snapshot = graph.get_state(
                config
            )

            self._validate_scope(
                state=snapshot.values,
                client_id=client_id,
                workflow_id=workflow_id,
            )

            approval_interrupted = any(
                task.name == "await_human_approval"
                and bool(task.interrupts)
                for task in snapshot.tasks
            )

            if not approval_interrupted:

                raise ValueError(
                    "Workflow is not interrupted "
                    "for human approval."
                )

            validate_approval_submission(
                state=snapshot.values,
                actor_user_id=actor_user_id,
                submission=submission,
            )

            resume_data = {
                "actor_user_id": actor_user_id,

                "submission": submission.model_dump(
                    mode="json"
                ),
            }

            # The updated graph automatically
            # continues into corrective execution
            # when approved actions are available.

            graph.invoke(
                Command(
                    resume=resume_data
                ),
                config=config,
                durability="sync",
            )

            updated_snapshot = graph.get_state(
                config
            )

            return self._serialize_snapshot(
                updated_snapshot
            )

    # ----------------------------------------------
    # Controlled execution continuation
    # ----------------------------------------------

    def continue_execution(
        self,
        client_id: int,
        workflow_id: str,
    ) -> dict:

        """
        Internal execution recovery entry point.

        Only trusted persisted workflow state is used.
        This method does not accept new recommendations
        or approval decisions from the caller.

        Automatic retry scheduling is handled separately.
        """

        config = self._build_config(
            workflow_id
        )

        workflow_id = config[
            "configurable"
        ]["thread_id"]

        with get_checkpointer() as checkpointer:

            graph = build_multi_agent_graph(
                checkpointer=checkpointer,
            )

            snapshot = graph.get_state(
                config
            )

            state = dict(snapshot.values)

            self._validate_scope(
                state=state,
                client_id=client_id,
                workflow_id=workflow_id,
            )

            workflow_status = state.get(
                "workflow_status"
            )

            # Never bypass an active human interrupt.

            if any(
                task.interrupts
                for task in snapshot.tasks
            ):

                raise ValueError(
                    "Interrupted workflows must be "
                    "resumed through their authorized "
                    "approval mechanism."
                )

            # Verify persisted human approval.

            approved_ids = state.get(
                "approved_recommendation_ids",
                [],
            )

            approved_by = state.get(
                "approved_by"
            )

            if (
                state.get("approval_status")
                not in {
                    "APPROVED",
                    "PARTIALLY_APPROVED",
                }
                or not approved_ids
                or type(approved_by) is not int
                or approved_by <= 0
            ):

                raise ValueError(
                    "Workflow has no authorized "
                    "corrective actions."
                )

            # Completed workflows are returned
            # without generating new checkpoints.

            if (
                workflow_status
                in self.TERMINAL_EXECUTION_STATUSES
                and not snapshot.next
            ):

                return self._serialize_snapshot(
                    snapshot
                )

            # Do not automatically retry uncertain
            # or retry-pending execution outcomes.
            # A dedicated retry policy is required.

            if workflow_status in {
                "EXECUTION_REVIEW_REQUIRED",
                "EXECUTION_RETRY_PENDING",
            }:

                raise ValueError(
                    "Workflow requires dedicated "
                    "retry or review processing."
                )

            pending_nodes = set(
                snapshot.next
            )

            if pending_nodes:

                # Resume only the execution portion
                # of an interrupted graph.

                if not pending_nodes.issubset(
                    self.EXECUTION_NODES
                ):

                    raise ValueError(
                        "Workflow is not positioned "
                        "at an execution node."
                    )

                if (
                    "execute_approved_actions"
                    in pending_nodes
                    and workflow_status
                    != "READY_FOR_EXECUTION"
                ):

                    raise ValueError(
                        "Execution requires controlled "
                        "recovery processing."
                    )

                resume_config = snapshot.config

            else:

                # Older workflows ended immediately
                # after ready_for_execution.
                #
                # Create a new checkpoint that
                # schedules the execution node.

                if (
                    workflow_status
                    != "READY_FOR_EXECUTION"
                    or state.get("current_stage")
                    != "EXECUTION_PENDING"
                ):

                    raise ValueError(
                        "Workflow is not eligible "
                        "for execution continuation."
                    )

                resume_config = graph.update_state(
                    snapshot.config,
                    {
                        "workflow_status": (
                            "READY_FOR_EXECUTION"
                        ),
                        "current_stage": (
                            "EXECUTION_PENDING"
                        ),
                        "completed_at": None,
                        "audit_trail": [
                            *state.get(
                                "audit_trail",
                                [],
                            ),
                            audit_event(
                                "EXECUTION_CONTINUATION",
                                (
                                    "Execution resumed "
                                    "from durable "
                                    "workflow checkpoint."
                                ),
                            ),
                        ],
                    },
                    as_node="ready_for_execution",
                )

            # Verify the scheduled checkpoint before
            # allowing execution to continue.

            scheduled_snapshot = graph.get_state(
                resume_config
            )

            scheduled_nodes = set(
                scheduled_snapshot.next
            )

            if (
                not scheduled_nodes
                or not scheduled_nodes.issubset(
                    self.EXECUTION_NODES
                )
            ):

                raise RuntimeError(
                    "Invalid execution continuation "
                    "checkpoint."
                )

            # Resume without new input.
            # This prevents restarting the AI agents.

            graph.invoke(
                None,
                config=resume_config,
                durability="sync",
            )

            updated_snapshot = graph.get_state(
                config
            )

            self._validate_scope(
                state=updated_snapshot.values,
                client_id=client_id,
                workflow_id=workflow_id,
            )

            return self._serialize_snapshot(
                updated_snapshot
            )

    # ----------------------------------------------
    # Retrieve durable workflow history
    # ----------------------------------------------

    def get_workflow_history(
        self,
        client_id: int,
        workflow_id: str,
        limit: int = 50,
    ) -> list[dict]:

        if not 1 <= limit <= 200:

            raise ValueError(
                "History limit must be "
                "between 1 and 200."
            )

        config = self._build_config(
            workflow_id
        )

        workflow_id = config[
            "configurable"
        ]["thread_id"]

        with get_checkpointer() as checkpointer:

            graph = build_multi_agent_graph(
                checkpointer=checkpointer,
            )

            latest_snapshot = graph.get_state(
                config
            )

            self._validate_scope(
                state=latest_snapshot.values,
                client_id=client_id,
                workflow_id=workflow_id,
            )

            history = []

            for snapshot in graph.get_state_history(
                config,
                limit=limit,
            ):

                history.append({
                    "checkpoint_id": (
                        snapshot.config
                        .get("configurable", {})
                        .get("checkpoint_id")
                    ),

                    "created_at": (
                        snapshot.created_at
                    ),

                    "workflow_status": (
                        snapshot.values.get(
                            "workflow_status"
                        )
                    ),

                    "current_stage": (
                        snapshot.values.get(
                            "current_stage"
                        )
                    ),

                    "next_nodes": list(
                        snapshot.next
                    ),

                    "metadata": snapshot.metadata,
                })

            return history
