"""
DuckDB access. Each request opens its own read-only connection -- DuckDB
file handles aren't safely shared across threads, and the warehouse here is
rebuilt wholesale (not incrementally written) so read-only is also the
correct safety contract.
"""
from collections.abc import Iterator

import duckdb

from app.config import settings


def get_connection() -> Iterator[duckdb.DuckDBPyConnection]:
    con = duckdb.connect(settings.db_path, read_only=True)
    try:
        yield con
    finally:
        con.close()


def warehouse_is_ready() -> bool:
    try:
        con = duckdb.connect(settings.db_path, read_only=True)
    except duckdb.Error:
        return False
    try:
        con.execute("SELECT 1 FROM fact_sales LIMIT 1")
        return True
    except duckdb.Error:
        return False
    finally:
        con.close()
