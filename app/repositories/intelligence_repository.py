
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.database.models import (
    Client,
    Requisition,
    Position,
    Supplier,
    ClientSupplier,
    Specialization,
    SupplierSpecialization,
    BroadcastSupplier,
    Bid,
)


class IntelligenceRepository:

    def __init__(self, session: Session):
        self.session = session

    def get_requisition(
        self,
        client_id: int,
        requisition_code: str,
    ):
        stmt = (
            select(Requisition)
            .join(
                Client,
                Client.client_id == Requisition.client_id,
            )
            .where(
                Requisition.client_id == client_id,
                Requisition.requisition_code == requisition_code,
                Client.is_active.is_(True),
            )
        )

        return self.session.scalar(stmt)

    def get_specialization(
        self,
        specialization_id: int,
    ):
        return self.session.get(
            Specialization,
            specialization_id,
        )

    def get_position_summary(
        self,
        requisition_id: int,
    ):
        stmt = (
            select(
                Position.position_status,
                func.count(Position.position_id),
            )
            .where(
                Position.requisition_id == requisition_id
            )
            .group_by(Position.position_status)
        )

        rows = self.session.execute(stmt).all()

        return {
            status: count
            for status, count in rows
        }

    def get_eligible_suppliers(
        self,
        requisition: Requisition,
    ):
        already_broadcast = (
            select(BroadcastSupplier.client_supplier_id)
            .where(
                BroadcastSupplier.requisition_id
                == requisition.requisition_id
            )
        )

        stmt = (
            select(
                Supplier.supplier_id,
                Supplier.supplier_code,
                Supplier.supplier_name,
                ClientSupplier.client_supplier_id,
            )
            .join(
                ClientSupplier,
                ClientSupplier.supplier_id
                == Supplier.supplier_id,
            )
            .join(
                SupplierSpecialization,
                SupplierSpecialization.supplier_id
                == Supplier.supplier_id,
            )
            .join(
                Specialization,
                Specialization.specialization_id
                == SupplierSpecialization.specialization_id,
            )
            .where(
                ClientSupplier.client_id
                == requisition.client_id,

                SupplierSpecialization.specialization_id
                == requisition.specialization_id,

                Supplier.is_active.is_(True),
                ClientSupplier.is_active.is_(True),
                SupplierSpecialization.is_active.is_(True),
                Specialization.is_active.is_(True),

                ClientSupplier.client_supplier_id.not_in(
                    already_broadcast
                ),
            )
            .order_by(Supplier.supplier_code)
        )

        return [
            dict(row)
            for row in self.session.execute(stmt).mappings()
        ]

    def get_candidate_pipeline(
        self,
        requisition_id: int,
    ):
        stmt = (
            select(
                Bid.bid_status,
                func.count(Bid.bid_id),
            )
            .where(
                Bid.requisition_id == requisition_id
            )
            .group_by(Bid.bid_status)
        )

        rows = self.session.execute(stmt).all()

        return {
            status: count
            for status, count in rows
        }
