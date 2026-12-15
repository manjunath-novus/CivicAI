from datetime import date, datetime

import pytest

from sqlalchemy import (
    Column,
    MetaData,
    Table,
    create_engine,
)

from sqlalchemy.orm import Session
from sqlalchemy import text

from backend.app.models.complaint import Complaint
from backend.app.models.department import Department

from backend.app.repositories.analytics_repository import (
    AnalyticsRepository,
)

from backend.app.schemas.analytics import (
    AnalyticsDateRange,
)


def project_table(
    metadata,
    original,
    fields,
):

    return Table(
        original.name,
        metadata,
        *[
            Column(
                name,
                original.c[name].type.copy(),
                primary_key=(name == "id"),
            )
            for name in fields
        ],
    )


def enum_input(column, value):

    enum_class = getattr(
        column.type,
        "enum_class",
        None,
    )

    if enum_class is None:
        return value

    return enum_class(value)


@pytest.fixture
def date_range():

    return AnalyticsDateRange(
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 5),
    )


@pytest.fixture
def repository():

    engine = create_engine(
        "sqlite:///:memory:"
    )

    metadata = MetaData()

    departments = project_table(
        metadata,
        Department.__table__,
        ["id", "name"],
    )

    complaints = project_table(
        metadata,
        Complaint.__table__,
        [
            "id",
            "category",
            "priority",
            "status",
            "department_id",
            "created_at",
            "resolved_at",
        ],
    )

    metadata.create_all(engine)

    def complaint(
        identifier,
        status,
        category,
        department_id,
        created_at,
        resolved_at=None,
        priority="medium",
    ):

        return {
            "id": identifier,

            "status": enum_input(
                complaints.c.status,
                status,
            ),

            "category": enum_input(
                complaints.c.category,
                category,
            ),

            "priority": enum_input(
                complaints.c.priority,
                priority,
            ),

            "department_id": department_id,

            "created_at": created_at,

            "resolved_at": resolved_at,
        }

    try:
        with Session(engine) as db:

            db.execute(
                departments.insert(),
                [
                    {
                        "id": 1,
                        "name": "Road Maintenance",
                    },
                    {
                        "id": 2,
                        "name": "Water Supply",
                    },
                ],
            )

            db.execute(
                complaints.insert(),
                [
                    complaint(
                        1,
                        "pending",
                        "pothole",
                        1,
                        datetime(2026, 12, 1),
                    ),
                    complaint(
                        2,
                        "resolved",
                        "pothole",
                        1,
                        datetime(2026, 12, 1),
                        datetime(2026, 12, 2),
                        priority="high",
                    ),
                    complaint(
                        3,
                        "closed",
                        "water_supply",
                        2,
                        datetime(2026, 12, 2),
                        datetime(2026, 12, 4),
                    ),
                    complaint(
                        4,
                        "in_progress",
                        "water_supply",
                        2,
                        datetime(2026, 12, 3),
                    ),
                    complaint(
                        5,
                        "rejected",
                        "other",
                        None,
                        datetime(2026, 12, 5, 23, 59),
                        priority="low",
                    ),
                    complaint(
                        6,
                        "pending",
                        "garbage",
                        1,
                        datetime(2026, 12, 6),
                    ),
                ],
            )

            db.commit()

            yield AnalyticsRepository(db)

    finally:
        engine.dispose()


def test_counts_complaints_with_date_filter(
    repository,
    date_range,
):

    result = repository.overview(
        date_range
    )

    assert result["total"] == 5


def test_counts_active_and_completed_complaints(
    repository,
    date_range,
):

    result = repository.overview(
        date_range
    )

    assert result["active"] == 2

    assert result["completed"] == 2


def test_calculates_average_resolution_duration(
    repository,
    date_range,
):

    result = repository.overview(
        date_range
    )

    assert result[
        "average_resolution_hours"
    ] == pytest.approx(36.0)

    assert result[
        "resolution_sample_count"
    ] == 2


def test_groups_complaint_statuses(
    repository,
    date_range,
):

    result = repository.distribution(
        "status",
        date_range,
    )

    assert result == {
        "pending": 1,
        "resolved": 1,
        "closed": 1,
        "in_progress": 1,
        "rejected": 1,
    }


def test_groups_complaint_categories(
    repository,
    date_range,
):

    result = repository.distribution(
        "category",
        date_range,
    )

    assert result == {
        "pothole": 2,
        "water_supply": 2,
        "other": 1,
    }


def test_groups_complaint_priorities(
    repository,
    date_range,
):

    result = repository.distribution(
        "priority",
        date_range,
    )

    assert result == {
        "medium": 3,
        "high": 1,
        "low": 1,
    }


def test_calculates_department_statistics(
    repository,
    date_range,
):

    rows = repository.department_statistics(
        date_range
    )

    departments = {
        row["department_id"]: row
        for row in rows
    }

    assert len(departments) == 3

    assert departments[1]["total"] == 2

    assert departments[1]["active"] == 1

    assert departments[1]["completed"] == 1

    assert departments[2][
        "average_resolution_hours"
    ] == pytest.approx(48.0)

    assert departments[None]["rejected"] == 1


def test_groups_daily_registration_counts(
    repository,
    date_range,
):

    result = (
        repository.daily_registration_counts(
            date_range
        )
    )

    assert result == {
        "2026-12-01": 2,
        "2026-12-02": 1,
        "2026-12-03": 1,
        "2026-12-05": 1,
    }


def test_returns_empty_period_safely(
    repository,
):

    empty_range = AnalyticsDateRange(
        start_date=date(2025, 1, 1),
        end_date=date(2025, 1, 31),
    )

    result = repository.overview(
        empty_range
    )

    assert result["total"] == 0

    assert result["active"] == 0

    assert result["completed"] == 0

    assert result[
        "average_resolution_hours"
    ] is None

    assert result[
        "resolution_sample_count"
    ] == 0


def test_rejects_unknown_distribution_field(
    repository,
    date_range,
):

    with pytest.raises(ValueError):

        repository.distribution(
            "private_field",
            date_range,
        )


def test_excludes_invalid_resolution_timestamps(
    repository,
    date_range,
):

    repository.db.execute(
        text(
            "UPDATE complaints "
            "SET resolved_at = :resolved_at "
            "WHERE id = :id"
        ),
        {
            "resolved_at": "2026-11-30 00:00:00",
            "id": 2,
        },
    )

    result = repository.overview(
        date_range
    )

    assert result[
        "resolution_sample_count"
    ] == 1

    assert result[
        "average_resolution_hours"
    ] == pytest.approx(48.0)


def test_excludes_missing_resolution_timestamps(
    repository,
    date_range,
):

    repository.db.execute(
        text(
            "UPDATE complaints "
            "SET resolved_at = NULL "
            "WHERE id = :id"
        ),
        {"id": 2},
    )

    result = repository.overview(
        date_range
    )

    assert result["completed"] == 2

    assert result[
        "resolution_sample_count"
    ] == 1