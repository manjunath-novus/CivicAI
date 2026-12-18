"""Complaint database model and enumerations."""

from datetime import datetime, timezone
from typing import TYPE_CHECKING
from enum import Enum

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    text
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from ..database.base import Base

from ..utils.reference_generator import (
    generate_complaint_reference
)

from .user import User
from .department import Department

if TYPE_CHECKING:

    from .status_history import ComplaintStatusHistory


# ==========================================
# COMPLAINT CATEGORY ENUM
# ==========================================


class ComplaintCategory(str, Enum):

    POTHOLE = "pothole"

    GARBAGE = "garbage"

    STREETLIGHT = "streetlight"

    WATER_SUPPLY = "water_supply"

    DRAINAGE = "drainage"

    SANITATION = "sanitation"

    PUBLIC_PROPERTY = "public_property"

    OTHER = "other"


# ==========================================
# COMPLAINT PRIORITY ENUM
# ==========================================


class ComplaintPriority(str, Enum):

    LOW = "low"

    MEDIUM = "medium"

    HIGH = "high"

    CRITICAL = "critical"


# ==========================================
# COMPLAINT STATUS ENUM
# ==========================================


class ComplaintStatus(str, Enum):

    PENDING = "pending"

    ASSIGNED = "assigned"

    IN_PROGRESS = "in_progress"

    RESOLVED = "resolved"

    CLOSED = "closed"

    REJECTED = "rejected"


# ==========================================
# COMPLAINT DATABASE MODEL
# ==========================================


class Complaint(Base):

    __tablename__ = "complaints"

    __table_args__ = (

        # Validate complaint category.

        CheckConstraint(

            "category IN ("
            "'pothole', "
            "'garbage', "
            "'streetlight', "
            "'water_supply', "
            "'drainage', "
            "'sanitation', "
            "'public_property', "
            "'other'"
            ")",

            name="ck_complaints_valid_category"
        ),

        # Validate complaint priority.

        CheckConstraint(

            "priority IN ("
            "'low', "
            "'medium', "
            "'high', "
            "'critical'"
            ")",

            name="ck_complaints_valid_priority"
        ),

        # Validate complaint status.

        CheckConstraint(

            "status IN ("
            "'pending', "
            "'assigned', "
            "'in_progress', "
            "'resolved', "
            "'closed', "
            "'rejected'"
            ")",

            name="ck_complaints_valid_status"
        ),

        # Validate latitude.

        CheckConstraint(

            "latitude IS NULL OR "
            "(latitude >= -90 AND latitude <= 90)",

            name="ck_complaints_valid_latitude"
        ),

        # Validate longitude.

        CheckConstraint(

            "longitude IS NULL OR "
            "(longitude >= -180 AND longitude <= 180)",

            name="ck_complaints_valid_longitude"
        ),

        # Coordinates must be supplied together.

        CheckConstraint(

            "(latitude IS NULL AND longitude IS NULL) "
            "OR "
            "(latitude IS NOT NULL AND longitude IS NOT NULL)",

            name="ck_complaints_coordinate_pair"
        ),

        # Active and completed complaints require an officer.

        CheckConstraint(

            "status NOT IN ("
            "'assigned', "
            "'in_progress', "
            "'resolved', "
            "'closed'"
            ") OR officer_id IS NOT NULL",

            name="ck_complaints_status_officer"
        ),

        # Pending complaints must not have an assigned officer.

        CheckConstraint(

            "status != 'pending' OR officer_id IS NULL",

            name="ck_complaints_pending_officer"
        ),

        # Resolution timestamps must match complaint status.

        CheckConstraint(

            "("
            "status IN ('resolved', 'closed') "
            "AND resolved_at IS NOT NULL"
            ") OR ("
            "status NOT IN ('resolved', 'closed') "
            "AND resolved_at IS NULL"
            ")",

            name="ck_complaints_resolution_timestamp"
        )
    )

    # ------------------------------------------
    # PRIMARY KEY
    # ------------------------------------------

    id: Mapped[int] = mapped_column(

        Integer,

        primary_key=True
    )

    # SQLAlchemy includes this counter in ORM UPDATE/DELETE predicates.
    # Competing writers reading the same version cannot both commit a change.
    version_id: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default=text("1"),
    )

    __mapper_args__ = {"version_id_col": version_id}

    # ------------------------------------------
    # PUBLIC COMPLAINT REFERENCE
    # ------------------------------------------

    reference_id: Mapped[str] = mapped_column(

        String(32),

        unique=True,

        index=True,

        nullable=False,

        default=generate_complaint_reference
    )

    # ------------------------------------------
    # FOREIGN KEYS
    # ------------------------------------------

    citizen_id: Mapped[int] = mapped_column(

        ForeignKey("users.id"),

        index=True,

        nullable=False
    )

    department_id: Mapped[int] = mapped_column(

        ForeignKey("departments.id"),

        index=True,

        nullable=False
    )

    officer_id: Mapped[int | None] = mapped_column(

        ForeignKey("users.id"),

        index=True,

        nullable=True
    )

    # ------------------------------------------
    # COMPLAINT INFORMATION
    # ------------------------------------------

    title: Mapped[str] = mapped_column(

        String(200),

        nullable=False
    )

    description: Mapped[str] = mapped_column(

        Text,

        nullable=False
    )

    category: Mapped[str] = mapped_column(

        String(30),

        index=True,

        nullable=False
    )

    priority: Mapped[str] = mapped_column(

        String(20),

        default=ComplaintPriority.MEDIUM.value,

        index=True,

        nullable=False
    )

    status: Mapped[str] = mapped_column(

        String(20),

        default=ComplaintStatus.PENDING.value,

        index=True,

        nullable=False
    )

    # ------------------------------------------
    # LOCATION INFORMATION
    # ------------------------------------------

    address: Mapped[str] = mapped_column(

        String(500),

        nullable=False
    )

    latitude: Mapped[float | None] = mapped_column(

        Float,

        nullable=True
    )

    longitude: Mapped[float | None] = mapped_column(

        Float,

        nullable=True
    )

    # ------------------------------------------
    # TIMESTAMPS
    # ------------------------------------------

    created_at: Mapped[datetime] = mapped_column(

        DateTime(timezone=True),

        default=lambda: datetime.now(timezone.utc),

        nullable=False,

        index=True
    )

    updated_at: Mapped[datetime] = mapped_column(

        DateTime(timezone=True),

        default=lambda: datetime.now(timezone.utc),

        onupdate=lambda: datetime.now(timezone.utc),

        nullable=False
    )

    resolved_at: Mapped[datetime | None] = mapped_column(

        DateTime(timezone=True),

        nullable=True
    )

    # ------------------------------------------
    # SQLALCHEMY RELATIONSHIPS
    # ------------------------------------------

    citizen: Mapped[User] = relationship(

        "User",

        foreign_keys=[citizen_id]
    )

    department: Mapped[Department] = relationship(

        "Department",

        foreign_keys=[department_id]
    )

    officer: Mapped[User | None] = relationship(

        "User",

        foreign_keys=[officer_id]
    )

    # ------------------------------------------
    # COMPLAINT STATUS HISTORY
    # ------------------------------------------

    status_history: Mapped[list["ComplaintStatusHistory"]] = relationship(

        "ComplaintStatusHistory",

        back_populates="complaint",

        order_by=(
            "ComplaintStatusHistory.created_at, "
            "ComplaintStatusHistory.id"
        )
    )