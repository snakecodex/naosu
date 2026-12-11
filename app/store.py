"""In-memory ticket store (Sprint 1).

Data lives in the server process: it disappears after a restart, also after an
automatic reload, and numbering starts from 1 again. One lock makes every status
change atomic, so of two simultaneous changes of the same status one wins and the
other sees the new status.
"""

import threading
from collections.abc import Callable
from datetime import UTC, datetime

from app.schemas import Status, Ticket


class TicketNotFoundError(Exception):
    """There is no ticket with this id."""


def utc_now() -> datetime:
    """Current time in UTC, to the second (serialised as 2026-12-05T10:15:00Z)."""
    return datetime.now(UTC).replace(microsecond=0)


class TicketStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._tickets: dict[int, Ticket] = {}
        self._next_id = 1

    def add(self, title: str, description: str, location: str) -> Ticket:
        with self._lock:
            ticket = Ticket(
                id=self._next_id,
                title=title,
                description=description,
                location=location,
                status=Status.NEW,
                created_at=utc_now(),
            )
            self._tickets[ticket.id] = ticket
            self._next_id += 1
            return ticket.model_copy(deep=True)

    def list(self, status: Status | None = None) -> list[Ticket]:
        with self._lock:
            tickets = [
                ticket.model_copy(deep=True)
                for ticket in self._tickets.values()
                if status is None or ticket.status == status
            ]
        return sorted(tickets, key=lambda t: (t.created_at, t.id), reverse=True)

    def get(self, ticket_id: int) -> Ticket:
        with self._lock:
            ticket = self._tickets.get(ticket_id)
            if ticket is None:
                raise TicketNotFoundError(ticket_id)
            return ticket.model_copy(deep=True)

    def update(self, ticket_id: int, change: Callable[[Ticket], Ticket]) -> Ticket:
        """Read, check and save a ticket under one lock.

        `change` gets a copy of the ticket and returns the new version; it may raise
        an exception to stop the change (then nothing is saved).
        """
        with self._lock:
            ticket = self._tickets.get(ticket_id)
            if ticket is None:
                raise TicketNotFoundError(ticket_id)
            new_ticket = change(ticket.model_copy(deep=True))
            self._tickets[ticket_id] = new_ticket
            return new_ticket.model_copy(deep=True)

    def clear(self) -> None:
        """Remove all tickets and start numbering from 1 (used by tests)."""
        with self._lock:
            self._tickets.clear()
            self._next_id = 1


store = TicketStore()
