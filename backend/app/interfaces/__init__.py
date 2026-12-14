"""CivicAI abstract interface contracts."""

from .repository_interface import (
    IUserRepository,
    IDepartmentRepository
)


__all__ = [
    "IUserRepository",
    "IDepartmentRepository"
]