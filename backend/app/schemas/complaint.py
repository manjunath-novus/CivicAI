"""Pydantic schemas for CivicAI complaint management."""

from datetime import datetime, timezone

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator
)

from ..models.complaint import (
    ComplaintCategory,
    ComplaintPriority,
    ComplaintStatus
)


# ==========================================
# CITIZEN COMPLAINT CREATION SCHEMA
# ==========================================


class ComplaintCreate(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    title: str = Field(

        min_length=5,

        max_length=200
    )

    description: str = Field(

        min_length=20,

        max_length=5000
    )

    category: ComplaintCategory

    address: str = Field(

        min_length=5,

        max_length=500
    )

    latitude: float | None = Field(

        default=None,

        ge=-90,

        le=90,

        allow_inf_nan=False
    )

    longitude: float | None = Field(

        default=None,

        ge=-180,

        le=180,

        allow_inf_nan=False
    )

    # Remove leading and trailing whitespace.

    @field_validator(

        "title",
        "description",
        "address",

        mode="before"
    )
    @classmethod
    def normalize_text(cls, value):

        if isinstance(value, str):

            return value.strip()

        return value

    # Coordinates must be supplied together.

    @model_validator(mode="after")
    def validate_coordinates(self):

        if (
            (self.latitude is None)
            !=
            (self.longitude is None)
        ):

            raise ValueError(

                "Latitude and longitude must "
                "be provided together."
            )

        return self


# ==========================================
# COMPLAINT SUMMARY SCHEMA
# ==========================================


class ComplaintSummary(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    id: int

    reference_id: str

    title: str

    category: ComplaintCategory

    priority: ComplaintPriority

    status: ComplaintStatus

    citizen_id: int

    department_id: int

    officer_id: int | None

    created_at: datetime

    updated_at: datetime

    # Normalize timestamps to UTC.

    @field_validator(
        "created_at",
        "updated_at"
    )
    @classmethod
    def normalize_timestamp(cls, value: datetime):

        if value.tzinfo is None:

            return value.replace(
                tzinfo=timezone.utc
            )

        return value.astimezone(
            timezone.utc
        )


# ==========================================
# COMPLETE COMPLAINT RESPONSE SCHEMA
# ==========================================


class ComplaintResponse(ComplaintSummary):

    description: str

    address: str

    latitude: float | None

    longitude: float | None

    resolved_at: datetime | None

    @field_validator("resolved_at")
    @classmethod
    def normalize_resolution_timestamp(
        cls,
        value: datetime | None
    ):

        if value is None:

            return None

        if value.tzinfo is None:

            return value.replace(
                tzinfo=timezone.utc
            )

        return value.astimezone(
            timezone.utc
        )


# ==========================================
# ADMINISTRATOR OFFICER ASSIGNMENT SCHEMA
# ==========================================


class ComplaintAssign(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    officer_id: int = Field(
        gt=0
    )

    remarks: str | None = Field(

        default=None,

        min_length=3,

        max_length=1000
    )

    @field_validator(
        "remarks",
        mode="before"
    )
    @classmethod
    def normalize_remarks(cls, value):

        if isinstance(value, str):

            return value.strip()

        return value


# ==========================================
# COMPLAINT STATUS UPDATE SCHEMA
# ==========================================


class ComplaintStatusUpdate(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    status: ComplaintStatus

    remarks: str = Field(

        min_length=3,

        max_length=1000
    )

    @field_validator(
        "remarks",
        mode="before"
    )
    @classmethod
    def normalize_remarks(cls, value):

        if isinstance(value, str):

            return value.strip()

        return value


# ==========================================
# COMPLAINT PRIORITY UPDATE SCHEMA
# ==========================================


class ComplaintPriorityUpdate(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    priority: ComplaintPriority


# ==========================================
# COMPLAINT STATUS HISTORY RESPONSE
# ==========================================


class ComplaintHistoryResponse(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    id: int

    complaint_id: int

    changed_by_id: int

    previous_status: ComplaintStatus | None

    new_status: ComplaintStatus

    remarks: str | None

    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def normalize_timestamp(cls, value: datetime):

        if value.tzinfo is None:

            return value.replace(
                tzinfo=timezone.utc
            )

        return value.astimezone(
            timezone.utc
        )


# ==========================================
# PAGINATED COMPLAINT RESPONSE
# ==========================================


class ComplaintListResponse(BaseModel):

    items: list[ComplaintSummary]

    total: int = Field(
        ge=0
    )

    skip: int = Field(
        ge=0
    )

    limit: int = Field(

        ge=1,

        le=100
    )


# ==========================================
# COMPLAINT SEARCH AND FILTER SCHEMA
# ==========================================


class ComplaintFilter(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    category: ComplaintCategory | None = None

    priority: ComplaintPriority | None = None

    status: ComplaintStatus | None = None

    department_id: int | None = Field(

        default=None,

        gt=0
    )

    officer_id: int | None = Field(

        default=None,

        gt=0
    )

    search: str | None = Field(

        default=None,

        min_length=2,

        max_length=200
    )

    skip: int = Field(

        default=0,

        ge=0
    )

    limit: int = Field(

        default=20,

        ge=1,

        le=100
    )

    @field_validator(
        "search",
        mode="before"
    )
    @classmethod
    def normalize_search(cls, value):

        if isinstance(value, str):

            return value.strip()

        return value