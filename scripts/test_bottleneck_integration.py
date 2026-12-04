
from collections import Counter
from dataclasses import asdict
from datetime import datetime
from zoneinfo import ZoneInfo
import json

from sqlalchemy import select

from app.database.connection import SessionLocal

from app.database.models import Client

from app.repositories.sla_repository import (
    SLARepository
)

from app.repositories.recruitment_repository import (
    RecruitmentRepository
)

from app.services.bottleneck_service import (
    BottleneckService
)


def main():

    as_of = datetime.now(
        ZoneInfo("Asia/Kolkata")
    )

    all_bottlenecks = []

    with SessionLocal() as session:

        sla_repository = SLARepository(
            session
        )

        recruitment_repository = (
            RecruitmentRepository(session)
        )

        service = BottleneckService(

            recruitment_repository,

            sla_repository
        )

        clients = session.scalars(

            select(Client)

            .where(
                Client.is_active.is_(True)
            )

            .order_by(Client.client_code)

        ).all()

        print("=" * 80)

        print("RECRUITMENT BOTTLENECK INTELLIGENCE")

        print("Evaluation time:", as_of)

        print("=" * 80)

        for client in clients:

            print("\nCLIENT:", client.client_code)

            print("NAME:", client.client_name)

            bottlenecks = service.detect(

                client_id=client.client_id,

                as_of=as_of
            )

            all_bottlenecks.extend(
                bottlenecks
            )

            print(
                "Detected bottlenecks:",
                len(bottlenecks)
            )

            for item in bottlenecks:

                print("-" * 80)

                print(
                    "Requisition:",
                    item.requisition_code
                )

                print(
                    "Bottleneck:",
                    item.bottleneck_type
                )

                print(
                    "Severity:",
                    item.severity
                )

                print(
                    "Monitoring:",
                    item.monitoring_type
                )

                print(
                    "Responsible:",
                    item.responsible_party
                )

                print(
                    "Responsible user:",
                    item.responsible_user_id
                )

                print(
                    "Responsible supplier:",
                    item.responsible_supplier_id
                )

                print(
                    "Affected activities:",
                    item.affected_count
                )

                print(
                    "Breached activities:",
                    item.breached_count
                )

                print(
                    "At-risk activities:",
                    item.at_risk_count
                )

                print(
                    "Max overdue hours:",
                    round(
                        item.max_overdue_minutes / 60,
                        2
                    )
                )

                print(
                    "Description:",
                    item.description
                )

                print(
                    "Evidence:",
                    json.dumps(
                        item.evidence,
                        indent=2,
                        default=str
                    )
                )

        print("\n" + "=" * 80)

        print("CONSOLIDATED BOTTLENECK SUMMARY")

        print("=" * 80)

        type_summary = Counter(

            item.bottleneck_type

            for item in all_bottlenecks
        )

        for name, count in sorted(
            type_summary.items()
        ):

            print(f"{name:45} {count}")

        print("\nSEVERITY SUMMARY")

        severity_summary = Counter(

            item.severity.value

            for item in all_bottlenecks
        )

        for severity, count in sorted(
            severity_summary.items()
        ):

            print(f"{severity:15} {count}")

        print(
            "\nTotal bottlenecks:",
            len(all_bottlenecks)
        )

        print(
            "Total breached SLA activities:",
            sum(
                item.breached_count
                for item in all_bottlenecks
            )
        )

        print(
            "Total at-risk SLA activities:",
            sum(
                item.at_risk_count
                for item in all_bottlenecks
            )
        )

        with open(

            "bottleneck_results.json",

            "w",

            encoding="utf-8"

        ) as file:

            json.dump(

                [
                    asdict(item)
                    for item in all_bottlenecks
                ],

                file,

                indent=2,

                default=str
            )

        print(
            "\nResults exported to bottleneck_results.json"
        )


if __name__ == "__main__":

    main()
