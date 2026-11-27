from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_is_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_search_rejects_empty_question():
    response = client.get("/search", params={"owner": "a", "name": "b", "q": ""})
    assert response.status_code == 422

def test_ask_rejects_empty_question():
    response = client.get("/ask", params={"owner": "a", "name": "b", "q": ""})
    assert response.status_code == 422

def test_home_serves_frontend():
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]