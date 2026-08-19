<template>
  <div class="page">
    <!-- 第二页：追问问题 -->
    <div>
      <h1>追问问题</h1>
      <p class="subtitle">AI 已根据你的主题生成澄清问题，请逐条回答以明确研究方向</p>
    </div>

    <div class="banner banner-info">
      初始主题：{{ store.query }}
    </div>

    <div v-if="store.status === 'asking'" class="card">
      <div class="loading-text">正在生成追问问题…</div>
    </div>

    <div v-else-if="store.questions.length" class="card">
      <div class="question-list">
        <div v-for="(q, i) in store.questions" :key="i" class="question-item">
          <div class="q-index">{{ i + 1 }}</div>
          <div class="q-body">
            <label class="q-label">{{ q }}</label>
            <input
              v-model="store.answers[i]"
              class="input"
              type="text"
              :placeholder="`你的回答（${i + 1}）`"
            />
          </div>
        </div>
      </div>

      <div class="actions">
        <button class="btn btn-primary" :disabled="!hasAnyAnswer" @click="handleStart">
          开始研究
        </button>
        <button class="btn btn-ghost" @click="router.push({ name: 'home' })">返回修改</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { useResearchStore } from '../stores/research'

const store = useResearchStore()
const router = useRouter()

// 至少回答一个问题才能开始研究（未回答的按「未回答」占位）
const hasAnyAnswer = computed(() => store.answers.some((a) => a && a.trim()))

async function handleStart() {
  try {
    await store.startResearch()
    router.push({ name: 'progress' })
  } catch (e) {
    alert(e.message)
  }
}
</script>

<style scoped>
.loading-text {
  text-align: center;
  color: var(--text-3);
  padding: 24px 0;
}

.question-list {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.question-item {
  display: flex;
  gap: 14px;
}

.q-index {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  background: var(--primary-weak);
  color: var(--primary);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 13px;
  font-weight: 600;
  flex-shrink: 0;
}

.q-body { flex: 1; display: flex; flex-direction: column; gap: 6px; }
.q-label { font-weight: 600; }

.actions {
  margin-top: 24px;
  display: flex;
  gap: 12px;
}
</style>
