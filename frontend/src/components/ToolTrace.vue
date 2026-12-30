<script setup lang="ts">
import type { AgentRun, ToolEvent } from '../types/agent'

defineProps<{
  run?: AgentRun
  runId: string | null
  events: ToolEvent[]
  loading: boolean
  awaitingAnswer: boolean
  error: string
}>()
const emit = defineEmits<{ retry: [] }>()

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
      <span v-if="runId && !loading && !error" class="trace-count">{{ events.length }} 条</span>
    </div>

    <dl v-if="runId" class="trace-summary">
      <div><dt>任务 ID</dt><dd class="run-identifier" :title="runId">{{ runId }}</dd></div>
      <div v-if="run?.duration_ms != null && run?.status !== 'running'">
        <dt>执行耗时</dt><dd>{{ formatDuration(run.duration_ms) }}</dd>
      </div>
    </dl>

    <div v-if="loading || awaitingAnswer" class="panel-state trace-empty" role="status">
      <span class="spinner" aria-hidden="true"></span>
      <p>{{ awaitingAnswer ? '任务执行中，完成后可查看记录。' : '正在加载工具调用记录…' }}</p>
    </div>
    <div v-else-if="error" class="trace-error">
      <p role="alert">{{ error }}</p>
      <button type="button" class="retry-button" @click="emit('retry')">重新加载</button>
    </div>
    <ol v-else-if="events.length" class="trace-list">
      <li v-for="(event, index) in events" :key="event.id">
        <details class="trace-event" :open="index === 0">
          <summary>
            <span class="trace-event-title">
              <strong>{{ event.tool_name || '工具调用' }}</strong>
              <span v-if="event.round_no != null">第 {{ event.round_no }} 轮</span>
            </span>
            <span class="status-chip" :data-status="event.status">{{ event.status === 'success' ? '成功' : '失败' }}</span>
          </summary>
          <dl class="event-details">
            <div><dt>调用参数</dt><dd><pre>{{ formatDetail(event.arguments) }}</pre></dd></div>
            <div><dt>返回结果</dt><dd><pre>{{ formatDetail(event.result) }}</pre></dd></div>
          </dl>
        </details>
      </li>
    </ol>
    <div v-else class="panel-state trace-empty">
      <span class="trace-empty-icon" aria-hidden="true"><i></i><i></i><i></i></span>
      <p>{{ runId ? '此任务没有工具调用记录。' : '选择一个历史任务，即可查看工具调用记录。' }}</p>
    </div>
  </aside>
</template>
