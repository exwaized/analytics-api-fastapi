from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from prometheus_fastapi_instrumentator import Instrumentator

from app.auth import authenticate, create_access_token
from app.db import warehouse_is_ready
from app.logging_conf import RequestLoggingMiddleware, configure_logging
from app.routers import analytics, ask
from app.schemas import LoginRequest, Token

configure_logging()

app = FastAPI(
    title="Analytics API",
    description=(
        "Service layer over the warehouse built by project1-batch-etl-aws "
        "(sales star schema) and project3-airflow-dbt-warehouse (SaaS MRR/"
        "churn marts): JWT-authenticated REST endpoints, a natural-language "
        "query endpoint, structured logging, health/metrics."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestLoggingMiddleware)

Instrumentator().instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)

app.include_router(analytics.router, tags=["analytics"])
app.include_router(ask.router, tags=["ask"])


@app.post("/auth/login", response_model=Token, tags=["auth"])
def login(body: LoginRequest):
    if not authenticate(body.username, body.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )
    return {"access_token": create_access_token(body.username)}


@app.get("/health", tags=["ops"])
def health():
    return {"status": "ok", "warehouse_ready": warehouse_is_ready()}


try:
    app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
except RuntimeError:
    pass
