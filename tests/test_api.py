from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)

def test_total_orders():
    res = client.post("/api/ask", json={"question": "What is the total delivered orders?"})
    assert res.status_code == 200
    data = res.json()
    assert data["value"] == 768115
    assert "SELECT" in data["sql"].upper()

def test_ambiguous_question():
    res = client.post("/api/ask", json={"question": "How is it?"})
    assert res.status_code == 200
    assert res.json()["value"] is None