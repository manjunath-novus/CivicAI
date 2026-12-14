"""Stateful municipal grievance chatbot service."""

from contextlib import contextmanager

from ..ml.prediction import predict_category

from pydantic import ValidationError
from sqlalchemy.orm import Session

from ..core.exceptions import (
    ConflictException,
    ResourceNotFoundException
)

from ..core.complaint_permissions import (
    ComplaintPermissions
)

from ..models import (
    Conversation,
    ConversationIntent,
    ConversationState,
    MessageRole,
    User,
    UserRole
)

from ..repositories import (
    ComplaintRepository,
    DepartmentRepository,
    UserRepository
)

from ..repositories.conversation_repository import (
    ConversationRepository
)

from ..schemas.chatbot import (
    ChatMessageRequest,
    ChatResponse,
    CollectedComplaintData,
    ConversationResponse,
    ConversationHistoryResponse,
    ConversationMessageResponse
)

from ..schemas.complaint import ComplaintCreate

from .assignment_service import AssignmentService
from .complaint_service import ComplaintService
from .intent_service import IntentService


class TransactionScopedComplaintRepository(
    ComplaintRepository
):

    """
    Defer the complaint service's commit until
    the complete chatbot transaction succeeds.
    """

    def commit(self):

        self.db.flush()


class ChatbotService:

    GREETING = (
        "Hello! I am the CivicAI assistant. "
        "I can help you register a municipal "
        "complaint or track an existing complaint."
    )

    HELP_MESSAGE = (
        "You can report a pothole, garbage issue, "
        "streetlight problem, water supply issue, "
        "drainage problem or another municipal issue. "
        "You can also track a complaint using its "
        "CIV reference number."
    )

    FIELD_PROMPTS = {

        "category": (
            "Please select a complaint category: "
            "pothole, garbage, streetlight, "
            "water_supply, drainage, sanitation, "
            "public_property or other."
        ),

        "title": (
            "Please provide a short title "
            "for your complaint."
        ),

        "description": (
            "Please describe the problem in detail "
            "(at least 20 characters)."
        ),

        "address": (
            "Please provide the address or "
            "location of the problem."
        )
    }

    def __init__(self, db: Session):

        self.db = db

        self.conversations = ConversationRepository(
            db
        )

        self.intents = IntentService()

        self.complaints = ComplaintService(

            complaints=(
                TransactionScopedComplaintRepository(
                    db
                )
            ),

            users=UserRepository(db),

            assignment=AssignmentService(
                DepartmentRepository(db)
            )
        )

    @contextmanager
    def _transaction(self):

        try:

            yield

            self.conversations.commit()

        except Exception:

            self.conversations.rollback()

            raise

    def _require_citizen(self, actor: User):

        ComplaintPermissions.require_role(
            actor,
            UserRole.CITIZEN
        )

    def _get_conversation(
        self,
        session_id: str,
        actor: User
    ) -> Conversation:

        self._require_citizen(actor)

        conversation = (
            self.conversations.get_by_session_id(
                session_id=session_id,
                citizen_id=actor.id
            )
        )

        if conversation is None:

            raise ResourceNotFoundException(
                "Conversation not found."
            )

        return conversation

    def start_conversation(
        self,
        actor: User
    ) -> ConversationResponse:

        self._require_citizen(actor)

        with self._transaction():

            conversation = (
                self.conversations.create(
                    citizen_id=actor.id
                )
            )

            self.conversations.add_message(
                conversation_id=conversation.id,
                role=MessageRole.ASSISTANT.value,
                content=self.GREETING
            )

        return ConversationResponse.model_validate(
            conversation
        )

    def get_conversation(
        self,
        session_id: str,
        actor: User
    ) -> ConversationResponse:

        conversation = self._get_conversation(
            session_id,
            actor
        )

        return ConversationResponse.model_validate(
            conversation
        )

    def get_history(
        self,
        session_id: str,
        actor: User
    ) -> ConversationHistoryResponse:

        conversation = self._get_conversation(
            session_id,
            actor
        )

        messages = self.conversations.get_messages(
            conversation.id
        )

        return ConversationHistoryResponse(

            session_id=conversation.session_id,

            messages=[
                ConversationMessageResponse.model_validate(
                    message
                )
                for message in messages
            ]
        )

    def _build_response(
        self,
        conversation: Conversation,
        reply: str,
        reference_id: str | None = None
    ) -> ChatResponse:

        data = CollectedComplaintData.model_validate(
            conversation.collected_data
        )

        missing_fields = []

        if (
            conversation.intent
            == ConversationIntent.REGISTER_COMPLAINT.value
            and conversation.state
            == ConversationState.COLLECTING.value
        ):

            missing_fields = data.missing_fields()

        return ChatResponse(

            session_id=conversation.session_id,

            reply=reply,

            intent=conversation.intent,

            state=conversation.state,

            collected_data=data,

            missing_fields=missing_fields,

            complaint_id=conversation.complaint_id,

            reference_id=reference_id,

            requires_confirmation=(
                conversation.state
                == ConversationState.CONFIRMING.value
            )
        )

    def _confirmation_summary(
        self,
        data: CollectedComplaintData
    ) -> str:

        return (
            "Please review your complaint:\n"
            f"Category: {data.category.value}\n"
            f"Title: {data.title}\n"
            f"Description: {data.description}\n"
            f"Address: {data.address}\n\n"
            "Reply 'yes' to submit or "
            "'no' to cancel."
        )

    def _next_question(
        self,
        conversation: Conversation,
        data: CollectedComplaintData
    ) -> str:

        conversation.collected_data = (
            data.model_dump(mode="json")
        )

        if data.is_complete():

            conversation.state = (
                ConversationState.CONFIRMING.value
            )

            return self._confirmation_summary(data)

        conversation.state = (
            ConversationState.COLLECTING.value
        )

        next_field = data.missing_fields()[0]

        return self.FIELD_PROMPTS[next_field]

    def _start_registration(self, conversation: Conversation, message: str) -> str:
        conversation.intent = ConversationIntent.REGISTER_COMPLAINT.value
        prediction = predict_category(message)
        category = prediction.category if prediction.source == "rule" else None
        data = CollectedComplaintData(category=category)
        prompt = self._next_question(conversation, data)
        if prediction.source == "ml" and prediction.category is not None:
            return f"The ML classifier suggests {prediction.category.value}. Please enter that category if correct, or choose another. ".replace(chr(10), chr(32)) + prompt
        return prompt

    def _collect_information(
        self,
        conversation: Conversation,
        message: str
    ) -> str:

        data = CollectedComplaintData.model_validate(
            conversation.collected_data
        )

        missing_fields = data.missing_fields()

        if not missing_fields:

            return self._next_question(
                conversation,
                data
            )

        field = missing_fields[0]

        values = data.model_dump(mode="json")

        if field == "category":

            category = self.intents.detect_category(
                message
            )

            if category is None:

                return self.FIELD_PROMPTS["category"]

            values["category"] = category.value

        else:

            values[field] = message

        try:

            updated_data = (
                CollectedComplaintData.model_validate(
                    values
                )
            )

        except ValidationError:

            return (
                "That information is not valid. "
                + self.FIELD_PROMPTS[field]
            )

        return self._next_question(
            conversation,
            updated_data
        )

    def _track_complaint(
        self,
        conversation: Conversation,
        message: str,
        actor: User
    ) -> tuple[str, str | None]:

        conversation.intent = (
            ConversationIntent.TRACK_COMPLAINT.value
        )

        reference = self.intents.extract_reference(
            message
        )

        if reference is None:

            conversation.state = (
                ConversationState.COLLECTING.value
            )

            return (
                "Please provide your complaint's "
                "CIV reference number.",
                None
            )

        try:

            complaint = self.complaints.get_by_reference(
                reference_id=reference,
                actor=actor
            )

        except ResourceNotFoundException:

            conversation.state = (
                ConversationState.COLLECTING.value
            )

            return (
                "Complaint not found. Please check "
                "your reference number and try again.",
                None
            )

        conversation.state = (
            ConversationState.COMPLETED.value
        )

        conversation.complaint_id = complaint.id

        reply = (
            f"Complaint: {complaint.title}\n"
            f"Reference: {complaint.reference_id}\n"
            f"Status: {complaint.status}\n"
            f"Priority: {complaint.priority}"
        )

        return reply, complaint.reference_id

    def _submit_complaint(
        self,
        conversation: Conversation,
        actor: User
    ) -> tuple[str, str]:

        collected = (
            CollectedComplaintData.model_validate(
                conversation.collected_data
            )
        )

        if not collected.is_complete():

            raise ConflictException(
                "Complaint information is incomplete."
            )

        claimed = (
            self.conversations.claim_confirmation(
                conversation.id
            )
        )

        if not claimed:

            raise ConflictException(
                "Conversation has already been "
                "processed or is no longer confirming."
            )

        complaint_data = ComplaintCreate(
            category=collected.category,
            title=collected.title,
            description=collected.description,
            address=collected.address
        )

        complaint = self.complaints.create_complaint(
            data=complaint_data,
            actor=actor
        )

        conversation.complaint_id = complaint.id

        conversation.state = (
            ConversationState.COMPLETED.value
        )

        reply = (
            "Your complaint has been registered "
            "successfully.\n"
            f"Reference: {complaint.reference_id}\n"
            f"Status: {complaint.status}"
        )

        return reply, complaint.reference_id

    def send_message(
        self,
        session_id: str,
        data: ChatMessageRequest,
        actor: User
    ) -> ChatResponse:

        with self._transaction():

            conversation = self._get_conversation(
                session_id,
                actor
            )

            if conversation.state in {

                ConversationState.COMPLETED.value,

                ConversationState.CANCELLED.value

            }:

                raise ConflictException(
                    "This conversation has ended. "
                    "Please start a new conversation."
                )

            message = data.message

            reference_id = None

            self.conversations.add_message(

                conversation_id=conversation.id,

                role=MessageRole.USER.value,

                content=message
            )

            # Global cancellation command.

            if self.intents.is_cancellation(message):

                conversation.state = (
                    ConversationState.CANCELLED.value
                )

                reply = (
                    "Conversation cancelled. "
                    "No new complaint was submitted."
                )

            # Awaiting explicit confirmation.

            elif (
                conversation.state
                == ConversationState.CONFIRMING.value
            ):

                if self.intents.is_confirmation(message):

                    reply, reference_id = (
                        self._submit_complaint(
                            conversation,
                            actor
                        )
                    )

                elif self.intents.is_denial(message):

                    conversation.state = (
                        ConversationState.CANCELLED.value
                    )

                    reply = (
                        "Complaint submission cancelled."
                    )

                else:

                    reply = (
                        "Please reply 'yes' to submit "
                        "or 'no' to cancel."
                    )

            # Collecting complaint information.

            elif (
                conversation.state
                == ConversationState.COLLECTING.value
            ):

                if (
                    conversation.intent
                    == ConversationIntent.TRACK_COMPLAINT.value
                ):

                    reply, reference_id = (
                        self._track_complaint(
                            conversation,
                            message,
                            actor
                        )
                    )

                else:

                    reply = self._collect_information(
                        conversation,
                        message
                    )

            # Detect initial user intent.

            else:

                intent = self.intents.detect_intent(
                    message
                )

                if (
                    intent
                    == ConversationIntent.REGISTER_COMPLAINT
                ):

                    reply = self._start_registration(
                        conversation,
                        message
                    )

                elif (
                    intent
                    == ConversationIntent.TRACK_COMPLAINT
                ):

                    reply, reference_id = (
                        self._track_complaint(
                            conversation,
                            message,
                            actor
                        )
                    )

                elif (
                    intent == ConversationIntent.HELP
                ):

                    conversation.intent = intent.value

                    reply = self.HELP_MESSAGE

                else:

                    reply = (
                        "I could not identify your request. "
                        + self.HELP_MESSAGE
                    )

            self.conversations.add_message(

                conversation_id=conversation.id,

                role=MessageRole.ASSISTANT.value,

                content=reply
            )

            self.db.flush()

            response = self._build_response(
                conversation,
                reply,
                reference_id
            )

        return response