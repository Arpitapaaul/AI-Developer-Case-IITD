
from backend.app.services.chatbot.numeric_guard import (
    validate_numeric_faithfulness
)


def test_supported_number():
    answer = "The bond amount is 10 lakh."
    sources = ["The official bond amount is 10 lakh."]

    is_valid, unsupported = validate_numeric_faithfulness(
        answer, sources
    )

    assert is_valid is True
    assert unsupported == []


def test_unsupported_number():
    answer = "The bond amount is 12 lakh."
    sources = ["The official bond amount is 10 lakh."]

    is_valid, unsupported = validate_numeric_faithfulness(
        answer, sources
    )

    assert is_valid is False
    assert "12 lakh" in unsupported
