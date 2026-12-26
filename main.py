import app.tools as tools
import app.intent as intent
import app.agent as agent


# fund_info = tools.lookup_fund("F001")
# print(fund_info)
# fund_info = tools.lookup_fund("F002")
# print(fund_info)
# # fund_info = tools.lookup_fund("F999")
# # print(fund_info)
# fund_info = tools.lookup_fund("")
# print(fund_info)
# 输出：
# {'fund_code': 'F001', 'fund_name': '青禾示例一号'}
# {'fund_code': 'F002', 'fund_name': '远山示例二号'}
# None

# intent_result = intent.recognize_intent("查询 F001 基金")
# print(intent_result)
# intent_result = intent.recognize_intent("F002 管理费是多少")
# print(intent_result)
# intent_result = intent.recognize_intent("查一下基金信息")
# print(intent_result)
# intent_result = intent.recognize_intent("查询 F999 基金")
# print(intent_result)
# intent_result = intent.recognize_intent("你好")
# print(intent_result)
response = agent.run_agent("F001 是什么基金？")
# print('模型回复:', response)
