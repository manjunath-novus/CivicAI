from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    String
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from ..database.base import Base

from .department import Department


class UserRole(str, Enum):

    CITIZEN = "citizen"

    ADMIN = "admin"

    OFFICER = "officer"


class User(Base):

    __tablename__ = "users"

    __table_args__ = (

        CheckConstraint(
            "role IN ('citizen', 'admin', 'officer')",
            name="ck_users_valid_role"
        ),

        CheckConstraint(
            "(role = 'officer' AND department_id IS NOT NULL) "
            "OR (role != 'officer' AND department_id IS NULL)",
            name="ck_users_department_role"
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(254),
        unique=True,
        nullable=False,
        index=True
    )

    phone: Mapped[str] = mapped_column(
        String(10),
        unique=True,
        nullable=False
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    role: Mapped[str] = mapped_column(
        String(20),
        default=UserRole.CITIZEN.value,
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    department_id: Mapped[int | None] = mapped_column(
        ForeignKey("departments.id"),
        nullable=True
    )

    department: Mapped[Department | None] = relationship()

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )