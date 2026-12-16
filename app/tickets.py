"""Ticket endpoints of API version 1 (contract: docs/api.md)."""

from fastapi import APIRouter, HTTPException

from app.schemas import Status, Ticket, TicketCreate
from app.store import TicketNotFoundError, store

NOT_FOUND = "Nie ma takiego zgłoszenia."

router = APIRouter(prefix="/tickets", tags=["tickets"])


def not_found() -> HTTPException:
    return HTTPException(status_code=404, detail=NOT_FOUND)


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
