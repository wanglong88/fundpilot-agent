from typing import Literal
from pydantic import BaseModel, ConfigDict

class IntentResult(BaseModel):
    intent: Literal["query_fund", "query_fee", "other"]
    fund_code: str | None
    missing_fields: list[str] = []


class FundArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fund_code: str