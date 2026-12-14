"""Text preprocessing utilities for complaint classification."""

import re
import unicodedata


def normalize_text(text: str) -> str:

    if not isinstance(text, str):
        raise TypeError("Complaint text must be a string.")

    # Normalize Unicode characters.

    text = unicodedata.normalize("NFKC", text)

    # Perform case normalization.

    text = text.casefold()

    # Remove web links.

    text = re.sub(
        r"https?://\S+|www\.\S+",
        " ",
        text
    )

    # Normalize punctuation and special characters.
    # Unicode letters and numbers are preserved.

    text = "".join(
    char
    if unicodedata.category(char)[0] in {"L", "M", "N"}
    or char.isspace()
    else " "
    for char in text
)

    text = text.replace("_", " ")

    # Remove redundant whitespace.

    text = " ".join(text.split())

    return text


def tokenize_text(text: str) -> list[str]:

    normalized = normalize_text(text)

    return normalized.split()


def is_valid_text(text: str) -> bool:

    if not isinstance(text, str):
        return False

    normalized = normalize_text(text)

    return len(normalized) >= 3