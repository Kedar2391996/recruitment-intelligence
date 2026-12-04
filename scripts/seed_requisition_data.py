
from datetime import datetime, timedelta, time
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import select, func

from app.database.connection import SessionLocal

from app.database.models import (
    Client,
    Supplier,
    ClientSupplier,
    Specialization,
    SupplierSpecialization,
    User,
    Role,
    UserRole,
    UserClient,
    Requisition,
    Position,
    Broadcast,
    BroadcastSupplier,
    RequisitionStatusHistory,
    RequisitionChangeHistory,
)


# --------------------------------------------------
# Configuration
# --------------------------------------------------

IST = ZoneInfo("Asia/Kolkata")

NOW = datetime.now(IST).replace(microsecond=0)

# Anchor the synthetic timeline to a previous Monday.
BASE_DATE = NOW.date() - timedelta(
    days=NOW.weekday() + 14
)

BASE_TIME = datetime.combine(
    BASE_DATE,
    time(9, 0),
    tzinfo=IST
)


def event_time(days=0, hours=0, minutes=0):

    return BASE_TIME + timedelta(
        days=days,
        hours=hours,
        minutes=minutes
    )


# --------------------------------------------------
# Requisition dataset
# --------------------------------------------------

REQUISITIONS = [
    # Code, client, HM, recruiter, specialization,
    # title, positions, status, skills

    (
        "REQ0001", "CL001", "USR006", "USR003",
        "MECH", "Mechanical Design Engineer",
        3, "OPEN", "AutoCAD, SolidWorks, GD&T"
    ),
    (
        "REQ0002", "CL001", "USR007", "USR005",
        "MFG", "Production Engineer",
        2, "OPEN", "Lean Manufacturing, Six Sigma"
    ),
    (
        "REQ0003", "CL001", "USR006", "USR003",
        "MFG", "Quality Engineer",
        3, "OPEN", "Quality Control, ISO 9001"
    ),
    (
        "REQ0004", "CL002", "USR008", "USR003",
        "IT", "Python Developer",
        4, "OPEN", "Python, SQL, FastAPI"
    ),
    (
        "REQ0005", "CL002", "USR009", "USR004",
        "IT", "AI Engineer",
        3, "OPEN", "Python, LangGraph, RAG"
    ),
    (
        "REQ0006", "CL002", "USR008", "USR004",
        "IT", "Full Stack Developer",
        2, "ON_HOLD", "React, Python, PostgreSQL"
    ),
    (
        "REQ0007", "CL003", "USR010", "USR005",
        "AUTO", "Automotive Design Engineer",
        3, "OPEN", "CATIA, Vehicle Design"
    ),
    (
        "REQ0008", "CL003", "USR011", "USR004",
        "MECH", "CAD Engineer",
        2, "OPEN", "AutoCAD, Creo"
    ),
    (
        "REQ0009", "CL003", "USR010", "USR005",
        "MFG", "Manufacturing Engineer",
        5, "OPEN", "Manufacturing, Process Planning"
    ),
    (
        "REQ0010", "CL001", "USR007", "USR003",
        "MECH", "Mechanical Engineer",
        3, "OPEN", "AutoCAD, SolidWorks, ANSYS"
    ),
    (
        "REQ0011", "CL002", "USR009", "USR004",
        "IT", "Data Engineer",
        2, "OPEN", "Python, SQL, Apache Spark"
    ),
    (
        "REQ0012", "CL003", "USR011", "USR005",
        "AUTO", "Vehicle Design Engineer",
        2, "CANCELLED", "CATIA, Vehicle Dynamics"
    ),
]


CLIENT_LOCATIONS = {
    "CL001": ("Pune", "Maharashtra"),
    "CL002": ("Bengaluru", "Karnataka"),
    "CL003": ("Chennai", "Tamil Nadu"),
}


SUPPLIER_USERS = {
    "SUP001": "USR012",
    "SUP002": "USR013",
    "SUP003": "USR014",
    "SUP004": "USR015",
    "SUP005": "USR016",
}


# --------------------------------------------------
# Broadcast scenarios
# --------------------------------------------------

BROADCASTS = [
    # Requisition, round, day, source,
    # supplier and delivery status

    (
        "REQ0001", 1, 0, "MANUAL",
        [
            ("SUP001", "ACKNOWLEDGED"),
            ("SUP003", "ACKNOWLEDGED"),
        ]
    ),
    (
        "REQ0003", 1, 0, "MANUAL",
        [
            ("SUP001", "BROADCASTED"),
            ("SUP003", "ACKNOWLEDGED"),
        ]
    ),
    (
        "REQ0004", 1, 0, "MANUAL",
        [
            ("SUP002", "ACKNOWLEDGED"),
            ("SUP004", "ACKNOWLEDGED"),
        ]
    ),
    (
        "REQ0005", 1, 0, "MANUAL",
        [
            ("SUP002", "ACKNOWLEDGED"),
            ("SUP004", "ACKNOWLEDGED"),
        ]
    ),
    (
        "REQ0005", 2, 3, "AI_RECOMMENDED",
        [
            ("SUP005", "ACKNOWLEDGED"),
        ]
    ),
    (
        "REQ0006", 1, 0, "MANUAL",
        [
            ("SUP002", "ACKNOWLEDGED"),
            ("SUP005", "ACKNOWLEDGED"),
        ]
    ),
    (
        "REQ0007", 1, 0, "MANUAL",
        [
            ("SUP001", "DECLINED"),
            ("SUP003", "ACKNOWLEDGED"),
            ("SUP005", "ACKNOWLEDGED"),
        ]
    ),
    (
        "REQ0008", 1, 0, "MANUAL",
        [
            ("SUP001", "ACKNOWLEDGED"),
            ("SUP003", "ACKNOWLEDGED"),
        ]
    ),
    (
        "REQ0009", 1, 0, "MANUAL",
        [
            ("SUP001", "ACKNOWLEDGED"),
            ("SUP003", "ACKNOWLEDGED"),
        ]
    ),
    (
        "REQ0010", 1, 0, "MANUAL",
        [
            ("SUP001", "ACKNOWLEDGED"),
            ("SUP003", "ACKNOWLEDGED"),
        ]
    ),
    (
        "REQ0011", 1, 0, "MANUAL",
        [
            ("SUP002", "FAILED"),
            ("SUP004", "ACKNOWLEDGED"),
        ]
    ),
    (
        "REQ0012", 1, 0, "MANUAL",
        [
            ("SUP001", "WITHDRAWN"),
            ("SUP003", "WITHDRAWN"),
        ]
    ),
]


# --------------------------------------------------
# Expected record counts
# --------------------------------------------------

EXPECTED_COUNTS = {
    "requisitions": 12,
    "positions": 34,
    "broadcast": 12,
    "broadcast_supplier": 24,
    "requisition_status_history": 30,
    "requisition_change_history": 5,
}


# --------------------------------------------------
# Master data helpers
# --------------------------------------------------

def get_active_record(session, model, **filters):

    record = session.scalar(
        select(model).filter_by(
            is_active=True,
            **filters
        )
    )

    if record is None:
        raise ValueError(
            f"Active {model.__name__} not found: "
            f"{filters}"
        )

    return record


def validate_user_access(
    session,
    user,
    client_id,
    role_code
):

    role = get_active_record(
        session,
        Role,
        role_code=role_code
    )

    if user.organization_type != role.organization_type:
        raise ValueError(
            f"Invalid organization for {user.user_code}"
        )

    get_active_record(
        session,
        UserRole,
        user_id=user.user_id,
        role_id=role.role_id
    )

    get_active_record(
        session,
        UserClient,
        user_id=user.user_id,
        client_id=client_id
    )

    if user.organization_type == "CLIENT":
        if user.client_id != client_id:
            raise ValueError("Invalid client ownership")


def add_status_history(
    session,
    requisition,
    previous_status,
    new_status,
    changed_at,
    changed_by,
    reason=None
):

    session.add(
        RequisitionStatusHistory(
            requisition_id=requisition.requisition_id,
            previous_status=previous_status,
            new_status=new_status,
            changed_at=changed_at,
            changed_by=changed_by,
            change_reason=reason
        )
    )


def add_change_history(
    session,
    requisition,
    previous_values,
    new_values,
    changed_at,
    changed_by,
    reason
):

    if not previous_values or not new_values:
        raise ValueError("Empty amendment values")

    if previous_values.keys() != new_values.keys():
        raise ValueError("Amendment keys do not match")

    if any(
        previous_values[key] == new_values[key]
        for key in previous_values
    ):
        raise ValueError("Unchanged amendment attribute")

    if not reason.strip():
        raise ValueError("Missing amendment reason")

    session.add(
        RequisitionChangeHistory(
            requisition_id=requisition.requisition_id,
            previous_values=previous_values,
            new_values=new_values,
            changed_at=changed_at,
            changed_by=changed_by,
            change_reason=reason
        )
    )


# --------------------------------------------------
# Seed requisitions, positions and history
# --------------------------------------------------

def seed_requisitions(session):

    requisition_map = {}

    manager = get_active_record(
        session,
        User,
        user_code="USR001"
    )

    for data in REQUISITIONS:

        (
            code,
            client_code,
            hm_code,
            recruiter_code,
            specialization_code,
            job_title,
            position_count,
            status,
            required_skills
        ) = data

        client = get_active_record(
            session, Client,
            client_code=client_code
        )

        hiring_manager = get_active_record(
            session, User,
            user_code=hm_code
        )

        recruiter = get_active_record(
            session, User,
            user_code=recruiter_code
        )

        specialization = get_active_record(
            session, Specialization,
            specialization_code=specialization_code
        )

        validate_user_access(
            session,
            hiring_manager,
            client.client_id,
            "HIRING_MANAGER"
        )

        validate_user_access(
            session,
            recruiter,
            client.client_id,
            "MSP_RECRUITER"
        )

        validate_user_access(
            session,
            manager,
            client.client_id,
            "MSP_MANAGER"
        )

        city, state = CLIENT_LOCATIONS[client_code]

        start_date = NOW.date() + timedelta(days=30)
        end_date = start_date + timedelta(days=365)

        min_experience = Decimal("3.0")
        work_mode = "ONSITE"
        priority = "MEDIUM"

        if code == "REQ0010":
            min_experience = Decimal("5.0")

        if code == "REQ0005":
            priority = "HIGH"

        if code == "REQ0004":
            work_mode = "HYBRID"

        last_event = event_time(hours=2)

        if code == "REQ0006":
            last_event = event_time(days=2)

        elif code == "REQ0008":
            last_event = event_time(days=7)

        elif code == "REQ0009":
            last_event = event_time(days=3)

        elif code == "REQ0010":
            last_event = event_time(days=4)

        elif code == "REQ0005":
            last_event = event_time(days=2)

        elif code == "REQ0004":
            last_event = event_time(days=1)

        elif code == "REQ0012":
            last_event = event_time(days=3)

        requisition = Requisition(
            requisition_code=code,
            client_id=client.client_id,
            hiring_manager_id=hiring_manager.user_id,
            msp_recruiter_id=recruiter.user_id,
            specialization_id=specialization.specialization_id,
            created_by=hiring_manager.user_id,
            job_title=job_title,
            job_description=(
                f"Recruitment requirement for {job_title}. "
                f"Candidate must possess relevant experience."
            ),
            required_skills=required_skills,
            preferred_skills="Communication, Problem Solving",
            required_qualification="Relevant Bachelor's Degree",
            min_experience_years=min_experience,
            max_experience_years=Decimal("8.0"),
            number_of_positions=position_count,
            work_city=city,
            work_state=state,
            work_mode=work_mode,
            start_date=start_date,
            end_date=end_date,
            priority=priority,
            requisition_status=status,
            released_at=event_time(hours=1),
            assigned_at=event_time(hours=2),
            assigned_by=manager.user_id,
            closed_at=(
                event_time(days=3)
                if status == "CANCELLED"
                else None
            ),
            closure_reason=(
                "Client project cancelled"
                if status == "CANCELLED"
                else None
            ),
            created_at=event_time(),
            updated_at=last_event
        )

        session.add(requisition)
        session.flush()

        requisition_map[code] = requisition

        # Initial requisition status events

        add_status_history(
            session,
            requisition,
            None,
            "DRAFT",
            event_time(),
            hiring_manager.user_id
        )

        add_status_history(
            session,
            requisition,
            "DRAFT",
            "OPEN",
            event_time(hours=1),
            hiring_manager.user_id
        )

        # Create individual positions

        for number in range(1, position_count + 1):

            cancelled = status == "CANCELLED"

            position_created_at = event_time()

            # REQ0009 originally had three positions.
            # Positions four and five were added later.

            if code == "REQ0009" and number > 3:
                position_created_at = event_time(days=3)

            position = Position(
                requisition_id=requisition.requisition_id,
                position_number=f"POS{number:03d}",
                start_date=start_date,
                end_date=end_date,
                position_status=(
                    "CANCELLED" if cancelled else "OPEN"
                ),
                cancelled_at=(
                    event_time(days=3)
                    if cancelled else None
                ),
                cancelled_by=(
                    hiring_manager.user_id
                    if cancelled else None
                ),
                cancellation_reason=(
                    "Client project cancelled"
                    if cancelled else None
                ),
                created_at=position_created_at,
                updated_at=(
                    event_time(days=3)
                    if cancelled else position_created_at
                )
            )

            session.add(position)

        # Hold scenario

        if code == "REQ0006":

            add_status_history(
                session,
                requisition,
                "OPEN",
                "ON_HOLD",
                event_time(days=2),
                hiring_manager.user_id,
                "Awaiting client budget confirmation"
            )

        # Multiple hold and resume scenario

        if code == "REQ0008":

            events = [
                (
                    "OPEN", "ON_HOLD", 1,
                    "Project scope under review"
                ),
                (
                    "ON_HOLD", "OPEN", 2,
                    "Project scope confirmed"
                ),
                (
                    "OPEN", "ON_HOLD", 4,
                    "Technical requirements under review"
                ),
                (
                    "ON_HOLD", "OPEN", 7,
                    "Technical requirements confirmed"
                ),
            ]

            for previous, new, day, reason in events:

                add_status_history(
                    session,
                    requisition,
                    previous,
                    new,
                    event_time(days=day),
                    hiring_manager.user_id,
                    reason
                )

        # Cancellation scenario

        if code == "REQ0012":

            add_status_history(
                session,
                requisition,
                "OPEN",
                "CANCELLED",
                event_time(days=3),
                hiring_manager.user_id,
                "Client project cancelled"
            )

        # Staffing demand amendment

        if code == "REQ0009":

            add_change_history(
                session,
                requisition,
                {"number_of_positions": 3},
                {"number_of_positions": 5},
                event_time(days=3),
                hiring_manager.user_id,
                "Additional manufacturing demand"
            )

        # Job requirement amendments

        if code == "REQ0010":

            add_change_history(
                session,
                requisition,
                {"min_experience_years": "3.0"},
                {"min_experience_years": "5.0"},
                event_time(days=2),
                hiring_manager.user_id,
                "Higher technical experience required"
            )

            add_change_history(
                session,
                requisition,
                {"required_skills": "AutoCAD, SolidWorks"},
                {
                    "required_skills":
                        "AutoCAD, SolidWorks, ANSYS"
                },
                event_time(days=4),
                hiring_manager.user_id,
                "Simulation expertise required"
            )

        # Priority amendment

        if code == "REQ0005":

            add_change_history(
                session,
                requisition,
                {"priority": "MEDIUM"},
                {"priority": "HIGH"},
                event_time(days=2),
                hiring_manager.user_id,
                "Urgent AI project staffing requirement"
            )

        # Work mode amendment

        if code == "REQ0004":

            add_change_history(
                session,
                requisition,
                {"work_mode": "ONSITE"},
                {"work_mode": "HYBRID"},
                event_time(days=1),
                hiring_manager.user_id,
                "Expanded candidate sourcing flexibility"
            )

        print(f"Prepared requisition: {code}")

    session.flush()

    return requisition_map


# --------------------------------------------------
# Seed broadcast headers and supplier details
# --------------------------------------------------

def seed_broadcasts(session, requisition_map):

    manager = get_active_record(
        session,
        User,
        user_code="USR001"
    )

    for data in BROADCASTS:

        code, round_number, day, source, suppliers = data

        requisition = requisition_map[code]

        broadcast_time = event_time(
            days=day,
            hours=3
        )

        broadcast_by = (
            manager.user_id
            if source == "AI_RECOMMENDED"
            else requisition.msp_recruiter_id
        )

        broadcast = Broadcast(
            requisition_id=requisition.requisition_id,
            broadcast_round=round_number,
            broadcast_source=source,
            broadcast_reason=(
                "Synthetic approved recommendation "
                "to expand supplier coverage"
                if source == "AI_RECOMMENDED"
                else "Initial supplier distribution"
            ),
            broadcast_by=broadcast_by,
            broadcast_at=broadcast_time,
            created_at=broadcast_time,
            updated_at=broadcast_time
        )

        session.add(broadcast)
        session.flush()

        for supplier_code, status in suppliers:

            supplier = get_active_record(
                session,
                Supplier,
                supplier_code=supplier_code
            )

            association = get_active_record(
                session,
                ClientSupplier,
                client_id=requisition.client_id,
                supplier_id=supplier.supplier_id
            )

            get_active_record(
                session,
                SupplierSpecialization,
                supplier_id=supplier.supplier_id,
                specialization_id=requisition.specialization_id
            )

            supplier_user = get_active_record(
                session,
                User,
                user_code=SUPPLIER_USERS[supplier_code]
            )

            validate_user_access(
                session,
                supplier_user,
                requisition.client_id,
                "SUPPLIER_RECRUITER"
            )

            if supplier_user.supplier_id != supplier.supplier_id:
                raise ValueError("Invalid supplier ownership")

            delivered_at = (
                None
                if status == "FAILED"
                else broadcast_time + timedelta(minutes=5)
            )

            acknowledged_at = (
                delivered_at + timedelta(hours=1)
                if status in ("ACKNOWLEDGED", "WITHDRAWN")
                else None
            )

            declined_at = (
                delivered_at + timedelta(hours=2)
                if status == "DECLINED"
                else None
            )

            withdrawn_at = (
                event_time(days=3)
                if status == "WITHDRAWN"
                else None
            )

            updated_at = (
                withdrawn_at
                or declined_at
                or acknowledged_at
                or delivered_at
                or broadcast_time + timedelta(minutes=15)
            )

            detail = BroadcastSupplier(
                broadcast_id=broadcast.broadcast_id,
                requisition_id=requisition.requisition_id,
                client_supplier_id=association.client_supplier_id,
                broadcast_status=status,
                broadcast_at=delivered_at,
                acknowledged_at=acknowledged_at,
                acknowledged_by=(
                    supplier_user.user_id
                    if acknowledged_at else None
                ),
                declined_at=declined_at,
                declined_by=(
                    supplier_user.user_id
                    if declined_at else None
                ),
                decline_reason=(
                    "Required resources unavailable"
                    if status == "DECLINED" else None
                ),
                withdrawn_at=withdrawn_at,
                withdrawn_by=(
                    requisition.msp_recruiter_id
                    if withdrawn_at else None
                ),
                withdrawal_reason=(
                    "Requisition cancelled by client"
                    if withdrawn_at else None
                ),
                delivery_attempts=(
                    3 if status == "FAILED" else 1
                ),
                last_delivery_error=(
                    "Synthetic VMS API delivery failure"
                    if status == "FAILED" else None
                ),
                created_at=broadcast_time,
                updated_at=updated_at
            )

            session.add(detail)

        print(
            f"Prepared broadcast: {code}, "
            f"round {round_number}"
        )

    session.flush()


# --------------------------------------------------
# Validate seeded dataset
# --------------------------------------------------

def verify_seed_data(session, requisition_map):

    requisition_ids = [
        r.requisition_id
        for r in requisition_map.values()
    ]

    models = [
        Requisition,
        Position,
        Broadcast,
        BroadcastSupplier,
        RequisitionStatusHistory,
        RequisitionChangeHistory,
    ]

    print("\nValidating seeded records:")

    for model in models:

        count = session.scalar(
            select(func.count())
            .select_from(model)
            .where(
                model.requisition_id.in_(requisition_ids)
            )
        )

        expected = EXPECTED_COUNTS[model.__tablename__]

        print(
            f"{model.__tablename__}: "
            f"{count} / {expected}"
        )

        if count != expected:
            raise ValueError(
                f"Unexpected record count in "
                f"{model.__tablename__}"
            )

    for requisition in requisition_map.values():

        positions = session.scalars(
            select(Position).where(
                Position.requisition_id ==
                requisition.requisition_id
            )
        ).all()

        if requisition.requisition_status == "CANCELLED":

            if any(
                p.position_status != "CANCELLED"
                for p in positions
            ):
                raise ValueError("Invalid cancelled positions")

        else:

            active_positions = sum(
                p.position_status != "CANCELLED"
                for p in positions
            )

            if active_positions != requisition.number_of_positions:
                raise ValueError("Position count mismatch")

        history = session.scalars(
            select(RequisitionStatusHistory)
            .where(
                RequisitionStatusHistory.requisition_id ==
                requisition.requisition_id
            )
            .order_by(
                RequisitionStatusHistory.changed_at,
                RequisitionStatusHistory.requisition_status_history_id
            )
        ).all()

        previous_status = None

        for event in history:

            if event.previous_status != previous_status:
                raise ValueError("Invalid status history chain")

            previous_status = event.new_status

        if previous_status != requisition.requisition_status:
            raise ValueError("Current status mismatch")

    print("Seed count and lifecycle validation passed.")


# --------------------------------------------------
# Main transaction
# --------------------------------------------------

def seed_requisition_data():

    with SessionLocal() as session:

        try:

            codes = [row[0] for row in REQUISITIONS]

            existing = session.scalars(
                select(Requisition).where(
                    Requisition.requisition_code.in_(codes)
                )
            ).all()

            if existing:

                if len(existing) != len(codes):
                    raise ValueError(
                        "Partial seed dataset detected. "
                        "Review existing records before continuing."
                    )

                requisition_map = {
                    r.requisition_code: r
                    for r in existing
                }

                verify_seed_data(
                    session,
                    requisition_map
                )

                print(
                    "\nDataset already exists. "
                    "No duplicate records inserted."
                )

                return

            requisition_map = seed_requisitions(session)

            seed_broadcasts(
                session,
                requisition_map
            )

            verify_seed_data(
                session,
                requisition_map
            )

            session.commit()

            print(
                "\nRequisition data seeded successfully!"
            )

        except Exception:

            session.rollback()

            print(
                "\nSeeding failed. "
                "All pending changes rolled back."
            )

            raise


if __name__ == "__main__":
    seed_requisition_data()
