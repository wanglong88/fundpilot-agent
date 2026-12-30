// 基金助手的 API 请求。
import type {
  AgentRun,
  AskResponse,
  RunDetail
} from '../types/agent'

async function request<T>(
  url: string,
  options?: RequestInit
): Promise<T> {

  const response = await fetch(`/api${url}`, options)

  if (!response.ok) {
    const error = await response.json().catch(() => null)

    throw new Error(
      typeof error?.detail === 'string'
        ? error.detail
        : `请求失败：${response.status}`
    )
  }

  return response.json()
}

// 执行 Agent
export function askAgent(message: string) {
  return request<AskResponse>('/ask', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({ message })
  })
}

// 查询历史记录
export function getRuns() {
  return request<AgentRun[]>('/runs')
}

// 查询运行详情
export function getRunDetail(runId: string) {
  return request<RunDetail>(
    `/runs/${encodeURIComponent(runId)}`
  )
}
