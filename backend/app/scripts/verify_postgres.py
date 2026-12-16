"""Verify core CivicAI workflows on a local PostgreSQL deployment."""

import argparse
import secrets

from io import BytesIO

import httpx

from PIL import Image

from sqlalchemy import text

from backend.app.database.connection import engine
from backend.app.database.session import get_db


BASE_URL = "http://127.0.0.1:8000/api/v1"

DEPARTMENT_NAME = "Road Maintenance"


def require_status(response, expected):

    if isinstance(expected, int):

        expected = (expected,)

    if response.status_code not in expected:

        raise RuntimeError(
            f"{response.request.method} "
            f"{response.request.url.path} "
            f"returned HTTP {response.status_code}; "
            f"expected {expected}"
        )

    return response


def register_user(
    client,
    name,
    email,
    password,
):

    phone = "9" + str(
        secrets.randbelow(1_000_000_000)
    ).zfill(9)

    response = client.post(
        f"{BASE_URL}/auth/register",

        json={
            "name": name,
            "email": email,
            "phone": phone,
            "password": password,
        },
    )

    require_status(
        response,
        (200, 201),
    )

    return response.json()


def login(
    client,
    email,
    password,
):

    response = client.post(
        f"{BASE_URL}/auth/login",

        data={
            "username": email,
            "password": password,
        },
    )

    require_status(
        response,
        200,
    )

    return {
        "Authorization": (
            "Bearer "
            + response.json()["access_token"]
        ),
    }


def prepare_test_roles(
    admin_email,
    officer_email,
):

    generator = get_db()

    try:

        db = next(generator)

        department_id = db.execute(
            text(
                """
                SELECT id
                FROM departments
                WHERE name = :name
                """
            ),

            {
                "name": DEPARTMENT_NAME,
            },
        ).scalar_one_or_none()

        if department_id is None:

            department_id = db.execute(
                text(
                    """
                    INSERT INTO departments
                        (
                            name,
                            description,
                            is_active,
                            created_at,
                            updated_at
                        )
                    VALUES
                        (
                            :name,
                            :description,
                            TRUE,
                            CURRENT_TIMESTAMP,
                            CURRENT_TIMESTAMP
                        )
                    RETURNING id
                    """
                ),

                {
                    "name": DEPARTMENT_NAME,

                    "description": (
                        "Synthetic department for "
                        "deployment verification."
                    ),
                },
            ).scalar_one()

        else:

            active = db.execute(
                text(
                    """
                    SELECT is_active
                    FROM departments
                    WHERE id = :department_id
                    """
                ),

                {
                    "department_id": department_id,
                },
            ).scalar_one()

            if not active:

                raise RuntimeError(
                    "Road Maintenance department "
                    "is inactive."
                )

        admin_result = db.execute(
            text(
                """
                UPDATE users
                SET role = 'admin'
                WHERE email = :email
                """
            ),

            {
                "email": admin_email,
            },
        )

        officer_result = db.execute(
            text(
                """
                UPDATE users
                SET
                    role = 'officer',
                    department_id = :department_id
                WHERE email = :email
                """
            ),

            {
                "email": officer_email,

                "department_id": department_id,
            },
        )

        if (
            admin_result.rowcount != 1
            or officer_result.rowcount != 1
        ):

            raise RuntimeError(
                "Failed to prepare synthetic users."
            )

        db.commit()

    except Exception:

        if "db" in locals():

            db.rollback()

        raise

    finally:

        generator.close()


def create_evidence():

    buffer = BytesIO()

    image = Image.new(
        "RGB",
        (32, 32),
        color=(40, 120, 120),
    )

    image.save(
        buffer,
        format="PNG",
    )

    return buffer.getvalue()


def verify_persisted_state(
    complaint_id,
    officer_id,
):

    generator = get_db()

    try:

        db = next(generator)

        complaint = db.execute(
            text(
                """
                SELECT status, officer_id
                FROM complaints
                WHERE id = :complaint_id
                """
            ),

            {
                "complaint_id": complaint_id,
            },
        ).one()

        if complaint.status != "resolved":

            raise RuntimeError(
                "Resolved status was not persisted."
            )

        if complaint.officer_id != officer_id:

            raise RuntimeError(
                "Officer assignment was not persisted."
            )

        event_count = db.execute(
            text(
                """
                SELECT COUNT(*)
                FROM notifications
                WHERE complaint_id = :complaint_id
                """
            ),

            {
                "complaint_id": complaint_id,
            },
        ).scalar_one()

        if event_count < 5:

            raise RuntimeError(
                "Expected lifecycle notifications "
                "were not persisted."
            )

        print(
            "[PASS] Complaint and notifications "
            "persisted in PostgreSQL"
        )

    finally:

        generator.close()


def main():

    parser = argparse.ArgumentParser(
        description=(
            "Verify local PostgreSQL "
            "deployment workflows."
        ),
    )

    parser.add_argument(
        "--confirm-local-demo",

        action="store_true",

        help=(
            "Confirm synthetic records may be "
            "created in the local demo database."
        ),
    )

    args = parser.parse_args()

    if not args.confirm_local_demo:

        parser.error(
            "Explicit local demo confirmation "
            "is required."
        )

    if engine.dialect.name != "postgresql":

        raise RuntimeError(
            "This verification requires PostgreSQL."
        )

    if engine.url.host != "db":

        raise RuntimeError(
            "Expected the local Compose database "
            "service named db."
        )

    suffix = secrets.token_hex(5)

    citizen_email = (
        f"pg-citizen-{suffix}@example.com"
    )

    admin_email = (
        f"pg-admin-{suffix}@example.com"
    )

    officer_email = (
        f"pg-officer-{suffix}@example.com"
    )

    outsider_email = (
        f"pg-outsider-{suffix}@example.com"
    )

    password = (
        "CivicAI!"
        + secrets.token_hex(16)
    )

    with httpx.Client(
        timeout=20.0,
        follow_redirects=False,
        trust_env=False,
    ) as client:

        # ==================================
        # 1. Operational health
        # ==================================

        require_status(
            client.get(
                f"{BASE_URL}/health/live"
            ),
            200,
        )

        require_status(
            client.get(
                f"{BASE_URL}/health/ready"
            ),
            200,
        )

        print("[PASS] Operational health probes")

        # ==================================
        # 2. Register synthetic users
        # ==================================

        register_user(
            client,
            "PostgreSQL Test Citizen",
            citizen_email,
            password,
        )

        register_user(
            client,
            "PostgreSQL Test Admin",
            admin_email,
            password,
        )

        register_user(
            client,
            "PostgreSQL Test Officer",
            officer_email,
            password,
        )

        register_user(
            client,
            "PostgreSQL Test Outsider",
            outsider_email,
            password,
        )

        prepare_test_roles(
            admin_email,
            officer_email,
        )

        print("[PASS] Synthetic user registration")

        # ==================================
        # 3. Authenticate each role
        # ==================================

        citizen_headers = login(
            client,
            citizen_email,
            password,
        )

        admin_headers = login(
            client,
            admin_email,
            password,
        )

        officer_headers = login(
            client,
            officer_email,
            password,
        )

        outsider_headers = login(
            client,
            outsider_email,
            password,
        )

        officer = require_status(
            client.get(
                f"{BASE_URL}/auth/me",
                headers=officer_headers,
            ),
            200,
        ).json()

        officer_id = officer["id"]

        print("[PASS] JWT authentication")

        # ==================================
        # 4. Create a complaint
        # ==================================

        complaint = require_status(
            client.post(
                f"{BASE_URL}/complaints",

                headers=citizen_headers,

                json={
                    "title": (
                        "PostgreSQL deployment "
                        "verification pothole"
                    ),

                    "description": (
                        "Synthetic pothole complaint "
                        "for Docker PostgreSQL testing."
                    ),

                    "category": "pothole",

                    "address": (
                        "Integration Test Main Road"
                    ),

                    "latitude": 12.9716,

                    "longitude": 77.5946,
                },
            ),

            (200, 201),
        ).json()

        complaint_id = complaint["id"]

        if complaint["status"] != "pending":

            raise RuntimeError(
                "Unexpected initial complaint status."
            )

        print("[PASS] Complaint registration")

        # ==================================
        # 5. Ownership enforcement
        # ==================================

        require_status(
            client.get(
                f"{BASE_URL}/complaints/"
                f"{complaint_id}",

                headers=outsider_headers,
            ),

            404,
        )

        print("[PASS] Complaint ownership isolation")

        # ==================================
        # 6. Private evidence upload
        # ==================================

        evidence = require_status(
            client.post(
                f"{BASE_URL}/complaints/"
                f"{complaint_id}/attachments",

                headers=citizen_headers,

                files={
                    "file": (
                        "test-evidence.png",
                        create_evidence(),
                        "image/png",
                    ),
                },

                data={
                    "kind": "complaint_evidence",
                },
            ),

            (200, 201),
        ).json()

        evidence_id = evidence["id"]

        evidence_url = (
            f"{BASE_URL}/complaints/"
            f"{complaint_id}/attachments/"
            f"{evidence_id}"
        )

        require_status(
            client.get(
                evidence_url,
                headers=citizen_headers,
            ),

            200,
        )

        require_status(
            client.get(
                evidence_url,
                headers=outsider_headers,
            ),

            404,
        )

        print("[PASS] Private evidence storage")

        # ==================================
        # 7. Administrator assignment
        # ==================================

        require_status(
            client.patch(
                f"{BASE_URL}/admin/complaints/"
                f"{complaint_id}/assign",

                headers=admin_headers,

                json={
                    "officer_id": officer_id,

                    "remarks": (
                        "PostgreSQL verification "
                        "assignment."
                    ),
                },
            ),

            200,
        )

        print("[PASS] Administrator assignment")

        # ==================================
        # 8. Officer lifecycle transitions
        # ==================================

        for status in (
            "in_progress",
            "resolved",
        ):

            require_status(
                client.patch(
                    f"{BASE_URL}/officers/"
                    f"complaints/{complaint_id}/status",

                    headers=officer_headers,

                    json={
                        "status": status,

                        "remarks": (
                            "PostgreSQL verification "
                            f"transition to {status}."
                        ),
                    },
                ),

                200,
            )

        print("[PASS] Officer lifecycle transitions")

        # ==================================
        # 9. Persistent notifications
        # ==================================

        notifications = require_status(
            client.get(
                f"{BASE_URL}/notifications",

                headers=citizen_headers,
            ),

            200,
        ).json()

        events = {
            item["event_type"]

            for item in notifications["items"]

            if item["complaint_id"] == complaint_id
        }

        expected_events = {
            "complaint_registered",
            "officer_assigned",
            "complaint_in_progress",
            "complaint_resolved",
        }

        if not expected_events.issubset(events):

            raise RuntimeError(
                "Expected complaint notifications "
                "are missing."
            )

        print("[PASS] Persistent notifications")

        # ==================================
        # 10. Administrator analytics
        # ==================================

        require_status(
            client.get(
                f"{BASE_URL}/admin/analytics/overview",

                headers=admin_headers,
            ),

            200,
        )

        require_status(
            client.get(
                f"{BASE_URL}/admin/analytics/overview",

                headers=citizen_headers,
            ),

            403,
        )

        print("[PASS] Analytics and role enforcement")

        # ==================================
        # 11. Verify database persistence
        # ==================================

        verify_persisted_state(
            complaint_id,
            officer_id,
        )

        print("\nVerification completed successfully.")

        print(
            "Synthetic complaint ID:",
            complaint_id,
        )

        print(
            "Synthetic evidence ID:",
            evidence_id,
        )

        print(
            "Synthetic citizen email:",
            citizen_email,
        )


if __name__ == "__main__":

    main()