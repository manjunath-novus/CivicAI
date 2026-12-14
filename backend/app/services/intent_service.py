"""Rule-based intent and complaint category recognition."""

import re

from ..models import (
    ComplaintCategory,
    ConversationIntent
)


class IntentService:

    CATEGORY_KEYWORDS = {

        ComplaintCategory.POTHOLE: (
            "pothole",
            "damaged road",
            "broken road",
            "road damage"
        ),

        ComplaintCategory.GARBAGE: (
            "garbage",
            "trash",
            "rubbish",
            "waste",
            "dumping"
        ),

        ComplaintCategory.STREETLIGHT: (
            "streetlight",
            "street light",
            "street lamp"
        ),

        ComplaintCategory.WATER_SUPPLY: (
            "water supply",
            "no water",
            "water leakage",
            "water shortage",
            "water pipe"
        ),

        ComplaintCategory.DRAINAGE: (
            "drainage",
            "blocked drain",
            "sewage",
            "waterlogging",
            "overflowing drain"
        ),

        ComplaintCategory.SANITATION: (
            "sanitation",
            "public toilet",
            "unhygienic"
        ),

        ComplaintCategory.PUBLIC_PROPERTY: (
            "public property",
            "broken bench",
            "damaged park",
            "public park"
        ),

        ComplaintCategory.OTHER: (
            "other",
            "other issue"
        )
    }

    REFERENCE_PATTERN = re.compile(
        r"\bCIV-\d{4}-[A-F0-9]{12}\b",
        re.IGNORECASE
    )

    @staticmethod
    def normalize(message: str) -> str:

        return " ".join(
            message.lower().strip().split()
        )

    def extract_reference(
        self,
        message: str
    ) -> str | None:

        match = self.REFERENCE_PATTERN.search(
            message
        )

        if match:
            return match.group().upper()

        return None

    def detect_category(
        self,
        message: str
    ) -> ComplaintCategory | None:

        normalized = self.normalize(message)

        enum_value = normalized.replace(" ", "_")

        try:
            return ComplaintCategory(enum_value)

        except ValueError:
            pass

        scores = {}

        for category, keywords in (
            self.CATEGORY_KEYWORDS.items()
        ):

            score = sum(
                1
                for keyword in keywords
                if re.search(
                    rf"\b{re.escape(keyword)}\b",
                    normalized
                )
            )

            if score > 0:
                scores[category] = score

        if not scores:
            return None

        highest_score = max(scores.values())

        winners = [
            category
            for category, score in scores.items()
            if score == highest_score
        ]

        # Ambiguous categories require clarification.

        if len(winners) != 1:
            return None

        return winners[0]

    def detect_intent(
        self,
        message: str
    ) -> ConversationIntent:

        normalized = self.normalize(message)

        if self.extract_reference(message):

            return ConversationIntent.TRACK_COMPLAINT

        if re.search(
            r"\b(track|status|tracking)\b",
            normalized
        ):

            return ConversationIntent.TRACK_COMPLAINT

        if re.search(
            r"\b(report|register|submit|complaint)\b",
            normalized
        ):

            return (
                ConversationIntent.REGISTER_COMPLAINT
            )

        if self.detect_category(message):

            return (
                ConversationIntent.REGISTER_COMPLAINT
            )

        if re.search(
            r"\b(help|hello|hi|hey|menu)\b",
            normalized
        ):

            return ConversationIntent.HELP

        return ConversationIntent.UNKNOWN

    def is_confirmation(
        self,
        message: str
    ) -> bool:

        normalized = self.normalize(
            message
        ).rstrip(".!?")

        return normalized in {
            "yes",
            "confirm",
            "submit",
            "yes please",
            "confirm complaint",
            "submit complaint"
        }

    def is_cancellation(
        self,
        message: str
    ) -> bool:

        normalized = self.normalize(
            message
        ).rstrip(".!?")

        return normalized in {
            "cancel",
            "stop",
            "abort",
            "cancel complaint"
        }

    def is_denial(
        self,
        message: str
    ) -> bool:

        normalized = self.normalize(
            message
        ).rstrip(".!?")

        return normalized in {
            "no",
            "not now",
            "do not submit"
        }