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


def lookup_fund(fund_code: str) -> dict | None:
    # TODO：根据基金代码查询基金信息
    return FUNDS.get(fund_code)
    # return FUNDS[fund_code]
    