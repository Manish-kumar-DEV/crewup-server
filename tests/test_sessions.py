import base64
import json


def _decode_session_code(code: str) -> dict:
    padded = code + "=" * (-len(code) % 4)
    return json.loads(base64.urlsafe_b64decode(padded))


def test_create_session_returns_decodable_token(client, auth_headers):
    resp = client.post(
        "/sessions",
        headers=auth_headers,
        json={"title": "Backend Engineer", "seniority": "Senior", "competencies": ["SQL", "APIs"], "context": "fintech"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["sessionID"]

    decoded = _decode_session_code(body["sessionCode"])
    assert decoded["sessionID"] == body["sessionID"]
    assert decoded["role"]["title"] == "Backend Engineer"
    assert decoded["role"]["competencies"] == ["SQL", "APIs"]
    assert decoded["reportEndpoint"].endswith("/reports")
    assert "orgID" in decoded
    # No fractional seconds, literal Z — the format CrewUpCoreTests pins
    # against the real Swift decoder.
    assert decoded["createdAt"].endswith("Z")
    assert "." not in decoded["createdAt"]


def test_create_session_requires_auth(client):
    resp = client.post("/sessions", json={"title": "X", "competencies": []})
    assert resp.status_code == 401


def test_list_sessions_returns_created_session(client, auth_headers):
    client.post("/sessions", headers=auth_headers, json={"title": "iOS Engineer", "competencies": ["Swift"]})
    resp = client.get("/sessions", headers=auth_headers)
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 1
    assert items[0]["title"] == "iOS Engineer"
    assert items[0]["hasReport"] is False
