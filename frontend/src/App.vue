<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { askAgentStream, getRunDetail, getRuns, type AgentStreamEvent } from './api/agent'
import AgentChat from './components/AgentChat.vue'
import RunHistory from './components/RunHistory.vue'
import ToolTrace from './components/ToolTrace.vue'
import type { AgentRun, RunDetail, ToolTraceEntry } from './types/agent'

interface Submission {
  question: string
  runId: string | null
  answer: string
}

const runs = ref<AgentRun[]>([])
const selectedRunId = ref<string | null>(null)
const detail = ref<RunDetail | null>(null)
const submission = ref<Submission | null>(null)
const streamEvents = ref<AgentStreamEvent[]>([])
const draft = ref('')
const sending = ref(false)
const loadingRuns = ref(false)
const loadingDetail = ref(false)
const askError = ref('')
const runsError = ref('')
const detailError = ref('')
const chat = ref<InstanceType<typeof AgentChat> | null>(null)
let runsRequest = 0
let detailRequest = 0

const selectedRun = computed(() =>
  detail.value?.run ?? runs.value.find((run) => run.run_id === selectedRunId.value),
)
const visibleSubmission = computed(() => {
  return !selectedRunId.value || selectedRunId.value === submission.value?.runId
    ? submission.value
    : null
})
const activeRunId = computed(() => selectedRunId.value ?? visibleSubmission.value?.runId ?? null)
const question = computed(() => selectedRun.value?.user_input ?? visibleSubmission.value?.question ?? '')
const answer = computed(() => visibleSubmission.value?.answer || selectedRun.value?.answer || '')
const awaitingAnswer = computed(() => sending.value && !!visibleSubmission.value)
const progress = computed(() => {
  const event = streamEvents.value.at(-1)
  if (event?.type === 'model_started' && typeof event.data.round_no === 'number') {
    return `模型正在执行第 ${event.data.round_no} 轮推理…`
  }
  if (event?.type === 'tool_started' && typeof event.data.tool_name === 'string') {
    return `正在调用 ${event.data.tool_name}…`
  }
  return 'Agent 正在处理你的问题…'
})

const liveTools = computed(() => {
  const tools = new Map<string, ToolTraceEntry>()
  for (const { type, data } of streamEvents.value) {
    if (type !== 'tool_started' && type !== 'tool_finished' && type !== 'tool_failed') continue
    const id = data.tool_call_id
    if (typeof id !== 'string') continue

    const previous = tools.get(id)
    tools.set(id, {
      tool_call_id: id,
      tool_name: typeof data.tool_name === 'string' ? data.tool_name : previous?.tool_name ?? '',
      round_no: typeof data.round_no === 'number' ? data.round_no : previous?.round_no ?? null,
      arguments: null,
      result: type === 'tool_failed'
        ? JSON.stringify({ error_type: data.error_type })
        : type === 'tool_finished' ? JSON.stringify(data.result) ?? null : null,
      status: type === 'tool_started' ? 'running' : type === 'tool_finished' ? 'success' : 'failed',
    })
  }
  return [...tools.values()]
})

const toolEvents = computed(() => detail.value?.tool_events ?? (visibleSubmission.value ? liveTools.value : []))

function errorMessage(error: unknown, fallback: string) {
  return error instanceof Error && error.message && !(error instanceof TypeError)
    ? error.message
    : fallback
}

async function refreshRuns() {
  const request = ++runsRequest
  loadingRuns.value = true
  runsError.value = ''
  try {
    const result = await getRuns()
    if (request === runsRequest) {
      runs.value = result.sort((a, b) => b.created_at.localeCompare(a.created_at))
    }
  } catch (error) {
    if (request === runsRequest) {
      runsError.value = errorMessage(error, '无法加载任务历史，请检查后端服务。')
    }
  } finally {
    if (request === runsRequest) loadingRuns.value = false
  }
}

async function selectRun(runId: string) {
  if (sending.value && runId === submission.value?.runId) {
    resetSelection()
    return
  }
  const request = ++detailRequest
  selectedRunId.value = runId
  detail.value = null
  detailError.value = ''
  loadingDetail.value = true
  try {
    const result = await getRunDetail(runId)
    if (request === detailRequest) detail.value = result
  } catch (error) {
    if (request === detailRequest) {
      detailError.value = errorMessage(error, '无法加载任务详情，请稍后重试。')
    }
  } finally {
    if (request === detailRequest) loadingDetail.value = false
  }
}

function resetSelection() {
  detailRequest++
  selectedRunId.value = null
  detail.value = null
  detailError.value = ''
  loadingDetail.value = false
}

function startNewTask() {
  if (sending.value) return
  resetSelection()
  draft.value = ''
  submission.value = null
  streamEvents.value = []
  askError.value = ''
  chat.value?.focusInput()
}

async function sendQuestion(message: string) {
  const question = message.trim()
  if (sending.value || !question) return
  resetSelection()
  submission.value = { question, runId: null, answer: '' }
  streamEvents.value = []
  askError.value = ''
  draft.value = ''
  sending.value = true
  try {
    await askAgentStream(question, (event) => {
      streamEvents.value.push(event)
      const current = submission.value
      if (!current) return

      const { type, data } = event
      switch (type) {
        case 'run_started':
          current.runId = typeof data.run_id === 'string' ? data.run_id : null
          break
        case 'run_completed':
          if (typeof data.run_id === 'string') current.runId = data.run_id
          current.answer = typeof data.answer === 'string' ? data.answer : ''
          break
        case 'run_failed':
          askError.value = typeof data.message === 'string' ? data.message : '执行失败'
          break
      }
    })
  } catch (error) {
    askError.value ||= errorMessage(error, '无法连接到基金助手，请检查后端服务后重试。')
  } finally {
    sending.value = false
    if (askError.value) draft.value = question
    const runId = visibleSubmission.value?.runId
    if (runId) void selectRun(runId)
    void refreshRuns()
  }
}

function retryDetail() {
  if (selectedRunId.value) void selectRun(selectedRunId.value)
}

onMounted(refreshRuns)
</script>

<template>
  <div class="app-shell">
    <aside class="sidebar" aria-label="任务导航">
      <div class="brand">
        <span class="brand-mark" aria-hidden="true"><i></i><i></i><i></i></span>
        <div>
          <span class="brand-name">FundPilot</span>
          <span class="brand-caption">基金研究工作台</span>
        </div>
      </div>

      <button class="new-task" type="button" :disabled="sending" @click="startNewTask">
        <span class="plus-icon" aria-hidden="true"></span>
        新建任务
      </button>

      <RunHistory
        :runs="runs"
        :selected-run-id="activeRunId"
        :loading="loadingRuns"
        :error="runsError"
        @select="selectRun"
        @refresh="refreshRuns"
      />
    </aside>

    <main class="workspace">
      <header class="workspace-header">
        <div class="workspace-title">
          <span class="workspace-mark" aria-hidden="true"></span>
          <h1>基金助手</h1>
        </div>
        <a class="mobile-trace-link" href="#tool-trace">查看工具调用 <span aria-hidden="true">↓</span></a>
      </header>

      <div class="workspace-content">
        <AgentChat
          ref="chat"
          v-model:draft="draft"
          :question="question"
          :answer="answer"
          :run="selectedRun"
          :loading-detail="loadingDetail"
          :sending="sending"
          :awaiting-answer="awaitingAnswer"
          :progress="progress"
          :error="askError"
          @send="sendQuestion"
        />
        <ToolTrace
          id="tool-trace"
          :run="selectedRun"
          :run-id="activeRunId"
          :events="toolEvents"
          :loading="loadingDetail"
          :awaiting-answer="awaitingAnswer"
          :error="detailError"
          @retry="retryDetail"
        />
      </div>
    </main>
  </div>
</template>

<style src="./style.css"></style>
