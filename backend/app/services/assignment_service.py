"""Deterministic municipal complaint assignment service."""

from collections.abc import Mapping
from types import MappingProxyType

from ..core.exceptions import CivicAIException

from ..interfaces.repository_interface import (
    IDepartmentRepository
)

from ..models.complaint import (
    ComplaintCategory,
    ComplaintPriority
)

from ..models.department import Department


# ==========================================
# CATEGORY-TO-DEPARTMENT MAPPING
# ==========================================


CATEGORY_DEPARTMENT_MAP: Mapping[
    ComplaintCategory,
    str
] = MappingProxyType({

    ComplaintCategory.POTHOLE:
        "Road Maintenance",

    ComplaintCategory.GARBAGE:
        "Solid Waste Management",

    ComplaintCategory.STREETLIGHT:
        "Electrical",

    ComplaintCategory.WATER_SUPPLY:
        "Water Supply",

    ComplaintCategory.DRAINAGE:
        "Drainage",

    ComplaintCategory.SANITATION:
        "Health and Sanitation",

    ComplaintCategory.PUBLIC_PROPERTY:
        "Public Works",

    ComplaintCategory.OTHER:
        "General Administration"
})


# ==========================================
# COMPLAINT ASSIGNMENT SERVICE
# ==========================================


class AssignmentService:

    """Resolve complaints to responsible departments."""

    def __init__(
        self,
        departments: IDepartmentRepository
    ):

        self.departments = departments

    # ------------------------------------------
    # RESOLVE DEPARTMENT NAME
    # ------------------------------------------

    def get_department_name(
        self,
        category: ComplaintCategory
    ) -> str:

        """Return the configured department name."""

        if not isinstance(
            category,
            ComplaintCategory
        ):

            raise CivicAIException(

                message="Invalid complaint category.",

                status_code=400,

                error_code="INVALID_COMPLAINT_CATEGORY"
            )

        department_name = (
            CATEGORY_DEPARTMENT_MAP.get(category)
        )

        if department_name is None:

            raise CivicAIException(

                message=(
                    "Department routing is not configured "
                    "for this complaint category."
                ),

                status_code=503,

                error_code="DEPARTMENT_ROUTING_UNAVAILABLE"
            )

        return department_name

    # ------------------------------------------
    # RESOLVE ACTIVE DEPARTMENT
    # ------------------------------------------

    def resolve_department(
        self,
        category: ComplaintCategory
    ) -> Department:

        """Retrieve the active department for a category."""

        department_name = self.get_department_name(
            category
        )

        department = self.departments.get_by_name(
            department_name
        )

        if department is None:

            raise CivicAIException(

                message=(
                    "The responsible municipal department "
                    "is currently unavailable."
                ),

                status_code=503,

                error_code="DEPARTMENT_UNAVAILABLE"
            )

        if not department.is_active:

            raise CivicAIException(

                message=(
                    "The responsible municipal department "
                    "is currently inactive."
                ),

                status_code=503,

                error_code="DEPARTMENT_INACTIVE"
            )

        return department

    # ------------------------------------------
    # RESOLVE DEPARTMENT ID
    # ------------------------------------------

    def resolve_department_id(
        self,
        category: ComplaintCategory
    ) -> int:

        """Return the dynamically resolved department ID."""

        department = self.resolve_department(
            category
        )

        return department.id

    # ------------------------------------------
    # DEFAULT COMPLAINT PRIORITY
    # ------------------------------------------

    def determine_initial_priority(
        self,
        category: ComplaintCategory
    ) -> ComplaintPriority:

        """Return the initial priority for a valid category."""

        # Validate that the category is supported.

        self.get_department_name(category)

        # Category alone is insufficient to assess severity.

        return ComplaintPriority.MEDIUM