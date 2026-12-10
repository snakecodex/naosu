import re

ISO_UTC = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")


def test_create_ticket_returns_201_with_status_new(client, ticket_body):
    response = client.post("/tickets", json=ticket_body)

    assert response.status_code == 201
    ticket = response.json()
    assert ticket["id"] == 1
    assert ticket["status"] == "new"
    assert ticket["suggestion"] is None
    assert ticket["classification"] is None
    assert ISO_UTC.match(ticket["created_at"])


def test_create_ticket_trims_whitespace(client, ticket_body):
    ticket_body["title"] = "  Cieknie kran  "

    response = client.post("/tickets", json=ticket_body)

    assert response.json()["title"] == "Cieknie kran"


def test_create_ticket_rejects_empty_title_with_field_name(client, ticket_body):
    ticket_body["title"] = "   "

    response = client.post("/tickets", json=ticket_body)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == "title"


def test_create_ticket_rejects_too_long_description(client, ticket_body):
    ticket_body["description"] = "x" * 2001

    assert client.post("/tickets", json=ticket_body).status_code == 422


def test_create_ticket_rejects_fields_outside_contract(client, ticket_body):
    ticket_body["status"] = "classified"

    assert client.post("/tickets", json=ticket_body).status_code == 422


def test_list_is_empty_at_start(client):
    response = client.get("/tickets")

    assert response.status_code == 200
    assert response.json() == []


def test_list_returns_newest_first(client, ticket_body):
    for title in ("Pierwsze", "Drugie", "Trzecie"):
        client.post("/tickets", json={**ticket_body, "title": title})

    ids = [ticket["id"] for ticket in client.get("/tickets").json()]

    assert ids == [3, 2, 1]


def test_list_filters_by_status(client, ticket_body):
    client.post("/tickets", json=ticket_body)

    assert len(client.get("/tickets?status=new").json()) == 1
    assert client.get("/tickets?status=suggested").json() == []


def test_list_rejects_unknown_status(client):
    assert client.get("/tickets?status=done").status_code == 422


def test_get_ticket(client, ticket_body):
    client.post("/tickets", json=ticket_body)

    response = client.get("/tickets/1")

    assert response.status_code == 200
    assert response.json()["title"] == "Cieknie kran"


def test_get_missing_ticket_returns_404_with_text(client):
    response = client.get("/tickets/99")

    assert response.status_code == 404
    assert response.json() == {"detail": "Nie ma takiego zgłoszenia."}


def test_get_ticket_with_non_integer_id_returns_422(client):
    assert client.get("/tickets/abc").status_code == 422


def test_suggest_turns_new_ticket_into_suggested(client, ticket_body):
    client.post("/tickets", json=ticket_body)

    response = client.post("/tickets/1/suggest")

    assert response.status_code == 200
    ticket = response.json()
    assert ticket["status"] == "suggested"
    assert ticket["suggestion"] == {
        "category": "plumbing",
        "priority": "medium",
        "suggested_action": None,
        "instruction_id": None,
    }
    assert ticket["classification"] is None


def test_suggest_again_keeps_the_same_suggestion(client, ticket_body):
    client.post("/tickets", json=ticket_body)
    first = client.post("/tickets/1/suggest").json()

    second = client.post("/tickets/1/suggest")

    assert second.status_code == 200
    assert second.json() == first


def test_suggest_missing_ticket_returns_404(client):
    response = client.post("/tickets/7/suggest")

    assert response.status_code == 404
    assert response.json() == {"detail": "Nie ma takiego zgłoszenia."}


def suggested_ticket(client, ticket_body):
    client.post("/tickets", json=ticket_body)
    return client.post("/tickets/1/suggest").json()


def test_approve_copies_the_suggestion(client, ticket_body):
    suggestion = suggested_ticket(client, ticket_body)["suggestion"]

    response = client.post("/tickets/1/decision", json={"decision": "approve"})

    assert response.status_code == 200
    ticket = response.json()
    assert ticket["status"] == "classified"
    assert ticket["suggestion"] == suggestion
    classification = dict(ticket["classification"])
    decided_at = classification.pop("decided_at")
    assert classification == {**suggestion, "decision": "approve"}
    assert ISO_UTC.match(decided_at)


def test_correct_keeps_the_original_suggestion(client, ticket_body):
    suggested_ticket(client, ticket_body)

    response = client.post(
        "/tickets/1/decision",
        json={"decision": "correct", "category": "plumbing", "priority": "high"},
    )

    ticket = response.json()
    assert response.status_code == 200
    assert ticket["suggestion"]["priority"] == "medium"
    assert ticket["classification"]["priority"] == "high"
    assert ticket["classification"]["decision"] == "correct"


def test_approve_with_extra_field_returns_422(client, ticket_body):
    suggested_ticket(client, ticket_body)

    response = client.post(
        "/tickets/1/decision", json={"decision": "approve", "priority": "high"}
    )

    assert response.status_code == 422


def test_correct_without_priority_returns_422(client, ticket_body):
    suggested_ticket(client, ticket_body)

    response = client.post(
        "/tickets/1/decision", json={"decision": "correct", "category": "plumbing"}
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == "priority"


def test_correct_with_suggested_action_returns_422(client, ticket_body):
    suggested_ticket(client, ticket_body)

    response = client.post(
        "/tickets/1/decision",
        json={
            "decision": "correct",
            "category": "plumbing",
            "priority": "high",
            "suggested_action": "Wymień uszczelkę.",
        },
    )

    assert response.status_code == 422


def test_decision_on_new_ticket_returns_409(client, ticket_body):
    client.post("/tickets", json=ticket_body)

    response = client.post("/tickets/1/decision", json={"decision": "approve"})

    assert response.status_code == 409
    assert response.json() == {"detail": "Najpierw poproś AI o propozycję."}


def test_second_decision_returns_409(client, ticket_body):
    suggested_ticket(client, ticket_body)
    client.post("/tickets/1/decision", json={"decision": "approve"})

    response = client.post("/tickets/1/decision", json={"decision": "approve"})

    assert response.status_code == 409
    assert response.json() == {"detail": "Decyzja w tym zgłoszeniu już zapadła."}


def test_suggest_after_decision_returns_409(client, ticket_body):
    suggested_ticket(client, ticket_body)
    client.post("/tickets/1/decision", json={"decision": "approve"})

    response = client.post("/tickets/1/suggest")

    assert response.status_code == 409
    assert response.json() == {"detail": "Decyzja w tym zgłoszeniu już zapadła."}


def test_decision_on_missing_ticket_returns_404(client):
    response = client.post("/tickets/5/decision", json={"decision": "approve"})

    assert response.status_code == 404


def test_full_flow_on_two_tickets(client, ticket_body):
    client.post("/tickets", json=ticket_body)
    client.post(
        "/tickets",
        json={
            "title": "Brak prądu",
            "description": "Nie działa gniazdko.",
            "location": "Pokój 12",
        },
    )
    for ticket_id in (1, 2):
        client.post(f"/tickets/{ticket_id}/suggest")
    client.post("/tickets/1/decision", json={"decision": "approve"})
    client.post(
        "/tickets/2/decision",
        json={"decision": "correct", "category": "electrical", "priority": "medium"},
    )

    tickets = client.get("/tickets?status=classified").json()

    assert [ticket["id"] for ticket in tickets] == [2, 1]
