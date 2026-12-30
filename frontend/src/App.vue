<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { askAgent, getRunDetail, getRuns } from './api/agent'
import AgentChat from './components/AgentChat.vue'
import RunHistory from './components/RunHistory.vue'
import ToolTrace from './components/ToolTrace.vue'
import type { AgentRun, AskResponse, RunDetail } from './types/agent'

interface Submission {
  question: string
  response?: AskResponse
}

const runs = ref<AgentRun[]>([])
const selectedRunId = ref<string | null>(null)
const detail = ref<RunDetail | null>(null)
const submission = ref<Submission | null>(null)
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
  return !selectedRunId.value || selectedRunId.value === submission.value?.response?.run_id
    ? submission.value
    : null
})
const question = computed(() => selectedRun.value?.user_input ?? visibleSubmission.value?.question ?? '')
const answer = computed(() => selectedRun.value?.answer ?? visibleSubmission.value?.response?.answer ?? '')
const awaitingAnswer = computed(() => sending.value && !selectedRunId.value)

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
  askError.value = ''
  chat.value?.focusInput()
}

async function sendQuestion(message: string) {
  if (sending.value) return
  resetSelection()
  submission.value = { question: message }
  askError.value = ''
  draft.value = ''
  sending.value = true
  try {
    const response = await askAgent(message)
    submission.value = { question: message, response }
    if (!selectedRunId.value) void selectRun(response.run_id)
  } catch (error) {
    askError.value = errorMessage(error, '无法连接到基金助手，请检查后端服务后重试。')
    draft.value = message
  } finally {
    sending.value = false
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
        :selected-run-id="selectedRunId"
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
          :error="askError"
          @send="sendQuestion"
        />
        <ToolTrace
          id="tool-trace"
          :run="selectedRun"
          :run-id="selectedRunId"
          :events="detail?.tool_events ?? []"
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
