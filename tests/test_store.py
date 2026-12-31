import threading

import pytest

from app.schemas import Classification, Decision, Status, Suggestion
from app.store import TicketNotFoundError, TicketStore, utc_now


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


def test_huge_id_is_missing_not_an_error():
    with pytest.raises(TicketNotFoundError):
        TicketStore().get(2**70)


def test_tickets_survive_a_restart(tmp_path):
    url = f"sqlite:///{tmp_path / 'naosu.db'}"

    def classify(ticket):
        ticket.suggestion = Suggestion(category="plumbing", priority="medium")
        ticket.classification = Classification(
            category="plumbing",
            priority="high",
            decision=Decision.CORRECT,
            decided_at=utc_now(),
        )
        ticket.status = Status.CLASSIFIED
        return ticket

    before = TicketStore(url)
    before.add("Cieknie kran", "W łazience kapie woda z kranu.", "Pokój 204")
    saved = before.update(1, classify)
    before.close()

    after = TicketStore(url)

    assert after.get(1) == saved
    assert after.get(1).created_at.tzinfo is not None
    assert after.add("Iskrzy gniazdko", "Opis", "Pokój 112").id == 2
    assert [ticket.id for ticket in after.list(Status.CLASSIFIED)] == [1]
    after.close()
