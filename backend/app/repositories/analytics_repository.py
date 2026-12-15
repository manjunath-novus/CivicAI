from datetime import datetime, time, timedelta, timezone
from enum import Enum

from sqlalchemy import case, extract, func, select
from sqlalchemy.orm import Session

from backend.app.models.complaint import Complaint
from backend.app.models.department import Department
from backend.app.schemas.analytics import AnalyticsDateRange


ACTIVE_STATUSES = (
    "pending",
    "assigned",
    "in_progress",
)

COMPLETED_STATUSES = (
    "resolved",
    "closed",
)


def enum_value(value) -> str:
    if isinstance(value, Enum):
        return str(value.value)

    return str(value)


def status_values(statuses: tuple[str, ...]):
    enum_class = getattr(
        Complaint.__table__.c.status.type,
        "enum_class",
        None,
    )

    if enum_class is None:
        return statuses

    return tuple(
        enum_class(status)
        for status in statuses
    )


class AnalyticsRepository:

    def __init__(self, db: Session):
        self.db = db
        self.dialect = db.get_bind().dialect.name

        if self.dialect not in {
            "sqlite",
            "postgresql",
        }:
            raise ValueError(
                "Unsupported analytics database dialect."
            )

    def _date_conditions(
        self,
        date_range: AnalyticsDateRange,
    ):
        start = datetime.combine(
            date_range.start_date,
            time.min,
            tzinfo=timezone.utc,
        )

        end_exclusive = datetime.combine(
            date_range.end_date + timedelta(days=1),
            time.min,
            tzinfo=timezone.utc,
        )

        timezone_enabled = getattr(
            Complaint.__table__.c.created_at.type,
            "timezone",
            False,
        )

        if (
            self.dialect == "sqlite"
            or not timezone_enabled
        ):
            start = start.replace(tzinfo=None)

            end_exclusive = end_exclusive.replace(
                tzinfo=None
            )

        return (
            Complaint.created_at >= start,
            Complaint.created_at < end_exclusive,
        )

    def _resolution_duration(self):

        if self.dialect == "sqlite":
            duration_hours = (
                func.julianday(Complaint.resolved_at)
                - func.julianday(Complaint.created_at)
            ) * 24.0

        else:
            duration_hours = (
                extract(
                    "epoch",
                    Complaint.resolved_at
                    - Complaint.created_at,
                )
                / 3600.0
            )

        return case(
            (
                Complaint.status.in_(
                    status_values(COMPLETED_STATUSES)
                )
                & Complaint.resolved_at.is_not(None)
                & (
                    Complaint.resolved_at
                    >= Complaint.created_at
                ),
                duration_hours,
            ),
            else_=None,
        )

    def _count_statuses(
        self,
        statuses: tuple[str, ...],
    ):
        return func.coalesce(
            func.sum(
                case(
                    (
                        Complaint.status.in_(
                            status_values(statuses)
                        ),
                        1,
                    ),
                    else_=0,
                )
            ),
            0,
        )

    def overview(
        self,
        date_range: AnalyticsDateRange,
    ) -> dict:

        duration = self._resolution_duration()

        statement = (
            select(
                func.count(
                    Complaint.id
                ).label("total"),

                self._count_statuses(
                    ACTIVE_STATUSES
                ).label("active"),

                self._count_statuses(
                    COMPLETED_STATUSES
                ).label("completed"),

                func.avg(
                    duration
                ).label("average_resolution_hours"),

                func.count(
                    duration
                ).label("resolution_sample_count"),
            )
            .select_from(Complaint)
            .where(
                *self._date_conditions(date_range)
            )
        )

        row = self.db.execute(
            statement
        ).mappings().one()

        return dict(row)

    def distribution(
        self,
        field: str,
        date_range: AnalyticsDateRange,
    ) -> dict[str, int]:

        columns = {
            "status": Complaint.status,
            "category": Complaint.category,
            "priority": Complaint.priority,
        }

        if field not in columns:
            raise ValueError(
                "Unsupported analytics distribution."
            )

        column = columns[field]

        statement = (
            select(
                column,
                func.count(Complaint.id),
            )
            .where(
                *self._date_conditions(date_range)
            )
            .group_by(column)
        )

        rows = self.db.execute(
            statement
        ).all()

        return {
            enum_value(value): int(count)
            for value, count in rows
        }

    def department_statistics(
        self,
        date_range: AnalyticsDateRange,
    ) -> list[dict]:

        duration = self._resolution_duration()

        statement = (
            select(
                Complaint.department_id.label(
                    "department_id"
                ),

                Department.name.label(
                    "department_name"
                ),

                func.count(
                    Complaint.id
                ).label("total"),

                self._count_statuses(
                    ACTIVE_STATUSES
                ).label("active"),

                self._count_statuses(
                    COMPLETED_STATUSES
                ).label("completed"),

                self._count_statuses(
                    ("rejected",)
                ).label("rejected"),

                func.avg(
                    duration
                ).label("average_resolution_hours"),

                func.count(
                    duration
                ).label("resolution_sample_count"),
            )
            .select_from(Complaint)
            .outerjoin(
                Department,
                Complaint.department_id
                == Department.id,
            )
            .where(
                *self._date_conditions(date_range)
            )
            .group_by(
                Complaint.department_id,
                Department.name,
            )
            .order_by(
                func.count(Complaint.id).desc(),
                Complaint.department_id.asc(),
            )
        )

        return [
            dict(row)
            for row in self.db.execute(
                statement
            ).mappings().all()
        ]

    def daily_registration_counts(
        self,
        date_range: AnalyticsDateRange,
    ) -> dict[str, int]:

        timestamp = Complaint.created_at

        timezone_enabled = getattr(
            Complaint.__table__.c.created_at.type,
            "timezone",
            False,
        )

        if (
            self.dialect == "postgresql"
            and timezone_enabled
        ):
            timestamp = func.timezone(
                "UTC",
                timestamp,
            )

        period = func.date(timestamp)

        statement = (
            select(
                period.label("period"),
                func.count(
                    Complaint.id
                ).label("count"),
            )
            .where(
                *self._date_conditions(date_range)
            )
            .group_by(period)
            .order_by(period)
        )

        return {
            str(day): int(count)
            for day, count in self.db.execute(
                statement
            ).all()
        }