import os

from fastapi.testclient import TestClient

from app.currency_utils import format_paise
from app.main import create_app


def _make_client(tmp_path, monkeypatch) -> TestClient:
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    return TestClient(create_app())


def _create_group(client: TestClient, participants: list[str]) -> int:
    response = client.post("/groups", json={"name": "Dinner", "participants": participants})
    assert response.status_code == 201
    return response.json()["id"]


def test_stores_an_expense_with_omitted_participants(tmp_path, monkeypatch):
    client = _make_client(tmp_path, monkeypatch)
    group_id = _create_group(client, ["Dev", "Rhea", "Asha"])
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "50.00", "description": "cab"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["payer"] == "Asha"
    assert body["amount"] == "50.00"
    assert body["participants"] == ["Dev", "Rhea", "Asha"]
    null_resp = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "50.00", "description": "cab", "participants": None},
    )
    assert null_resp.status_code == 201
    assert null_resp.json()["participants"] == ["Dev", "Rhea", "Asha"]


def test_whole_rupee_split_and_summary(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_CURRENCY", "INR")
    client = _make_client(tmp_path, monkeypatch)
    group_id = _create_group(client, ["Dev", "Rhea", "Asha"])
    posted = client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "100.00",
            "description": "dinner",
            "participants": ["Dev", "Rhea", "Asha"],
        },
    )
    assert posted.status_code == 201

    settlement = client.get(f"/groups/{group_id}/settlement")
    assert settlement.status_code == 200
    assert settlement.json() == {
        "transfers": [
            {"from": "Dev", "to": "Asha", "amount": "34.00"},
            {"from": "Rhea", "to": "Asha", "amount": "33.00"},
        ]
    }

    summary = client.get(f"/groups/{group_id}/summary")
    assert summary.status_code == 200
    expected_summary = "Dinner | Dev pays Asha INR 34.00 | Rhea pays Asha INR 33.00"
    assert summary.json()["summary"] == expected_summary


def test_paying_only_for_yourself_creates_no_transfer(tmp_path, monkeypatch):
    client = _make_client(tmp_path, monkeypatch)
    group_id = _create_group(client, ["Dev", "Asha"])
    posted = client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "100.00",
            "description": "coffee",
            "participants": ["Asha"],
        },
    )
    assert posted.status_code == 201
    assert client.get(f"/groups/{group_id}/settlement").json() == {"transfers": []}
    assert client.get(f"/groups/{group_id}/summary").json()["summary"] == "Dinner is settled"


def test_apostrophe_names_and_multi_expense_settlement(tmp_path, monkeypatch):
    client = _make_client(tmp_path, monkeypatch)
    group_id = _create_group(client, ["O'Brien", "Dev", "Asha"])
    client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "O'Brien",
            "amount": "10.50",
            "description": "O'Brien's tea",
            "participants": ["O'Brien", "Dev"],
        },
    )
    client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "10.00",
            "description": None,
            "participants": ["Dev", "Asha"],
        },
    )
    settlement = client.get(f"/groups/{group_id}/settlement")
    assert settlement.status_code == 200
    assert settlement.json() == {
        "transfers": [
            {"from": "Dev", "to": "O'Brien", "amount": "5.25"},
            {"from": "Dev", "to": "Asha", "amount": "5.00"},
        ]
    }


def test_missing_group_returns_404_on_expense_endpoints(tmp_path, monkeypatch):
    client = _make_client(tmp_path, monkeypatch)
    missing = client.post("/groups/999/expenses", json={"payer": "Asha", "amount": "10.00"})
    assert missing.status_code == 404
    assert client.get("/groups/999/settlement").status_code == 404
    assert client.get("/groups/999/summary").status_code == 404


def test_rejects_bad_amounts_and_unknown_people(tmp_path, monkeypatch):
    client = _make_client(tmp_path, monkeypatch)
    group_id = _create_group(client, ["Dev", "Asha"])
    bad_payloads = [
        {"payer": "Ghost", "amount": "10.00", "description": "cab"},
        {"payer": "", "amount": "10.00", "description": "cab"},
        {"payer": "Asha", "amount": "0.00", "description": "cab"},
        {"payer": "Asha", "amount": "-10.00", "description": "cab"},
        {"payer": "Asha", "amount": "abc", "description": "cab"},
        {"payer": "Asha", "amount": "nan", "description": "cab"},
        {"payer": "Asha", "amount": "10.5", "description": "cab"},
        {"payer": "Asha", "amount": "10.999", "description": "cab"},
        {"payer": "Asha", "amount": 100, "description": "cab"},
        {"payer": "Asha", "amount": True, "description": "cab"},
        {"payer": "Asha", "amount": "10.00", "description": 123},
        {"payer": "Asha", "amount": "10.00", "participants": []},
        {"payer": "Asha", "amount": "10.00", "participants": ["Ghost"]},
        {"payer": "Asha", "amount": "10.00", "participants": ["Dev", "Dev"]},
    ]
    for payload in bad_payloads:
        response = client.post(f"/groups/{group_id}/expenses", json=payload)
        assert response.status_code in (400, 422)


def test_format_paise_negative():
    assert format_paise(-3400) == "-34.00"
