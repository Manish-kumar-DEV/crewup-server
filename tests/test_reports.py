import base64
import json

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def _signed_report(session_id: str, *, key: Ed25519PrivateKey | None = None, **overrides) -> dict:
    """Builds a canonical-report-JSON + signature pair the way the Mac app's
    ReportSigner does: sign the exact UTF-8 bytes of the report JSON with a
    fresh Ed25519 (Curve25519.Signing-compatible) key."""
    key = key or Ed25519PrivateKey.generate()
    report = {
        "id": "b2b1a1a0-0000-4000-8000-000000000001",
        "role": {
            "id": "b2b1a1a0-0000-4000-8000-000000000002",
            "title": "Backend Engineer",
            "seniority": "Senior",
            "competencies": ["SQL"],
            "context": "",
        },
        "exchanges": [],
        "knowledgeScore": 0.82,
        "integrityScore": 0.95,
        "integrityFindings": [],
        "recommendation": "advance",
        "summary": "Strong SQL fundamentals.",
        "createdAt": "2026-07-20T18:00:00Z",
        "sessionID": session_id,
    }
    report.update(overrides)
    canonical = json.dumps(report, separators=(",", ":"), sort_keys=True)
    signature = key.sign(canonical.encode("utf-8"))
    public_bytes = key.public_key().public_bytes_raw()
    return {
        "canonicalReportJson": canonical,
        "signature": base64.b64encode(signature).decode("ascii"),
        "publicKey": base64.b64encode(public_bytes).decode("ascii"),
        "signedAt": "2026-07-20T18:00:05Z",
    }


def _create_session(client, auth_headers) -> str:
    resp = client.post(
        "/sessions", headers=auth_headers, json={"title": "Backend Engineer", "competencies": ["SQL"]}
    )
    return resp.json()["sessionID"]


def test_valid_signed_report_is_accepted(client, auth_headers):
    session_id = _create_session(client, auth_headers)
    payload = _signed_report(session_id)
    resp = client.post("/reports", json=payload)
    assert resp.status_code == 201, resp.text
    assert resp.json()["verified"] is True


def test_tampered_report_body_is_rejected(client, auth_headers):
    session_id = _create_session(client, auth_headers)
    payload = _signed_report(session_id)
    # Flip the score after signing — the signature no longer covers this text.
    tampered = json.loads(payload["canonicalReportJson"])
    tampered["knowledgeScore"] = 0.99
    payload["canonicalReportJson"] = json.dumps(tampered, separators=(",", ":"), sort_keys=True)
    resp = client.post("/reports", json=payload)
    assert resp.status_code == 400
    assert "signature" in resp.json()["detail"].lower()


def test_wrong_key_signature_is_rejected(client, auth_headers):
    session_id = _create_session(client, auth_headers)
    payload = _signed_report(session_id)
    # Swap in a different key's public bytes — signature won't match.
    other = Ed25519PrivateKey.generate()
    payload["publicKey"] = base64.b64encode(other.public_key().public_bytes_raw()).decode("ascii")
    resp = client.post("/reports", json=payload)
    assert resp.status_code == 400


def test_uppercase_session_id_still_resolves(client, auth_headers):
    # Regression test: found via a live round trip against the real Swift app
    # — Swift's `UUID.uuidString` always encodes uppercase, but session ids
    # are stored lowercase (Python's `str(uuid.uuid4())`), so every real
    # upload from the Mac app has an uppercase sessionID in its signed body.
    session_id = _create_session(client, auth_headers)
    payload = _signed_report(session_id.upper())
    resp = client.post("/reports", json=payload)
    assert resp.status_code == 201, resp.text


def test_unknown_session_is_rejected(client):
    payload = _signed_report("00000000-0000-4000-8000-000000000099")
    resp = client.post("/reports", json=payload)
    assert resp.status_code == 404


def test_duplicate_upload_for_same_session_is_rejected(client, auth_headers):
    session_id = _create_session(client, auth_headers)
    first = _signed_report(session_id)
    resp1 = client.post("/reports", json=first)
    assert resp1.status_code == 201

    second = _signed_report(session_id)
    resp2 = client.post("/reports", json=second)
    assert resp2.status_code == 409


def test_uploaded_report_appears_in_listing_and_detail(client, auth_headers):
    session_id = _create_session(client, auth_headers)
    client.post("/reports", json=_signed_report(session_id, summary="Great candidate."))

    listing = client.get("/reports", headers=auth_headers)
    assert listing.status_code == 200
    items = listing.json()
    assert len(items) == 1
    assert items[0]["roleTitle"] == "Backend Engineer"
    assert items[0]["recommendation"] == "advance"

    detail = client.get(f"/reports/{items[0]['id']}", headers=auth_headers)
    assert detail.status_code == 200
    assert detail.json()["summary"] == "Great candidate."
    assert json.loads(detail.json()["canonicalReportJson"])["sessionID"] == session_id


def test_report_listing_requires_auth(client, auth_headers):
    session_id = _create_session(client, auth_headers)
    client.post("/reports", json=_signed_report(session_id))
    resp = client.get("/reports")
    assert resp.status_code == 401
