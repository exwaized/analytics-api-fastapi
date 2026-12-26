from app.routers.ask import _validate_sql


def test_ask_disabled_without_api_key(client, auth_headers):
    resp = client.post(
        "/ask", json={"question": "total revenue by region"}, headers=auth_headers
    )
    assert resp.status_code == 501


def test_validate_sql_accepts_plain_select():
    sql = _validate_sql("SELECT category, SUM(total_amount) FROM fact_sales GROUP BY category")
    assert sql.startswith("SELECT")
    assert sql.endswith("LIMIT 200")


def test_validate_sql_rejects_non_select():
    import pytest

    with pytest.raises(ValueError):
        _validate_sql("DELETE FROM fact_sales")


def test_validate_sql_rejects_ddl_disguised_as_select():
    import pytest

    with pytest.raises(ValueError):
        _validate_sql("SELECT 1; DROP TABLE fact_sales")
