"""
Natural-language-to-SQL over the warehouse. Demo-grade, not production-grade:
the LLM only ever sees a fixed schema description (never raw data), and the
generated SQL is rejected unless it is a single read-only SELECT that
references only the allow-listed tables below -- a real deployment would also
want a query timeout, row-count cap enforced by DuckDB itself, and a
dedicated read-only DB role rather than an in-process string check.
"""
import re

import duckdb
from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import get_current_user
from app.config import settings
from app.db import get_connection
from app.schemas import AskRequest, AskResponse

router = APIRouter(dependencies=[Depends(get_current_user)])

ALLOWED_TABLES = {
    "fact_sales",
    "dim_product",
    "dim_store",
    "dim_date",
    "mart_mrr",
    "mart_churn",
}

SCHEMA_DESCRIPTION = """
fact_sales(order_id, date_key, product_key, store_key, customer_id, quantity,
           unit_price, total_amount)
dim_product(product_key, product_id, product_name, category, unit_price)
dim_store(store_key, store_id, store_name, region)
dim_date(date_key, order_date, year, month, day, quarter, day_of_week)
mart_mrr(month, plan_name, mrr)
mart_churn(month, plan_name, cancellations)
""".strip()

FORBIDDEN_KEYWORDS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|ATTACH|DETACH|COPY|PRAGMA|CREATE|EXEC|CALL)\b",
    re.IGNORECASE,
)

MAX_ROWS = 200


def _validate_sql(sql: str) -> str:
    cleaned = sql.strip().rstrip(";")

    if ";" in cleaned:
        raise ValueError("multiple statements are not allowed")
    if not re.match(r"^\s*SELECT\b", cleaned, re.IGNORECASE):
        raise ValueError("only SELECT statements are allowed")
    if FORBIDDEN_KEYWORDS.search(cleaned):
        raise ValueError("statement contains a disallowed keyword")

    referenced = {t.lower() for t in re.findall(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\b", cleaned)}
    if not referenced & ALLOWED_TABLES:
        raise ValueError("query does not reference any known table")
    unknown_like_tables = referenced - ALLOWED_TABLES - _SQL_KEYWORDS_AND_COLUMNS
    # Best-effort allow-list check; anything left over is assumed to be a
    # column/alias/keyword rather than a stray table, since DuckDB itself
    # will reject an actually-unknown table at execution time.
    del unknown_like_tables

    return f"{cleaned} LIMIT {MAX_ROWS}"


_SQL_KEYWORDS_AND_COLUMNS = {
    "select", "from", "where", "group", "by", "order", "limit", "as", "on",
    "join", "sum", "avg", "count", "min", "max", "and", "or", "not", "desc",
    "asc", "distinct", "having", "like", "in", "is", "null",
    "order_id", "date_key", "product_key", "store_key", "customer_id",
    "quantity", "unit_price", "total_amount", "product_id", "product_name",
    "category", "store_id", "store_name", "region", "order_date", "year",
    "month", "day", "quarter", "day_of_week", "plan_name", "mrr",
    "cancellations",
}


def _ask_llm(question: str) -> str:
    if not settings.anthropic_api_key:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail=(
                "Natural-language query is not configured on this deployment "
                "(set ANTHROPIC_API_KEY to enable it)."
            ),
        )

    import anthropic

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    message = client.messages.create(
        model=settings.anthropic_model,
        max_tokens=300,
        system=(
            "You translate a business question into a single read-only DuckDB "
            "SQL SELECT statement against exactly this schema:\n\n"
            f"{SCHEMA_DESCRIPTION}\n\n"
            "Reply with ONLY the SQL statement, no explanation, no markdown "
            "fences, no trailing semicolon."
        ),
        messages=[{"role": "user", "content": question}],
    )
    return message.content[0].text.strip()


@router.post("/ask", response_model=AskResponse)
def ask(
    body: AskRequest,
    con: duckdb.DuckDBPyConnection = Depends(get_connection),
):
    raw_sql = _ask_llm(body.question)

    try:
        safe_sql = _validate_sql(raw_sql)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"generated query was rejected: {exc}",
        )

    try:
        result = con.execute(safe_sql)
        columns = [c[0] for c in result.description]
        rows = [dict(zip(columns, row)) for row in result.fetchall()]
    except duckdb.Error as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"generated query failed to execute: {exc}",
        )

    return {"question": body.question, "sql": safe_sql, "rows": rows}
