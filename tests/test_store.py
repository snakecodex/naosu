import threading

import pytest

from app.schemas import Status
from app.store import TicketNotFoundError, TicketStore


class StatusChangedError(Exception):
    pass


def test_update_is_atomic_one_of_two_simultaneous_changes_wins():
    store = TicketStore()
    store.add("Cieknie kran", "W łazience kapie woda z kranu.", "Pokój 204")
    start = threading.Barrier(2)
    results = []

    def change(ticket):
        if ticket.status != Status.NEW:
            raise StatusChangedError
        ticket.status = Status.SUGGESTED
        return ticket

    def worker():
        start.wait()
        try:
            store.update(1, change)
            results.append("ok")
        except StatusChangedError:
            results.append("conflict")

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(results) == ["conflict", "ok"]


def test_failed_change_saves_nothing():
    store = TicketStore()
    store.add("Cieknie kran", "Opis", "Pokój 204")

    def change(ticket):
        ticket.status = Status.SUGGESTED
        raise StatusChangedError

    with pytest.raises(StatusChangedError):
        store.update(1, change)

    assert store.get(1).status == Status.NEW


def test_returned_ticket_is_a_copy():
    store = TicketStore()
    ticket = store.add("Cieknie kran", "Opis", "Pokój 204")

    ticket.title = "Zmienione poza magazynem"

    assert store.get(1).title == "Cieknie kran"


def test_missing_ticket_raises():
    with pytest.raises(TicketNotFoundError):
        TicketStore().get(1)
