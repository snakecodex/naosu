"""Mock language model: proposes a category and a priority from keywords (Sprint 1).

In Sprint 2 the same function will ask a local model (Bielik via Ollama). The rules
are simple on purpose: the result is predictable, so tests and demos repeat.
"""

import re
import unicodedata

from app.schemas import Category, Priority, Suggestion

# Word beginnings without Polish letters (text is normalised first).
# fmt: off
CATEGORY_KEYWORDS: dict[Category, tuple[str, ...]] = {
    Category.ELECTRICAL: (
        "prad", "gniazd", "swiatl", "zarow", "lamp", "bezpiecznik", "iskrz",
        "kabel", "kabl", "wylacznik", "kontakt",
    ),
    Category.PLUMBING: (
        "kran", "wod", "ciekn", "kapie", "przeciek", "toalet", "sedes", "prysznic",
        "wann", "umywal", "rur", "odplyw", "zatkan", "kanaliz", "spluczk",
    ),
    Category.HEATING_COOLING: (
        "ogrzew", "kaloryfer", "grzejnik", "klimatyz", "zimno", "goraco",
        "temperatur", "wentylac", "nagrzew",
    ),
    Category.APPLIANCES: (
        "lodowk", "telewizor", "tv", "pralk", "czajnik", "suszark", "mikrofal",
        "zmywark", "sejf", "minibar", "ekspres", "pilot",
    ),
    Category.FURNITURE: (
        "lozk", "krzesl", "szaf", "stol", "biurk", "fotel", "materac", "drzwi",
        "zamek", "okn", "zaslon", "rolet", "szuflad", "lustr", "polk",
    ),
    Category.IT_NETWORK: (
        "wifi", "wi-fi", "internet", "siec", "router", "komputer", "drukark",
        "haslo", "telefon", "zasieg",
    ),
}
HIGH_PRIORITY = (
    "pozar", "dym", "iskrz", "porazen", "zalew", "zalan", "gaz", "brak pradu",
    "brak wody", "brak ogrzewania", "nie da sie zamknac", "nie mozna zamknac",
    "awaria", "pilne",
)
LOW_PRIORITY = (
    "drobn", "rysa", "zarysowan", "kosmetyczn", "skrzypi", "nie pilne", "niepilne",
    "kiedy bedzie czas", "przy okazji",
)
# fmt: on


def normalise(text: str) -> str:
    """Lower case without Polish letters: "Łóżko" -> "lozko"."""
    text = text.lower().replace("ł", "l")
    text = unicodedata.normalize("NFKD", text)
    return "".join(char for char in text if not unicodedata.combining(char))


def _hits(text: str, words: tuple[str, ...]) -> int:
    return sum(1 for word in words if re.search(r"\b" + re.escape(word), text))


def suggest(title: str, description: str) -> Suggestion:
    """Category with the most keyword hits (ties: order above) and a priority."""
    text = normalise(f"{title} {description}")
    scores = {
        category: _hits(text, words) for category, words in CATEGORY_KEYWORDS.items()
    }
    best = max(scores, key=lambda category: scores[category])
    category = best if scores[best] > 0 else Category.OTHER
    if _hits(text, HIGH_PRIORITY):
        priority = Priority.HIGH
    elif _hits(text, LOW_PRIORITY):
        priority = Priority.LOW
    else:
        priority = Priority.MEDIUM
    return Suggestion(category=category, priority=priority)
