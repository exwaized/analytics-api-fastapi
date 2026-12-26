def test_revenue_by_category(client, auth_headers):
    resp = client.get("/revenue/by-category", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) > 0
    assert set(body[0].keys()) == {"category", "revenue"}
    revenues = [row["revenue"] for row in body]
    assert revenues == sorted(revenues, reverse=True)


def test_top_products_respects_limit(client, auth_headers):
    resp = client.get("/revenue/top-products?limit=3", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 3


def test_mrr(client, auth_headers):
    resp = client.get("/mrr", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) > 0
    assert set(resp.json()[0].keys()) == {"month", "plan_name", "mrr"}


def test_churn(client, auth_headers):
    resp = client.get("/churn", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) > 0
    assert set(resp.json()[0].keys()) == {"month", "plan_name", "cancellations"}
