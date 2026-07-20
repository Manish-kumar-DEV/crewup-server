from app.seed import seed_org
from tests.test_reports import _signed_report


def _login(client, email, password):
    resp = client.post("/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['accessToken']}"}


def test_org_cannot_see_another_orgs_sessions(client, db_session):
    seed_org(db_session, org_name="Acme", admin_email="a@acme.test", admin_password="pw-acme-1")
    seed_org(db_session, org_name="Globex", admin_email="b@globex.test", admin_password="pw-globex-1")

    acme_headers = _login(client, "a@acme.test", "pw-acme-1")
    globex_headers = _login(client, "b@globex.test", "pw-globex-1")

    client.post("/sessions", headers=acme_headers, json={"title": "Acme Role", "competencies": ["X"]})
    client.post("/sessions", headers=globex_headers, json={"title": "Globex Role", "competencies": ["Y"]})

    acme_sessions = client.get("/sessions", headers=acme_headers).json()
    globex_sessions = client.get("/sessions", headers=globex_headers).json()

    assert [s["title"] for s in acme_sessions] == ["Acme Role"]
    assert [s["title"] for s in globex_sessions] == ["Globex Role"]


def test_org_cannot_see_another_orgs_reports(client, db_session):
    seed_org(db_session, org_name="Acme", admin_email="a2@acme.test", admin_password="pw-acme-2")
    seed_org(db_session, org_name="Globex", admin_email="b2@globex.test", admin_password="pw-globex-2")

    acme_headers = _login(client, "a2@acme.test", "pw-acme-2")
    globex_headers = _login(client, "b2@globex.test", "pw-globex-2")

    acme_session_id = client.post(
        "/sessions", headers=acme_headers, json={"title": "Acme Role", "competencies": ["X"]}
    ).json()["sessionID"]
    client.post("/reports", json=_signed_report(acme_session_id))

    # Globex is authenticated but has zero reports of its own.
    globex_reports = client.get("/reports", headers=globex_headers).json()
    assert globex_reports == []

    acme_reports = client.get("/reports", headers=acme_headers).json()
    assert len(acme_reports) == 1

    # Globex cannot fetch Acme's report by ID either.
    detail = client.get(f"/reports/{acme_reports[0]['id']}", headers=globex_headers)
    assert detail.status_code == 404
