from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator
)


class DepartmentCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    name: str = Field(
        min_length=3,
        max_length=150
    )

    description: str = Field(
        min_length=5,
        max_length=1000
    )

    @field_validator(
        "name",
        "description",
        mode="before"
    )
    @classmethod
    def normalize_text(cls, value):

        if isinstance(value, str):
            return value.strip()

        return value


class DepartmentResponse(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    id: int

    name: str

    description: str

    is_active: bool