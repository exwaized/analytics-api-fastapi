def test_login_success(client):
    resp = client.post(
        "/auth/login", json={"username": "admin", "password": "admin123"}
    )
    assert resp.status_code == 200
    assert resp.json()["token_type"] == "bearer"
    assert resp.json()["access_token"]


def test_login_wrong_password(client):
    resp = client.post(
        "/auth/login", json={"username": "admin", "password": "wrong"}
    )
    assert resp.status_code == 401


def test_protected_route_requires_token(client):
    resp = client.get("/revenue/by-category")
    assert resp.status_code == 401


def test_protected_route_rejects_bad_token(client):
    resp = client.get(
        "/revenue/by-category", headers={"Authorization": "Bearer not-a-real-token"}
    )
    assert resp.status_code == 401
