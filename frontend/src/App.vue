<template>
  <div class="layout">
    <!-- 左侧导航栏（参考原型：新建研究 / 历史记录 / 系统设置） -->
    <aside class="sidebar">
      <div class="brand">
        <span class="brand-dot"></span>
        知研台
      </div>
      <nav class="nav">
        <router-link to="/" class="nav-item" active-class="active">
          新建研究
        </router-link>
        <a class="nav-item disabled" title="暂未开放">历史记录</a>
        <a class="nav-item disabled" title="暂未开放">系统设置</a>
      </nav>
      <div class="sidebar-footer">深度研究工作台<br />多轮联网检索 · 结构化报告</div>
    </aside>

    <!-- 主区域 -->
    <main class="main">
      <!-- 步骤指示器：四页 = 四步 -->
      <div class="step-bar" v-if="currentStep">
        <div
          v-for="step in 4"
          :key="step"
          class="step"
          :class="{ active: step === currentStep, done: step < currentStep }"
        >
          <span class="step-dot">{{ step < currentStep ? '✓' : step }}</span>
          <span class="step-label">{{ stepTitles[step] }}</span>
        </div>
      </div>

      <router-view />
    </main>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const stepTitles = { 1: '输入主题', 2: '追问问题', 3: '研究进度', 4: '研究报告' }
const currentStep = computed(() => route.meta.step || 0)
</script>

<style scoped>
.layout {
  display: flex;
  min-height: 100vh;
}

/* ===== 侧边栏 ===== */
.sidebar {
  width: 220px;
  flex-shrink: 0;
  background: #fff;
  border-right: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  padding: 20px 14px;
  position: sticky;
  top: 0;
  height: 100vh;
}
.brand {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 18px;
  font-weight: 700;
  color: var(--primary);
  padding: 0 10px 18px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 14px;
}
.brand-dot {
  width: 10px;
  height: 10px;
  border-radius: 3px;
  background: linear-gradient(135deg, var(--primary), var(--accent));
}
.nav { display: flex; flex-direction: column; gap: 4px; flex: 1; }
.nav-item {
  display: block;
  padding: 9px 12px;
  border-radius: 8px;
  color: var(--text-2);
  text-decoration: none;
  font-size: 14px;
  cursor: pointer;
}
.nav-item:hover { background: var(--bg); color: var(--primary); }
.nav-item.active { background: var(--primary-weak); color: var(--primary); font-weight: 600; }
.nav-item.disabled { color: #c1c9d6; cursor: not-allowed; }
.sidebar-footer { font-size: 12px; color: var(--text-3); padding: 0 10px; line-height: 1.8; }

/* ===== 主区域 ===== */
.main { flex: 1; min-width: 0; }

/* ===== 步骤指示器 ===== */
.step-bar {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0;
  background: #fff;
  border-bottom: 1px solid var(--border);
  padding: 14px 24px;
  position: sticky;
  top: 0;
  z-index: 10;
}
.step {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 20px;
  color: var(--text-3);
  position: relative;
}
.step:not(:last-child)::after {
  content: '';
  position: absolute;
  right: -14px;
  top: 50%;
  width: 28px;
  height: 1px;
  background: var(--border);
}
.step-dot {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  border: 1.5px solid var(--border);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  background: #fff;
}
.step.active { color: var(--primary); font-weight: 600; }
.step.active .step-dot { border-color: var(--primary); background: var(--primary); color: #fff; }
.step.done { color: var(--accent); }
.step.done .step-dot { border-color: var(--accent); background: var(--accent); color: #fff; }
.step-label { font-size: 13px; white-space: nowrap; }
</style>
