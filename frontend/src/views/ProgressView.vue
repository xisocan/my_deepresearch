<template>
  <div class="page">
    <!-- 第三页：研究进度 -->
    <div>
      <h1>研究进度</h1>
      <p class="subtitle">
        {{ statusText }}
      </p>
    </div>

    <!-- 运行中：进度条 -->
    <div v-if="store.status === 'running'" class="card">
      <div class="stats">
        <div class="stat">
          <div class="stat-value">{{ progress.currentDepth || 0 }} / {{ progress.totalDepth || 0 }}</div>
          <div class="stat-label">当前深度</div>
        </div>
        <div class="stat">
          <div class="stat-value">{{ progress.completedQueries || 0 }} / {{ progress.totalQueries || 0 }}</div>
          <div class="stat-label">完成查询</div>
        </div>
      </div>

      <div class="bar">
        <div
          class="bar-fill"
          :style="{ width: percent + '%' }"
        ></div>
      </div>
      <div class="bar-tip">{{ percent }}% · 正在轮询检索与信息分析，请稍候…</div>

      <div v-if="progress.currentQuery" class="banner banner-info">
        当前查询：{{ progress.currentQuery }}
      </div>
    </div>

    <!-- 出错 -->
    <div v-else-if="store.status === 'error'" class="card">
      <div class="banner banner-error">{{ store.error || '研究过程发生未知错误' }}</div>
      <div class="actions">
        <button class="btn" @click="router.push({ name: 'home' })">返回重试</button>
      </div>
    </div>

    <!-- 完成：学习成果 + 报告入口 -->
    <div v-else-if="store.status === 'done'" class="card">
      <div class="banner banner-success">研究完成！共提取 {{ store.learnings.length }} 条学习成果，访问 {{ store.visitedUrls.length }} 个来源</div>

      <template v-if="store.learnings.length">
        <h3 class="section-title">学习成果</h3>
        <ul class="learnings">
          <li v-for="(l, i) in store.learnings" :key="i" class="learning-item">{{ l }}</li>
        </ul>
      </template>

      <template v-if="store.visitedUrls.length">
        <h3 class="section-title">访问的来源（{{ store.visitedUrls.length }}）</h3>
        <ul class="urls">
          <li v-for="(u, i) in store.visitedUrls" :key="i">
            <a :href="u" target="_blank" rel="noopener">{{ u }}</a>
          </li>
        </ul>
      </template>

      <div class="actions">
        <button class="btn btn-primary" @click="router.push({ name: 'report' })">查看研究报告</button>
        <button class="btn btn-ghost" @click="router.push({ name: 'home' })">开始新研究</button>
      </div>
    </div>

    <!-- 其他状态（兜底） -->
    <div v-else class="card">
      <div class="loading-text">研究尚未开始，请先回到首页输入主题。</div>
      <div class="actions">
        <button class="btn btn-primary" @click="router.push({ name: 'home' })">去输入主题</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useResearchStore } from '../stores/research'

const store = useResearchStore()
const router = useRouter()

const progress = computed(() => store.progress || {})

// 总查询数可能为 0（尚未开始），进度百分比取完成比例
const percent = computed(() => {
  const total = progress.value.totalQueries || 0
  if (!total) return 0
  return Math.min(100, Math.round(((progress.value.completedQueries || 0) / total) * 100))
})

const statusText = computed(() => {
  switch (store.status) {
    case 'running': return '深度研究进行中，AI 正在多轮检索与分析'
    case 'done': return '研究已完成'
    case 'error': return '研究过程中出现错误'
    default: return '等待开始'
  }
})

// 进入页面即开始轮询，离开时停止
onMounted(() => {
  if (store.status === 'running') store.startPolling()
})
onUnmounted(() => store.stopPolling())
</script>

<style scoped>
.stats {
  display: flex;
  gap: 24px;
  margin-bottom: 18px;
}
.stat-value { font-size: 28px; font-weight: 700; color: var(--primary); }
.stat-label { font-size: 12px; color: var(--text-3); margin-top: 2px; }

.bar {
  height: 8px;
  border-radius: 4px;
  background: var(--border);
  overflow: hidden;
}
.bar-fill {
  height: 100%;
  border-radius: 4px;
  background: linear-gradient(90deg, var(--primary), var(--accent));
  transition: width 0.4s ease;
}
.bar-tip { font-size: 12px; color: var(--text-3); margin-top: 8px; }

.section-title { margin: 18px 0 10px; font-size: 15px; }
.learnings { list-style: none; display: flex; flex-direction: column; gap: 8px; }
.learning-item {
  padding: 10px 12px;
  background: var(--bg);
  border-radius: 8px;
  font-size: 13px;
  border-left: 3px solid var(--accent);
}
.urls { list-style: none; display: flex; flex-direction: column; gap: 4px; font-size: 13px; }
.urls a { color: var(--primary); word-break: break-all; }

.actions { margin-top: 22px; display: flex; gap: 12px; }
.loading-text { text-align: center; color: var(--text-3); padding: 12px 0; }
</style>
