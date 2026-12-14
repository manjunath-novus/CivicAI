from getpass import getpass

from pydantic import ValidationError

from sqlalchemy.exc import SQLAlchemyError

from ..database.session import SessionLocal

from ..repositories.user_repository import (
    UserRepository
)

from ..repositories.department_repository import (
    DepartmentRepository
)

from ..services.auth_service import AuthService

from ..schemas.user import UserCreate

from ..core.exceptions import CivicAIException


# ==========================================
# ADMINISTRATOR CREATION UTILITY
# ==========================================


def main() -> int:

    """Create a CivicAI administrator account."""

    print("\n========================================")

    print("     CivicAI Administrator Setup")

    print("========================================\n")

    try:

        # Collect administrator information.

        name = input(
            "Administrator name: "
        ).strip()

        email = input(
            "Email address: "
        ).strip()

        phone = input(
            "Mobile number: "
        ).strip()

        # Collect passwords without displaying them.

        password = getpass(
            "Password: "
        )

        confirm_password = getpass(
            "Confirm password: "
        )

        # Verify password confirmation.

        if password != confirm_password:

            print("\nError: Passwords do not match.")

            return 1

        # Validate administrator information.

        data = UserCreate(

            name=name,

            email=email,

            phone=phone,

            password=password
        )

        # Initialize database session.

        with SessionLocal() as db:

            user_repository = UserRepository(db)

            department_repository = (
                DepartmentRepository(db)
            )

            # Initialize authentication service.

            service = AuthService(

                user_repository,

                department_repository
            )

            # Create administrator account.

            admin = service.create_admin(data)

            # Display safe account information.

            print("\n========================================")

            print(" Administrator created successfully!")

            print("========================================")

            print(f"User ID: {admin.id}")

            print(f"Name: {admin.name}")

            print(f"Email: {admin.email}")

            print(f"Phone: {admin.phone}")

            print(f"Role: {admin.role}")

            print(f"Active: {admin.is_active}")

            print("========================================\n")

        return 0

    except ValidationError as error:

        print("\nValidation failed:\n")

        for item in error.errors():

            field = ".".join(
                str(part) for part in item["loc"]
            )

            print(
                f"{field}: {item['msg']}"
            )

        return 1

    except CivicAIException as error:

        print(f"\nError: {error.message}")

        return 1

    except SQLAlchemyError:

        print(
            "\nDatabase error. "
            "Check the database configuration "
            "and migration status."
        )

        return 1

    except (KeyboardInterrupt, EOFError):

        print("\nAdministrator creation cancelled.")

        return 1


# ==========================================
# SCRIPT ENTRY POINT
# ==========================================


if __name__ == "__main__":

    raise SystemExit(main())