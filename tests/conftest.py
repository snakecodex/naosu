import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.store import store


@pytest.fixture
def client():
    store.clear()
    with TestClient(app) as test_client:
        yield test_client
    store.clear()


@pytest.fixture
def ticket_body():
    return {
        "title": "Cieknie kran",
        "description": "W łazience kapie woda z kranu.",
        "location": "Pokój 204",
    }
