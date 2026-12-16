from datetime import UTC, datetime

import pytest
from pydantic import TypeAdapter, ValidationError

from app.schemas import (
    ApproveDecision,
    CorrectDecision,
    DecisionRequest,
    Ticket,
    TicketCreate,
)

decision_adapter = TypeAdapter(DecisionRequest)


def test_ticket_create_accepts_contract_example_and_trims_whitespace():
    ticket = TicketCreate(
        title="  Cieknie kran ",
        description="W łazience kapie woda z kranu.",
        location="Pokój 204",
    )

    assert ticket.title == "Cieknie kran"


def test_ticket_create_rejects_title_of_only_spaces():
    with pytest.raises(ValidationError) as error:
        TicketCreate(title="   ", description="Opis", location="Pokój 204")

    assert error.value.errors()[0]["loc"] == ("title",)


def test_ticket_create_rejects_title_longer_than_120_characters():
    with pytest.raises(ValidationError):
        TicketCreate(title="x" * 121, description="Opis", location="Pokój 204")


def test_ticket_create_rejects_fields_outside_contract():
    with pytest.raises(ValidationError):
        TicketCreate(
            title="Cieknie kran",
            description="Opis",
            location="Pokój 204",
            priority="high",
        )


def test_classified_ticket_example_from_contract_is_valid():
    ticket = Ticket.model_validate(
        {
            "id": 1,
            "title": "Cieknie kran",
            "description": "W łazience kapie woda z kranu.",
            "location": "Pokój 204",
            "status": "classified",
            "created_at": "2026-12-05T10:15:00Z",
            "suggestion": {
                "category": "plumbing",
                "priority": "medium",
                "suggested_action": None,
                "instruction_id": None,
            },
            "classification": {
                "category": "plumbing",
                "priority": "high",
                "suggested_action": None,
                "instruction_id": None,
                "decision": "correct",
                "decided_at": "2026-12-05T10:20:00Z",
            },
        }
    )

    assert ticket.created_at == datetime(2026, 12, 5, 10, 15, tzinfo=UTC)
    assert ticket.model_dump(mode="json")["created_at"] == "2026-12-05T10:15:00Z"


def test_approve_decision_accepts_exact_body():
    decision = decision_adapter.validate_python({"decision": "approve"})

    assert isinstance(decision, ApproveDecision)


def test_approve_decision_rejects_extra_field():
    with pytest.raises(ValidationError):
        decision_adapter.validate_python({"decision": "approve", "priority": "high"})


def test_correct_decision_accepts_contract_example_and_null_extras():
    decision = decision_adapter.validate_python(
        {
            "decision": "correct",
            "category": "plumbing",
            "priority": "high",
            "suggested_action": None,
            "instruction_id": None,
        }
    )

    assert isinstance(decision, CorrectDecision)


def test_correct_decision_requires_priority():
    with pytest.raises(ValidationError):
        decision_adapter.validate_python(
            {"decision": "correct", "category": "plumbing"}
        )


def test_correct_decision_rejects_non_null_suggested_action():
    with pytest.raises(ValidationError):
        decision_adapter.validate_python(
            {
                "decision": "correct",
                "category": "plumbing",
                "priority": "high",
                "suggested_action": "Wymień uszczelkę.",
            }
        )


def test_unknown_decision_is_rejected():
    with pytest.raises(ValidationError):
        decision_adapter.validate_python({"decision": "maybe"})
