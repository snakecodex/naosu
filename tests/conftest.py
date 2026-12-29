import os

# Tests use a database in memory and never touch the local naosu.db file.
os.environ["NAOSU_DB_URL"] = "sqlite://"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.store import store  # noqa: E402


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
