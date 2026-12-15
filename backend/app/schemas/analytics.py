from datetime import date, datetime, timedelta, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic import model_validator


MAX_REPORT_DAYS = 366


class AnalyticsDateRange(BaseModel):

    model_config = ConfigDict(extra="forbid")

    start_date: date
    end_date: date

    @model_validator(mode="after")
    def validate_range(self):

        if self.start_date > self.end_date:
            raise ValueError(
                "Start date must not be after end date."
            )

        days = (
            self.end_date - self.start_date
        ).days + 1

        if days > MAX_REPORT_DAYS:
            raise ValueError(
                "Date range must not exceed 366 days."
            )

        if self.end_date == date.max:
            raise ValueError(
                "End date is outside supported range."
            )

        return self


class CountMetric(BaseModel):

    name: str
    count: int = Field(ge=0)


class AnalyticsOverviewResponse(BaseModel):

    date_range: AnalyticsDateRange

    total_complaints: int
    active_complaints: int

    pending_complaints: int
    assigned_complaints: int
    in_progress_complaints: int

    resolved_complaints: int
    closed_complaints: int
    rejected_complaints: int

    completed_complaints: int

    completion_rate: float = Field(
        ge=0,
        le=100,
    )

    average_resolution_hours: float | None

    resolution_sample_count: int

    by_status: list[CountMetric]
    by_category: list[CountMetric]
    by_priority: list[CountMetric]


class DepartmentMetric(BaseModel):

    department_id: int | None
    department_name: str

    total_complaints: int
    active_complaints: int
    completed_complaints: int
    rejected_complaints: int

    completion_rate: float = Field(
        ge=0,
        le=100,
    )

    average_resolution_hours: float | None

    resolution_sample_count: int


class DepartmentAnalyticsResponse(BaseModel):

    date_range: AnalyticsDateRange

    departments: list[DepartmentMetric]


TrendGranularity = Literal[
    "daily",
    "monthly",
]


class TrendPoint(BaseModel):

    period: str
    count: int = Field(ge=0)


class ComplaintTrendResponse(BaseModel):

    date_range: AnalyticsDateRange

    granularity: TrendGranularity

    total_complaints: int

    points: list[TrendPoint]


def default_date_range() -> AnalyticsDateRange:

    today = datetime.now(
        timezone.utc
    ).date()

    return AnalyticsDateRange(
        start_date=today - timedelta(days=29),
        end_date=today,
    )