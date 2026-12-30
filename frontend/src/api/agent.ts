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


export interface AgentStreamEvent {
  type: string
  data: Record<string, unknown>
}

export async function askAgentStream(
  message: string,
  onEvent: (event: AgentStreamEvent) => void,
  signal?: AbortSignal
) {
  // 1. 发起请求
  const response = await fetch('/api/ask/stream', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Accept': 'text/event-stream'
    },
    body: JSON.stringify({ message }),
    signal
  })

  if (!response.ok) {
    throw new Error(`请求失败：${response.status}`)
  }

  if (!response.body) {
    throw new Error('服务器未返回事件流')
  }

  // 2. 创建流读取器
  const reader = response.body.getReader()

  // 3. 创建文本解码器
  const decoder = new TextDecoder('utf-8')

  // 4. 创建缓冲区
  let buffer = ''
  let completed = false

  try {
    while (true) {

      // 5. 持续读取数据
      const { done, value } = await reader.read()

      // 6. 将二进制数据转换成文本
      buffer += done
        ? decoder.decode()
        : decoder.decode(value, { stream: true })

      // 7. 查找完整的 SSE 事件
      let index: number

      while ((index = buffer.indexOf('\n\n')) !== -1) {

        const block = buffer.slice(0, index)

        // 保留尚未处理的数据
        buffer = buffer.slice(index + 2)

        const lines = block.split('\n')

        const eventLine = lines.find(
          line => line.startsWith('event:')
        )

        const dataLine = lines.find(
          line => line.startsWith('data:')
        )

        if (!eventLine || !dataLine) continue

        // 8. 解析事件
        const type = eventLine.slice(6).trim()
        const data = JSON.parse(dataLine.slice(5).trim())

        // 9. 通知外部调用者
        onEvent({ type, data })

        if (
          type === 'run_completed' ||
          type === 'run_failed'
        ) {
          completed = true
        }
      }

      if (done) break
    }

    if (!completed) {
      throw new Error('事件流异常中断')
    }

  } finally {
    await reader.cancel().catch(() => {})
    reader.releaseLock()
  }
}