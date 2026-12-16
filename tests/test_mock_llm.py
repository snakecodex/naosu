import pytest

from app.mock_llm import normalise, suggest
from app.schemas import Category, Priority


def test_contract_example_is_plumbing_with_medium_priority():
    suggestion = suggest("Cieknie kran", "W łazience kapie woda z kranu.")

    assert suggestion.category == Category.PLUMBING
    assert suggestion.priority == Priority.MEDIUM
    assert suggestion.suggested_action is None
    assert suggestion.instruction_id is None


@pytest.mark.parametrize(
    ("title", "description", "category", "priority"),
    [
        ("Brak prądu", "W pokoju nie działa żadne gniazdko.", "electrical", "high"),
        (
            "Zimno w pokoju",
            "Kaloryfer jest zimny od rana.",
            "heating_cooling",
            "medium",
        ),
        (
            "Nie działa Wi-Fi",
            "Internet się rozłącza co chwilę.",
            "it_network",
            "medium",
        ),
        ("Skrzypi łóżko", "Drobna sprawa, przy okazji.", "furniture", "low"),
        ("Lodówka nie chłodzi", "Minibar jest ciepły.", "appliances", "medium"),
        ("Iskrzy kontakt", "Przy włączaniu lampy coś iskrzy.", "electrical", "high"),
        ("Dziwny zapach", "Coś tu jest nie tak.", "other", "medium"),
    ],
)
def test_keyword_rules(title, description, category, priority):
    suggestion = suggest(title, description)

    assert (suggestion.category, suggestion.priority) == (category, priority)


def test_normalise_removes_polish_letters():
    assert normalise("Łóżko ŻÓŁTE źle") == "lozko zolte zle"


def test_keyword_must_start_a_word():
    # "dowód" contains "wod" inside the word: it is not about water.
    assert suggest("Zgubiony dowód", "Gość zostawił dowód.").category == "other"
