# 定义意图识别结果和基金查询工具参数的 Pydantic 校验模型。

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class IntentResult(BaseModel):
    intent: Literal["query_fund", "query_fee", "other"]
    fund_code: str | None
    missing_fields: list[str] = []


class FundArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fund_code: str
    
class SearchFundDocumentsArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fund_code: str = Field(min_length=1)
    query: str = Field(min_length=1)
    version: str | None = None
    fee_name: Literal["管理费", "托管费"] | None = None
    
    
class CompareFundFeesArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fund_codes: list[str]
    fee_name: Literal["管理费", "托管费"]