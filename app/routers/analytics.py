import duckdb
from fastapi import APIRouter, Depends

from app.auth import get_current_user
from app.db import get_connection
from app.schemas import ChurnPoint, MRRPoint, RevenueByCategory, TopProduct

router = APIRouter(dependencies=[Depends(get_current_user)])


@router.get("/revenue/by-category", response_model=list[RevenueByCategory])
def revenue_by_category(con: duckdb.DuckDBPyConnection = Depends(get_connection)):
    rows = con.execute(
        """
        SELECT p.category AS category, SUM(f.total_amount) AS revenue
        FROM fact_sales f
        JOIN dim_product p ON f.product_key = p.product_key
        GROUP BY p.category
        ORDER BY revenue DESC
        """
    ).fetchall()
    return [{"category": r[0], "revenue": float(r[1])} for r in rows]


@router.get("/revenue/top-products", response_model=list[TopProduct])
def top_products(
    limit: int = 10, con: duckdb.DuckDBPyConnection = Depends(get_connection)
):
    rows = con.execute(
        """
        SELECT
            p.product_name,
            p.category,
            SUM(f.total_amount) AS revenue,
            SUM(f.quantity) AS units_sold
        FROM fact_sales f
        JOIN dim_product p ON f.product_key = p.product_key
        GROUP BY p.product_name, p.category
        ORDER BY revenue DESC
        LIMIT ?
        """,
        [limit],
    ).fetchall()
    return [
        {
            "product_name": r[0],
            "category": r[1],
            "revenue": float(r[2]),
            "units_sold": int(r[3]),
        }
        for r in rows
    ]


@router.get("/mrr", response_model=list[MRRPoint])
def mrr(con: duckdb.DuckDBPyConnection = Depends(get_connection)):
    rows = con.execute(
        """
        SELECT month, plan_name, mrr
        FROM mart_mrr
        ORDER BY month, plan_name
        """
    ).fetchall()
    return [{"month": r[0], "plan_name": r[1], "mrr": float(r[2])} for r in rows]


@router.get("/churn", response_model=list[ChurnPoint])
def churn(con: duckdb.DuckDBPyConnection = Depends(get_connection)):
    rows = con.execute(
        """
        SELECT month, plan_name, cancellations
        FROM mart_churn
        ORDER BY month, plan_name
        """
    ).fetchall()
    return [
        {"month": r[0], "plan_name": r[1], "cancellations": int(r[2])} for r in rows
    ]
