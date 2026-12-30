# 提供按基金代码查询示例基金信息和费率的工具。

FUNDS = {
    "F001": {
        "fund_code": "F001",
        "fund_name": "青禾示例一号"
    },
    "F002": {
        "fund_code": "F002",
        "fund_name": "远山示例二号"
    }
}

FEES = {
    "F001": {
        "management_fee": "0.60%",
        "custody_fee": "0.10%"
    },
    "F002": {
        "management_fee": "0.40%",
        "custody_fee": None
    }
}


def lookup_fund(fund_code: str) -> dict | None:
    # TODO：根据基金代码查询基金信息
    return FUNDS.get(fund_code)
    # return FUNDS[fund_code]
    
    
def get_fee(fund_code: str) -> dict | None:
    return FEES.get(fund_code)