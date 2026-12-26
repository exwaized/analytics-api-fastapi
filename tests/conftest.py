import os
from pathlib import Path

import pytest

TEST_DB = Path(__file__).parent / "test_warehouse.duckdb"
os.environ["DB_PATH"] = str(TEST_DB)
os.environ.setdefault("ANTHROPIC_API_KEY", "")

from scripts.build_warehouse import build  # noqa: E402

build(str(TEST_DB), force=True, seed=1)

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    return TestClient(app)


@pytest.fixture(scope="session")
def auth_headers(client):
    resp = client.post(
        "/auth/login", json={"username": "admin", "password": "admin123"}
    )
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
