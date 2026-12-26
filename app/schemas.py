from pydantic import BaseModel


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    username: str
    password: str


class RevenueByCategory(BaseModel):
    category: str
    revenue: float


class TopProduct(BaseModel):
    product_name: str
    category: str
    revenue: float
    units_sold: int


class MRRPoint(BaseModel):
    month: str
    plan_name: str
    mrr: float


class ChurnPoint(BaseModel):
    month: str
    plan_name: str
    cancellations: int


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    question: str
    sql: str
    rows: list[dict]
