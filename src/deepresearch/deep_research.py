"""
其核心功能是：自动进行多轮、多层次的网络搜索和信息分析，最终生成结构化的研究报告。

简单来说，它模拟了一个人类研究员的工作流程：

提出初始问题
分解为多个搜索查询
搜索并阅读结果
提取关键信息
根据发现提出新的子问题
重复以上步骤，直到达到指定的深度
汇总所有发现，生成最终报告
"""
import os
import asyncio
import json
import logging
from datetime import datetime
from typing import Optional, List, Callable, get_args, get_origin
from dataclasses import dataclass, field
from concurrent.futures import ThreadPoolExecutor, as_completed

from pydantic import BaseModel, Field
from openai import OpenAI
import requests

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ===== 数据模型 =====

class SearchResult(BaseModel):
    """搜索结果数据模型"""
    url: str = ""
    markdown: str = ""
    title: str = ""


class SearchResponse(BaseModel):
    """搜索响应数据模型"""
    data: List[SearchResult] = Field(default_factory=list)
    success: bool = True


class SerpQuery(BaseModel):
    """SERP 查询数据模型"""
    query: str = Field(description="The SERP query")
    researchGoal: str = Field(default="", description="The goal of the research")


class ProcessedResult(BaseModel):
    """处理后的搜索结果"""
    learnings: List[str] = Field(default_factory=list)
    followUpQuestions: List[str] = Field(default_factory=list)


class ResearchProgress(BaseModel):
    """研究进度数据模型"""
    currentDepth: int = 0
    totalDepth: int = 0
    currentBreadth: int = 0
    totalBreadth: int = 0
    currentQuery: Optional[str] = None
    totalQueries: int = 0
    completedQueries: int = 0


class ResearchResult(BaseModel):
    """研究结果数据模型"""
    learnings: List[str] = Field(default_factory=list)
    visitedUrls: List[str] = Field(default_factory=list)


class FinalReport(BaseModel):
    """最终报告数据模型"""
    reportMarkdown: str = ""


class FinalAnswer(BaseModel):
    """最终答案数据模型"""
    exactAnswer: str = ""


# ===== 配置 =====

# 并发限制
CONCURRENCY_LIMIT = int(os.environ.get("FIRECRAWL_CONCURRENCY", "2"))

# Firecrawl 配置
FIRECRAWL_KEY = os.environ.get("FIRECRAWL_KEY", "")
FIRECRAWL_BASE_URL = os.environ.get("FIRECRAWL_BASE_URL", "https://api.firecrawl.dev")

# OpenAI 配置
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4-turbo")


# ===== Firecrawl 客户端 =====

class FirecrawlApp:
    """Firecrawl API 客户端"""
    
    def __init__(self, api_key: str = "", api_url: str = "https://api.firecrawl.dev"):
        self.api_key = api_key
        self.api_url = api_url.rstrip("/")
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
    
    def search(self, query: str, timeout: int = 15000, limit: int = 5, 
               scrape_options: Optional[dict] = None) -> SearchResponse:
        """
        执行搜索
        
        Args:
            query: 搜索查询
            timeout: 超时时间（毫秒）
            limit: 返回结果数量限制
            scrape_options: 抓取选项
        
        Returns:
            搜索结果
        """
        url = f"{self.api_url}/v1/search"
        
        payload = {
            "query": query,
            "limit": limit,
            "timeout": timeout
        }
        
        if scrape_options:
            payload["scrapeOptions"] = scrape_options
        
        if not self.api_key:
            logger.error("未配置 FIRECRAWL_KEY，无法执行搜索")
            return SearchResponse(success=False)

        try:
            response = requests.post(
                url,
                headers=self.headers,
                json=payload,
                timeout=timeout / 1000 + 5  # 转换为秒并增加缓冲
            )
            response.raise_for_status()
            data = response.json()
            
            # 解析响应
            results = []
            for item in data.get("data", []):
                results.append(SearchResult(
                    url=item.get("url", ""),
                    markdown=item.get("markdown", ""),
                    title=item.get("title", "")
                ))
            
            return SearchResponse(data=results, success=True)
        
        except requests.exceptions.Timeout:
            logger.warning(f"搜索超时: {query}")
            return SearchResponse(success=False)
        except Exception as e:
            logger.error(f"搜索失败: {query}, 错误: {e}")
            return SearchResponse(success=False)


# ===== AI 客户端 =====

class AIClient:
    """AI 客户端封装"""
    
    def __init__(self, api_key: str = "", model: str = "gpt-4-turbo", base_url: Optional[str] = None):
        self.client = OpenAI(api_key=api_key or OPENAI_API_KEY, base_url=base_url)
        self.model = model
    
    def generate_object(self, system: str, prompt: str, schema: type, 
                        timeout: int = 60000) -> BaseModel:
        """
        生成结构化对象
        
        Args:
            system: 系统提示词
            prompt: 用户提示词
            schema: 输出模型类
            timeout: 超时时间（毫秒）
        
        Returns:
            生成的结构化对象
        """
        # 构建 schema 描述
        schema_description = self._build_schema_description(schema)
        
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": f"{prompt}\n\n请严格按照以下 JSON 格式返回结果:\n{schema_description}"}
        ]
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            response_format={"type": "json_object"},
            temperature=0.7,
            timeout=timeout / 1000
        )
        
        content = response.choices[0].message.content
        
        # 解析 JSON 并转换为 Pydantic 模型
        data = {}
        try:
            data = json.loads(content)
            return schema(**data)
        except Exception as e:
            # 容错：AI 偶尔会把 List[模型] 输出成纯字符串数组，尝试自动包装
            coerced = self._coerce_plain_strings(data, schema)
            if coerced is not None:
                logger.warning("AI 返回了字符串数组，已自动包装成模型对象")
                return coerced
            logger.error(f"解析 AI 响应失败: {e}, 内容: {content}")
            raise

    def _coerce_plain_strings(self, data: dict, schema: type):
        """把字符串数组字段包装成模型对象（AI 未按嵌套结构输出时的兜底）"""
        try:
            for name, field in schema.model_fields.items():
                value = data.get(name)
                inner = field.annotation
                # 仅处理 List[BaseModel] 类型的字段
                if get_origin(inner) is list and isinstance(value, list):
                    item_type = get_args(inner)[0]
                    if isinstance(item_type, type) and issubclass(item_type, BaseModel):
                        wrapped = []
                        for item in value:
                            if isinstance(item, str):
                                # 用模型第一个字段承载字符串（如 SerpQuery.query），其余字段取默认值
                                first_field = next(iter(item_type.model_fields))
                                wrapped.append(item_type(**{first_field: item}))
                            else:
                                wrapped.append(item)
                        data[name] = wrapped
            return schema(**data)
        except Exception:
            return None
    
    def _build_schema_description(self, schema: type) -> str:
        """构建 schema 描述字符串（递归展开嵌套模型，让 AI 看到完整字段结构）"""
        def render(model: type) -> str:
            if not hasattr(model, "model_fields"):
                return "{}"
            lines = []
            for name, field in model.model_fields.items():
                description = field.description or ""
                inner = field.annotation
                if get_origin(inner) is list:
                    # List[模型] 或 List[str] 等
                    item_type = get_args(inner)[0]
                    if isinstance(item_type, type) and issubclass(item_type, BaseModel):
                        lines.append(f'  "{name}": [\n{render(item_type)}\n  ]  // {description}')
                    else:
                        type_name = item_type.__name__ if hasattr(item_type, "__name__") else str(item_type)
                        lines.append(f'  "{name}": [<{type_name}>]  // {description}')
                elif isinstance(inner, type) and issubclass(inner, BaseModel):
                    # 嵌套模型
                    lines.append(f'  "{name}": {render(inner)}  // {description}')
                else:
                    type_name = inner.__name__ if hasattr(inner, "__name__") else str(inner)
                    lines.append(f'  "{name}": <{type_name}>  // {description}')
            return "{\n" + "\n".join(lines) + "\n}"

        return render(schema)


# ===== 工具函数 =====

def log(*args):
    """日志输出"""
    logger.info(" ".join(str(arg) for arg in args))


def trim_prompt(text: str, max_length: int = 25000) -> str:
    """截断提示词到指定长度"""
    if len(text) > max_length:
        return text[:max_length] + "..."
    return text


def compact(items: list) -> list:
    """过滤空值"""
    return [item for item in items if item]


# ===== 核心功能函数 =====

async def generate_serp_queries(
    query: str,
    ai_client: AIClient,
    system_prompt: str,
    num_queries: int = 3,
    learnings: Optional[List[str]] = None
) -> List[SerpQuery]:
    """
    生成 SERP 查询
    
    Args:
        query: 用户查询
        ai_client: AI 客户端
        system_prompt: 系统提示词
        num_queries: 生成查询数量
        learnings: 之前的学习成果
    
    Returns:
        SERP 查询列表
    """
    learnings_text = ""
    if learnings:
        learnings_text = f"\n\n以下是之前研究的学习成果，用于生成更具体的查询:\n" + "\n".join(learnings)
    
    prompt = f"""根据用户提供的提示词，生成一系列 SERP 查询来研究该主题。最多返回 {num_queries} 个查询，但如果原始提示词已经很清晰，可以返回更少。确保每个查询都是唯一的且不相似:

<prompt>{query}</prompt>{learnings_text}"""
    
    # 定义查询模型
    class QueriesResponse(BaseModel):
        queries: List[SerpQuery] = Field(description=f"SERP 查询列表，最多 {num_queries} 个")
    
    res = ai_client.generate_object(
        system=system_prompt,
        prompt=prompt,
        schema=QueriesResponse
    )
    
    log(f"创建了 {len(res.queries)} 个查询", [q.query for q in res.queries])
    
    return res.queries[:num_queries]


async def process_serp_result(
    query: str,
    result: SearchResponse,
    ai_client: AIClient,
    system_prompt: str,
    num_learnings: int = 3,
    num_follow_up_questions: int = 3
) -> ProcessedResult:
    """
    处理搜索结果
    
    Args:
        query: 搜索查询
        result: 搜索结果
        ai_client: AI 客户端
        system_prompt: 系统提示词
        num_learnings: 学习成果数量
        num_follow_up_questions: 后续问题数量
    
    Returns:
        处理后的结果
    """
    contents = compact([item.markdown for item in result.data if item.markdown])
    contents = [trim_prompt(content, 25000) for content in contents]

    if not contents:
        log(f"查询 {query} 未获得可用内容，跳过 AI 处理")
        return ProcessedResult(learnings=[], followUpQuestions=[])

    log(f"执行查询: {query}, 找到 {len(contents)} 个内容")
    
    contents_text = "\n".join([
        f"<content>\n{content}\n</content>" 
        for content in contents
    ])
    
    prompt = trim_prompt(f"""根据以下 SERP 搜索结果的内容，针对查询 <query>{query}</query>，生成一系列学习成果。最多返回 {num_learnings} 个学习成果，但如果内容已经很清晰，可以返回更少。确保每个学习成果都是唯一的且不相似。学习成果应该简洁明了，尽可能详细和信息密集。确保包含任何实体（如人物、地点、公司、产品、事物等）以及任何精确的指标、数字或日期。这些学习成果将用于进一步研究该主题。

<contents>{contents_text}</contents>""")
    
    # 定义学习成果模型
    class LearningsResponse(BaseModel):
        learnings: List[str] = Field(description=f"学习成果列表，最多 {num_learnings} 个")
        followUpQuestions: List[str] = Field(description=f"后续问题列表，最多 {num_follow_up_questions} 个")
    
    res = ai_client.generate_object(
        system=system_prompt,
        prompt=prompt,
        schema=LearningsResponse
    )
    
    log(f"创建了 {len(res.learnings)} 个学习成果", res.learnings)
    
    return ProcessedResult(
        learnings=res.learnings[:num_learnings],
        followUpQuestions=res.followUpQuestions[:num_follow_up_questions]
    )


async def write_final_report(
    prompt: str,
    learnings: List[str],
    visited_urls: List[str],
    ai_client: AIClient,
    system_prompt: str
) -> str:
    """
    生成最终报告
    
    Args:
        prompt: 用户提示词
        learnings: 学习成果
        visited_urls: 访问过的 URL
        ai_client: AI 客户端
        system_prompt: 系统提示词
    
    Returns:
        最终报告 Markdown
    """
    learnings_string = "\n".join([
        f"<learning>\n{learning}\n</learning>" 
        for learning in learnings
    ])
    
    prompt_text = trim_prompt(f"""根据用户提供的提示词，使用研究中的学习成果撰写一份关于该主题的最终报告。尽可能详细，目标 3 页或更多，包含所有研究学习成果:

<prompt>{prompt}</prompt>

以下是之前研究的所有学习成果:

<learnings>
{learnings_string}
</learnings>""")
    
    res = ai_client.generate_object(
        system=system_prompt,
        prompt=prompt_text,
        schema=FinalReport
    )
    
    # 添加来源 URL 部分
    urls_section = f"\n\n## 来源\n\n" + "\n".join([f"- {url}" for url in visited_urls])
    
    return res.reportMarkdown + urls_section


async def write_final_answer(
    prompt: str,
    learnings: List[str],
    ai_client: AIClient,
    system_prompt: str
) -> str:
    """
    生成最终答案
    
    Args:
        prompt: 用户提示词
        learnings: 学习成果
        ai_client: AI 客户端
        system_prompt: 系统提示词
    
    Returns:
        最终答案
    """
    learnings_string = "\n".join([
        f"<learning>\n{learning}\n</learning>" 
        for learning in learnings
    ])
    
    prompt_text = trim_prompt(f"""根据用户提供的提示词，使用研究中的学习成果撰写关于该主题的最终答案。遵循提示词中指定的格式。不要闲聊或包含除答案之外的任何其他文本。保持答案尽可能简洁 - 通常应该只有几个词或最多一句话。尝试遵循提示词中指定的格式（例如，如果提示词使用 LaTeX，答案应该是 LaTeX 格式。如果提示词给出多个答案选项，答案应该是其中一个选项）。

<prompt>{prompt}</prompt>

以下是关于该主题的研究学习成果，可用于帮助回答提示词:

<learnings>
{learnings_string}
</learnings>""")
    
    res = ai_client.generate_object(
        system=system_prompt,
        prompt=prompt_text,
        schema=FinalAnswer
    )
    
    return res.exactAnswer


async def deep_research(
    query: str,
    breadth: int,
    depth: int,
    firecrawl: FirecrawlApp,
    ai_client: AIClient,
    system_prompt: str,
    learnings: Optional[List[str]] = None,
    visited_urls: Optional[List[str]] = None,
    on_progress: Optional[Callable[[ResearchProgress], None]] = None
) -> ResearchResult:
    """
    深度研究主函数
    
    Args:
        query: 查询
        breadth: 广度（每层查询数量）
        depth: 深度（递归层数）
        firecrawl: Firecrawl 客户端
        ai_client: AI 客户端
        system_prompt: 系统提示词
        learnings: 初始学习成果
        visited_urls: 已访问的 URL
        on_progress: 进度回调函数
    
    Returns:
        研究结果
    """
    learnings = learnings or []
    visited_urls = visited_urls or []
    
    progress = ResearchProgress(
        currentDepth=depth,
        totalDepth=depth,
        currentBreadth=breadth,
        totalBreadth=breadth,
        totalQueries=0,
        completedQueries=0
    )
    
    def report_progress(update: dict):
        for key, value in update.items():
            setattr(progress, key, value)
        if on_progress:
            on_progress(progress)
    
    # 生成 SERP 查询
    serp_queries = await generate_serp_queries(
        query=query,
        ai_client=ai_client,
        system_prompt=system_prompt,
        learnings=learnings,
        num_queries=breadth
    )
    
    report_progress({
        "totalQueries": len(serp_queries),
        "currentQuery": serp_queries[0].query if serp_queries else None
    })
    
    # 使用信号量控制并发
    semaphore = asyncio.Semaphore(CONCURRENCY_LIMIT)
    
    async def process_query(serp_query: SerpQuery) -> ResearchResult:
        async with semaphore:
            try:
                # 执行搜索
                result = await asyncio.to_thread(
                    firecrawl.search,
                    serp_query.query,
                    timeout=15000,
                    limit=5,
                    scrape_options={"formats": ["markdown"]}
                )

                if not result.success:
                    log(f"搜索失败，跳过该查询: {serp_query.query}")
                    return ResearchResult(learnings=[], visitedUrls=[])

                # 收集 URL
                new_urls = compact([item.url for item in result.data])
                new_breadth = max(1, breadth // 2)
                new_depth = depth - 1
                
                # 处理搜索结果
                new_learnings = await process_serp_result(
                    query=serp_query.query,
                    result=result,
                    ai_client=ai_client,
                    system_prompt=system_prompt,
                    num_follow_up_questions=new_breadth
                )
                
                all_learnings = learnings + new_learnings.learnings
                all_urls = visited_urls + new_urls
                
                if new_depth > 0:
                    log(f"深入研究，广度: {new_breadth}, 深度: {new_depth}")
                    
                    report_progress({
                        "currentDepth": new_depth,
                        "currentBreadth": new_breadth,
                        "completedQueries": progress.completedQueries + 1,
                        "currentQuery": serp_query.query
                    })
                    
                    next_query = f"""
                    之前的研究目标: {serp_query.researchGoal}
                    后续研究方向: {chr(10).join(new_learnings.followUpQuestions)}
                    """.strip()
                    
                    return await deep_research(
                        query=next_query,
                        breadth=new_breadth,
                        depth=new_depth,
                        firecrawl=firecrawl,
                        ai_client=ai_client,
                        system_prompt=system_prompt,
                        learnings=all_learnings,
                        visited_urls=all_urls,
                        on_progress=on_progress
                    )
                else:
                    report_progress({
                        "currentDepth": 0,
                        "completedQueries": progress.completedQueries + 1,
                        "currentQuery": serp_query.query
                    })
                    return ResearchResult(
                        learnings=all_learnings,
                        visitedUrls=all_urls
                    )
                    
            except Exception as e:
                error_msg = str(e)
                if "Timeout" in error_msg:
                    log(f"查询超时: {serp_query.query}: {e}")
                else:
                    log(f"查询错误: {serp_query.query}: {e}")
                return ResearchResult(learnings=[], visitedUrls=[])
    
    # 并发执行所有查询
    tasks = [process_query(q) for q in serp_queries]
    results = await asyncio.gather(*tasks)
    
    # 合并结果
    all_learnings = list(set(
        learning for r in results for learning in r.learnings
    ))
    all_urls = list(set(
        url for r in results for url in r.visitedUrls
    ))
    
    return ResearchResult(learnings=all_learnings, visitedUrls=all_urls)


# ===== 主函数 =====

async def main():
    """主函数示例"""
    # 初始化客户端
    firecrawl = FirecrawlApp(
        api_key=FIRECRAWL_KEY,
        api_url=FIRECRAWL_BASE_URL
    )
    
    ai_client = AIClient(
        api_key=OPENAI_API_KEY,
        model=OPENAI_MODEL
    )
    
    # 系统提示词（从 prompts 模块导入）
    from deepresearch.prompts import get_research_system_prompt
    system_prompt_text = get_research_system_prompt()
    
    # 执行深度研究
    result = await deep_research(
        query="量子计算在药物发现领域的最新进展",
        breadth=3,
        depth=2,
        firecrawl=firecrawl,
        ai_client=ai_client,
        system_prompt=system_prompt_text,
        on_progress=lambda p: print(f"进度: {p}")
    )
    
    print(f"学习成果: {len(result.learnings)}")
    print(f"访问 URL: {len(result.visitedUrls)}")
    
    # 生成最终报告
    report = await write_final_report(
        prompt="量子计算在药物发现领域的最新进展",
        learnings=result.learnings,
        visited_urls=result.visitedUrls,
        ai_client=ai_client,
        system_prompt=system_prompt_text
    )
    
    print("\n=== 最终报告 ===\n")
    print(report)


if __name__ == "__main__":
    asyncio.run(main())