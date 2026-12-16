"""Inspect CivicAI database indexes and representative query plans."""

import argparse

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from backend.app.database.session import get_db


@dataclass(frozen=True)
class QueryPlan:

    name: str

    table: str

    statement: str

    parameters: dict


def build_query_plans(
    user_id: int,
    department_id: int,
) -> list[QueryPlan]:

    today = datetime.now(timezone.utc).date()

    start_date = (
        today - timedelta(days=29)
    ).isoformat()

    end_date = (
        today + timedelta(days=1)
    ).isoformat()

    return [
        QueryPlan(
            name="Citizen complaint listing",

            table="complaints",

            statement="""
                SELECT id, title, status, created_at
                FROM complaints
                WHERE citizen_id = :user_id
                ORDER BY created_at DESC, id DESC
                LIMIT 20
            """,

            parameters={
                "user_id": user_id,
            },
        ),

        QueryPlan(
            name="Citizen complaint count",

            table="complaints",

            statement="""
                SELECT COUNT(*)
                FROM complaints
                WHERE citizen_id = :user_id
            """,

            parameters={
                "user_id": user_id,
            },
        ),

        QueryPlan(
            name="Officer assigned complaint listing",

            table="complaints",

            statement="""
                SELECT id, title, status, created_at
                FROM complaints
                WHERE officer_id = :user_id
                AND department_id = :department_id
                ORDER BY created_at DESC, id DESC
                LIMIT 20
            """,

            parameters={
                "user_id": user_id,

                "department_id": department_id,
            },
        ),

        QueryPlan(
            name="Complaint history retrieval",

            table="complaint_status_history",

            statement="""
                SELECT id, created_at
                FROM complaint_status_history
                WHERE complaint_id = :complaint_id
                ORDER BY created_at ASC, id ASC
            """,

            parameters={
                "complaint_id": 1,
            },
        ),

        QueryPlan(
            name="Notification history",

            table="notifications",

            statement="""
                SELECT id, title, created_at, read_at
                FROM notifications
                WHERE user_id = :user_id
                ORDER BY created_at DESC, id DESC
                LIMIT 20
            """,

            parameters={
                "user_id": user_id,
            },
        ),

        QueryPlan(
            name="Unread notification count",

            table="notifications",

            statement="""
                SELECT COUNT(*)
                FROM notifications
                WHERE user_id = :user_id
                AND read_at IS NULL
            """,

            parameters={
                "user_id": user_id,
            },
        ),

        QueryPlan(
            name="Unread notification history",

            table="notifications",

            statement="""
                SELECT id, title, created_at
                FROM notifications
                WHERE user_id = :user_id
                AND read_at IS NULL
                ORDER BY created_at DESC, id DESC
                LIMIT 20
            """,

            parameters={
                "user_id": user_id,
            },
        ),

        QueryPlan(
            name="Analytics date-range aggregation",

            table="complaints",

            statement="""
                SELECT status, COUNT(*)
                FROM complaints
                WHERE created_at >= :start_date
                AND created_at < :end_date
                GROUP BY status
            """,

            parameters={
                "start_date": start_date,

                "end_date": end_date,
            },
        ),
    ]


def format_columns(
    columns,
) -> str:

    return ", ".join(
        str(column)
        for column in (columns or [])
    ) or "(none)"


def inspect_database_indexes(
    db: Session,
) -> set[str]:

    inspector = inspect(
        db.connection()
    )

    tables = set(
        inspector.get_table_names()
    )

    print("\n" + "=" * 65)

    print("DATABASE INDEX INVENTORY")

    print("=" * 65)

    for table in sorted(tables):

        print(f"\nTABLE: {table}")

        primary_key = (
            inspector.get_pk_constraint(table)
        )

        print(
            "  PRIMARY KEY: "
            + format_columns(
                primary_key.get(
                    "constrained_columns"
                )
            )
        )

        indexes = inspector.get_indexes(
            table
        )

        if not indexes:

            print(
                "  No explicit indexes reported."
            )

        for index in indexes:

            columns = format_columns(
                index.get("column_names")
            )

            unique = index.get(
                "unique",
                False,
            )

            print(
                f"  INDEX: {index['name']}"
            )

            print(
                f"    Columns: {columns}"
            )

            print(
                f"    Unique: {unique}"
            )

        constraints = (
            inspector.get_unique_constraints(
                table
            )
        )

        for constraint in constraints:

            columns = format_columns(
                constraint.get("column_names")
            )

            print(
                f"  UNIQUE CONSTRAINT: "
                f"{constraint.get('name')}"
            )

            print(
                f"    Columns: {columns}"
            )

    return tables


def explain_query_plans(
    db: Session,
    available_tables: set[str],
    plans: list[QueryPlan],
) -> None:

    dialect = db.get_bind().dialect.name

    print("\n" + "=" * 65)

    print("REPRESENTATIVE QUERY EXECUTION PLANS")

    print("=" * 65)

    if dialect != "sqlite":

        print(
            "Query-plan inspection currently "
            "supports SQLite only."
        )

        print(
            "PostgreSQL inspection will be "
            "introduced after deployment."
        )

        return

    for index, plan in enumerate(
        plans,
        start=1,
    ):

        print(
            f"\n{index}. {plan.name}"
        )

        if plan.table not in available_tables:

            print(
                f"  Skipped: table "
                f"'{plan.table}' does not exist."
            )

            continue

        statement = text(
            "EXPLAIN QUERY PLAN "
            + plan.statement
        )

        rows = db.execute(
            statement,

            plan.parameters,
        ).all()

        for row in rows:

            print(
                f"  {row[-1]}"
            )


def main():

    parser = argparse.ArgumentParser(
        description=(
            "Inspect CivicAI database indexes "
            "and representative query plans."
        ),
    )

    parser.add_argument(
        "--user-id",

        type=int,

        default=1,
    )

    parser.add_argument(
        "--department-id",

        type=int,

        default=1,
    )

    args = parser.parse_args()

    if args.user_id <= 0:

        parser.error(
            "User ID must be positive."
        )

    if args.department_id <= 0:

        parser.error(
            "Department ID must be positive."
        )

    session_generator = get_db()

    try:

        db = next(
            session_generator
        )

        print("=" * 65)

        print("CIVICAI DATABASE PERFORMANCE INSPECTION")

        print("=" * 65)

        print(
            "Database dialect:",
            db.get_bind().dialect.name,
        )

        available_tables = (
            inspect_database_indexes(db)
        )

        plans = build_query_plans(
            user_id=args.user_id,

            department_id=args.department_id,
        )

        explain_query_plans(
            db=db,

            available_tables=available_tables,

            plans=plans,
        )

        print("\n" + "=" * 65)

        print("Inspection completed.")

        print(
            "No schema or application data "
            "modifications were requested."
        )

        print("=" * 65)

    finally:

        session_generator.close()


if __name__ == "__main__":

    main()