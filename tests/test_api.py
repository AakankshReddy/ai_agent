import pytest
from fastapi import HTTPException

from ai_agent.api.dependencies import get_agent
from ai_agent.main import complete, health
from ai_agent.schemas.word import CompleteRequest
from ai_agent.services.validation import matches, normalize_pattern


def test_health_returns_ok() -> None:
    assert health() == {"status": "ok"}


def test_normalize_pattern_uppercases_lowercase() -> None:
    assert normalize_pattern("a**le") == "A**LE"


@pytest.mark.parametrize("pattern", ["A1*", "A *", "A" * 21, "***", "APPLE"])
def test_invalid_patterns_are_rejected(pattern: str) -> None:
    with pytest.raises(ValueError):
        normalize_pattern(pattern)


def test_matches_checks_fixed_letters_and_length() -> None:
    assert matches("APPLE", "A**LE")
    assert matches("ANGLE", "A**LE")
    assert not matches("ADORE", "A**LE")
    assert not matches("APPLES", "A**LE")


def test_complete_returns_matching_mock_words() -> None:
    response = complete(CompleteRequest(pattern="a**le"), get_agent())

    assert response.pattern == "A**LE"
    assert [result.word for result in response.results] == ["APPLE", "AMPLE", "ANGLE"]


def test_complete_rejects_invalid_pattern_with_422() -> None:
    with pytest.raises(HTTPException) as error:
        complete(CompleteRequest(pattern="A1*"), get_agent())

    assert error.value.status_code == 422
