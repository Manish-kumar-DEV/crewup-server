def test_login_succeeds_with_correct_password(client, org_and_admin):
    _, user = org_and_admin
    resp = client.post("/auth/login", json={"email": user.email, "password": "hunter22"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["tokenType"] == "bearer"
    assert len(body["accessToken"]) > 20


def test_login_fails_with_wrong_password(client, org_and_admin):
    _, user = org_and_admin
    resp = client.post("/auth/login", json={"email": user.email, "password": "wrong"})
    assert resp.status_code == 401


def test_login_fails_for_unknown_email(client, org_and_admin):
    resp = client.post("/auth/login", json={"email": "nobody@acme.test", "password": "hunter22"})
    assert resp.status_code == 401


def test_protected_endpoint_rejects_missing_token(client):
    resp = client.get("/sessions")
    assert resp.status_code == 401


def test_protected_endpoint_rejects_garbage_token(client):
    resp = client.get("/sessions", headers={"Authorization": "Bearer not-a-real-token"})
    assert resp.status_code == 401
