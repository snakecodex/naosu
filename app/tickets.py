"""Ticket endpoints of API version 1 (contract: docs/api.md)."""

from collections.abc import Callable

from fastapi import APIRouter, HTTPException

from app import mock_llm
from app.schemas import Status, Ticket, TicketCreate
from app.store import TicketNotFoundError, store

NOT_FOUND = "Nie ma takiego zgłoszenia."
ALREADY_DECIDED = "Decyzja w tym zgłoszeniu już zapadła."

router = APIRouter(prefix="/tickets", tags=["tickets"])


def not_found() -> HTTPException:
    return HTTPException(status_code=404, detail=NOT_FOUND)


def conflict(message: str) -> HTTPException:
    return HTTPException(status_code=409, detail=message)


def change_ticket(ticket_id: int, change: Callable[[Ticket], Ticket]) -> Ticket:
    """Status change under the store lock; 404 when the ticket does not exist."""
    try:
        return store.update(ticket_id, change)
    except TicketNotFoundError:
        raise not_found() from None


@router.post("", status_code=201)
def create_ticket(body: TicketCreate) -> Ticket:
    """1. Accept a ticket; it starts with status `new`."""
    return store.add(body.title, body.description, body.location)


@router.get("")
def list_tickets(status: Status | None = None) -> list[Ticket]:
    """2. List tickets, newest first; optional filter by status."""
    return store.list(status)


@router.get("/{ticket_id}")
def get_ticket(ticket_id: int) -> Ticket:
    """3. One ticket."""
    try:
        return store.get(ticket_id)
    except TicketNotFoundError:
        raise not_found() from None


@router.post("/{ticket_id}/suggest")
def request_suggestion(ticket_id: int) -> Ticket:
    """4. AI suggestion: new -> suggested; suggested stays the same; classified: 409."""

    def change(ticket: Ticket) -> Ticket:
        if ticket.status == Status.CLASSIFIED:
            raise conflict(ALREADY_DECIDED)
        if ticket.status == Status.NEW:
            # The mock answers at once. A real model (Sprint 2) must not run
            # while the store lock is held.
            ticket.suggestion = mock_llm.suggest(ticket.title, ticket.description)
            ticket.status = Status.SUGGESTED
        return ticket

    return change_ticket(ticket_id, change)
