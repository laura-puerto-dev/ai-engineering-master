import pytest
from tools import find_educational_resource


@pytest.mark.parametrize(
    ("subject", "topic", "expected_count"),
    [
        ("mathematics", "fractions", 2),
        ("mathematics", "equivalent fractions", 1),
        ("physics and chemistry", "density", 1),
        (" MATHEMATICS ", " FRACTIONS ", 2),
        ("mathematics", "logarithms", 0),
    ],
)
def test_find_educational_resource(
    subject: str,
    topic: str,
    expected_count: int,
) -> None:
    result = find_educational_resource.invoke({"subject": subject, "topic": topic})

    assert len(result) == expected_count


@pytest.mark.parametrize(
    ("subject", "topic", "expected_error"),
    [
        ("history", "fractions", "Unsupported subject"),
        ("mathematics", "", "Topic cannot be empty"),
        ("mathematics", "   ", "Topic cannot be empty"),
    ],
)
def test_find_educational_resource_invalid_arguments(
    subject: str,
    topic: str,
    expected_error: str,
) -> None:
    with pytest.raises(ValueError, match=expected_error):
        find_educational_resource.invoke({"subject": subject, "topic": topic})


def test_find_educational_resource_returns_expected_content() -> None:
    result = find_educational_resource.invoke(
        {"subject": "mathematics", "topic": "equivalent fractions"}
    )

    assert len(result) == 1

    resource = result[0]

    assert resource["title"] == "Fracciones: Igualdades"
    assert resource["subject"] == "mathematics"
    assert "equivalent fractions" in resource["topics"]
    assert resource["provider"] == "PhET"
    assert resource["url"] == (
        "https://phet.colorado.edu/es/simulations/fractions-equality"
    )
