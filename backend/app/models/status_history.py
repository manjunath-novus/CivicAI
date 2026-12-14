"""Complaint status history database model."""

from datetime import datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from ..database.base import Base

from .complaint import Complaint

from .user import User


# ==========================================
# COMPLAINT STATUS HISTORY MODEL
# ==========================================


class ComplaintStatusHistory(Base):

    __tablename__ = "complaint_status_history"

    __table_args__ = (

        # Validate previous complaint status.

        CheckConstraint(

            "previous_status IS NULL OR "
            "previous_status IN ("
            "'pending', "
            "'assigned', "
            "'in_progress', "
            "'resolved', "
            "'closed', "
            "'rejected'"
            ")",

            name="ck_history_valid_previous_status"
        ),

        # Validate new complaint status.

        CheckConstraint(

            "new_status IN ("
            "'pending', "
            "'assigned', "
            "'in_progress', "
            "'resolved', "
            "'closed', "
            "'rejected'"
            ")",

            name="ck_history_valid_new_status"
        ),

        # Prevent recording unchanged statuses.

        CheckConstraint(

            "previous_status IS NULL OR "
            "previous_status != new_status",

            name="ck_history_status_changed"
        ),

        # Initial history events must begin at pending.

        CheckConstraint(

            "previous_status IS NOT NULL OR "
            "new_status = 'pending'",

            name="ck_history_initial_status"
        )
    )

    # ------------------------------------------
    # PRIMARY KEY
    # ------------------------------------------

    id: Mapped[int] = mapped_column(

        Integer,

        primary_key=True
    )

    # ------------------------------------------
    # COMPLAINT FOREIGN KEY
    # ------------------------------------------

    complaint_id: Mapped[int] = mapped_column(

        ForeignKey("complaints.id"),

        index=True,

        nullable=False
    )

    # ------------------------------------------
    # RESPONSIBLE USER
    # ------------------------------------------

    changed_by_id: Mapped[int] = mapped_column(

        ForeignKey("users.id"),

        index=True,

        nullable=False
    )

    # ------------------------------------------
    # STATUS INFORMATION
    # ------------------------------------------

    previous_status: Mapped[str | None] = mapped_column(

        String(20),

        nullable=True
    )

    new_status: Mapped[str] = mapped_column(

        String(20),

        nullable=False
    )

    # ------------------------------------------
    # STATUS CHANGE REMARKS
    # ------------------------------------------

    remarks: Mapped[str | None] = mapped_column(

        Text,

        nullable=True
    )

    # ------------------------------------------
    # EVENT TIMESTAMP
    # ------------------------------------------

    created_at: Mapped[datetime] = mapped_column(

        DateTime(timezone=True),

        default=lambda: datetime.now(timezone.utc),

        index=True,

        nullable=False
    )

    # ------------------------------------------
    # SQLALCHEMY RELATIONSHIPS
    # ------------------------------------------

    complaint: Mapped[Complaint] = relationship(

        "Complaint",

        back_populates="status_history"
    )

    changed_by: Mapped[User] = relationship(

        "User",

        foreign_keys=[changed_by_id]
    )