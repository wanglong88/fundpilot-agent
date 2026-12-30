<script setup lang="ts">
import type { AgentRun, RunStatus } from '../types/agent'

defineProps<{
  runs: AgentRun[]
  selectedRunId: string | null
  loading: boolean
  error: string
}>()
const emit = defineEmits<{ select: [runId: string]; refresh: [] }>()

const statusLabels: Record<RunStatus, string> = {
  running: '运行中',
  success: '已完成',
  failed: '失败',
}
const dateFormat = new Intl.DateTimeFormat('zh-CN', {
  month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false,
})

function formatTime(value: string) {
  const timestamp = value.includes(' ') ? `${value.replace(' ', 'T')}Z` : value
  const date = new Date(timestamp)
  return Number.isNaN(date.getTime()) ? value : dateFormat.format(date)
}
</script>

<template>
  <section class="run-history" aria-labelledby="history-title">
    <div class="history-heading">
      <h2 id="history-title">历史任务</h2>
      <button
        class="refresh-button"
        type="button"
        aria-label="刷新历史任务"
        title="刷新历史任务"
        :disabled="loading"
        @click="emit('refresh')"
      >
        <span v-if="loading" class="spinner" aria-hidden="true"></span>
        <span v-else aria-hidden="true">↻</span>
      </button>
    </div>

    <p v-if="loading && !runs.length" class="history-state" role="status">正在加载历史任务…</p>
    <div v-if="error" class="history-error">
      <p role="alert">{{ error }}</p>
      <button type="button" class="history-retry" @click="emit('refresh')">重试</button>
    </div>
    <p v-else-if="!loading && !runs.length" class="history-state">暂无历史任务</p>

    <ul v-if="runs.length" class="history-list">
      <li v-for="run in runs" :key="run.run_id">
        <button
          type="button"
          class="history-item"
          :class="{ 'is-selected': run.run_id === selectedRunId }"
          :aria-pressed="run.run_id === selectedRunId"
          @click="emit('select', run.run_id)"
        >
          <span class="history-question" :title="run.user_input">{{ run.user_input }}</span>
          <span class="history-meta">
            <span class="history-status" :data-status="run.status">{{ statusLabels[run.status] ?? run.status }}</span>
            <time>{{ formatTime(run.created_at) }}</time>
          </span>
        </button>
      </li>
    </ul>
  </section>
</template>
