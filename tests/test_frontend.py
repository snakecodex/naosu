from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_serves_index_html():
    response = client.get("/")

    assert response.status_code == 200
    assert "<title>Naosu</title>" in response.text


def test_frontend_scripts_are_served_as_javascript():
    response = client.get("/api.js")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/javascript")


def test_api_documentation_stays_available_after_mount():
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200
