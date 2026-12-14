"""Abstract repository contracts for complaint management."""

from abc import ABC, abstractmethod

from ..models.complaint import Complaint

from ..models.status_history import ComplaintStatusHistory

from ..schemas.complaint import ComplaintFilter


# ==========================================
# COMPLAINT REPOSITORY INTERFACE
# ==========================================


class IComplaintRepository(ABC):

    """Define database operations for complaint management."""

    # ------------------------------------------
    # CREATE COMPLAINT
    # ------------------------------------------

    @abstractmethod
    def create(
        self,
        complaint: Complaint
    ) -> Complaint:

        """Add and flush a new complaint without committing."""

        raise NotImplementedError

    # ------------------------------------------
    # RETRIEVE BY PRIMARY KEY
    # ------------------------------------------

    @abstractmethod
    def get_by_id(
        self,
        complaint_id: int
    ) -> Complaint | None:

        """Retrieve a complaint using its internal ID."""

        raise NotImplementedError

    # ------------------------------------------
    # RETRIEVE BY PUBLIC REFERENCE
    # ------------------------------------------

    @abstractmethod
    def get_by_reference(
        self,
        reference_id: str
    ) -> Complaint | None:

        """Retrieve a complaint using its tracking reference."""

        raise NotImplementedError

    # ------------------------------------------
    # LIST ALL COMPLAINTS
    # ------------------------------------------

    @abstractmethod
    def get_all(
        self,
        filters: ComplaintFilter
    ) -> list[Complaint]:

        """Retrieve filtered and paginated complaints."""

        raise NotImplementedError

    # ------------------------------------------
    # CITIZEN COMPLAINTS
    # ------------------------------------------

    @abstractmethod
    def get_by_citizen(
        self,
        citizen_id: int,
        filters: ComplaintFilter
    ) -> list[Complaint]:

        """Retrieve complaints belonging to a citizen."""

        raise NotImplementedError

    # ------------------------------------------
    # OFFICER COMPLAINTS
    # ------------------------------------------

    @abstractmethod
    def get_by_officer(
        self,
        officer_id: int,
        filters: ComplaintFilter
    ) -> list[Complaint]:

        """Retrieve complaints assigned to an officer."""

        raise NotImplementedError

    # ------------------------------------------
    # UPDATE COMPLAINT
    # ------------------------------------------

    @abstractmethod
    def update(
        self,
        complaint: Complaint
    ) -> Complaint:

        """Flush changes to an existing complaint without committing."""

        raise NotImplementedError

    # ------------------------------------------
    # ADD STATUS HISTORY
    # ------------------------------------------

    @abstractmethod
    def add_history(
        self,
        history: ComplaintStatusHistory
    ) -> ComplaintStatusHistory:

        """Add and flush a status history record without committing."""

        raise NotImplementedError

    # ------------------------------------------
    # RETRIEVE STATUS HISTORY
    # ------------------------------------------

    @abstractmethod
    def get_history(
        self,
        complaint_id: int
    ) -> list[ComplaintStatusHistory]:

        """Retrieve history ordered by timestamp and ID."""

        raise NotImplementedError

    # ------------------------------------------
    # COUNT COMPLAINTS
    # ------------------------------------------

    @abstractmethod
    def count(
        self,
        filters: ComplaintFilter,
        *,
        citizen_id: int | None = None,
        officer_id: int | None = None
    ) -> int:

        """Count matching complaints without pagination."""

        raise NotImplementedError

    # ------------------------------------------
    # COMMIT TRANSACTION
    # ------------------------------------------

    @abstractmethod
    def commit(self) -> None:

        """Commit the complete complaint transaction."""

        raise NotImplementedError

    # ------------------------------------------
    # ROLLBACK TRANSACTION
    # ------------------------------------------

    @abstractmethod
    def rollback(self) -> None:

        """Roll back uncommitted database operations."""

        raise NotImplementedError