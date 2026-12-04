import hashlib
import json
import logging

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, text

from app.database.connection import SessionLocal
from app.database.models import Client, Requisition

from app.services.client_monitoring_service import (
    ClientMonitoringService,
)

from app.workflows.workflow_service import (
    WorkflowService,
)

from app.workflows.workflow_listing_service import (
    WorkflowListingService,
)


logger = logging.getLogger(__name__)


class ProactiveMonitoringService:

    # Shared lock identifier for scheduler instances.
    SCHEDULER_LOCK_ID = 73120401

    TERMINAL_STATUSES = {
        "COMPLETED",
        "PARTIALLY_COMPLETED",
        "EXECUTION_FAILED",
        "FAILED",
        "REJECTED",
        "NO_ACTION_REQUIRED",
    }

    VOLATILE_FIELDS = {
        "detected_at",
        "evaluated_at",
        "elapsed_minutes",
        "remaining_minutes",
        "overdue_minutes",
        "max_overdue_minutes",
        "utilization_percentage",
        "max_utilization_percentage",
    }

    def __init__(
        self,
        cooldown_minutes: int = 30,
        max_investigations: int = 2,
    ):

        if cooldown_minutes < 1:
            raise ValueError("Invalid cooldown.")

        if max_investigations < 1:
            raise ValueError(
                "Invalid investigation limit."
            )

        self.cooldown = timedelta(
            minutes=cooldown_minutes
        )

        self.max_investigations = (
            max_investigations
        )

        self.workflow_service = WorkflowService()

        self.listing_service = (
            WorkflowListingService()
        )

    # ------------------------------------------
    # Normalize evidence for duplicate detection
    # ------------------------------------------

    @classmethod
    def _normalize_evidence(cls, value):

        if isinstance(value, dict):

            return {
                key: cls._normalize_evidence(item)
                for key, item in value.items()
                if key not in cls.VOLATILE_FIELDS
            }

        if isinstance(value, list):

            normalized = [
                cls._normalize_evidence(item)
                for item in value
            ]

            return sorted(
                normalized,
                key=lambda item: json.dumps(
                    item,
                    sort_keys=True,
                    default=str,
                ),
            )

        return value

    @classmethod
    def build_fingerprint(
        cls,
        bottlenecks: list[dict],
    ) -> str:

        normalized = cls._normalize_evidence(
            bottlenecks
        )

        payload = json.dumps(
            normalized,
            sort_keys=True,
            default=str,
            separators=(",", ":"),
        )

        return hashlib.sha256(
            payload.encode("utf-8")
        ).hexdigest()

    # ------------------------------------------
    # Active client discovery
    # ------------------------------------------

    @staticmethod
    def get_active_client_ids() -> list[int]:

        with SessionLocal() as session:

            return list(
                session.scalars(
                    select(Client.client_id)
                    .where(
                        Client.is_active.is_(True)
                    )
                    .order_by(Client.client_id)
                ).all()
            )

    # ------------------------------------------
    # Collect current bottlenecks
    # ------------------------------------------

    @staticmethod
    def collect_candidates(
        client_id: int,
    ) -> dict[str, list[dict]]:

        with SessionLocal() as session:

            now = datetime.now(timezone.utc)

            open_codes = set(
                session.scalars(
                    select(
                        Requisition.requisition_code
                    ).where(
                        Requisition.client_id
                        == client_id,

                        Requisition.requisition_status
                        == "OPEN",

                        Requisition.released_at
                        .is_not(None),

                        Requisition.released_at <= now,
                    )
                ).all()
            )

            if not open_codes:
                return {}

            monitoring = ClientMonitoringService(
                session
            )

            result = (
                monitoring.get_client_bottlenecks(
                    client_id=client_id
                )
            )

            grouped = defaultdict(list)

            for bottleneck in result.bottlenecks:

                code = bottleneck.requisition_code

                if code not in open_codes:
                    continue

                grouped[code].append(
                    bottleneck.model_dump(
                        mode="json"
                    )
                )

            return dict(grouped)

    # ------------------------------------------
    # Investigation eligibility
    # ------------------------------------------

    def evaluate_eligibility(
        self,
        client_id: int,
        requisition_code: str,
        bottlenecks: list[dict],
    ) -> tuple[bool, str]:

        if not bottlenecks:

            return False, "NO_BOTTLENECKS"

        workflows = (
            self.listing_service.list_workflows(
                client_id=client_id,
                requisition_code=requisition_code,
                limit=200,
            )
        )

        if not workflows:

            return True, "NEW_BOTTLENECKS"

        # Check all returned workflows, not just
        # the latest investigation.

        for workflow in workflows:

            if (
                workflow.get("is_interrupted")
                or workflow.get("workflow_status")
                not in self.TERMINAL_STATUSES
            ):

                return False, "ACTIVE_WORKFLOW_EXISTS"

        latest = workflows[0]

        timestamp = (
            latest.get("completed_at")
            or latest.get("checkpoint_created_at")
            or latest.get("started_at")
        )

        if not timestamp:

            return False, "MISSING_WORKFLOW_TIMESTAMP"

        if isinstance(timestamp, str):

            timestamp = datetime.fromisoformat(
                timestamp
            )

        if timestamp.tzinfo is None:

            timestamp = timestamp.replace(
                tzinfo=timezone.utc
            )

        elapsed = (
            datetime.now(timezone.utc)
            - timestamp
        )

        if elapsed < self.cooldown:

            return False, "COOLDOWN_ACTIVE"

        if latest["workflow_status"] == "FAILED":

            return True, "RETRY_FAILED_INVESTIGATION"

        previous = self.workflow_service.get_workflow(
            client_id=client_id,
            workflow_id=latest["workflow_id"],
        )

        previous_bottlenecks = (
            previous["state"].get(
                "bottlenecks",
                [],
            )
        )

        current_fingerprint = (
            self.build_fingerprint(bottlenecks)
        )

        previous_fingerprint = (
            self.build_fingerprint(
                previous_bottlenecks
            )
        )

        if (
            current_fingerprint
            == previous_fingerprint
        ):

            return False, "UNCHANGED_BOTTLENECKS"

        return True, "BOTTLENECK_EVIDENCE_CHANGED"

    # ------------------------------------------
    # Monitoring priority
    # ------------------------------------------

    @staticmethod
    def _priority(candidate: dict) -> tuple:

        severity_rank = {
            "CRITICAL": 4,
            "HIGH": 3,
            "MEDIUM": 2,
            "LOW": 1,
        }

        bottlenecks = candidate["bottlenecks"]

        return (
            -max(
                severity_rank.get(
                    item["severity"], 0
                )
                for item in bottlenecks
            ),
            -sum(
                item.get("breached_count", 0)
                for item in bottlenecks
            ),
            -max(
                item.get(
                    "max_overdue_minutes", 0
                )
                for item in bottlenecks
            ),
            candidate["client_id"],
            candidate["requisition_code"],
        )

    # ------------------------------------------
    # Execute one monitoring cycle
    # ------------------------------------------

    def run_cycle(
        self,
        dry_run: bool = True,
    ) -> dict:

        started_at = datetime.now(timezone.utc)

        report = {
            "started_at": started_at.isoformat(),
            "dry_run": dry_run,
            "status": "RUNNING",
            "clients_scanned": 0,
            "requisitions_with_bottlenecks": 0,
            "investigations_started": 0,
            "decisions": [],
            "errors": [],
        }

        # Keep the same database connection for
        # the entire advisory-lock lifetime.

        with SessionLocal() as lock_session:

            acquired = lock_session.execute(
                text(
                    "SELECT pg_try_advisory_lock(:id)"
                ),
                {"id": self.SCHEDULER_LOCK_ID},
            ).scalar_one()

            if not acquired:

                report["status"] = "SKIPPED_LOCKED"

                report["completed_at"] = (
                    datetime.now(
                        timezone.utc
                    ).isoformat()
                )

                return report

            try:

                candidates = []

                for client_id in (
                    self.get_active_client_ids()
                ):

                    try:

                        grouped = (
                            self.collect_candidates(
                                client_id
                            )
                        )

                        report["clients_scanned"] += 1

                        for code, items in (
                            grouped.items()
                        ):

                            candidates.append({
                                "client_id": client_id,
                                "requisition_code": code,
                                "bottlenecks": items,
                            })

                    except Exception as error:

                        logger.error(
                            "Client monitoring failed: "
                            "client=%s error=%s",
                            client_id,
                            type(error).__name__,
                        )

                        report["errors"].append({
                            "client_id": client_id,
                            "error_type": (
                                type(error).__name__
                            ),
                        })

                candidates.sort(
                    key=self._priority
                )

                report[
                    "requisitions_with_bottlenecks"
                ] = len(candidates)

                selected_count = 0

                for candidate in candidates:

                    client_id = candidate["client_id"]

                    code = candidate[
                        "requisition_code"
                    ]

                    decision = {
                        "client_id": client_id,
                        "requisition_code": code,
                        "bottleneck_count": len(
                            candidate["bottlenecks"]
                        ),
                    }

                    try:

                        eligible, reason = (
                            self.evaluate_eligibility(
                                client_id=client_id,
                                requisition_code=code,
                                bottlenecks=candidate[
                                    "bottlenecks"
                                ],
                            )
                        )

                        decision["reason"] = reason

                        if not eligible:

                            decision["action"] = "SKIP"

                        elif (
                            selected_count
                            >= self.max_investigations
                        ):

                            decision["action"] = "DEFER"

                            decision["reason"] = (
                                "CYCLE_LIMIT_REACHED"
                            )

                        elif dry_run:

                            selected_count += 1

                            decision["action"] = (
                                "WOULD_START"
                            )

                        else:

                            selected_count += 1

                            result = (
                                self.workflow_service
                                .start_workflow(
                                    client_id=client_id,
                                    requisition_code=code,
                                    trigger_type="SCHEDULED",
                                )
                            )

                            report[
                                "investigations_started"
                            ] += 1

                            decision["action"] = (
                                "STARTED"
                            )

                            decision["workflow_id"] = (
                                result["workflow_id"]
                            )

                            decision["workflow_status"] = (
                                result["workflow_status"]
                            )

                    except Exception as error:

                        decision["action"] = "ERROR"

                        decision["error_type"] = (
                            type(error).__name__
                        )

                        report["errors"].append({
                            "client_id": client_id,
                            "requisition_code": code,
                            "error_type": (
                                type(error).__name__
                            ),
                        })

                        logger.error(
                            "Investigation processing "
                            "failed: client=%s "
                            "requisition=%s error=%s",
                            client_id,
                            code,
                            type(error).__name__,
                        )

                    report["decisions"].append(
                        decision
                    )

                report["status"] = (
                    "COMPLETED_WITH_ERRORS"
                    if report["errors"]
                    else "COMPLETED"
                )

            finally:

                lock_session.execute(
                    text(
                        "SELECT pg_advisory_unlock(:id)"
                    ),
                    {"id": self.SCHEDULER_LOCK_ID},
                )

        report["completed_at"] = (
            datetime.now(timezone.utc).isoformat()
        )

        return report