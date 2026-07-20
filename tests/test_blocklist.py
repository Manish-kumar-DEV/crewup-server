def test_blocklist_is_public_and_matches_known_tools(client):
    resp = client.get("/blocklist")
    assert resp.status_code == 200
    body = resp.json()
    assert "com.cluely.app" in body["bundleIDs"]
    assert "cluely" in body["processNames"]
