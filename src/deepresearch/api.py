"""FastAPI 后端：为前端页面提供追问、深度研究、进度查询接口

启动方式：uv run uvicorn deepresearch.api:app --port 8000
"""
import asyncio
import logging
import uuid
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .config import Config
from .deep_research import (
    AIClient,
    FirecrawlApp,
    ResearchProgress,
    deep_research,
    write_final_report,
)
from .feedback import generate_feedback
from .prompts import get_research_system_prompt, get_feedback_system_prompt

# 配置日志（需在包内模块导入语句之前调用，保证本文件的日志格式生效）
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = FastAPI(title="深度研究 API")

# ===== 配置 =====

FIRECRAWL_BASE_URL = "https://api.firecrawl.dev"
AI_MODEL = "deepseek-chat"
AI_BASE_URL = "https://api.deepseek.com"


# ===== 请求/响应模型 =====

class FeedbackRequest(BaseModel):
    """生成追问问题的请求"""
    query: str
    num_questions: int = 3


class FeedbackResponse(BaseModel):
    """生成追问问题的响应"""
    questions: List[str]


class ResearchRequest(BaseModel):
    """启动深度研究的请求"""
    query: str
    breadth: int = 4
    depth: int = 2


class TaskStatus(BaseModel):
    """研究任务状态（前端轮询用）"""
    taskId: Optional[str] = None     # 任务 ID（前端轮询进度用）
    status: str = "running"          # running / done / error
    progress: Optional[dict] = None  # ResearchProgress 的字段快照
    learnings: List[str] = []
    visitedUrls: List[str] = []
    report: str = ""
    error: str = ""


# ===== 任务存储（内存态，进程重启即清空）=====

_tasks: Dict[str, dict] = {}


def _get_ai_client() -> AIClient:
    """构造 AI 客户端（与 run.py 相同的 DeepSeek 配置）"""
    return AIClient(api_key=Config.DEEPSEEK_API_KEY or "", model=AI_MODEL, base_url=AI_BASE_URL)


# ===== 接口 =====

@app.get("/api/health")
async def health():
    """健康检查"""
    return {"status": "ok"}


@app.post("/api/feedback", response_model=FeedbackResponse)
async def feedback(req: FeedbackRequest):
    """生成澄清问题（第一步：追问）"""
    if not Config.DEEPSEEK_API_KEY:
        raise HTTPException(status_code=500, detail="缺少 DEEPSEEK_API_KEY，请检查 .env 配置")

    ai_client = _get_ai_client()
    questions = await generate_feedback(
        query=req.query,
        ai_client=ai_client,
        system_prompt_text=get_feedback_system_prompt(),
        num_questions=req.num_questions,
    )
    return FeedbackResponse(questions=questions)


@app.post("/api/research", response_model=TaskStatus)
async def start_research(req: ResearchRequest):
    """启动深度研究后台任务，立即返回任务 ID（前端轮询进度）"""
    if not Config.FIRECRAWL_KEY or not Config.DEEPSEEK_API_KEY:
        raise HTTPException(status_code=500, detail="缺少 API key，请检查 .env 中的 FIRECRAWL_KEY 和 DEEPSEEK_API_KEY")

    task_id = uuid.uuid4().hex[:12]
    _tasks[task_id] = {
        "status": "running",
        "progress": {},
        "learnings": [],
        "visitedUrls": [],
        "report": "",
        "error": "",
    }

    async def run_task():
        """后台执行深度研究，结果写入任务存储"""
        try:
            firecrawl = FirecrawlApp(api_key=Config.FIRECRAWL_KEY, api_url=FIRECRAWL_BASE_URL)
            ai_client = _get_ai_client()
            system_prompt = get_research_system_prompt()

            result = await deep_research(
                query=req.query,
                breadth=req.breadth,
                depth=req.depth,
                firecrawl=firecrawl,
                ai_client=ai_client,
                system_prompt=system_prompt,
                on_progress=lambda p: _tasks[task_id].update(progress=p.model_dump()),
            )

            report = await write_final_report(
                prompt=req.query,
                learnings=result.learnings,
                visited_urls=result.visitedUrls,
                ai_client=ai_client,
                system_prompt=system_prompt,
            )

            _tasks[task_id].update(
                status="done",
                learnings=result.learnings,
                visitedUrls=result.visitedUrls,
                report=report,
            )
            logger.info(f"研究任务 {task_id} 完成，共 {len(result.learnings)} 条学习成果")
        except Exception as e:
            logger.error(f"研究任务 {task_id} 失败: {e}")
            _tasks[task_id].update(status="error", error=str(e))

    _tasks[task_id]["taskId"] = task_id
    asyncio.create_task(run_task())
    return _tasks[task_id]


@app.get("/api/research/{task_id}", response_model=TaskStatus)
async def get_research_status(task_id: str):
    """查询研究任务状态（前端轮询）"""
    task = _tasks.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task
