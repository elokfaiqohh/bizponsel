def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] is True
    assert body["data"]["service"]
    assert "timestamp" in body["data"]


def test_info_endpoint(client):
    res = client.get("/api/info")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] is True
    assert body["data"]["framework"] == "FastAPI"
    assert body["data"]["health"] == "/api/health"


def test_root(client):
    res = client.get("/")
    assert res.status_code == 200
    assert res.json()["status"] is True
