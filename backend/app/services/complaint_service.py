"""Business logic for CivicAI complaint management."""

from ..core.complaint_permissions import ComplaintPermissions
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone

from sqlalchemy.orm import object_session

from ..core.exceptions import (
    ForbiddenException,
    ConflictException,
    ResourceNotFoundException
)

from ..interfaces import (
    IComplaintRepository,
    IUserRepository
)

from ..models import (
    Complaint,
    ComplaintStatusHistory,
    ComplaintStatus,
    User,
    UserRole
)
from backend.app.services.notification_service import (
    NotificationService,
)

from ..schemas.complaint import (
    ComplaintCreate,
    ComplaintAssign,
    ComplaintStatusUpdate,
    ComplaintPriorityUpdate,
    ComplaintFilter,
    ComplaintSummary,
    ComplaintListResponse
)

from .assignment_service import AssignmentService


# ==========================================
# ALLOWED COMPLAINT STATUS TRANSITIONS
# ==========================================


ALLOWED_TRANSITIONS = {

    ComplaintStatus.PENDING: frozenset({

        ComplaintStatus.ASSIGNED,
        ComplaintStatus.REJECTED

    }),

    ComplaintStatus.ASSIGNED: frozenset({

        ComplaintStatus.IN_PROGRESS,
        ComplaintStatus.REJECTED

    }),

    ComplaintStatus.IN_PROGRESS: frozenset({

        ComplaintStatus.RESOLVED,
        ComplaintStatus.REJECTED

    }),

    ComplaintStatus.RESOLVED: frozenset({

        ComplaintStatus.CLOSED,
        ComplaintStatus.IN_PROGRESS

    }),

    ComplaintStatus.CLOSED: frozenset(),

    ComplaintStatus.REJECTED: frozenset()
}


# ==========================================
# COMPLAINT SERVICE
# ==========================================


class ComplaintService:

    """Coordinate complaint management business operations."""

    def __init__(
        self,
        complaints: IComplaintRepository,
        users: IUserRepository,
        assignment: AssignmentService
    ):

        self.complaints = complaints

        self.users = users

        self.assignment = assignment

    # ------------------------------------------
    # ATOMIC TRANSACTION MANAGEMENT
    # ------------------------------------------

    def _notification_service(self, complaint: Complaint) -> NotificationService:
        # Reuse the session that owns the complaint. Never open a new session.
        db = object_session(complaint)
        if db is None:
            raise RuntimeError("Complaint is not attached to a database session.")
        return NotificationService(db)

    @contextmanager
    def _transaction(self) -> Iterator[None]:

        """Commit a complete operation or roll it back."""

        try:

            yield

            self.complaints.commit()

        except Exception:

            self.complaints.rollback()

            raise

       # ------------------------------------------
    # VALIDATE ACTIVE USER
    # ------------------------------------------

    def _require_active_user(
        self,
        actor: User
    ) -> None:

        ComplaintPermissions.require_active_user(
            actor
        )

    # ------------------------------------------
    # VALIDATE REQUIRED ROLE
    # ------------------------------------------

    def _require_role(
        self,
        actor: User,
        role: UserRole
    ) -> None:

        ComplaintPermissions.require_role(
            actor,
            role
        )

    # ------------------------------------------
    # VALIDATE COMPLAINT ACCESS
    # ------------------------------------------

    def _ensure_access(
        self,
        complaint: Complaint,
        actor: User
    ) -> None:

        ComplaintPermissions.ensure_access(
            complaint,
            actor
        )

    # ------------------------------------------
    # VALIDATE COMPLAINT ACCESS
    # ------------------------------------------

    def _ensure_access(
        self,
        complaint: Complaint,
        actor: User
    ) -> None:

        ComplaintPermissions.ensure_access(
            complaint,
            actor
        )

    # ------------------------------------------
    # VALIDATE STATUS TRANSITION
    # ------------------------------------------

    def _validate_transition(
        self,
        current_status: ComplaintStatus,
        new_status: ComplaintStatus
    ) -> None:

        allowed = ALLOWED_TRANSITIONS.get(
            current_status,
            frozenset()
        )

        if new_status not in allowed:

            raise ConflictException(

                f"Cannot change complaint status "
                f"from {current_status.value} "
                f"to {new_status.value}."
            )

    # ------------------------------------------
    # RECORD COMPLAINT HISTORY
    # ------------------------------------------

    def _record_history(
        self,
        complaint: Complaint,
        actor: User,
        previous_status: ComplaintStatus | None,
        new_status: ComplaintStatus,
        remarks: str | None = None
    ) -> ComplaintStatusHistory:

        history = ComplaintStatusHistory(

            complaint_id=complaint.id,

            changed_by_id=actor.id,

            previous_status=(
                previous_status.value
                if previous_status is not None
                else None
            ),

            new_status=new_status.value,

            remarks=remarks
        )

        return self.complaints.add_history(
            history
        )

    # ------------------------------------------
    # CREATE COMPLAINT
    # ------------------------------------------

    def create_complaint(
        self,
        data: ComplaintCreate,
        actor: User
    ) -> Complaint:

        """Register a new citizen complaint."""

        self._require_role(
            actor,
            UserRole.CITIZEN
        )

        with self._transaction():

            department = (
                self.assignment.resolve_department(
                    data.category
                )
            )

            priority = (
                self.assignment.determine_initial_priority(
                    data.category
                )
            )

            complaint = Complaint(

                citizen_id=actor.id,

                department_id=department.id,

                title=data.title,

                description=data.description,

                category=data.category.value,

                priority=priority.value,

                status=ComplaintStatus.PENDING.value,

                address=data.address,

                latitude=data.latitude,

                longitude=data.longitude
            )

            complaint = self.complaints.create(
                complaint
            )

            self._record_history(

                complaint=complaint,

                actor=actor,

                previous_status=None,

                new_status=ComplaintStatus.PENDING,

                remarks="Complaint registered successfully."
            )

            self._notification_service(complaint).complaint_registered(
                complaint
            )

        return complaint

    # ------------------------------------------
    # GET COMPLAINT BY ID
    # ------------------------------------------

    def get_complaint(
        self,
        complaint_id: int,
        actor: User
    ) -> Complaint:

        self._require_active_user(actor)

        complaint = self.complaints.get_by_id(
            complaint_id
        )

        if complaint is None:

            raise ResourceNotFoundException(
                "Complaint not found."
            )

        self._ensure_access(
            complaint,
            actor
        )

        return complaint

    # ------------------------------------------
    # GET COMPLAINT BY REFERENCE
    # ------------------------------------------

    def get_by_reference(
        self,
        reference_id: str,
        actor: User
    ) -> Complaint:

        self._require_active_user(actor)

        complaint = self.complaints.get_by_reference(
            reference_id
        )

        if complaint is None:

            raise ResourceNotFoundException(
                "Complaint not found."
            )

        self._ensure_access(
            complaint,
            actor
        )

        return complaint

    # ------------------------------------------
    # LIST COMPLAINTS
    # ------------------------------------------

    def list_complaints(
        self,
        filters: ComplaintFilter,
        actor: User
    ) -> ComplaintListResponse:

        """Return complaints accessible to the actor."""

        self._require_active_user(actor)

        if actor.role == UserRole.ADMIN.value:

            complaints = self.complaints.get_all(
                filters
            )

            total = self.complaints.count(
                filters
            )

        elif actor.role == UserRole.CITIZEN.value:

            complaints = self.complaints.get_by_citizen(

                actor.id,

                filters
            )

            total = self.complaints.count(

                filters,

                citizen_id=actor.id
            )

        else:

            # Restrict officer queries to their own department.

            if actor.department_id is None:

                raise ForbiddenException(
                    "Officer has no assigned department."
                )

            if (
                filters.department_id is not None
                and filters.department_id
                != actor.department_id
            ):

                return ComplaintListResponse(

                    items=[],

                    total=0,

                    skip=filters.skip,

                    limit=filters.limit
                )

            scoped_filters = filters.model_copy(

                update={
                    "department_id": actor.department_id
                }
            )

            complaints = self.complaints.get_by_officer(

                actor.id,

                scoped_filters
            )

            total = self.complaints.count(

                scoped_filters,

                officer_id=actor.id
            )

        return ComplaintListResponse(

            items=[

                ComplaintSummary.model_validate(
                    complaint
                )

                for complaint in complaints
            ],

            total=total,

            skip=filters.skip,

            limit=filters.limit
        )

    # ------------------------------------------
    # ASSIGN MUNICIPAL OFFICER
    # ------------------------------------------

    def assign_officer(
        self,
        complaint_id: int,
        data: ComplaintAssign,
        actor: User
    ) -> Complaint:

        """Assign an eligible officer to a pending complaint."""

        self._require_role(
            actor,
            UserRole.ADMIN
        )

        with self._transaction():

            complaint = self.get_complaint(

                complaint_id,

                actor
            )

            current_status = ComplaintStatus(
                complaint.status
            )

            self._validate_transition(

                current_status,

                ComplaintStatus.ASSIGNED
            )

            officer = self.users.get_by_id(
                data.officer_id
            )

            if officer is None:

                raise ResourceNotFoundException(
                    "Officer not found."
                )

            if officer.role != UserRole.OFFICER.value:

                raise ConflictException(
                    "Selected user is not a municipal officer."
                )

            if not officer.is_active:

                raise ConflictException(
                    "Selected officer is inactive."
                )

            if officer.department_id != complaint.department_id:

                raise ConflictException(
                    "Officer belongs to a different department."
                )

            if not complaint.department.is_active:

                raise ConflictException(
                    "Complaint department is inactive."
                )

            previous_officer_id = complaint.officer_id

            complaint.officer_id = officer.id

            complaint.status = (
                ComplaintStatus.ASSIGNED.value
            )

            complaint = self.complaints.update(
                complaint
            )

            self._record_history(

                complaint=complaint,

                actor=actor,

                previous_status=current_status,

                new_status=ComplaintStatus.ASSIGNED,

                remarks=(
                    data.remarks
                    or "Municipal officer assigned."
                )
            )

            self._notification_service(complaint).officer_assigned(
                complaint,
                previous_officer_id=previous_officer_id,
            )

        return complaint

        # ------------------------------------------
    # STATUS CHANGE PERMISSIONS
    # ------------------------------------------

    def _authorize_status_change(
        self,
        complaint: Complaint,
        actor: User,
        new_status: ComplaintStatus
    ) -> None:

        ComplaintPermissions.authorize_status_change(
            complaint,
            actor,
            new_status
        )
        self._ensure_access(
            complaint,
            actor
        )

        if new_status == ComplaintStatus.ASSIGNED:

            raise ConflictException(
                "Use the officer assignment operation."
            )

        if actor.role == UserRole.ADMIN.value:

            if new_status in {

                ComplaintStatus.IN_PROGRESS,

                ComplaintStatus.RESOLVED,

                ComplaintStatus.REJECTED
            }:

                return

        elif actor.role == UserRole.OFFICER.value:

            if new_status in {

                ComplaintStatus.IN_PROGRESS,

                ComplaintStatus.RESOLVED
            }:

                return

        elif actor.role == UserRole.CITIZEN.value:

            if (
                complaint.status
                == ComplaintStatus.RESOLVED.value

                and new_status in {

                    ComplaintStatus.CLOSED,

                    ComplaintStatus.IN_PROGRESS
                }
            ):

                return

        raise ForbiddenException(
            "You are not authorized to perform "
            "this complaint status change."
        )

    # ------------------------------------------
    # UPDATE COMPLAINT STATUS
    # ------------------------------------------

    def update_status(
        self,
        complaint_id: int,
        data: ComplaintStatusUpdate,
        actor: User
    ) -> Complaint:

        """Perform an authorized lifecycle transition."""

        with self._transaction():

            complaint = self.get_complaint(

                complaint_id,

                actor
            )

            current_status = ComplaintStatus(
                complaint.status
            )

            new_status = data.status

            self._authorize_status_change(

                complaint,

                actor,

                new_status
            )

            self._validate_transition(

                current_status,

                new_status
            )

            complaint.status = new_status.value

            # Set the resolution timestamp.

            if new_status == ComplaintStatus.RESOLVED:

                complaint.resolved_at = datetime.now(
                    timezone.utc
                )

            # Preserve resolved_at when closing.
            # Clear it when reopening or rejecting.

            elif new_status != ComplaintStatus.CLOSED:

                complaint.resolved_at = None

            complaint = self.complaints.update(
                complaint
            )

            self._record_history(

                complaint=complaint,

                actor=actor,

                previous_status=current_status,

                new_status=new_status,

                remarks=data.remarks
            )

            self._notification_service(complaint).status_changed(
                complaint,
                previous_status=current_status,
            )

        return complaint

    # ------------------------------------------
    # UPDATE COMPLAINT PRIORITY
    # ------------------------------------------

    def update_priority(
        self,
        complaint_id: int,
        data: ComplaintPriorityUpdate,
        actor: User
    ) -> Complaint:

        """Allow administrators to modify complaint priority."""

        self._require_role(
            actor,
            UserRole.ADMIN
        )

        with self._transaction():

            complaint = self.get_complaint(

                complaint_id,

                actor
            )

            if complaint.status in {

                ComplaintStatus.CLOSED.value,

                ComplaintStatus.REJECTED.value
            }:

                raise ConflictException(
                    "Cannot modify a completed complaint."
                )

            complaint.priority = data.priority.value

            complaint = self.complaints.update(
                complaint
            )

        return complaint

    # ------------------------------------------
    # GET COMPLAINT HISTORY
    # ------------------------------------------

    def get_complaint_history(
        self,
        complaint_id: int,
        actor: User
    ) -> list[ComplaintStatusHistory]:

        """Retrieve authorized complaint lifecycle history."""

        complaint = self.get_complaint(

            complaint_id,

            actor
        )

        return self.complaints.get_history(
            complaint.id
        )