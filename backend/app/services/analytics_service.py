from datetime import timedelta

from backend.app.repositories.analytics_repository import (
    AnalyticsRepository,
)

from backend.app.schemas.analytics import (
    AnalyticsDateRange,
    AnalyticsOverviewResponse,
    ComplaintTrendResponse,
    CountMetric,
    DepartmentAnalyticsResponse,
    DepartmentMetric,
    TrendGranularity,
    TrendPoint,
)


STATUSES = (
    "pending",
    "assigned",
    "in_progress",
    "resolved",
    "closed",
    "rejected",
)

CATEGORIES = (
    "pothole",
    "garbage",
    "streetlight",
    "water_supply",
    "drainage",
    "sanitation",
    "public_property",
    "other",
)

PRIORITIES = (
    "low",
    "medium",
    "high",
    "critical",
)


def completion_rate(
    completed: int,
    total: int,
) -> float:

    if total == 0:
        return 0.0

    return round(
        completed / total * 100,
        2,
    )


def round_duration(
    duration,
) -> float | None:

    if duration is None:
        return None

    return round(
        float(duration),
        2,
    )


def build_distribution(
    values: tuple[str, ...],
    counts: dict[str, int],
) -> list[CountMetric]:

    # Preserve known categories, including those
    # with no complaints in the reporting period.
    metrics = [
        CountMetric(
            name=value,
            count=counts.get(value, 0),
        )
        for value in values
    ]

    # Do not silently discard future enum values.
    metrics.extend(
        CountMetric(
            name=value,
            count=counts[value],
        )
        for value in sorted(
            set(counts) - set(values)
        )
    )

    return metrics


class AnalyticsService:

    def __init__(
        self,
        repository: AnalyticsRepository,
    ):

        self.repository = repository

    def get_overview(
        self,
        date_range: AnalyticsDateRange,
    ) -> AnalyticsOverviewResponse:

        summary = (
            self.repository.overview(
                date_range
            )
        )

        statuses = (
            self.repository.distribution(
                "status",
                date_range,
            )
        )

        categories = (
            self.repository.distribution(
                "category",
                date_range,
            )
        )

        priorities = (
            self.repository.distribution(
                "priority",
                date_range,
            )
        )

        total = int(summary["total"])

        completed = int(
            summary["completed"]
        )

        return AnalyticsOverviewResponse(
            date_range=date_range,

            total_complaints=total,

            active_complaints=int(
                summary["active"]
            ),

            pending_complaints=statuses.get(
                "pending", 0
            ),

            assigned_complaints=statuses.get(
                "assigned", 0
            ),

            in_progress_complaints=statuses.get(
                "in_progress", 0
            ),

            resolved_complaints=statuses.get(
                "resolved", 0
            ),

            closed_complaints=statuses.get(
                "closed", 0
            ),

            rejected_complaints=statuses.get(
                "rejected", 0
            ),

            completed_complaints=completed,

            completion_rate=completion_rate(
                completed,
                total,
            ),

            average_resolution_hours=round_duration(
                summary[
                    "average_resolution_hours"
                ]
            ),

            resolution_sample_count=int(
                summary[
                    "resolution_sample_count"
                ]
            ),

            by_status=build_distribution(
                STATUSES,
                statuses,
            ),

            by_category=build_distribution(
                CATEGORIES,
                categories,
            ),

            by_priority=build_distribution(
                PRIORITIES,
                priorities,
            ),
        )

    def get_department_analytics(
        self,
        date_range: AnalyticsDateRange,
    ) -> DepartmentAnalyticsResponse:

        rows = (
            self.repository.department_statistics(
                date_range
            )
        )

        departments = []

        for row in rows:

            department_id = row[
                "department_id"
            ]

            department_name = row[
                "department_name"
            ]

            if department_id is None:
                department_name = (
                    "Unassigned department"
                )

            elif not department_name:
                department_name = (
                    f"Department #{department_id}"
                )

            total = int(row["total"])

            completed = int(
                row["completed"]
            )

            departments.append(
                DepartmentMetric(
                    department_id=department_id,

                    department_name=department_name,

                    total_complaints=total,

                    active_complaints=int(
                        row["active"]
                    ),

                    completed_complaints=completed,

                    rejected_complaints=int(
                        row["rejected"]
                    ),

                    completion_rate=completion_rate(
                        completed,
                        total,
                    ),

                    average_resolution_hours=(
                        round_duration(
                            row[
                                "average_resolution_hours"
                            ]
                        )
                    ),

                    resolution_sample_count=int(
                        row[
                            "resolution_sample_count"
                        ]
                    ),
                )
            )

        return DepartmentAnalyticsResponse(
            date_range=date_range,
            departments=departments,
        )

    def get_trends(
        self,
        date_range: AnalyticsDateRange,
        granularity: TrendGranularity = "daily",
    ) -> ComplaintTrendResponse:

        if granularity not in {
            "daily",
            "monthly",
        }:
            raise ValueError(
                "Unsupported trend granularity."
            )

        daily_counts = (
            self.repository.daily_registration_counts(
                date_range
            )
        )

        grouped_counts: dict[str, int] = {}

        current = date_range.start_date

        while current <= date_range.end_date:

            day = current.isoformat()

            period = (
                day
                if granularity == "daily"
                else day[:7]
            )

            grouped_counts[period] = (
                grouped_counts.get(period, 0)
                + daily_counts.get(day, 0)
            )

            current += timedelta(days=1)

        points = [
            TrendPoint(
                period=period,
                count=count,
            )
            for period, count
            in grouped_counts.items()
        ]

        return ComplaintTrendResponse(
            date_range=date_range,

            granularity=granularity,

            total_complaints=sum(
                point.count
                for point in points
            ),

            points=points,
        )