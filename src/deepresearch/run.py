import asyncio
import logging
import os
import sys
from .config import Config

# 配置日志（需在导入包内模块之前调用，保证本文件的日志格式生效）
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

from deepresearch.deep_research import (
    FirecrawlApp,
    AIClient,
    deep_research,
    write_final_report,
    write_final_answer,
)
from deepresearch.feedback import generate_feedback
from deepresearch.prompts import get_research_system_prompt, get_feedback_system_prompt


# ===== 配置 =====

FIRECRAWL_KEY = Config.FIRECRAWL_KEY
FIRECRAWL_BASE_URL = "https://api.firecrawl.dev"
AI_API_KEY = Config.DEEPSEEK_API_KEY
AI_BASE_URL = "https://api.deepseek.com"
AI_MODEL = "deepseek-chat"


# ===== 辅助函数 =====

def log(*args):
    """统一的日志输出函数"""
    message = " ".join(str(arg) for arg in args)
    logger.info(message)


def parse_int(value: str, default: int) -> int:
    """解析整数输入，失败时返回默认值"""
    try:
        return int(value)
    except ValueError:
        return default


# ===== 用户输入处理 =====

async def ask_question(prompt: str) -> str:
    """
    获取用户输入

    Args:
        prompt: 提示信息

    Returns:
        用户输入的内容
    """
    # 使用 asyncio 的事件循环来运行同步的 input 函数
    loop = asyncio.get_event_loop()
    answer = await loop.run_in_executor(None, lambda: input(prompt))
    return answer.strip()


# ===== 文件操作 =====

async def write_file(filename: str, content: str):
    """
    异步写入文件

    Args:
        filename: 文件名
        content: 文件内容
    """
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, lambda: open(filename, 'w', encoding='utf-8').write(content))
    logger.info(f"文件已保存: {filename}")


# ===== 主函数 =====

async def run():
    """
    深度研究助手的运行入口
    """
    # 校验 API key
    if not FIRECRAWL_KEY or not AI_API_KEY:
        logger.error("缺少 API key：请设置 FIRECRAWL_KEY 和 DEEPSEEK_API_KEY")
        sys.exit(1)

    # 构造客户端
    firecrawl = FirecrawlApp(
        api_key=FIRECRAWL_KEY,
        api_url=FIRECRAWL_BASE_URL
    )
    ai_client = AIClient(
        api_key=AI_API_KEY,
        model=AI_MODEL,
        base_url=AI_BASE_URL
    )
    system_prompt_text = get_research_system_prompt()

    print(f"使用模型: {ai_client.model}")
    print()

    # 获取初始查询
    initial_query = await ask_question("你想研究什么？\n")

    # 获取广度和深度参数
    breadth_input = await ask_question("输入研究广度（推荐 2-10，默认 4）：")
    breadth = parse_int(breadth_input, 4)

    depth_input = await ask_question("输入研究深度（推荐 1-5，默认 2）：")
    depth = parse_int(depth_input, 2)

    # 询问是否生成报告
    output_type = await ask_question("你想生成详细报告还是特定答案？（report/answer，默认 report）：")
    is_report = output_type.strip().lower() != 'answer'

    combined_query = initial_query

    if is_report:
        log("正在创建研究计划...")

        # 生成后续问题
        follow_up_questions = await generate_feedback(
            query=initial_query,
            ai_client=ai_client,
            system_prompt_text=get_feedback_system_prompt()
        )

        print("\n为了更好地了解你的研究需求，请回答以下问题：")

        # 收集后续问题的答案
        answers = []
        for i, question in enumerate(follow_up_questions):
            answer = await ask_question(f"\n{question}\n你的回答：")
            answers.append(answer)

        # 组合所有信息用于深度研究
        combined_query = f"""
初始查询: {initial_query}
后续问题与回答:
{chr(10).join([f"Q: {q}\nA: {a}" for q, a in zip(follow_up_questions, answers)])}
"""

    print("\n开始研究...\n")

    # 执行深度研究
    result = await deep_research(
        query=combined_query,
        breadth=breadth,
        depth=depth,
        firecrawl=firecrawl,
        ai_client=ai_client,
        system_prompt=system_prompt_text,
        on_progress=lambda p: log(f"进度: 深度 {p.currentDepth}/{p.totalDepth}, 完成查询 {p.completedQueries}/{p.totalQueries}")
    )

    learnings = result.learnings
    visited_urls = result.visitedUrls

    print(f"\n\n学习成果:\n\n{chr(10).join(learnings)}")
    print(f"\n\n访问的 URL ({len(visited_urls)}):\n\n{chr(10).join(visited_urls)}")
    print("\n正在撰写最终报告...")

    if is_report:
        # 生成最终报告
        report = await write_final_report(
            prompt=combined_query,
            learnings=learnings,
            visited_urls=visited_urls,
            ai_client=ai_client,
            system_prompt=system_prompt_text
        )

        # 保存报告
        await write_file('report.md', report)
        print(f"\n\n最终报告:\n\n{report}")
        print("\n报告已保存到 report.md")
    else:
        # 生成最终答案
        answer = await write_final_answer(
            prompt=combined_query,
            learnings=learnings,
            ai_client=ai_client,
            system_prompt=system_prompt_text
        )

        # 保存答案
        await write_file('answer.md', answer)
        print(f"\n\n最终答案:\n\n{answer}")
        print("\n答案已保存到 answer.md")


# ===== 程序入口 =====

def main() -> None:
    """程序入口"""
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        print("\n\n程序被用户中断")
        sys.exit(0)
    except Exception as e:
        logger.error(f"程序运行出错: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
