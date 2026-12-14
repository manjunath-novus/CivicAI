from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator
)

from ..models.user import UserRole


class UserCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    name: str = Field(
        min_length=2,
        max_length=100
    )

    email: EmailStr

    phone: str = Field(
        pattern=r"^[6-9][0-9]{9}$"
    )

    password: str = Field(
        min_length=12,
        max_length=128
    )

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, value):

        if isinstance(value, str):
            return value.strip()

        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):

        return value.lower()

    @field_validator("password")
    @classmethod
    def validate_password(cls, value):

        if not value.strip():

            raise ValueError(
                "Password cannot contain only spaces."
            )

        return value


class OfficerCreate(UserCreate):

    department_id: int = Field(gt=0)


class UserResponse(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    id: int

    name: str

    email: EmailStr

    phone: str

    role: UserRole

    is_active: bool

    department_id: int | None

    created_at: datetime