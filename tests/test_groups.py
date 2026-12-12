import os

from fastapi.testclient import TestClient

from app.main import create_app


def _make_client(tmp_path, monkeypatch) -> TestClient:
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    return TestClient(create_app())


def test_creates_and_reads_a_group(tmp_path, monkeypatch):
    client = _make_client(tmp_path, monkeypatch)
    created = client.post(
        "/groups",
        json={"name": "Friday dinner", "participants": ["Dev", "Rhea", "Asha"]},
    )
    assert created.status_code == 201
    body = created.json()
    assert body["name"] == "Friday dinner"
    assert body["participants"] == ["Dev", "Rhea", "Asha"]

    fetched = client.get(f"/groups/{body['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == body


def test_preserves_apostrophe_names(tmp_path, monkeypatch):
    client = _make_client(tmp_path, monkeypatch)
    created = client.post(
        "/groups",
        json={"name": "O'Brien's Trip", "participants": ["O'Brien", "Asha"]},
    )
    assert created.status_code == 201
    assert created.json()["participants"] == ["O'Brien", "Asha"]


def test_missing_group_returns_404(tmp_path, monkeypatch):
    client = _make_client(tmp_path, monkeypatch)
    response = client.get("/groups/999")
    assert response.status_code == 404


def test_rejects_blank_or_invalid_group_inputs(tmp_path, monkeypatch):
    client = _make_client(tmp_path, monkeypatch)
    bad_payloads = [
        {"name": "", "participants": ["Asha"]},
        {"name": "   ", "participants": ["Asha"]},
        {"name": 123, "participants": ["Asha"]},
        {"name": "Trip", "participants": []},
        {"name": "Trip", "participants": [""]},
        {"name": "Trip", "participants": ["   "]},
        {"name": "Trip", "participants": ["Asha", "Asha"]},
        {"name": "Trip", "participants": "Asha"},
    ]
    for payload in bad_payloads:
        response = client.post("/groups", json=payload)
        assert response.status_code in (400, 422)
