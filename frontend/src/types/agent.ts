// 基金助手的请求、响应和运行记录类型。
export type RunStatus = 'running' | 'success' | 'failed'

export interface AgentRun {
  run_id: string
  user_input: string
  answer: string | null
  status: RunStatus
  duration_ms: number | null
  error_type: string | null
  created_at: string
}

export interface ToolTraceEntry {
  round_no: number | null
  tool_call_id: string
  tool_name: string
  arguments: string | null
  result: string | null
  status: RunStatus
}

export interface ToolEvent extends ToolTraceEntry {
  id: number
  run_id: string
  status: 'success' | 'failed'
}

export interface AskResponse {
  run_id: string
  answer: string
}

export interface RunDetail {
  run: AgentRun
  tool_events: ToolEvent[]
}
