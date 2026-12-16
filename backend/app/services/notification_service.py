from enum import Enum

from sqlalchemy.orm import Session

from backend.app.models.complaint import Complaint

from backend.app.repositories.notification_repository import (
    NotificationRepository,
)


def status_value(status) -> str:

    if isinstance(status, Enum):
        return str(status.value)

    return str(status)


STATUS_MESSAGES = {
    "in_progress": (
        "Work started",
        "Work has started on your complaint.",
    ),
    "resolved": (
        "Complaint resolved",
        "Your complaint has been marked as resolved.",
    ),
    "closed": (
        "Complaint closed",
        "Your complaint has been closed.",
    ),
    "rejected": (
        "Complaint rejected",
        "Your complaint has been rejected.",
    ),
}


class NotificationService:

    def __init__(self, db: Session):
        self.repository = NotificationRepository(db)

    def _notify(
        self,
        user_id: int,
        complaint: Complaint,
        event_type: str,
        title: str,
        message: str,
    ):

        if complaint.id is None:
            raise ValueError(
                "Complaint must be flushed before notification creation."
            )

        self.repository.create(
            user_id=user_id,
            complaint_id=complaint.id,
            event_type=event_type,
            title=title,
            message=(
                f"{message} "
                f"Reference: {complaint.reference_id}."
            ),
        )

    def complaint_registered(
        self,
        complaint: Complaint,
    ):

        self._notify(
            complaint.citizen_id,
            complaint,
            "complaint_registered",
            "Complaint registered",
            "Your complaint was registered successfully.",
        )

    def officer_assigned(
        self,
        complaint: Complaint,
        previous_officer_id: int | None = None,
    ):

        officer_id = complaint.officer_id

        if officer_id is None:
            raise ValueError(
                "Complaint has no assigned officer."
            )

        if previous_officer_id == officer_id:
            return

        reassigned = previous_officer_id is not None

        self._notify(
            complaint.citizen_id,
            complaint,
            "officer_reassigned" if reassigned
            else "officer_assigned",
            "Officer reassigned" if reassigned
            else "Officer assigned",
            "An officer has been assigned to your complaint.",
        )

        self._notify(
            officer_id,
            complaint,
            "assignment_received",
            "New complaint assignment",
            "A complaint has been assigned to you.",
        )

        if reassigned:
            self._notify(
                previous_officer_id,
                complaint,
                "assignment_removed",
                "Complaint reassigned",
                "A complaint was reassigned to another officer.",
            )

    def status_changed(
        self,
        complaint: Complaint,
        previous_status,
    ):

        old = status_value(previous_status)
        new = status_value(complaint.status)

        if old == new:
            return

        if old == "resolved" and new == "in_progress":

            self._notify(
                complaint.citizen_id,
                complaint,
                "complaint_reopened",
                "Complaint reopened",
                "Your complaint has been reopened.",
            )

            if complaint.officer_id is not None:
                self._notify(
                    complaint.officer_id,
                    complaint,
                    "complaint_reopened",
                    "Complaint reopened",
                    "A complaint assigned to you was reopened.",
                )

            return

        if new not in STATUS_MESSAGES:
            return

        title, message = STATUS_MESSAGES[new]

        self._notify(
            complaint.citizen_id,
            complaint,
            f"complaint_{new}",
            title,
            message,
        )