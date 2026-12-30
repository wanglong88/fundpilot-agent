<script setup lang="ts">
import type { AgentRun, RunStatus, ToolTraceEntry } from '../types/agent'

defineProps<{
  run?: AgentRun
  runId: string | null
  events: ToolTraceEntry[]
  loading: boolean
  awaitingAnswer: boolean
  error: string
}>()
const emit = defineEmits<{ retry: [] }>()
const statusLabels: Record<RunStatus, string> = { running: '执行中', success: '成功', failed: '失败' }

function formatDetail(value: string | null) {
  if (value == null || value === '') return '—'
  try {
    return JSON.stringify(JSON.parse(value), null, 2)
  } catch {
    return value
  }
}

function formatDuration(milliseconds: number) {
  return milliseconds >= 1000 ? `${(milliseconds / 1000).toFixed(2)} 秒` : `${milliseconds} 毫秒`
}
</script>

<template>
  <aside class="trace-panel panel" aria-labelledby="trace-title">
    <div class="panel-heading">
      <h2 id="trace-title">工具调用</h2>
      <span v-if="runId && (events.length || (!loading && !error))" class="trace-count">{{ events.length }} 条</span>
    </div>

    <dl v-if="runId" class="trace-summary">
      <div><dt>任务 ID</dt><dd class="run-identifier" :title="runId">{{ runId }}</dd></div>
      <div v-if="run?.duration_ms != null && run?.status !== 'running'">
        <dt>执行耗时</dt><dd>{{ formatDuration(run.duration_ms) }}</dd>
      </div>
    </dl>

    <div v-if="error" class="trace-error">
      <p role="alert">{{ error }}</p>
      <button type="button" class="retry-button" @click="emit('retry')">重新加载</button>
    </div>
    <ol v-if="events.length" class="trace-list">
      <li v-for="(event, index) in events" :key="event.tool_call_id">
        <details class="trace-event" :open="index === 0">
          <summary>
            <span class="trace-event-title">
              <strong>{{ event.tool_name || '工具调用' }}</strong>
              <span v-if="event.round_no != null">第 {{ event.round_no }} 轮</span>
            </span>
            <span class="status-chip" :data-status="event.status">{{ statusLabels[event.status] }}</span>
          </summary>
          <dl class="event-details">
            <div v-if="event.arguments != null"><dt>调用参数</dt><dd><pre>{{ formatDetail(event.arguments) }}</pre></dd></div>
            <div v-if="event.status !== 'running'"><dt>返回结果</dt><dd><pre>{{ formatDetail(event.result) }}</pre></dd></div>
          </dl>
        </details>
      </li>
    </ol>
    <div v-else-if="loading || awaitingAnswer" class="panel-state trace-empty" role="status">
      <span class="spinner" aria-hidden="true"></span>
      <p>{{ awaitingAnswer ? '等待工具调用…' : '正在加载工具调用记录…' }}</p>
    </div>
    <div v-else-if="!error" class="panel-state trace-empty">
      <span class="trace-empty-icon" aria-hidden="true"><i></i><i></i><i></i></span>
      <p>{{ runId ? '此任务没有工具调用记录。' : '选择一个历史任务，即可查看工具调用记录。' }}</p>
    </div>
  </aside>
</template>
