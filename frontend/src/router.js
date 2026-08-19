import { createRouter, createWebHistory } from 'vue-router'
import HomeView from './views/HomeView.vue'
import QuestionsView from './views/QuestionsView.vue'
import ProgressView from './views/ProgressView.vue'
import ReportView from './views/ReportView.vue'

// 四个页面即研究流程的四步（meta.step 用于步骤指示器高亮）
const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: HomeView, meta: { step: 1, title: '输入主题' } },
    { path: '/questions', name: 'questions', component: QuestionsView, meta: { step: 2, title: '追问问题' } },
    { path: '/progress', name: 'progress', component: ProgressView, meta: { step: 3, title: '研究进度' } },
    { path: '/report', name: 'report', component: ReportView, meta: { step: 4, title: '研究报告' } },
  ],
})

export default router
