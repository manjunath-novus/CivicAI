"""CivicAI SQLAlchemy database models."""

from .department import Department

from .user import (
    User,
    UserRole
)

from .complaint import (
    Complaint,
    ComplaintCategory,
    ComplaintPriority,
    ComplaintStatus
)

from backend.app.models.attachment import (
    ComplaintAttachment,
)

from .conversation import (
    Conversation,
    ConversationMessage,
    ConversationIntent,
    ConversationState,
    MessageRole
)

from .status_history import ComplaintStatusHistory
from backend.app.models.notification import Notification

__all__ = [

    "Department",

    "User",

    "UserRole",

    "Complaint",

    "ComplaintCategory",

    "ComplaintPriority",

    "ComplaintStatus",

    "ComplaintStatusHistory"
]