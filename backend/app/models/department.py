from sqlalchemy import Boolean, String, Text

from sqlalchemy.orm import Mapped, mapped_column

from ..database.base import Base


class Department(Base):

    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(150),
        unique=True,
        nullable=False
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )