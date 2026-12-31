"""Ticket store in SQLite, through SQLAlchemy (Sprint 2).

Data lives in one file and survives a server restart. One lock makes every status
change atomic, so of two simultaneous changes of the same status one wins and the
other sees the new status. The lock works inside one process, so the server still
has to run without `--workers`.
"""

import os
import threading
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, DateTime, String, Text, create_engine, delete, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from sqlalchemy.pool import StaticPool

from app.schemas import Status, Ticket

DEFAULT_URL = "sqlite:///naosu.db"
MEMORY_URL = "sqlite://"


class TicketNotFoundError(Exception):
    """There is no ticket with this id."""


def utc_now() -> datetime:
    """Current time in UTC, to the second (serialised as 2026-12-05T10:15:00Z)."""
    return datetime.now(UTC).replace(microsecond=0)


class Base(DeclarativeBase):
    pass


class TicketRow(Base):
    """One ticket. The suggestion and the human decision are kept as JSON."""

    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text)
    location: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(20), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime)
    suggestion: Mapped[dict[str, Any] | None] = mapped_column(JSON(none_as_null=True))
    classification: Mapped[dict[str, Any] | None] = mapped_column(
        JSON(none_as_null=True)
    )


def to_ticket(row: TicketRow) -> Ticket:
    return Ticket(
        id=row.id,
        title=row.title,
        description=row.description,
        location=row.location,
        status=row.status,
        # SQLite does not keep the time zone; the store always saves UTC.
        created_at=row.created_at.replace(tzinfo=UTC),
        suggestion=row.suggestion,
        classification=row.classification,
    )


class TicketStore:
    def __init__(self, url: str = MEMORY_URL) -> None:
        self._lock = threading.Lock()
        options: dict[str, Any] = {"connect_args": {"check_same_thread": False}}
        if url == MEMORY_URL:
            # A database in memory exists only inside its connection: keep one.
            options["poolclass"] = StaticPool
        self._engine = create_engine(url, **options)
        Base.metadata.create_all(self._engine)

    def add(self, title: str, description: str, location: str) -> Ticket:
        with self._lock, Session(self._engine) as session:
            row = TicketRow(
                title=title,
                description=description,
                location=location,
                status=Status.NEW.value,
                created_at=utc_now().replace(tzinfo=None),
            )
            session.add(row)
            session.commit()
            return to_ticket(row)

    def list(self, status: Status | None = None) -> list[Ticket]:
        query = select(TicketRow).order_by(
            TicketRow.created_at.desc(), TicketRow.id.desc()
        )
        if status is not None:
            query = query.where(TicketRow.status == status.value)
        with self._lock, Session(self._engine) as session:
            return [to_ticket(row) for row in session.scalars(query)]

    def get(self, ticket_id: int) -> Ticket:
        with self._lock, Session(self._engine) as session:
            return to_ticket(self._find(session, ticket_id))

    def update(self, ticket_id: int, change: Callable[[Ticket], Ticket]) -> Ticket:
        """Read, check and save a ticket under one lock.

        `change` gets a copy of the ticket and returns the new version; it may raise
        an exception to stop the change (then nothing is saved).
        """
        with self._lock, Session(self._engine) as session:
            row = self._find(session, ticket_id)
            data = change(to_ticket(row)).model_dump(mode="json")
            row.status = data["status"]
            row.suggestion = data["suggestion"]
            row.classification = data["classification"]
            session.commit()
            return to_ticket(row)

    def clear(self) -> None:
        """Remove all tickets and start numbering from 1 (used by tests)."""
        with self._lock, Session(self._engine) as session:
            session.execute(delete(TicketRow))
            session.commit()

    def close(self) -> None:
        """Close the connections to the database file."""
        self._engine.dispose()

    @staticmethod
    def _find(session: Session, ticket_id: int) -> TicketRow:
        # SQLite keeps integers in 64 bits; a bigger id cannot exist.
        row = session.get(TicketRow, ticket_id) if abs(ticket_id) < 2**63 else None
        if row is None:
            raise TicketNotFoundError(ticket_id)
        return row


store = TicketStore(os.environ.get("NAOSU_DB_URL", DEFAULT_URL))
