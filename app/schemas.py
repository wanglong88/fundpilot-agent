from typing import Literal
from pydantic import BaseModel

class IntentResult(BaseModel):
    intent: Literal["query_fund", "query_fee", "other"]
    fund_code: str | None
    missing_fields: list[str] = []

