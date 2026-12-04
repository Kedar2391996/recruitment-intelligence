import argparse
import json
import logging
import os

from datetime import datetime, timezone
from pathlib import Path

from apscheduler.schedulers.blocking import (
    BlockingScheduler,
)

from dotenv import load_dotenv

from app.services.proactive_monitoring_service import (
    ProactiveMonitoringService,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_ROOT / ".env")


logger = logging.getLogger(__name__)


def configure_logging():

    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s | "
            "%(levelname)s | "
            "%(name)s | "
            "%(message)s"
        ),
    )


def positive_integer(value):

    number = int(value)

    if number < 1:

        raise argparse.ArgumentTypeError(
            "Value must be greater than zero."
        )

    return number


def parse_arguments():

    parser = argparse.ArgumentParser(
        description=(
            "TalentIQ proactive recruitment "
            "monitoring scheduler"
        )
    )

    modes = parser.add_mutually_exclusive_group()

    modes.add_argument(
        "--dry-run",
        action="store_true",
        help="Evaluate without starting investigations.",
    )

    modes.add_argument(
        "--once",
        action="store_true",
        help="Execute one live monitoring cycle.",
    )

    modes.add_argument(
        "--continuous",
        action="store_true",
        help="Start continuous scheduled monitoring.",
    )

    parser.add_argument(
        "--interval-minutes",
        type=positive_integer,
        default=os.getenv(
            "MONITORING_INTERVAL_MINUTES",
            "5",
        ),
    )

    parser.add_argument(
        "--cooldown-minutes",
        type=positive_integer,
        default=os.getenv(
            "MONITORING_COOLDOWN_MINUTES",
            "30",
        ),
    )

    parser.add_argument(
        "--max-investigations",
        type=positive_integer,
        default=os.getenv(
            "MONITORING_MAX_INVESTIGATIONS",
            "2",
        ),
    )

    return parser.parse_args()


def execute_monitoring_cycle(
    service,
    dry_run=False,
):

    logger.info(
        "Monitoring cycle started | dry_run=%s",
        dry_run,
    )

    try:

        report = service.run_cycle(
            dry_run=dry_run
        )

        logger.info(
            "Monitoring cycle finished | "
            "status=%s | clients=%s | "
            "affected_requisitions=%s | "
            "investigations_started=%s | errors=%s",
            report["status"],
            report["clients_scanned"],
            report["requisitions_with_bottlenecks"],
            report["investigations_started"],
            len(report["errors"]),
        )

        print(
            json.dumps(
                report,
                indent=2,
                default=str,
            ),
            flush=True,
        )

        return report

    except Exception as error:

        logger.error(
            "Monitoring cycle failed | error=%s",
            type(error).__name__,
        )

        raise


def start_scheduler(
    service,
    interval_minutes,
):

    scheduler = BlockingScheduler(
        timezone=timezone.utc,
    )

    scheduler.add_job(
        execute_monitoring_cycle,
        trigger="interval",
        minutes=interval_minutes,
        kwargs={
            "service": service,
            "dry_run": False,
        },
        id="talentiq_proactive_monitoring",
        name="TalentIQ Proactive Monitoring",
        max_instances=1,
        coalesce=True,
        misfire_grace_time=60,
        next_run_time=datetime.now(timezone.utc),
        replace_existing=True,
    )

    logger.info(
        "TalentIQ scheduler started | "
        "interval=%s minutes",
        interval_minutes,
    )

    try:

        scheduler.start()

    except (KeyboardInterrupt, SystemExit):

        logger.info(
            "Scheduler shutdown requested."
        )

    finally:

        if scheduler.running:

            scheduler.shutdown(wait=True)

        logger.info(
            "TalentIQ scheduler stopped."
        )


def main():

    configure_logging()

    args = parse_arguments()

    service = ProactiveMonitoringService(
        cooldown_minutes=args.cooldown_minutes,
        max_investigations=args.max_investigations,
    )

    logger.info(
        "Scheduler configuration | "
        "interval=%s | cooldown=%s | "
        "max_investigations=%s",
        args.interval_minutes,
        args.cooldown_minutes,
        args.max_investigations,
    )

    if args.continuous:

        start_scheduler(
            service=service,
            interval_minutes=args.interval_minutes,
        )

    else:

        report = execute_monitoring_cycle(
            service=service,
            dry_run=not args.once,
        )

        if report["errors"]:

            raise SystemExit(1)


if __name__ == "__main__":

    main()