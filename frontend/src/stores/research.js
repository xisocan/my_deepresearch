import { defineStore } from 'pinia'

// 跨页面共享的研究状态（首页 → 追问 → 进度 → 报告 四页共用）
export const useResearchStore = defineStore('research', {
  state: () => ({
    query: '',          // 首页输入的研究主题
    breadth: 4,         // 研究广度
    depth: 2,           // 研究深度
    questions: [],      // 追问问题列表
    answers: [],        // 追问回答（与 questions 一一对应）
    taskId: null,       // 后端研究任务 ID
    status: 'idle',     // idle / asking / ready / running / done / error
    progress: {},       // 进度快照（深度、查询数等）
    learnings: [],      // 学习成果
    visitedUrls: [],    // 访问的 URL
    report: '',         // 最终报告 Markdown
    error: '',          // 错误信息
    _pollTimer: null,   // 轮询定时器句柄
  }),

  actions: {
    /** 第一步：生成追问问题 */
    async requestFeedback() {
      this.status = 'asking'
      const res = await fetch('/api/feedback', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: this.query, num_questions: 3 }),
      })
      if (!res.ok) {
        const detail = await res.json().catch(() => ({}))
        throw new Error(detail.detail || `追问生成失败（${res.status}）`)
      }
      const data = await res.json()
      this.questions = data.questions
      this.answers = data.questions.map(() => '')
      this.status = 'ready'
    },

    /** 第二步：启动深度研究后台任务 */
    async startResearch() {
      // 组合初始查询 + 追问问答，交给研究引擎
      const qaText = this.questions.length
        ? this.questions.map((q, i) => `Q: ${q}\nA: ${this.answers[i] || '（未回答）'}`).join('\n')
        : ''
      const combinedQuery = qaText
        ? `初始查询: ${this.query}\n后续问题与回答:\n${qaText}`
        : this.query

      const res = await fetch('/api/research', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query: combinedQuery,
          breadth: this.breadth,
          depth: this.depth,
        }),
      })
      if (!res.ok) {
        const detail = await res.json().catch(() => ({}))
        throw new Error(detail.detail || `启动研究失败（${res.status}）`)
      }
      const data = await res.json()
      this.taskId = data.taskId
      this.status = 'running'
      this._applyTask(data)
    },

    /** 轮询任务进度（进度页调用） */
    startPolling() {
      this.stopPolling()
      this._pollTimer = setInterval(() => this.pollStatus(), 2000)
      return this.pollStatus()
    },

    stopPolling() {
      if (this._pollTimer) {
        clearInterval(this._pollTimer)
        this._pollTimer = null
      }
    },

    async pollStatus() {
      if (!this.taskId) return
      const res = await fetch(`/api/research/${this.taskId}`)
      if (!res.ok) return
      const data = await res.json()
      this._applyTask(data)
      if (data.status === 'done' || data.status === 'error') {
        this.stopPolling()
      }
      return data
    },

    /** 应用后端任务快照到本地状态 */
    _applyTask(task) {
      if (task.status) this.status = task.status
      if (task.progress) this.progress = task.progress
      if (task.learnings) this.learnings = task.learnings
      if (task.visitedUrls) this.visitedUrls = task.visitedUrls
      if (task.report) this.report = task.report
      if (task.error) this.error = task.error
    },

    /** 开始新一轮研究 */
    reset() {
      this.stopPolling()
      this.query = ''
      this.questions = []
      this.answers = []
      this.taskId = null
      this.status = 'idle'
      this.progress = {}
      this.learnings = []
      this.visitedUrls = []
      this.report = ''
      this.error = ''
    },
  },
})
