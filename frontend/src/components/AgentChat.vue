<script setup lang="ts">
import { ref } from 'vue'
import type { AgentRun } from '../types/agent'

const props = defineProps<{
  question: string
  answer: string
  run?: AgentRun
  loadingDetail: boolean
  sending: boolean
  awaitingAnswer: boolean
  progress: string
  error: string
}>()
const emit = defineEmits<{ send: [message: string] }>()
const draft = defineModel<string>('draft', { required: true })
const input = ref<HTMLTextAreaElement | null>(null)

const suggestions = ['查询 F001 的基金信息', '查询 F002 的管理费']

function focusInput() {
  input.value?.focus()
}

function useSuggestion(suggestion: string) {
  draft.value = suggestion
  focusInput()
}

function submit() {
  const message = draft.value.trim()
  if (message && !props.sending) emit('send', message)
}

function onInputKeydown(event: KeyboardEvent) {
  if (event.key !== 'Enter' || event.shiftKey || event.isComposing) return
  event.preventDefault()
  submit()
}

defineExpose({ focusInput })
</script>

<template>
  <section class="chat-panel panel" aria-labelledby="chat-title">
    <div class="panel-heading">
      <h2 id="chat-title">任务对话</h2>
      <span v-if="run" class="status-chip" :data-status="run.status">
        {{ run.status === 'success' ? '已完成' : run.status === 'failed' ? '失败' : '运行中' }}
      </span>
    </div>

    <div class="chat-body">
      <div v-if="!question && loadingDetail" class="panel-state" role="status">
        <span class="spinner" aria-hidden="true"></span> 正在加载任务对话…
      </div>

      <div v-else-if="!question" class="welcome">
        <span class="welcome-mark brand-mark" aria-hidden="true"><i></i><i></i><i></i></span>
        <h3>想查询哪只基金？</h3>
        <p>输入基金代码，查询基金信息和费率。</p>
        <div class="suggestions" aria-label="示例问题">
          <button
            v-for="suggestion in suggestions"
            :key="suggestion"
            class="suggestion"
            type="button"
            :disabled="sending"
            @click="useSuggestion(suggestion)"
          >
            {{ suggestion }} <span aria-hidden="true">↗</span>
          </button>
        </div>
      </div>

      <div v-else class="conversation" aria-live="polite">
        <article class="message user-message">
          <span class="message-avatar user-avatar" aria-hidden="true">我</span>
          <div class="message-content">
            <h3>你的提问</h3>
            <p>{{ question }}</p>
          </div>
        </article>

        <article class="message agent-message">
          <span class="message-avatar agent-avatar brand-mark" aria-hidden="true"><i></i><i></i><i></i></span>
          <div class="message-content">
            <h3>Agent 回答</h3>
            <p v-if="answer">{{ answer }}</p>
            <p v-else-if="awaitingAnswer || loadingDetail" class="inline-state" role="status">
              <span class="spinner" aria-hidden="true"></span>
              {{ awaitingAnswer ? progress : '正在加载回答…' }}
            </p>
            <p v-else-if="run?.status === 'failed'" class="message-error">
              任务执行失败<span v-if="run.error_type"> · {{ run.error_type }}</span>
            </p>
            <p v-else-if="run?.status === 'running'" class="inline-state">任务正在运行。</p>
            <p v-else class="inline-state">暂无回答。</p>
          </div>
        </article>
      </div>
    </div>

    <div class="composer-area">
      <div v-if="error" class="error-notice" role="alert">
        <span class="error-mark" aria-hidden="true">!</span>
        <div><strong>发送失败</strong><p>{{ error }}</p></div>
      </div>

      <form class="composer" @submit.prevent="submit">
        <label for="agent-question">输入问题</label>
        <textarea
          id="agent-question"
          ref="input"
          v-model="draft"
          rows="2"
          placeholder="例如：查询 F001 的基金名称及管理费"
          :disabled="sending"
          aria-describedby="composer-hint"
          @keydown="onInputKeydown"
        ></textarea>
        <div class="composer-actions">
          <span id="composer-hint">Enter 发送 · Shift + Enter 换行</span>
          <button type="submit" class="send-button" :disabled="sending || !draft.trim()">
            <span v-if="sending" class="spinner" aria-hidden="true"></span>
            {{ sending ? '处理中' : '发送' }}
            <span v-if="!sending" class="send-arrow" aria-hidden="true">↑</span>
          </button>
        </div>
      </form>
    </div>
  </section>
</template>
