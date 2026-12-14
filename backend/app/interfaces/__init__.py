"""CivicAI repository interfaces."""

from .repository_interface import (
    IUserRepository,
    IDepartmentRepository
)

from .complaint_interface import IComplaintRepository


__all__ = [

    "IUserRepository",

    "IDepartmentRepository",

    "IComplaintRepository"
]