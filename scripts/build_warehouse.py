"""
Builds the local DuckDB warehouse this API serves: a sales star schema
(mirroring project1-batch-etl-aws's dim/fact tables) and SaaS MRR/churn
marts (mirroring project3-airflow-dbt-warehouse's dbt marts). Synthetic data
is generated directly here rather than re-running those projects' own
pipelines, so this service is deployable on its own without checking out the
rest of the portfolio -- the schemas are what's shared, not the runtime.

Idempotent: skips rebuilding if the warehouse file already exists, unless
--force is passed.
"""
import argparse
import os
import random
from datetime import date, timedelta

import duckdb
import pandas as pd
from faker import Faker

DEFAULT_DB_PATH = os.environ.get("DB_PATH", "data/warehouse.duckdb")

CATEGORIES = ["Electronics", "Home & Kitchen", "Sportswear", "Books", "Toys"]
REGIONS = ["North America", "Europe", "APAC", "LATAM"]
PLANS = ["Starter", "Growth", "Scale", "Enterprise"]
PLAN_PRICE = {"Starter": 29, "Growth": 99, "Scale": 299, "Enterprise": 999}


def build_sales_star_schema(fake: Faker, n_products=40, n_stores=10, n_orders=5000):
    dim_product = pd.DataFrame(
        [
            {
                "product_key": i + 1,
                "product_id": f"P{i + 1:04d}",
                "product_name": fake.unique.catch_phrase(),
                "category": random.choice(CATEGORIES),
                "unit_price": round(random.uniform(5, 500), 2),
            }
            for i in range(n_products)
        ]
    )
    fake.unique.clear()

    dim_store = pd.DataFrame(
        [
            {
                "store_key": i + 1,
                "store_id": f"S{i + 1:03d}",
                "store_name": f"{fake.city()} Store",
                "region": random.choice(REGIONS),
            }
            for i in range(n_stores)
        ]
    )

    start = date.today() - timedelta(days=180)
    dates = [start + timedelta(days=i) for i in range(180)]
    dim_date = pd.DataFrame(
        [
            {
                "date_key": int(d.strftime("%Y%m%d")),
                "order_date": d,
                "year": d.year,
                "month": d.month,
                "day": d.day,
                "quarter": (d.month - 1) // 3 + 1,
                "day_of_week": d.isoweekday(),
            }
            for d in dates
        ]
    )

    rows = []
    for i in range(n_orders):
        product = dim_product.sample(1).iloc[0]
        store = dim_store.sample(1).iloc[0]
        order_date = random.choice(dates)
        quantity = random.randint(1, 5)
        rows.append(
            {
                "order_id": f"O{i + 1:06d}",
                "date_key": int(order_date.strftime("%Y%m%d")),
                "product_key": int(product["product_key"]),
                "store_key": int(store["store_key"]),
                "customer_id": f"C{random.randint(1, 1200):05d}",
                "quantity": quantity,
                "unit_price": float(product["unit_price"]),
                "total_amount": round(quantity * float(product["unit_price"]), 2),
            }
        )
    fact_sales = pd.DataFrame(rows)

    return dim_product, dim_store, dim_date, fact_sales


def build_saas_marts(n_months=12):
    months = pd.date_range(end=date.today(), periods=n_months, freq="MS").strftime(
        "%Y-%m"
    )

    mrr_rows, churn_rows = [], []
    base_customers = {plan: random.randint(20, 200) for plan in PLANS}
    for month in months:
        for plan in PLANS:
            drift = random.uniform(0.95, 1.08)
            base_customers[plan] = max(1, int(base_customers[plan] * drift))
            mrr_rows.append(
                {
                    "month": month,
                    "plan_name": plan,
                    "mrr": round(base_customers[plan] * PLAN_PRICE[plan], 2),
                }
            )
            churn_rows.append(
                {
                    "month": month,
                    "plan_name": plan,
                    "cancellations": random.randint(0, max(1, base_customers[plan] // 15)),
                }
            )

    return pd.DataFrame(mrr_rows), pd.DataFrame(churn_rows)


def build(db_path: str, force: bool = False, seed: int = 7) -> None:
    if os.path.exists(db_path) and not force:
        print(f"{db_path} already exists, skipping (use --force to rebuild)")
        return

    random.seed(seed)
    Faker.seed(seed)
    fake = Faker()

    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    if force and os.path.exists(db_path):
        os.remove(db_path)

    dim_product, dim_store, dim_date, fact_sales = build_sales_star_schema(fake)
    mart_mrr, mart_churn = build_saas_marts()

    con = duckdb.connect(db_path)
    con.execute("CREATE TABLE dim_product AS SELECT * FROM dim_product")
    con.execute("CREATE TABLE dim_store AS SELECT * FROM dim_store")
    con.execute("CREATE TABLE dim_date AS SELECT * FROM dim_date")
    con.execute("CREATE TABLE fact_sales AS SELECT * FROM fact_sales")
    con.execute("CREATE TABLE mart_mrr AS SELECT * FROM mart_mrr")
    con.execute("CREATE TABLE mart_churn AS SELECT * FROM mart_churn")
    con.close()

    print(f"Built warehouse at {db_path}: "
          f"{len(fact_sales)} sales rows, {len(mart_mrr)} MRR rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--db-path", default=DEFAULT_DB_PATH)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    build(args.db_path, force=args.force)
