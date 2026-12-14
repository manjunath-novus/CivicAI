"""SQLAlchemy repository for CivicAI complaint management."""

from sqlalchemy import (
    select,
    func,
    or_
)

from sqlalchemy.orm import Session

from ..interfaces.complaint_interface import (
    IComplaintRepository
)

from ..models.complaint import Complaint

from ..models.status_history import (
    ComplaintStatusHistory
)

from ..schemas.complaint import ComplaintFilter


# ==========================================
# COMPLAINT REPOSITORY
# ==========================================


class ComplaintRepository(IComplaintRepository):

    """Implement complaint database operations using SQLAlchemy."""

    def __init__(self, db: Session):

        self.db = db

    # ------------------------------------------
    # CREATE COMPLAINT
    # ------------------------------------------

    def create(
        self,
        complaint: Complaint
    ) -> Complaint:

        """Insert and flush a complaint without committing."""

        self.db.add(complaint)

        self.db.flush()

        self.db.refresh(complaint)

        return complaint

    # ------------------------------------------
    # GET COMPLAINT BY ID
    # ------------------------------------------

    def get_by_id(
        self,
        complaint_id: int
    ) -> Complaint | None:

        return self.db.get(
            Complaint,
            complaint_id
        )

    # ------------------------------------------
    # GET COMPLAINT BY PUBLIC REFERENCE
    # ------------------------------------------

    def get_by_reference(
        self,
        reference_id: str
    ) -> Complaint | None:

        statement = select(Complaint).where(

            Complaint.reference_id
            == reference_id.strip().upper()
        )

        return self.db.scalar(statement)

    # ------------------------------------------
    # BUILD FILTER CONDITIONS
    # ------------------------------------------

    def _build_conditions(
        self,
        filters: ComplaintFilter,
        *,
        citizen_id: int | None = None,
        officer_id: int | None = None
    ) -> list:

        """Build reusable complaint query conditions."""

        conditions = []

        # Enforce citizen ownership scope.

        if citizen_id is not None:

            conditions.append(

                Complaint.citizen_id == citizen_id
            )

        # Enforce assigned officer scope.

        if officer_id is not None:

            conditions.append(

                Complaint.officer_id == officer_id
            )

        # Filter by complaint category.

        if filters.category is not None:

            conditions.append(

                Complaint.category
                == filters.category.value
            )

        # Filter by complaint priority.

        if filters.priority is not None:

            conditions.append(

                Complaint.priority
                == filters.priority.value
            )

        # Filter by complaint status.

        if filters.status is not None:

            conditions.append(

                Complaint.status
                == filters.status.value
            )

        # Filter by department.

        if filters.department_id is not None:

            conditions.append(

                Complaint.department_id
                == filters.department_id
            )

        # Filter by assigned officer.

        if filters.officer_id is not None:

            conditions.append(

                Complaint.officer_id
                == filters.officer_id
            )

        # Case-insensitive complaint search.

        if filters.search is not None:

            search = filters.search

            conditions.append(

                or_(

                    Complaint.reference_id.icontains(

                        search,
                        autoescape=True
                    ),

                    Complaint.title.icontains(

                        search,
                        autoescape=True
                    ),

                    Complaint.description.icontains(

                        search,
                        autoescape=True
                    ),

                    Complaint.address.icontains(

                        search,
                        autoescape=True
                    )
                )
            )

        return conditions

    # ------------------------------------------
    # INTERNAL COMPLAINT LISTING
    # ------------------------------------------

    def _list_complaints(
        self,
        filters: ComplaintFilter,
        *,
        citizen_id: int | None = None,
        officer_id: int | None = None
    ) -> list[Complaint]:

        """Apply filtering, scope, ordering and pagination."""

        conditions = self._build_conditions(

            filters,

            citizen_id=citizen_id,

            officer_id=officer_id
        )

        statement = (

            select(Complaint)

            .where(*conditions)

            .order_by(

                Complaint.created_at.desc(),

                Complaint.id.desc()
            )

            .offset(filters.skip)

            .limit(filters.limit)
        )

        return list(

            self.db.scalars(statement).all()
        )

    # ------------------------------------------
    # GET ALL COMPLAINTS
    # ------------------------------------------

    def get_all(
        self,
        filters: ComplaintFilter
    ) -> list[Complaint]:

        return self._list_complaints(filters)

    # ------------------------------------------
    # GET CITIZEN COMPLAINTS
    # ------------------------------------------

    def get_by_citizen(
        self,
        citizen_id: int,
        filters: ComplaintFilter
    ) -> list[Complaint]:

        return self._list_complaints(

            filters,

            citizen_id=citizen_id
        )

    # ------------------------------------------
    # GET OFFICER COMPLAINTS
    # ------------------------------------------

    def get_by_officer(
        self,
        officer_id: int,
        filters: ComplaintFilter
    ) -> list[Complaint]:

        return self._list_complaints(

            filters,

            officer_id=officer_id
        )

    # ------------------------------------------
    # UPDATE COMPLAINT
    # ------------------------------------------

    def update(
        self,
        complaint: Complaint
    ) -> Complaint:

        """Flush changes to an existing session-managed complaint."""

        self.db.flush()

        self.db.refresh(complaint)

        return complaint

    # ------------------------------------------
    # ADD STATUS HISTORY
    # ------------------------------------------

    def add_history(
        self,
        history: ComplaintStatusHistory
    ) -> ComplaintStatusHistory:

        """Insert a history event without committing."""

        self.db.add(history)

        self.db.flush()

        self.db.refresh(history)

        return history

    # ------------------------------------------
    # GET COMPLAINT STATUS HISTORY
    # ------------------------------------------

    def get_history(
        self,
        complaint_id: int
    ) -> list[ComplaintStatusHistory]:

        statement = (

            select(ComplaintStatusHistory)

            .where(

                ComplaintStatusHistory.complaint_id
                == complaint_id
            )

            .order_by(

                ComplaintStatusHistory.created_at.asc(),

                ComplaintStatusHistory.id.asc()
            )
        )

        return list(

            self.db.scalars(statement).all()
        )

    # ------------------------------------------
    # COUNT MATCHING COMPLAINTS
    # ------------------------------------------

    def count(
        self,
        filters: ComplaintFilter,
        *,
        citizen_id: int | None = None,
        officer_id: int | None = None
    ) -> int:

        """Count matching complaints without pagination."""

        conditions = self._build_conditions(

            filters,

            citizen_id=citizen_id,

            officer_id=officer_id
        )

        statement = (

            select(func.count(Complaint.id))

            .where(*conditions)
        )

        return int(

            self.db.scalar(statement) or 0
        )

    # ------------------------------------------
    # COMMIT TRANSACTION
    # ------------------------------------------

    def commit(self) -> None:

        """Commit all pending database changes."""

        self.db.commit()

    # ------------------------------------------
    # ROLLBACK TRANSACTION
    # ------------------------------------------

    def rollback(self) -> None:

        """Revert all uncommitted database changes."""

        self.db.rollback()