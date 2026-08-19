<template>
  <div class="page">
    <!-- 第四页：研究报告 -->
    <div class="report-head">
      <div>
        <h1>研究报告</h1>
        <p class="subtitle">基于 {{ store.learnings.length }} 条学习成果生成的 Markdown 报告</p>
      </div>
      <div class="actions">
        <button class="btn" @click="downloadMarkdown">下载 Markdown</button>
        <button class="btn" @click="printReport">打印 / 导出 PDF</button>
        <button class="btn btn-primary" @click="startNew">开始新研究</button>
      </div>
    </div>

    <div v-if="store.report" class="card report-body">
      <!-- eslint-disable-next-line vue/no-v-html：报告为后端生成的受信任 Markdown -->
      <div class="markdown" v-html="rendered"></div>
    </div>

    <div v-else class="card">
      <div class="banner banner-error">报告为空，可能研究尚未完成或已出错。</div>
      <div class="actions">
        <button class="btn" @click="router.push({ name: 'progress' })">返回进度页</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { marked } from 'marked'
import { useResearchStore } from '../stores/research'

const store = useResearchStore()
const router = useRouter()

// 后端生成的是受信任的 Markdown，直接用 marked 渲染
const rendered = computed(() => marked.parse(store.report || ''))

function downloadMarkdown() {
  const blob = new Blob([store.report], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = '研究报告.md'
  a.click()
  URL.revokeObjectURL(url)
}

function printReport() {
  // 打开打印窗口，浏览器可另存为 PDF
  const win = window.open('', '_blank')
  if (!win) return alert('浏览器拦截了弹窗，请允许后重试')
  win.document.write(`
    <html><head><meta charset="utf-8"><title>研究报告</title>
    <style>
      body { font-family: 'PingFang SC', 'Microsoft YaHei', sans-serif; max-width: 800px; margin: 32px auto; padding: 0 24px; line-height: 1.7; color: #1d2939; }
      h1 { font-size: 24px; } h2 { font-size: 20px; border-bottom: 1px solid #e4e9f2; padding-bottom: 6px; }
      code, pre { background: #f3f6fa; border-radius: 6px; } pre { padding: 12px; overflow-x: auto; }
      blockquote { border-left: 3px solid #3159c7; margin: 0; padding-left: 12px; color: #667085; }
      table { border-collapse: collapse; width: 100%; }
      td, th { border: 1px solid #e4e9f2; padding: 6px 10px; }
      a { color: #3159c7; }
    </style></head><body>${rendered.value}</body></html>
  `)
  win.document.close()
  win.print()
}

function startNew() {
  store.reset()
  router.push({ name: 'home' })
}
</script>

<style scoped>
.report-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  flex-wrap: wrap;
}
.actions { display: flex; gap: 10px; flex-wrap: wrap; }

/* ===== Markdown 排版 ===== */
.markdown :deep(h1) { font-size: 22px; margin: 16px 0 10px; }
.markdown :deep(h2) { font-size: 18px; margin: 20px 0 8px; border-bottom: 1px solid var(--border); padding-bottom: 6px; }
.markdown :deep(h3) { font-size: 15px; margin: 16px 0 6px; }
.markdown :deep(p) { margin: 8px 0; }
.markdown :deep(ul), .markdown :deep(ol) { padding-left: 22px; margin: 8px 0; }
.markdown :deep(li) { margin: 4px 0; }
.markdown :deep(a) { color: var(--primary); }
.markdown :deep(blockquote) { border-left: 3px solid var(--primary); margin: 10px 0; padding: 4px 12px; color: var(--text-3); background: var(--bg); border-radius: 0 8px 8px 0; }
.markdown :deep(code) { background: var(--bg); border-radius: 4px; padding: 2px 5px; font-size: 13px; }
.markdown :deep(pre) { background: var(--bg); border-radius: 8px; padding: 12px; overflow-x: auto; margin: 10px 0; }
.markdown :deep(pre code) { padding: 0; background: transparent; }
.markdown :deep(table) { border-collapse: collapse; width: 100%; margin: 10px 0; }
.markdown :deep(td), .markdown :deep(th) { border: 1px solid var(--border); padding: 6px 10px; text-align: left; }
.markdown :deep(strong) { font-weight: 600; }
</style>
