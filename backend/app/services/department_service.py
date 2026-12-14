from ..interfaces.repository_interface import (
    IDepartmentRepository
)

from ..models.department import Department

from ..schemas.department import DepartmentCreate

from ..core.exceptions import ConflictException


class DepartmentService:

    """Business logic for municipal department management."""

    def __init__(
        self,
        repository: IDepartmentRepository
    ):

        self.repository = repository

    # ==========================================
    # CREATE DEPARTMENT
    # ==========================================

    def create_department(
        self,
        data: DepartmentCreate
    ) -> Department:

        """Create a new municipal department."""

        existing = self.repository.get_by_name(
            data.name
        )

        if existing:

            raise ConflictException(
                "Department already exists."
            )

        department = Department(

            name=data.name,

            description=data.description,

            is_active=True
        )

        return self.repository.create(
            department
        )

    # ==========================================
    # RETRIEVE ACTIVE DEPARTMENTS
    # ==========================================

    def get_departments(self) -> list[Department]:

        """Retrieve all active municipal departments."""

        return self.repository.get_all(
            active_only=True
        )