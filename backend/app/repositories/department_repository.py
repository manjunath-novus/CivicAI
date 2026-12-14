from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models.department import Department

from ..interfaces.repository_interface import (
    IDepartmentRepository
)

from ..core.exceptions import ConflictException


class DepartmentRepository(IDepartmentRepository):

    """SQLAlchemy implementation of department repository."""

    def __init__(self, db: Session):

        self.db = db

    # ==========================================
    # RETRIEVE DEPARTMENT BY ID
    # ==========================================

    def get_by_id(
        self,
        department_id: int
    ) -> Department | None:

        return self.db.get(

            Department,

            department_id
        )

    # ==========================================
    # RETRIEVE DEPARTMENT BY NAME
    # ==========================================

    def get_by_name(
        self,
        name: str
    ) -> Department | None:

        statement = select(Department).where(

            Department.name == name
        )

        return self.db.scalar(statement)

    # ==========================================
    # CREATE DEPARTMENT
    # ==========================================

    def create(
        self,
        department: Department
    ) -> Department:

        try:

            self.db.add(department)

            self.db.commit()

            self.db.refresh(department)

            return department

        except IntegrityError as error:

            self.db.rollback()

            raise ConflictException(

                "Department could not be created. "
                "The department name may already exist."

            ) from error

    # ==========================================
    # RETRIEVE DEPARTMENTS
    # ==========================================

    def get_all(
        self,
        active_only: bool = True
    ) -> list[Department]:

        statement = select(Department)

        if active_only:

            statement = statement.where(

                Department.is_active.is_(True)
            )

        statement = statement.order_by(

            Department.id
        )

        return list(

            self.db.scalars(statement).all()
        )