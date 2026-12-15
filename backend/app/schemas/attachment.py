from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class AttachmentKind(StrEnum):
    COMPLAINT_EVIDENCE = "complaint_evidence"
    RESOLUTION_EVIDENCE = "resolution_evidence"


class AttachmentResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: str
    complaint_id: int
    uploaded_by: int
    kind: AttachmentKind
    content_type: str
    size_bytes: int
    width: int
    height: int
    created_at: datetime