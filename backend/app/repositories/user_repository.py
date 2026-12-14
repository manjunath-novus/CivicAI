from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models.user import User

from ..interfaces.repository_interface import (
    IUserRepository
)

from ..core.exceptions import ConflictException


class UserRepository(IUserRepository):

    """SQLAlchemy implementation of user repository."""

    def __init__(self, db: Session):

        self.db = db

    # ==========================================
    # RETRIEVE USER BY ID
    # ==========================================

    def get_by_id(
        self,
        user_id: int
    ) -> User | None:

        return self.db.get(
            User,
            user_id
        )

    # ==========================================
    # RETRIEVE USER BY EMAIL
    # ==========================================

    def get_by_email(
        self,
        email: str
    ) -> User | None:

        statement = select(User).where(

            User.email == email.strip().lower()
        )

        return self.db.scalar(statement)

    # ==========================================
    # RETRIEVE USER BY PHONE
    # ==========================================

    def get_by_phone(
        self,
        phone: str
    ) -> User | None:

        statement = select(User).where(

            User.phone == phone
        )

        return self.db.scalar(statement)

    # ==========================================
    # CREATE USER
    # ==========================================

    def create(
        self,
        user: User
    ) -> User:

        try:

            self.db.add(user)

            self.db.commit()

            self.db.refresh(user)

            return user

        except IntegrityError as error:

            self.db.rollback()

            raise ConflictException(

                "User could not be created. "
                "Email or phone may already be registered."

            ) from error

    # ==========================================
    # RETRIEVE ALL USERS WITH PAGINATION
    # ==========================================

    def get_all(
        self,
        skip: int = 0,
        limit: int = 100
    ) -> list[User]:

        statement = (

            select(User)

            .order_by(User.id)

            .offset(skip)

            .limit(limit)
        )

        return list(

            self.db.scalars(statement).all()
        )