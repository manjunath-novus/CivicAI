"""Authorization policies for CivicAI complaint management."""

from ..core.exceptions import (
    ForbiddenException,
    ConflictException,
    ResourceNotFoundException
)

from ..models import (
    Complaint,
    ComplaintStatus,
    User,
    UserRole
)


class ComplaintPermissions:

    """Centralized complaint authorization policies."""

    @staticmethod
    def require_active_user(actor: User) -> None:

        """Require an active user with a recognized role."""

        if not actor.is_active:

            raise ForbiddenException(
                "Inactive users cannot manage complaints."
            )

        if actor.id is None:

            raise ForbiddenException(
                "Invalid authenticated user."
            )

        if actor.role not in {
            UserRole.CITIZEN.value,
            UserRole.ADMIN.value,
            UserRole.OFFICER.value
        }:

            raise ForbiddenException(
                "Invalid user role."
            )

        if (
            actor.role == UserRole.OFFICER.value
            and actor.department_id is None
        ):

            raise ForbiddenException(
                "Officer has no assigned department."
            )

    @classmethod
    def require_role(
        cls,
        actor: User,
        role: UserRole
    ) -> None:

        """Require a specific role."""

        cls.require_active_user(actor)

        if actor.role != role.value:

            raise ForbiddenException(
                "You do not have permission "
                "to perform this operation."
            )

    @classmethod
    def can_access(
        cls,
        complaint: Complaint,
        actor: User
    ) -> bool:

        """Determine whether a user can access a complaint."""

        cls.require_active_user(actor)

        # Administrators can access all complaints.

        if actor.role == UserRole.ADMIN.value:

            return True

        # Citizens can access only their own complaints.

        if actor.role == UserRole.CITIZEN.value:

            return complaint.citizen_id == actor.id

        # Officers must be assigned to the complaint
        # and belong to the correct department.

        if actor.role == UserRole.OFFICER.value:

            return (
                complaint.officer_id == actor.id
                and complaint.department_id
                == actor.department_id
            )

        return False

    @classmethod
    def ensure_access(
        cls,
        complaint: Complaint,
        actor: User
    ) -> None:

        """Enforce complaint resource-level authorization."""

        if not cls.can_access(
            complaint,
            actor
        ):

            raise ResourceNotFoundException(
                "Complaint not found."
            )

    @classmethod
    def authorize_status_change(
        cls,
        complaint: Complaint,
        actor: User,
        new_status: ComplaintStatus
    ) -> None:

        """Authorize a requested complaint status operation."""

        cls.ensure_access(
            complaint,
            actor
        )

        current_status = ComplaintStatus(
            complaint.status
        )

        # Officer assignment must use its dedicated operation.

        if new_status == ComplaintStatus.ASSIGNED:

            raise ConflictException(
                "Use the officer assignment operation."
            )

        # Administrator permissions.

        if actor.role == UserRole.ADMIN.value:

            if new_status in {
                ComplaintStatus.IN_PROGRESS,
                ComplaintStatus.RESOLVED,
                ComplaintStatus.REJECTED
            }:

                return

        # Officer permissions.

        elif actor.role == UserRole.OFFICER.value:

            if (
                current_status == ComplaintStatus.RESOLVED
                and new_status == ComplaintStatus.IN_PROGRESS
            ):

                raise ForbiddenException(
                    "Officers cannot reopen resolved complaints."
                )

            if new_status in {
                ComplaintStatus.IN_PROGRESS,
                ComplaintStatus.RESOLVED
            }:

                return

        # Citizen permissions.

        elif actor.role == UserRole.CITIZEN.value:

            if (
                current_status == ComplaintStatus.RESOLVED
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