from abc import ABC, abstractmethod

from ..models.user import User
from ..models.department import Department


# ==========================================
# USER REPOSITORY INTERFACE
# ==========================================


class IUserRepository(ABC):

    """Abstract contract for user database operations."""

    @abstractmethod
    def get_by_id(
        self,
        user_id: int
    ) -> User | None:

        """Retrieve a user using their unique ID."""

        pass

    @abstractmethod
    def get_by_email(
        self,
        email: str
    ) -> User | None:

        """Retrieve a user using their email address."""

        pass

    @abstractmethod
    def get_by_phone(
        self,
        phone: str
    ) -> User | None:

        """Retrieve a user using their mobile number."""

        pass

    @abstractmethod
    def create(
        self,
        user: User
    ) -> User:

        """Create and persist a new user."""

        pass

    @abstractmethod
    def get_all(
        self,
        skip: int = 0,
        limit: int = 100
    ) -> list[User]:

        """Retrieve users with pagination."""

        pass


# ==========================================
# DEPARTMENT REPOSITORY INTERFACE
# ==========================================


class IDepartmentRepository(ABC):

    """Abstract contract for department database operations."""

    @abstractmethod
    def get_by_id(
        self,
        department_id: int
    ) -> Department | None:

        """Retrieve a department using its unique ID."""

        pass

    @abstractmethod
    def get_by_name(
        self,
        name: str
    ) -> Department | None:

        """Retrieve a department using its name."""

        pass

    @abstractmethod
    def create(
        self,
        department: Department
    ) -> Department:

        """Create and persist a new department."""

        pass

    @abstractmethod
    def get_all(
        self,
        active_only: bool = True
    ) -> list[Department]:

        """Retrieve departments with optional active filtering."""

        pass