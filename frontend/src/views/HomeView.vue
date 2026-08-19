<template>
  <div class="page">
    <!-- 第一页：输入研究主题 -->
    <div>
      <h1>深度研究</h1>
      <p class="subtitle">输入研究主题，AI 将自动进行多轮联网检索与分析，最终生成结构化研究报告</p>
    </div>

    <div class="card">
      <label class="field-label">研究主题</label>
      <textarea
        v-model="store.query"
        class="textarea"
        rows="4"
        placeholder="例如：2026 年动力电池行业的关键技术与供应链风险"
      ></textarea>

      <div class="params">
        <div class="param">
          <div class="param-head">
            <label>研究广度</label>
            <span class="param-value">{{ store.breadth }} 个查询 / 层</span>
          </div>
          <input
            v-model.number="store.breadth"
            type="range"
            min="2"
            max="10"
            step="1"
            class="range"
          />
        </div>
        <div class="param">
          <div class="param-head">
            <label>研究深度</label>
            <span class="param-value">{{ store.depth }} 层递归</span>
          </div>
          <input
            v-model.number="store.depth"
            type="range"
            min="1"
            max="5"
            step="1"
            class="range"
          />
        </div>
      </div>

      <div class="actions">
        <button
          class="btn btn-primary"
          :disabled="!store.query.trim() || store.status === 'asking'"
          @click="handleFeedback"
        >
          {{ store.status === 'asking' ? '正在生成追问…' : '生成追问问题' }}
        </button>
      </div>

      <div v-if="error" class="banner banner-error">{{ error }}</div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useResearchStore } from '../stores/research'

const store = useResearchStore()
const router = useRouter()
const error = ref('')

async function handleFeedback() {
  error.value = ''
  try {
    await store.requestFeedback()
    router.push({ name: 'questions' })
  } catch (e) {
    error.value = e.message
  }
}
</script>

<style scoped>
.field-label {
  display: block;
  font-weight: 600;
  margin-bottom: 8px;
}

.params {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  margin-top: 20px;
}

.param-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
  font-weight: 600;
}

.param-value {
  color: var(--primary);
  font-size: 13px;
  font-weight: 500;
}

.range {
  width: 100%;
  accent-color: var(--primary);
  cursor: pointer;
}

.actions {
  margin-top: 24px;
  display: flex;
  gap: 12px;
  align-items: center;
}

@media (max-width: 640px) {
  .params { grid-template-columns: 1fr; }
}
</style>
