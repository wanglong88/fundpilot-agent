# 下一次学习：Day 7 SSE 取消与第一阶段验收

最后更新：2026-12-30｜优先级：当前断点

## 1. 已核验的断点

- [x] 后端入口 `app.api:app`，前端在 `frontend/`，Vite 将 `/api` 请求转发给 `127.0.0.1:8001`。当前源码有 `POST /ask`、`POST /ask/stream` 和运行记录查询，无 `/sse-demo`。
- [x] 后端通过真实异步 Agent Loop 发送任务、模型及工具事件。临时 SQLite 和假模型下，HTTP 流、成功与失败终态已验证。
- [x] Vue 已接入 `askAgentStream` 和实时状态。前端构建与 TypeScript 解析验证通过，浏览器实际渲染待验收。
- [x] 已复现断开 SSE 会取消运行中的模型协程，但记录仍为 `running`。`askAgentStream` 已接收可选 `AbortSignal`，`App.vue` 尚未传入。

## 2. 当前学习任务

目标：让请求被取消后，SQLite 的任务状态也能结束。先验证后端，再用现有 Vue 页面触发同一条取消链路。

1. 从 `app/api.py` 的 `event_generator()` 找到 `task.cancel()`，顺着 `producer()` 读到 `app/service.py` 的 `execute_agent()`。想一想取消时抛出的 `asyncio.CancelledError` 会走哪条分支，以及哪一层持有 `run_id`。
2. 用假模型挂起一轮请求，读到 `run_started` 并保存 `run_id`，在 `model_started` 后关闭客户端连接。用 `GET /runs/{run_id}` 确认修复前的 `running`。在服务层处理取消，给已创建且尚未完成的运行写入 `cancelled` 状态和耗时，再继续抛出取消异常。确保已经写入的成功终态不会被覆盖。
3. 后端回归通过后，在 `frontend/src/App.vue` 创建每次请求自己的 `AbortController` 并把 `signal` 交给 `askAgentStream`。在 `AgentChat.vue` 接入运行中的取消操作，确认主动取消有清晰反馈，并让任务历史能显示取消状态。`run_id` 已收到时，用它核对后端记录。
4. 复述流式链路。`getReader()` 读取分块，`TextDecoder` 流式解码 UTF-8，缓冲区保留不完整的事件帧，完整帧才更新 Vue 状态。`run_completed` 携带完整答案，`run_failed` 表示执行失败，未收到终止事件就结束则属于异常中断。主动取消通过客户端信号触发。

前置条件：使用项目 `.venv` 和前端现有依赖。离线复现时将模型调用替换为可控协程，并使用临时 SQLite。浏览器演示可在已配置开发模型的环境使用下列入口。

```powershell
# 终端一，在项目根目录
.\.venv\Scripts\python.exe -m uvicorn app.api:app --port 8001

# 终端二，在项目根目录
pnpm --dir frontend dev
```

## 3. 验收

- [x] 使用假模型验证真实 HTTP 事件流、正常结束、工具循环、未知基金代码、超时、循环上限及 SQLite 查询。跨分块中文解码、`run_failed` 和异常 EOF 已在 TypeScript 层验证。
- [ ] 客户端在模型运行期间断开，假模型协程被取消，后端运行最终为 `cancelled`；成功和失败仍各自正确落库。
- [ ] 浏览器能看到进度和工具轨迹先更新，随后显示完整答案；主动取消有反馈，历史状态和数据库一致。
- [ ] 学习者能独立说明 `fetch`、可读流、解码、事件帧和 Vue 状态的关系，并解释为何需要同时取消模型和更新任务记录。
- [ ] 补跑 `python -m pytest -q tests`。如需恢复根目录旧 API 脚本，替换点应落在实际调用位置，或直接替换 `app.api.execute_agent` 以测试 HTTP 状态映射。
- [ ] 记录阶段证据，按本人实现和讲解结果更新掌握度，再进入 Day 8。

## 4. 验收后进入 Day 8

使用 `TRAINING_DATA.md` 的虚构基金 A、B 资料实现最小文档切分与关键词检索：

- 保留基金代码、版本、是否现行、段落编号；先用关键词过滤，不直接引入向量数据库。
- 按基金/版本查询关键词，能分别定位 F001 旧、现行版本管理费；不得把不同基金或版本混用。
- 保留缺失项，不编造 F002 托管费。通过后进入 Day 9 Embedding（向量化）与语义检索。
