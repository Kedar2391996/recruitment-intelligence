from collections import Counter
from dataclasses import asdict
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import (
    Client,
    Requisition,
)

from app.services.intelligence_service import (
    IntelligenceService,
)

from app.schemas.recruitment import (
    BottleneckDetails,
)

from app.api.monitoring_schemas import (
    ClientRequisitionsResponse,
    ClientBottlenecksResponse,
)


class ClientMonitoringService:

    def __init__(self, session: Session):

        self.session = session

        self.intelligence_service = (
            IntelligenceService(session)
        )

    def list_requisitions(
        self,
        client_id: int,
    ) -> ClientRequisitionsResponse:

        stmt = (
            select(Requisition.requisition_code)
            .join(
                Client,
                Client.client_id == Requisition.client_id,
            )
            .where(
                Requisition.client_id == client_id,
                Client.is_active.is_(True),
            )
            .order_by(
                Requisition.requisition_code
            )
        )

        requisition_codes = (
            self.session.scalars(stmt).all()
        )

        requisitions = [

            self.intelligence_service.get_requisition_details(
                client_id=client_id,
                requisition_code=code,
            )

            for code in requisition_codes
        ]

        status_counts = Counter(
            item.requisition_status
            for item in requisitions
        )

        open_position_count = sum(

            item.positions.open

            for item in requisitions

            if item.requisition_status == "OPEN"
        )

        return ClientRequisitionsResponse(

            client_id=client_id,

            requisition_count=len(requisitions),

            open_requisition_count=(
                status_counts.get("OPEN", 0)
            ),

            on_hold_requisition_count=(
                status_counts.get("ON_HOLD", 0)
            ),

            open_position_count=open_position_count,

            status_breakdown=dict(status_counts),

            requisitions=requisitions,
        )

    def get_client_bottlenecks(
        self,
        client_id: int,
    ) -> ClientBottlenecksResponse:

        client = self.session.scalar(

            select(Client).where(

                Client.client_id == client_id,

                Client.is_active.is_(True),
            )
        )

        if client is None:

            raise ValueError(
                "Active client not found."
            )

        as_of = datetime.now(
            ZoneInfo(client.timezone)
        )

        detected = (
            self.intelligence_service
            .bottleneck_service.detect(
                client_id=client_id,
                as_of=as_of,
            )
        )

        bottlenecks = [

            BottleneckDetails(**asdict(item))

            for item in detected
        ]

        severity_counts = Counter(

            item.severity

            for item in bottlenecks
        )

        monitoring_counts = Counter(

            item.monitoring_type

            for item in bottlenecks
        )

        affected_requisitions = {

            item.requisition_id

            for item in bottlenecks
        }

        return ClientBottlenecksResponse(

            client_id=client_id,

            evaluated_at=as_of,

            bottleneck_count=len(bottlenecks),

            affected_requisition_count=(
                len(affected_requisitions)
            ),

            critical_count=(
                severity_counts.get("CRITICAL", 0)
            ),

            high_count=(
                severity_counts.get("HIGH", 0)
            ),

            medium_count=(
                severity_counts.get("MEDIUM", 0)
            ),

            low_count=(
                severity_counts.get("LOW", 0)
            ),

            reactive_count=(
                monitoring_counts.get("REACTIVE", 0)
            ),

            proactive_count=(
                monitoring_counts.get("PROACTIVE", 0)
            ),

            breached_activity_count=sum(

                item.breached_count

                for item in bottlenecks
            ),

            at_risk_activity_count=sum(

                item.at_risk_count

                for item in bottlenecks
            ),

            bottlenecks=bottlenecks,
        )