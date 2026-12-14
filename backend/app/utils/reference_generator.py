"""Complaint reference number generation utilities."""

from datetime import datetime, timezone
from uuid import uuid4


def generate_complaint_reference() -> str:

    """Generate a public complaint tracking reference."""

    year = datetime.now(timezone.utc).year

    unique_part = uuid4().hex[:12].upper()

    return f"CIV-{year}-{unique_part}"