from datetime import datetime

from pydantic import BaseModel


class HealthResponse(BaseModel):

    success: bool

    status: str

    application: str

    version: str

    environment: str

    timestamp: datetime


class ApplicationInfoResponse(BaseModel):

    name: str

    version: str

    description: str

    documentation: str