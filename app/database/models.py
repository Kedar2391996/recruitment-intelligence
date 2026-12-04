

from datetime import datetime, date, time
from decimal import Decimal
from sqlalchemy.sql.expression import TextClause

from sqlalchemy import Computed
from sqlalchemy.dialects.postgresql import TSVECTOR
from pgvector.sqlalchemy import Vector

from sqlalchemy.dialects.postgresql import JSONB

from typing import Any
from uuid import UUID
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from sqlalchemy import (
    BigInteger,
    Boolean,
    String,
    DateTime,
    Identity,
    func,
    true,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    Integer,
    Text,
    Numeric,
    Date,
    ForeignKeyConstraint,
    Index,
    Time
)

from sqlalchemy.orm import Mapped, mapped_column
from app.database.connection import Base



class Client(Base):

    __tablename__ = "clients"

    client_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    client_code: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False
    )

    client_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    country_code: Mapped[str] = mapped_column(
        String(2),
        nullable=False,
        server_default="IN"
    )

    timezone: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        server_default="Asia/Kolkata"
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=true()
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

class Supplier(Base):

    __tablename__ = "suppliers"

    supplier_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    supplier_code: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False
    )

    supplier_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    country_code: Mapped[str] = mapped_column(
        String(2),
        nullable=False,
        server_default="IN"
    )

    city: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    state: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=true()
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )


class ClientSupplier(Base):

    __tablename__ = "client_suppliers"

    __table_args__ = (
        UniqueConstraint(
            "client_id",
            "supplier_id",
            name="uq_client_supplier"
        ),
    )

    client_supplier_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    client_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("clients.client_id"),
        nullable=False
    )

    supplier_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("suppliers.supplier_id"),
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=true()
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )


class Specialization(Base):

    __tablename__ = "specializations"

    specialization_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    specialization_code: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False
    )

    specialization_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=true()
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

class SupplierSpecialization(Base):

    __tablename__ = "supplier_specializations"

    __table_args__ = (
        UniqueConstraint(
            "supplier_id",
            "specialization_id",
            name="uq_supplier_specialization"
        ),
    )

    supplier_specialization_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    supplier_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("suppliers.supplier_id"),
        nullable=False
    )

    specialization_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("specializations.specialization_id"),
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=true()
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

class User(Base):

    __tablename__ = "users"

    __table_args__ = (
        CheckConstraint(
            """
            (
                organization_type = 'MSP'
                AND client_id IS NULL
                AND supplier_id IS NULL
            )
            OR
            (
                organization_type = 'CLIENT'
                AND client_id IS NOT NULL
                AND supplier_id IS NULL
            )
            OR
            (
                organization_type = 'SUPPLIER'
                AND client_id IS NULL
                AND supplier_id IS NOT NULL
            )
            """,
            name="ck_user_organization"
        ),
    )

    user_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    user_code: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False
    )

    first_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    last_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False
    )

    organization_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    client_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("clients.client_id"),
        nullable=True
    )

    supplier_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("suppliers.supplier_id"),
        nullable=True
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=true()
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

class Role(Base):

    __tablename__ = "roles"

    __table_args__ = (
        CheckConstraint(
            "organization_type IN ('MSP', 'CLIENT', 'SUPPLIER')",
            name="ck_role_organization_type"
        ),
    )

    role_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    role_code: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False
    )

    role_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    organization_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=true()
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

class UserRole(Base):

    __tablename__ = "user_roles"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "role_id",
            name="uq_user_role"
        ),
    )

    user_role_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=False
    )

    role_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("roles.role_id"),
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=true()
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

class UserClient(Base):

    __tablename__ = "user_clients"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "client_id",
            name="uq_user_client"
        ),
    )

    user_client_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=False
    )

    client_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("clients.client_id"),
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=true()
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

class Requisition(Base):

    __tablename__ = "requisitions"

    # Identification and ownership

    requisition_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    requisition_code: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False
    )

    client_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("clients.client_id"),
        nullable=False
    )

    hiring_manager_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=False
    )

    msp_recruiter_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=True
    )

    specialization_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("specializations.specialization_id"),
        nullable=False
    )

    created_by: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=False
    )

    # Job requirements

    job_title: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    job_description: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    required_skills: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    preferred_skills: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    required_qualification: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    min_experience_years: Mapped[Decimal] = mapped_column(
        Numeric(4, 1),
        nullable=False
    )

    max_experience_years: Mapped[Decimal | None] = mapped_column(
        Numeric(4, 1),
        nullable=True
    )

    number_of_positions: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    work_city: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    work_state: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    work_mode: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    end_date: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    # Recruitment tracking

    priority: Mapped[str] = mapped_column(
        String(20),
        server_default="MEDIUM",
        nullable=False
    )

    requisition_status: Mapped[str] = mapped_column(
        String(30),
        server_default="DRAFT",
        nullable=False
    )

    released_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    assigned_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    assigned_by: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=True
    )

    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    closure_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    # Database constraints

    __table_args__ = (

        UniqueConstraint(
            "requisition_id",
            "client_id",
            name="uq_requisition_client"
        ),


        CheckConstraint(
            "number_of_positions > 0",
            name="ck_requisition_position_count"
        ),

        CheckConstraint(
            "end_date >= start_date",
            name="ck_requisition_date_range"
        ),

        CheckConstraint(
            """
            min_experience_years >= 0
            AND (
                max_experience_years IS NULL
                OR max_experience_years >= min_experience_years
            )
            """,
            name="ck_requisition_experience_range"
        ),

        CheckConstraint(
            """
            requisition_status IN (
                'DRAFT',
                'OPEN',
                'ON_HOLD',
                'CLOSED',
                'CANCELLED'
            )
            """,
            name="ck_requisition_status"
        ),

        CheckConstraint(
            """
            priority IN (
                'LOW',
                'MEDIUM',
                'HIGH',
                'CRITICAL'
            )
            """,
            name="ck_requisition_priority"
        ),

        CheckConstraint(
            """
            work_mode IN (
                'ONSITE',
                'HYBRID',
                'REMOTE'
            )
            """,
            name="ck_requisition_work_mode"
        ),

    )

class Position(Base):

    __tablename__ = "positions"

    # Identification

    position_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    requisition_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("requisitions.requisition_id"),
        nullable=False
    )

    position_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    # Position requirements

    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    end_date: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    # Position fulfillment

    supplier_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("suppliers.supplier_id"),
        nullable=True
    )

    bid_number: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    position_status: Mapped[str] = mapped_column(
        String(30),
        server_default="OPEN",
        nullable=False
    )

    filled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # Position cancellation

    cancelled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    cancelled_by: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=True
    )

    cancellation_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    # Audit columns

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    # Database constraints

    __table_args__ = (

        UniqueConstraint(
            "requisition_id",
            "position_number",
            name="uq_requisition_position_number"
        ),
              UniqueConstraint(
              "position_id",
              "requisition_id",
              name="uq_position_requisition"
        ),

        CheckConstraint(
            "end_date >= start_date",
            name="ck_position_date_range"
        ),

        CheckConstraint(
            """
            position_status IN (
                'OPEN',
                'FILLED',
                'CANCELLED'
            )
            """,
            name="ck_position_status"
        ),

        CheckConstraint(
            """
            (
                position_status = 'FILLED'
                AND supplier_id IS NOT NULL
                AND bid_number IS NOT NULL
                AND btrim(bid_number) <> ''
                AND filled_at IS NOT NULL
            )
            OR
            (
                position_status IN ('OPEN', 'CANCELLED')
                AND supplier_id IS NULL
                AND bid_number IS NULL
                AND filled_at IS NULL
            )
            """,
            name="ck_position_fulfillment"
        ),

        CheckConstraint(
            """
            (
                position_status = 'CANCELLED'
                AND cancelled_at IS NOT NULL
                AND cancelled_by IS NOT NULL
                AND cancellation_reason IS NOT NULL
                AND btrim(cancellation_reason) <> ''
            )
            OR
            (
                position_status IN ('OPEN', 'FILLED')
                AND cancelled_at IS NULL
                AND cancelled_by IS NULL
                AND cancellation_reason IS NULL
            )
            """,
            name="ck_position_cancellation"
        ),

    )

class Broadcast(Base):

    __tablename__ = "broadcast"

    # Identification

    broadcast_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    requisition_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("requisitions.requisition_id"),
        nullable=False
    )

    broadcast_round: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    # Broadcast tracking

    broadcast_source: Mapped[str] = mapped_column(
        String(30),
        server_default="MANUAL",
        nullable=False
    )

    broadcast_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    broadcast_by: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=False
    )

    broadcast_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )


    # Corrective action idempotency

    idempotency_key: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), nullable=True
    )

    request_fingerprint: Mapped[str | None] = mapped_column(
        String(64), nullable=True
    )

    # Audit columns

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    # Database constraints

    __table_args__ = (

        UniqueConstraint(
            "idempotency_key",
            name="uq_broadcast_idempotency"
        ),

        CheckConstraint(
            """
            (
                idempotency_key IS NULL
                AND request_fingerprint IS NULL
            )
            OR
            (
                idempotency_key IS NOT NULL
                AND request_fingerprint IS NOT NULL
                AND request_fingerprint ~ '^[0-9a-f]{64}$'
                AND broadcast_source = 'AI_RECOMMENDED'
            )
            """,
            name="ck_broadcast_idempotency"
        ),


        UniqueConstraint(
            "requisition_id",
            "broadcast_round",
            name="uq_requisition_broadcast_round"
        ),

        UniqueConstraint(
            "broadcast_id",
            "requisition_id",
            name="uq_broadcast_requisition"
        ),

        CheckConstraint(
            "broadcast_round >= 1",
            name="ck_broadcast_round"
        ),

        CheckConstraint(
            """
            broadcast_source IN (
                'MANUAL',
                'AI_RECOMMENDED'
            )
            """,
            name="ck_broadcast_source"
        ),

        CheckConstraint(
            """
            broadcast_source <> 'AI_RECOMMENDED'
            OR (
                broadcast_reason IS NOT NULL
                AND btrim(broadcast_reason) <> ''
            )
            """,
            name="ck_broadcast_ai_reason"
        ),

    )

class BroadcastSupplier(Base):

    __tablename__ = "broadcast_supplier"

    # Identification

    broadcast_supplier_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    broadcast_id: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False
    )

    requisition_id: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False
    )

    client_supplier_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("client_suppliers.client_supplier_id"),
        nullable=False
    )

    # Broadcast tracking

    broadcast_status: Mapped[str] = mapped_column(
        String(30),
        server_default="PENDING",
        nullable=False
    )

    broadcast_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # Supplier acknowledgement

    acknowledged_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    acknowledged_by: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=True
    )

    # Supplier decline

    declined_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    declined_by: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=True
    )

    decline_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    # Supplier withdrawal

    withdrawn_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    withdrawn_by: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=True
    )

    withdrawal_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    # Delivery tracking

    delivery_attempts: Mapped[int] = mapped_column(
        Integer,
        server_default="0",
        nullable=False
    )

    last_delivery_error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    # Audit columns

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    # Database constraints

    __table_args__ = (

        ForeignKeyConstraint(
            ["broadcast_id", "requisition_id"],
            ["broadcast.broadcast_id", "broadcast.requisition_id"],
            name="fk_broadcast_supplier_broadcast"
        ),

        UniqueConstraint(
                  "broadcast_supplier_id",
                  "requisition_id",
                  name="uq_broadcast_supplier_requisition"
            ),

        UniqueConstraint(
            "requisition_id",
            "client_supplier_id",
            name="uq_requisition_broadcast_supplier"
        ),

        CheckConstraint(
            """
            broadcast_status IN (
                'PENDING',
                'FAILED',
                'BROADCASTED',
                'ACKNOWLEDGED',
                'DECLINED',
                'WITHDRAWN'
            )
            """,
            name="ck_broadcast_supplier_status"
        ),

        CheckConstraint(
            "delivery_attempts >= 0",
            name="ck_broadcast_supplier_attempts"
        ),

        CheckConstraint(
            """
            (
                broadcast_status IN ('PENDING', 'FAILED')
                AND broadcast_at IS NULL
            )
            OR
            (
                broadcast_status IN (
                    'BROADCASTED',
                    'ACKNOWLEDGED',
                    'DECLINED',
                    'WITHDRAWN'
                )
                AND broadcast_at IS NOT NULL
            )
            """,
            name="ck_broadcast_supplier_delivery"
        ),

        CheckConstraint(
            """
            (
                acknowledged_at IS NULL
                AND acknowledged_by IS NULL
            )
            OR
            (
                acknowledged_at IS NOT NULL
                AND acknowledged_by IS NOT NULL
                AND broadcast_at IS NOT NULL
                AND acknowledged_at >= broadcast_at
            )
            """,
            name="ck_broadcast_supplier_acknowledgement"
        ),

        CheckConstraint(
            """
            (
                broadcast_status = 'ACKNOWLEDGED'
                AND acknowledged_at IS NOT NULL
            )
            OR
            (
                broadcast_status IN (
                    'PENDING',
                    'FAILED',
                    'BROADCASTED'
                )
                AND acknowledged_at IS NULL
            )
            OR
            broadcast_status IN ('DECLINED', 'WITHDRAWN')
            """,
            name="ck_broadcast_supplier_ack_status"
        ),

        CheckConstraint(
            """
            (
                broadcast_status = 'DECLINED'
                AND declined_at IS NOT NULL
                AND declined_by IS NOT NULL
                AND decline_reason IS NOT NULL
                AND btrim(decline_reason) <> ''
                AND broadcast_at IS NOT NULL
                AND declined_at >= broadcast_at
                AND (
                    acknowledged_at IS NULL
                    OR declined_at >= acknowledged_at
                )
            )
            OR
            (
                broadcast_status <> 'DECLINED'
                AND declined_at IS NULL
                AND declined_by IS NULL
                AND decline_reason IS NULL
            )
            """,
            name="ck_broadcast_supplier_decline"
        ),

        CheckConstraint(
            """
            (
                broadcast_status = 'WITHDRAWN'
                AND withdrawn_at IS NOT NULL
                AND withdrawn_by IS NOT NULL
                AND withdrawal_reason IS NOT NULL
                AND btrim(withdrawal_reason) <> ''
                AND broadcast_at IS NOT NULL
                AND withdrawn_at >= broadcast_at
                AND (
                    acknowledged_at IS NULL
                    OR withdrawn_at >= acknowledged_at
                )
            )
            OR
            (
                broadcast_status <> 'WITHDRAWN'
                AND withdrawn_at IS NULL
                AND withdrawn_by IS NULL
                AND withdrawal_reason IS NULL
            )
            """,
            name="ck_broadcast_supplier_withdrawal"
        ),

    )

class RequisitionStatusHistory(Base):

    __tablename__ = "requisition_status_history"

    # Identification

    requisition_status_history_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    requisition_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("requisitions.requisition_id"),
        nullable=False
    )

    # Status tracking

    previous_status: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True
    )

    new_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    # Status change audit

    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    changed_by: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=False
    )

    change_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    # Database constraints and indexes

    __table_args__ = (

        CheckConstraint(
            """
            previous_status IS NULL
            OR previous_status IN (
                'DRAFT',
                'OPEN',
                'ON_HOLD',
                'CLOSED',
                'CANCELLED'
            )
            """,
            name="ck_req_status_history_previous"
        ),

        CheckConstraint(
            """
            new_status IN (
                'DRAFT',
                'OPEN',
                'ON_HOLD',
                'CLOSED',
                'CANCELLED'
            )
            """,
            name="ck_req_status_history_new"
        ),

        CheckConstraint(
            """
            (
                previous_status IS NULL
                AND new_status = 'DRAFT'
            )
            OR
            (
                previous_status IS NOT NULL
                AND (
                    (
                        previous_status = 'DRAFT'
                        AND new_status IN (
                            'OPEN',
                            'CANCELLED'
                        )
                    )
                    OR
                    (
                        previous_status = 'OPEN'
                        AND new_status IN (
                            'ON_HOLD',
                            'CLOSED',
                            'CANCELLED'
                        )
                    )
                    OR
                    (
                        previous_status = 'ON_HOLD'
                        AND new_status IN (
                            'OPEN',
                            'CANCELLED'
                        )
                    )
                )
            )
            """,
            name="ck_req_status_history_transition"
        ),

        CheckConstraint(
            """
            (
                new_status NOT IN (
                    'ON_HOLD',
                    'CLOSED',
                    'CANCELLED'
                )
                AND previous_status IS DISTINCT FROM 'ON_HOLD'
            )
            OR
            (
                change_reason IS NOT NULL
                AND btrim(change_reason) <> ''
            )
            """,
            name="ck_req_status_history_reason"
        ),

        Index(
            "ix_req_status_history_req_changed",
            "requisition_id",
            "changed_at",
            "requisition_status_history_id"
        ),

        Index(
            "uq_req_status_history_initial",
            "requisition_id",
            unique=True,
            postgresql_where=TextClause(
                "previous_status IS NULL"
            )
        ),

    )

class RequisitionChangeHistory(Base):

    __tablename__ = "requisition_change_history"

    # Identification

    requisition_change_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    requisition_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("requisitions.requisition_id"),
        nullable=False
    )

    # Requirement change tracking

    previous_values: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False
    )

    new_values: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False
    )

    # Amendment audit

    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    changed_by: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=False
    )

    change_reason: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    # Database constraints and indexes


    # Database constraints and indexes

    __table_args__ = (

        CheckConstraint(
            "jsonb_typeof(previous_values) = 'object'",
            name="ck_req_change_previous_object"
        ),

        CheckConstraint(
            "jsonb_typeof(new_values) = 'object'",
            name="ck_req_change_new_object"
        ),

        CheckConstraint(
            "previous_values <> '{}'::jsonb",
            name="ck_req_change_previous_not_empty"
        ),

        CheckConstraint(
            "new_values <> '{}'::jsonb",
            name="ck_req_change_new_not_empty"
        ),

        CheckConstraint(
            "previous_values <> new_values",
            name="ck_req_change_values_different"
        ),

        CheckConstraint(
            "btrim(change_reason) <> ''",
            name="ck_req_change_reason"
        ),

        Index(
            "ix_req_change_history_req_changed",
            "requisition_id",
            "changed_at",
            "requisition_change_id"
        ),

    )

class Candidate(Base):

    __tablename__ = "candidates"

    candidate_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    candidate_code: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False
    )

    first_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    last_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False
    )

    phone: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True
    )

    country_code: Mapped[str] = mapped_column(
        String(2),
        server_default="IN",
        nullable=False
    )

    city: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    state: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    qualification: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    skills: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    total_experience_years: Mapped[Decimal] = mapped_column(
        Numeric(4, 1),
        nullable=False
    )

    current_job_title: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True
    )

    resume_text: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    created_by: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        server_default=true(),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    __table_args__ = (

        CheckConstraint(
            "total_experience_years >= 0",
            name="ck_candidate_experience"
        ),

        CheckConstraint(
            """
            email = lower(btrim(email))
            AND btrim(email) <> ''
            """,
            name="ck_candidate_email_normalized"
        ),

    )

class Bid(Base):

    __tablename__ = "bids"

    bid_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    bid_number: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False
    )

    requisition_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("requisitions.requisition_id"),
        nullable=False
    )

    position_id: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False
    )

    candidate_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("candidates.candidate_id"),
        nullable=False
    )

    broadcast_supplier_id: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False
    )

    submitted_by: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=False
    )

    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    candidate_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False
    )

    supplier_comments: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    bid_status: Mapped[str] = mapped_column(
        String(30),
        server_default="SUBMITTED",
        nullable=False
    )

    withdrawn_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    withdrawn_by: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=True
    )

    withdrawal_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    __table_args__ = (

        ForeignKeyConstraint(
            ["position_id", "requisition_id"],
            ["positions.position_id",
             "positions.requisition_id"],
            name="fk_bid_position_requisition"
        ),

        ForeignKeyConstraint(
            ["broadcast_supplier_id", "requisition_id"],
            ["broadcast_supplier.broadcast_supplier_id",
             "broadcast_supplier.requisition_id"],
            name="fk_bid_broadcast_supplier"
        ),

        UniqueConstraint(
            "requisition_id",
            "candidate_id",
            name="uq_requisition_candidate_bid"
        ),

        CheckConstraint(
            """
            bid_status IN (
                'SUBMITTED',
                'MSP_REJECTED',
                'HM_REVIEW_PENDING',
                'HM_REJECTED',
                'INTERVIEW_PENDING',
                'INTERVIEW_IN_PROGRESS',
                'SELECTED',
                'NOT_SELECTED',
                'WITHDRAWN',
                'CANCELLED'
            )
            """,
            name="ck_bid_status"
        ),

        CheckConstraint(
            """
            jsonb_typeof(candidate_snapshot) = 'object'
            AND candidate_snapshot <> '{}'::jsonb
            """,
            name="ck_bid_candidate_snapshot"
        ),

        CheckConstraint(
            """
            (
                bid_status = 'WITHDRAWN'
                AND withdrawn_at IS NOT NULL
                AND withdrawn_by IS NOT NULL
                AND withdrawal_reason IS NOT NULL
                AND btrim(withdrawal_reason) <> ''
                AND withdrawn_at >= submitted_at
            )
            OR
            (
                bid_status <> 'WITHDRAWN'
                AND withdrawn_at IS NULL
                AND withdrawn_by IS NULL
                AND withdrawal_reason IS NULL
            )
            """,
            name="ck_bid_withdrawal"
        ),

        Index(
            "ix_bid_requisition_status",
            "requisition_id",
            "bid_status"
        ),

        Index(
            "ix_bid_position",
            "position_id"
        ),

        Index(
            "ix_bid_broadcast_supplier",
            "broadcast_supplier_id"
        ),

    )

class CandidateReview(Base):

    __tablename__ = "candidate_reviews"

    candidate_review_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    bid_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("bids.bid_id"),
        nullable=False
    )

    review_stage: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    reviewer_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=False
    )

    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    review_status: Mapped[str] = mapped_column(
        String(30),
        server_default="PENDING",
        nullable=False
    )

    rejection_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    review_comments: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    cancelled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    __table_args__ = (

        UniqueConstraint(
            "bid_id",
            "review_stage",
            name="uq_bid_review_stage"
        ),

        CheckConstraint(
            """
            review_stage IN (
                'MSP_SCREENING',
                'HM_REVIEW'
            )
            """,
            name="ck_candidate_review_stage"
        ),

        CheckConstraint(
            """
            review_status IN (
                'PENDING',
                'APPROVED',
                'REJECTED',
                'CANCELLED'
            )
            """,
            name="ck_candidate_review_status"
        ),

        CheckConstraint(
            """
            (
                review_status IN ('APPROVED', 'REJECTED')
                AND reviewed_at IS NOT NULL
                AND reviewed_at >= assigned_at
            )
            OR
            (
                review_status IN ('PENDING', 'CANCELLED')
                AND reviewed_at IS NULL
            )
            """,
            name="ck_candidate_review_completion"
        ),

        CheckConstraint(
            """
            (
                review_status = 'REJECTED'
                AND rejection_reason IS NOT NULL
                AND btrim(rejection_reason) <> ''
            )
            OR
            (
                review_status <> 'REJECTED'
                AND rejection_reason IS NULL
            )
            """,
            name="ck_candidate_review_rejection"
        ),

        CheckConstraint(
            """
            (
                review_status = 'CANCELLED'
                AND cancelled_at IS NOT NULL
                AND cancelled_at >= assigned_at
            )
            OR
            (
                review_status <> 'CANCELLED'
                AND cancelled_at IS NULL
            )
            """,
            name="ck_candidate_review_cancellation"
        ),

        Index(
            "ix_candidate_review_stage_status",
            "review_stage",
            "review_status",
            "assigned_at"
        ),

    )

class Interview(Base):

    __tablename__ = "interviews"

    interview_id: Mapped[int] = mapped_column(
        BigInteger, Identity(), primary_key=True
    )

    interview_code: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False
    )

    bid_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("bids.bid_id"),
        nullable=False
    )

    interview_round: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    interview_type: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    interview_mode: Mapped[str] = mapped_column(
        String(20), nullable=False
    )

    hiring_manager_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=False
    )

    interview_status: Mapped[str] = mapped_column(
        String(40),
        server_default="PENDING_SUPPLIER_CONFIRMATION",
        nullable=False
    )

    initiated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    initiated_by: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=False
    )

    scheduled_start_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    scheduled_end_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    proposed_by: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=False
    )

    proposed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    confirmed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    confirmed_by: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=True
    )

    meeting_details: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    conducted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    cancelled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    cancelled_by: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=True
    )

    cancellation_reason: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    no_show_party: Mapped[str | None] = mapped_column(
        String(30), nullable=True
    )

    no_show_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    __table_args__ = (

        UniqueConstraint(
            "bid_id",
            "interview_round",
            name="uq_bid_interview_round"
        ),

        CheckConstraint(
            "interview_round >= 1",
            name="ck_interview_round"
        ),

        CheckConstraint(
            """
            interview_type IN (
                'TECHNICAL',
                'MANAGERIAL',
                'HR',
                'OTHER'
            )
            """,
            name="ck_interview_type"
        ),

        CheckConstraint(
            """
            interview_mode IN (
                'VIDEO', 'PHONE', 'IN_PERSON'
            )
            """,
            name="ck_interview_mode"
        ),

        CheckConstraint(
            """
            interview_status IN (
                'PENDING_SUPPLIER_CONFIRMATION',
                'PENDING_HM_CONFIRMATION',
                'CONFIRMED',
                'PENDING_FEEDBACK',
                'COMPLETED',
                'CANCELLED',
                'NO_SHOW'
            )
            """,
            name="ck_interview_status"
        ),

        CheckConstraint(
            "scheduled_end_at > scheduled_start_at",
            name="ck_interview_schedule_range"
        ),

        CheckConstraint(
            """
            proposed_at >= initiated_at
            AND scheduled_start_at > proposed_at
            """,
            name="ck_interview_proposal_time"
        ),

        CheckConstraint(
            """
            (
                confirmed_at IS NULL
                AND confirmed_by IS NULL
            )
            OR
            (
                confirmed_at IS NOT NULL
                AND confirmed_by IS NOT NULL
                AND confirmed_at >= proposed_at
                AND confirmed_at <= scheduled_start_at
            )
            """,
            name="ck_interview_confirmation"
        ),

        CheckConstraint(
            """
            (
                interview_status IN (
                    'CONFIRMED',
                    'PENDING_FEEDBACK',
                    'COMPLETED',
                    'NO_SHOW'
                )
                AND confirmed_at IS NOT NULL
            )
            OR
            (
                interview_status IN (
                    'PENDING_SUPPLIER_CONFIRMATION',
                    'PENDING_HM_CONFIRMATION'
                )
                AND confirmed_at IS NULL
            )
            OR interview_status = 'CANCELLED'
            """,
            name="ck_interview_confirmation_status"
        ),

        CheckConstraint(
            """
            (
                interview_status IN (
                    'PENDING_FEEDBACK', 'COMPLETED'
                )
                AND conducted_at IS NOT NULL
                AND conducted_at >= scheduled_start_at
            )
            OR
            (
                interview_status NOT IN (
                    'PENDING_FEEDBACK', 'COMPLETED'
                )
                AND conducted_at IS NULL
            )
            """,
            name="ck_interview_conducted"
        ),

        CheckConstraint(
            """
            (
                interview_status = 'CANCELLED'
                AND cancelled_at IS NOT NULL
                AND cancelled_by IS NOT NULL
                AND cancellation_reason IS NOT NULL
                AND btrim(cancellation_reason) <> ''
                AND cancelled_at >= proposed_at
                AND (
                    confirmed_at IS NULL
                    OR cancelled_at >= confirmed_at
                )
            )
            OR
            (
                interview_status <> 'CANCELLED'
                AND cancelled_at IS NULL
                AND cancelled_by IS NULL
                AND cancellation_reason IS NULL
            )
            """,
            name="ck_interview_cancellation"
        ),

        CheckConstraint(
            """
            (
                interview_status = 'NO_SHOW'
                AND no_show_party IS NOT NULL
                AND no_show_party IN (
                    'CANDIDATE', 'HIRING_MANAGER', 'BOTH'
                )
                AND no_show_at IS NOT NULL
                AND no_show_at >= scheduled_start_at
            )
            OR
            (
                interview_status <> 'NO_SHOW'
                AND no_show_party IS NULL
                AND no_show_at IS NULL
            )
            """,
            name="ck_interview_no_show"
        ),

        Index(
            "ix_interview_status_schedule",
            "interview_status",
            "scheduled_start_at"
        ),

        Index(
            "ix_interview_status_proposed",
            "interview_status",
            "proposed_at"
        ),

    )

class InterviewScheduleHistory(Base):

    __tablename__ = "interview_schedule_history"

    schedule_history_id: Mapped[int] = mapped_column(
        BigInteger, Identity(), primary_key=True
    )

    interview_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("interviews.interview_id"),
        nullable=False
    )

    event_type: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    previous_start_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    previous_end_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    new_start_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    new_end_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    previous_status: Mapped[str | None] = mapped_column(
        String(40), nullable=True
    )

    new_status: Mapped[str] = mapped_column(
        String(40), nullable=False
    )

    changed_by: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=False
    )

    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    change_reason: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    __table_args__ = (

        CheckConstraint(
            """
            event_type IN (
                'INITIATED',
                'ALTERNATIVE_PROPOSED',
                'CONFIRMED',
                'RESCHEDULED',
                'CANCELLED',
                'CONDUCTED',
                'NO_SHOW'
            )
            """,
            name="ck_interview_history_event"
        ),

        CheckConstraint(
            """
            previous_status IS NULL
            OR previous_status IN (
                'PENDING_SUPPLIER_CONFIRMATION',
                'PENDING_HM_CONFIRMATION',
                'CONFIRMED',
                'PENDING_FEEDBACK',
                'COMPLETED',
                'CANCELLED',
                'NO_SHOW'
            )
            """,
            name="ck_interview_history_previous_status"
        ),

        CheckConstraint(
            """
            new_status IN (
                'PENDING_SUPPLIER_CONFIRMATION',
                'PENDING_HM_CONFIRMATION',
                'CONFIRMED',
                'PENDING_FEEDBACK',
                'COMPLETED',
                'CANCELLED',
                'NO_SHOW'
            )
            """,
            name="ck_interview_history_new_status"
        ),

        CheckConstraint(
            """
            (
                event_type = 'INITIATED'
                AND previous_status IS NULL
                AND previous_start_at IS NULL
                AND previous_end_at IS NULL
                AND new_status =
                    'PENDING_SUPPLIER_CONFIRMATION'
            )
            OR
            (
                event_type <> 'INITIATED'
                AND previous_status IS NOT NULL
                AND previous_start_at IS NOT NULL
                AND previous_end_at IS NOT NULL
            )
            """,
            name="ck_interview_history_initial"
        ),

        CheckConstraint(
            """
            (
                previous_start_at IS NULL
                AND previous_end_at IS NULL
            )
            OR
            (
                previous_start_at IS NOT NULL
                AND previous_end_at IS NOT NULL
                AND previous_end_at > previous_start_at
            )
            """,
            name="ck_interview_history_previous_range"
        ),

        CheckConstraint(
            "new_end_at > new_start_at",
            name="ck_interview_history_new_range"
        ),

        CheckConstraint(
            """
            event_type NOT IN (
                'ALTERNATIVE_PROPOSED',
                'RESCHEDULED',
                'CANCELLED',
                'NO_SHOW'
            )
            OR (
                change_reason IS NOT NULL
                AND btrim(change_reason) <> ''
            )
            """,
            name="ck_interview_history_reason"
        ),

        CheckConstraint(
            """
            event_type NOT IN (
                'ALTERNATIVE_PROPOSED',
                'RESCHEDULED'
            )
            OR (
                previous_start_at <> new_start_at
                OR previous_end_at <> new_end_at
            )
            """,
            name="ck_interview_history_schedule_change"
        ),

        Index(
            "ix_interview_history_interview_changed",
            "interview_id",
            "changed_at",
            "schedule_history_id"
        ),

        Index(
            "uq_interview_history_initial",
            "interview_id",
            unique=True,
            postgresql_where=TextClause(
                "event_type = 'INITIATED'"
            )
        ),

    )

class InterviewFeedback(Base):

    __tablename__ = "interview_feedback"

    feedback_id: Mapped[int] = mapped_column(
        BigInteger, Identity(), primary_key=True
    )

    interview_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("interviews.interview_id"),
        unique=True,
        nullable=False
    )

    feedback_by: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=False
    )

    feedback_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    technical_rating: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    communication_rating: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    overall_rating: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    decision: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    strengths: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    improvement_areas: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    feedback_comments: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    rejection_reason: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    __table_args__ = (

        CheckConstraint(
            """
            technical_rating IS NULL
            OR technical_rating BETWEEN 1 AND 5
            """,
            name="ck_feedback_technical_rating"
        ),

        CheckConstraint(
            """
            communication_rating IS NULL
            OR communication_rating BETWEEN 1 AND 5
            """,
            name="ck_feedback_communication_rating"
        ),

        CheckConstraint(
            "overall_rating BETWEEN 1 AND 5",
            name="ck_feedback_overall_rating"
        ),

        CheckConstraint(
            """
            decision IN (
                'SELECTED',
                'NOT_SELECTED',
                'NEXT_ROUND'
            )
            """,
            name="ck_feedback_decision"
        ),

        CheckConstraint(
            "btrim(feedback_comments) <> ''",
            name="ck_feedback_comments"
        ),

        CheckConstraint(
            """
            (
                decision = 'NOT_SELECTED'
                AND rejection_reason IS NOT NULL
                AND btrim(rejection_reason) <> ''
            )
            OR
            (
                decision <> 'NOT_SELECTED'
                AND rejection_reason IS NULL
            )
            """,
            name="ck_feedback_rejection"
        ),

    )

class ClientWorkingHours(Base):

    __tablename__ = "client_working_hours"

    client_working_hours_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    client_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("clients.client_id"),
        nullable=False
    )

    day_of_week: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    is_working_day: Mapped[bool] = mapped_column(
        Boolean,
        server_default=true(),
        nullable=False
    )

    start_time: Mapped[time | None] = mapped_column(
        Time(timezone=False),
        nullable=True
    )

    end_time: Mapped[time | None] = mapped_column(
        Time(timezone=False),
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    __table_args__ = (

        UniqueConstraint(
            "client_id",
            "day_of_week",
            name="uq_client_working_day"
        ),

        CheckConstraint(
            "day_of_week BETWEEN 0 AND 6",
            name="ck_client_working_day"
        ),

        CheckConstraint(
            """
            (
                is_working_day = true
                AND start_time IS NOT NULL
                AND end_time IS NOT NULL
                AND end_time > start_time
            )
            OR
            (
                is_working_day = false
                AND start_time IS NULL
                AND end_time IS NULL
            )
            """,
            name="ck_client_working_hours"
        ),

    )

class ClientHoliday(Base):

    __tablename__ = "client_holidays"

    client_holiday_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    client_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("clients.client_id"),
        nullable=False
    )

    holiday_date: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    holiday_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    holiday_type: Mapped[str] = mapped_column(
        String(30),
        server_default="COMPANY",
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        server_default=true(),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    __table_args__ = (

        UniqueConstraint(
            "client_id",
            "holiday_date",
            name="uq_client_holiday_date"
        ),

        CheckConstraint(
            """
            holiday_type IN (
                'NATIONAL',
                'REGIONAL',
                'COMPANY'
            )
            """,
            name="ck_client_holiday_type"
        ),

        CheckConstraint(
            "btrim(holiday_name) <> ''",
            name="ck_client_holiday_name"
        ),

    )

class SLAPolicy(Base):

    __tablename__ = "sla_policies"

    sla_policy_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    client_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("clients.client_id"),
        nullable=False
    )

    stage_code: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    policy_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    sla_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    warning_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    responsible_party: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    pause_on_hold: Mapped[bool] = mapped_column(
        Boolean,
        server_default=true(),
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        server_default=true(),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    __table_args__ = (

        UniqueConstraint(
            "client_id",
            "stage_code",
            name="uq_client_sla_stage"
        ),

        CheckConstraint(
            """
            stage_code IN (
                'REQUISITION_ASSIGNMENT',
                'REQUISITION_BROADCAST',
                'SUPPLIER_ACKNOWLEDGEMENT',
                'CANDIDATE_SUBMISSION',
                'MSP_SCREENING',
                'HM_REVIEW',
                'INTERVIEW_INITIATION',
                'INTERVIEW_CONFIRMATION',
                'INTERVIEW_FEEDBACK'
            )
            """,
            name="ck_sla_policy_stage"
        ),

        CheckConstraint(
            "sla_minutes > 0",
            name="ck_sla_policy_duration"
        ),

        CheckConstraint(
            """
            warning_minutes > 0
            AND warning_minutes < sla_minutes
            """,
            name="ck_sla_policy_warning"
        ),

        CheckConstraint(
            """
            responsible_party IN (
                'MSP_MANAGER',
                'MSP_RECRUITER',
                'SUPPLIER',
                'HIRING_MANAGER',
                'DYNAMIC'
            )
            """,
            name="ck_sla_policy_responsible"
        ),

        CheckConstraint(
            "btrim(policy_name) <> ''",
            name="ck_sla_policy_name"
        ),

    )

class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    __table_args__ = (
        UniqueConstraint(
            "client_id",
            "document_code",
            "version",
            name="uq_knowledge_document_version",
        ),
        CheckConstraint(
            "effective_to IS NULL OR "
            "effective_to >= effective_from",
            name="ck_knowledge_document_effective_dates",
        ),
        CheckConstraint(
            "document_type IN ("
            "'SLA_POLICY', "
            "'SUPPLIER_DISTRIBUTION_SOP', "
            "'RECRUITMENT_SCREENING_SOP', "
            "'INTERVIEW_MANAGEMENT_SOP', "
            "'CORRECTIVE_ACTION_POLICY'"
            ")",
            name="ck_knowledge_document_type",
        ),
        Index(
            "ix_knowledge_documents_client_active",
            "client_id",
            "is_active",
        ),
    )

    document_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True,
    )

    client_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("clients.client_id"),
        nullable=False,
    )

    document_code: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    document_title: Mapped[str] = mapped_column(
        String(250),
        nullable=False,
    )

    document_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    version: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    effective_from: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    effective_to: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    source_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    content_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        server_default=true(),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "chunk_index",
            name="uq_knowledge_chunk_index",
        ),
        CheckConstraint(
            "chunk_index >= 0",
            name="ck_knowledge_chunk_index",
        ),
        CheckConstraint(
            "token_count > 0",
            name="ck_knowledge_chunk_token_count",
        ),
        CheckConstraint(
            "page_number IS NULL OR page_number > 0",
            name="ck_knowledge_chunk_page_number",
        ),
        Index(
            "ix_knowledge_chunks_search_vector",
            "search_vector",
            postgresql_using="gin",
        ),
    )

    chunk_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True,
    )

    document_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey(
            "knowledge_documents.document_id",
            ondelete="CASCADE",
        ),
        nullable=False,
    )

    chunk_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    section_title: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    page_number: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    chunk_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    token_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    embedding_model: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    embedding: Mapped[list[float]] = mapped_column(
        Vector(1536),
        nullable=False,
    )

    search_vector: Mapped[str] = mapped_column(
        TSVECTOR,
        Computed(
            "to_tsvector('english'::regconfig, chunk_text)",
            persisted=True,
        ),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )



# ============================================================
# CORRECTIVE ACTION EXECUTION
# ============================================================


class CorrectiveActionExecution(Base):

    __tablename__ = "corrective_action_executions"

    execution_id: Mapped[int] = mapped_column(
        BigInteger, Identity(), primary_key=True
    )

    recommendation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), nullable=False
    )

    workflow_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), nullable=False
    )

    client_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("clients.client_id"),
        nullable=False
    )

    requisition_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False
    )

    action_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    target_supplier_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("suppliers.supplier_id"),
        nullable=True
    )

    target_user_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=True
    )

    approved_by: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=False
    )

    approved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    approval_comments: Mapped[str | None] = mapped_column(
        String(2000), nullable=True
    )

    recommendation_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False
    )

    idempotency_key: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), nullable=False
    )

    execution_status: Mapped[str] = mapped_column(
        String(30),
        server_default="NOT_STARTED",
        nullable=False
    )

    attempt_count: Mapped[int] = mapped_column(
        Integer, server_default="0", nullable=False
    )

    max_attempts: Mapped[int] = mapped_column(
        Integer, server_default="3", nullable=False
    )

    next_retry_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    claim_token: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), nullable=True
    )

    claim_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    execution_result: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )

    last_error_code: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    last_error_message: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    __table_args__ = (

        ForeignKeyConstraint(
            ["requisition_id", "client_id"],
            ["requisitions.requisition_id", "requisitions.client_id"],
            name="fk_cae_requisition_client"
        ),

        ForeignKeyConstraint(
            ["client_id", "target_supplier_id"],
            ["client_suppliers.client_id", "client_suppliers.supplier_id"],
            name="fk_cae_client_supplier"
        ),

        UniqueConstraint(
            "recommendation_id",
            name="uq_cae_recommendation"
        ),

        UniqueConstraint(
            "idempotency_key",
            name="uq_cae_idempotency"
        ),

        CheckConstraint(
            "idempotency_key = recommendation_id",
            name="ck_cae_idempotency"
        ),

        CheckConstraint(
            """
            execution_status IN (
                'NOT_STARTED',
                'IN_PROGRESS',
                'RETRY_PENDING',
                'SUCCEEDED',
                'FAILED',
                'BLOCKED',
                'OUTCOME_UNKNOWN'
            )
            """,
            name="ck_cae_status"
        ),

        CheckConstraint(
            """
            (
                action_type IN (
                    'BROADCAST_ADDITIONAL_SUPPLIER',
                    'SEND_SUPPLIER_REMINDER'
                )
                AND target_supplier_id IS NOT NULL
                AND target_user_id IS NULL
            )
            OR
            (
                action_type IN (
                    'SEND_MSP_RECRUITER_REMINDER',
                    'SEND_HIRING_MANAGER_REMINDER'
                )
                AND target_supplier_id IS NULL
                AND target_user_id IS NOT NULL
            )
            """,
            name="ck_cae_action_target"
        ),

        CheckConstraint(
            """
            max_attempts > 0
            AND attempt_count >= 0
            AND attempt_count <= max_attempts
            """,
            name="ck_cae_attempt_count"
        ),

        CheckConstraint(
            """
            jsonb_typeof(recommendation_snapshot) = 'object'
            AND recommendation_snapshot <> '{}'::jsonb
            """,
            name="ck_cae_snapshot"
        ),

        CheckConstraint(
            """
            execution_result IS NULL
            OR jsonb_typeof(execution_result) = 'object'
            """,
            name="ck_cae_result"
        ),

        CheckConstraint(
            """
            (
                execution_status = 'IN_PROGRESS'
                AND claim_token IS NOT NULL
                AND claim_expires_at IS NOT NULL
                AND started_at IS NOT NULL
            )
            OR
            (
                execution_status <> 'IN_PROGRESS'
                AND claim_token IS NULL
                AND claim_expires_at IS NULL
            )
            """,
            name="ck_cae_claim"
        ),

        CheckConstraint(
            """
            (
                execution_status = 'RETRY_PENDING'
                AND next_retry_at IS NOT NULL
                AND attempt_count < max_attempts
            )
            OR
            (
                execution_status <> 'RETRY_PENDING'
                AND next_retry_at IS NULL
            )
            """,
            name="ck_cae_retry"
        ),

        CheckConstraint(
            """
            (
                execution_status IN (
                    'SUCCEEDED', 'FAILED',
                    'BLOCKED', 'OUTCOME_UNKNOWN'
                )
                AND completed_at IS NOT NULL
            )
            OR
            (
                execution_status IN (
                    'NOT_STARTED',
                    'IN_PROGRESS',
                    'RETRY_PENDING'
                )
                AND completed_at IS NULL
            )
            """,
            name="ck_cae_completion"
        ),

        CheckConstraint(
            """
            started_at IS NULL
            OR started_at >= approved_at
            """,
            name="ck_cae_start_time"
        ),

        CheckConstraint(
            """
            completed_at IS NULL
            OR (
                completed_at >= approved_at
                AND (
                    started_at IS NULL
                    OR completed_at >= started_at
                )
            )
            """,
            name="ck_cae_completion_time"
        ),

        CheckConstraint(
            """
            execution_status <> 'SUCCEEDED'
            OR (
                execution_result IS NOT NULL
                AND attempt_count > 0
                AND started_at IS NOT NULL
            )
            """,
            name="ck_cae_success"
        ),

        Index(
            "ix_cae_workflow",
            "workflow_id"
        ),

        Index(
            "ix_cae_client_requisition",
            "client_id",
            "requisition_id"
        ),

        Index(
            "ix_cae_status_retry",
            "execution_status",
            "next_retry_at"
        ),

        Index(
            "ix_cae_status_claim",
            "execution_status",
            "claim_expires_at"
        ),

    )


class CorrectiveActionExecutionAttempt(Base):

    __tablename__ = "corrective_action_execution_attempts"

    attempt_id: Mapped[int] = mapped_column(
        BigInteger, Identity(), primary_key=True
    )

    execution_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("corrective_action_executions.execution_id"),
        nullable=False
    )

    attempt_number: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    attempt_status: Mapped[str] = mapped_column(
        String(30),
        server_default="IN_PROGRESS",
        nullable=False
    )

    api_operation: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    http_status_code: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    request_payload: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )

    response_payload: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )

    error_code: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    error_message: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    is_retryable: Mapped[bool | None] = mapped_column(
        Boolean, nullable=True
    )

    duration_ms: Mapped[int | None] = mapped_column(
        BigInteger, nullable=True
    )

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    __table_args__ = (

        UniqueConstraint(
            "execution_id",
            "attempt_number",
            name="uq_caea_execution_attempt"
        ),

        CheckConstraint(
            "attempt_number > 0",
            name="ck_caea_attempt_number"
        ),

        CheckConstraint(
            """
            attempt_status IN (
                'IN_PROGRESS',
                'SUCCEEDED',
                'FAILED',
                'OUTCOME_UNKNOWN'
            )
            """,
            name="ck_caea_status"
        ),

        CheckConstraint(
            "duration_ms IS NULL OR duration_ms >= 0",
            name="ck_caea_duration"
        ),

        CheckConstraint(
            """
            http_status_code IS NULL
            OR http_status_code BETWEEN 100 AND 599
            """,
            name="ck_caea_http_status"
        ),

        CheckConstraint(
            """
            (
                attempt_status = 'IN_PROGRESS'
                AND completed_at IS NULL
            )
            OR
            (
                attempt_status <> 'IN_PROGRESS'
                AND completed_at IS NOT NULL
                AND completed_at >= started_at
            )
            """,
            name="ck_caea_completion"
        ),

        CheckConstraint(
            """
            request_payload IS NULL
            OR jsonb_typeof(request_payload) = 'object'
            """,
            name="ck_caea_request"
        ),

        CheckConstraint(
            """
            response_payload IS NULL
            OR jsonb_typeof(response_payload) = 'object'
            """,
            name="ck_caea_response"
        ),

        Index(
            "uq_caea_active_attempt",
            "execution_id",
            unique=True,
            postgresql_where=TextClause(
                "attempt_status = 'IN_PROGRESS'"
            )
        ),

    )


class NotificationDelivery(Base):

    __tablename__ = "notification_deliveries"

    notification_id: Mapped[int] = mapped_column(
        BigInteger, Identity(), primary_key=True
    )

    idempotency_key: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), nullable=False
    )

    client_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("clients.client_id"),
        nullable=False
    )

    requisition_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False
    )

    notification_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    recipient_supplier_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("suppliers.supplier_id"),
        nullable=True
    )

    recipient_user_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id"),
        nullable=True
    )

    notification_channel: Mapped[str] = mapped_column(
        String(20),
        server_default="MOCK",
        nullable=False
    )

    subject: Mapped[str] = mapped_column(
        String(250), nullable=False
    )

    message: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    delivery_status: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    request_fingerprint: Mapped[str] = mapped_column(
        String(64), nullable=False
    )

    delivered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    __table_args__ = (

        UniqueConstraint(
            "idempotency_key",
            name="uq_notification_idempotency"
        ),

        ForeignKeyConstraint(
            ["requisition_id", "client_id"],
            ["requisitions.requisition_id", "requisitions.client_id"],
            name="fk_notification_requisition_client"
        ),

        ForeignKeyConstraint(
            ["client_id", "recipient_supplier_id"],
            ["client_suppliers.client_id", "client_suppliers.supplier_id"],
            name="fk_notification_client_supplier"
        ),

        CheckConstraint(
            """
            (
                notification_type = 'SUPPLIER_REMINDER'
                AND recipient_supplier_id IS NOT NULL
                AND recipient_user_id IS NULL
            )
            OR
            (
                notification_type IN (
                    'MSP_RECRUITER_REMINDER',
                    'HIRING_MANAGER_REMINDER'
                )
                AND recipient_supplier_id IS NULL
                AND recipient_user_id IS NOT NULL
            )
            """,
            name="ck_notification_recipient"
        ),

        CheckConstraint(
            "notification_channel = 'MOCK'",
            name="ck_notification_channel"
        ),

        CheckConstraint(
            """
            (
                delivery_status = 'DELIVERED'
                AND delivered_at IS NOT NULL
            )
            OR
            (
                delivery_status = 'FAILED'
                AND delivered_at IS NULL
            )
            """,
            name="ck_notification_delivery"
        ),

        CheckConstraint(
            "request_fingerprint ~ '^[0-9a-f]{64}$'",
            name="ck_notification_fingerprint"
        ),

        CheckConstraint(
            """
            btrim(subject) <> ''
            AND btrim(message) <> ''
            """,
            name="ck_notification_content"
        ),

        Index(
            "ix_notification_client_requisition",
            "client_id",
            "requisition_id"
        ),

    )
