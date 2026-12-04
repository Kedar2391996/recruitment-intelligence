
from sqlalchemy import select

from app.database.connection import SessionLocal
from app.database.models import (
    Client,
    Supplier,
    ClientSupplier,
    Specialization,
    SupplierSpecialization,
)

from app.integrations.vms.client import VMSClient


def get_external_supplier_availability(
    client_id: int,
    supplier_code: str,
    specialization_code: str,
) -> dict:
    """Retrieve supplier candidate availability and
    estimated submission time from the external VMS.

    Availability is not a guarantee of candidate suitability.
    """

    supplier_code = supplier_code.strip().upper()
    specialization_code = (
        specialization_code.strip().upper()
    )

    with SessionLocal() as session:

        stmt = (
            select(Supplier.supplier_id)
            .join(
                ClientSupplier,
                ClientSupplier.supplier_id
                == Supplier.supplier_id,
            )
            .join(
                Client,
                Client.client_id
                == ClientSupplier.client_id,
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
                Client.client_id == client_id,
                Supplier.supplier_code == supplier_code,
                Specialization.specialization_code
                == specialization_code,
                Client.is_active.is_(True),
                Supplier.is_active.is_(True),
                ClientSupplier.is_active.is_(True),
                SupplierSpecialization.is_active.is_(True),
                Specialization.is_active.is_(True),
            )
        )

        supplier_id = session.scalar(stmt)

    if supplier_id is None:
        return {
            "success": False,
            "data": None,
            "error": {
                "code": "SUPPLIER_NOT_ELIGIBLE",
                "message": (
                    "Supplier or specialization is not "
                    "eligible for this client."
                ),
                "retryable": False,
            },
        }

    return VMSClient().get_supplier_availability(
        supplier_code,
        specialization_code,
    )
