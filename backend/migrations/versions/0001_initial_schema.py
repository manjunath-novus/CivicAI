"""Create initial CivicAI database schema.

Revision ID: 0001_initial
Revises: None
"""

from alembic import op

import sqlalchemy as sa


# ==========================================
# MIGRATION REVISION INFORMATION
# ==========================================


revision = "0001_initial"

down_revision = None

branch_labels = None

depends_on = None


# ==========================================
# DATABASE UPGRADE
# ==========================================


def upgrade() -> None:

    """Create initial tables and seed municipal departments."""

    # ------------------------------------------
    # CREATE DEPARTMENTS TABLE
    # ------------------------------------------

    departments = op.create_table(

        "departments",

        sa.Column(
            "id",
            sa.Integer(),
            nullable=False
        ),

        sa.Column(
            "name",
            sa.String(length=150),
            nullable=False
        ),

        sa.Column(
            "description",
            sa.Text(),
            nullable=False
        ),

        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False
        ),

        sa.PrimaryKeyConstraint(
            "id"
        ),

        sa.UniqueConstraint(
            "name"
        )
    )

    # ------------------------------------------
    # CREATE USERS TABLE
    # ------------------------------------------

    op.create_table(

        "users",

        sa.Column(
            "id",
            sa.Integer(),
            nullable=False
        ),

        sa.Column(
            "name",
            sa.String(length=100),
            nullable=False
        ),

        sa.Column(
            "email",
            sa.String(length=254),
            nullable=False
        ),

        sa.Column(
            "phone",
            sa.String(length=10),
            nullable=False
        ),

        sa.Column(
            "password_hash",
            sa.String(length=255),
            nullable=False
        ),

        sa.Column(
            "role",
            sa.String(length=20),
            nullable=False
        ),

        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False
        ),

        sa.Column(
            "department_id",
            sa.Integer(),
            nullable=True
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False
        ),

        sa.PrimaryKeyConstraint(
            "id"
        ),

        sa.UniqueConstraint(
            "phone"
        ),

        sa.ForeignKeyConstraint(
            ["department_id"],
            ["departments.id"]
        ),

        sa.CheckConstraint(

            "role IN ('citizen', 'admin', 'officer')",

            name="ck_users_valid_role"
        ),

        sa.CheckConstraint(

            "(role = 'officer' AND department_id IS NOT NULL) "
            "OR (role != 'officer' AND department_id IS NULL)",

            name="ck_users_department_role"
        )
    )

    # ------------------------------------------
    # CREATE UNIQUE EMAIL INDEX
    # ------------------------------------------

    op.create_index(

        "ix_users_email",

        "users",

        ["email"],

        unique=True
    )

    # ------------------------------------------
    # INSERT DEFAULT MUNICIPAL DEPARTMENTS
    # ------------------------------------------

    op.bulk_insert(

        departments,

        [

            {
                "name": "Road Maintenance",

                "description":
                    "Road repairs and potholes",

                "is_active": True
            },

            {
                "name": "Solid Waste Management",

                "description":
                    "Garbage collection and disposal",

                "is_active": True
            },

            {
                "name": "Electrical",

                "description":
                    "Streetlights and public lighting",

                "is_active": True
            },

            {
                "name": "Water Supply",

                "description":
                    "Water shortage and pipeline issues",

                "is_active": True
            },

            {
                "name": "Drainage",

                "description":
                    "Drainage and sewage management",

                "is_active": True
            },

            {
                "name": "Health and Sanitation",

                "description":
                    "Public health and cleanliness",

                "is_active": True
            },

            {
                "name": "Public Works",

                "description":
                    "Public infrastructure maintenance",

                "is_active": True
            },

            {
                "name": "General Administration",

                "description":
                    "Other municipal grievances",

                "is_active": True
            }
        ]
    )


# ==========================================
# DATABASE DOWNGRADE
# ==========================================


def downgrade() -> None:

    """Remove the initial CivicAI database schema."""

    op.drop_index(

        "ix_users_email",

        table_name="users"
    )

    op.drop_table(
        "users"
    )

    op.drop_table(
        "departments"
    )