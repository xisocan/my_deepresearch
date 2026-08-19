import json
import logging
from typing import List, Optional
from pydantic import BaseModel, Field
from openai import OpenAI

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ===== 数据模型 =====

class FeedbackQuestions(BaseModel):
    """反馈问题数据模型"""
    questions: List[str] = Field(
        description="用于澄清研究方向的后续问题列表"
    )


# ===== AI 客户端 =====

class AIClient:
    """AI 客户端封装"""
    
    def __init__(self, api_key: str = "", model: str = "gpt-4-turbo", base_url: Optional[str] = None):
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model
    
    def generate_object(
        self, 
        system: str, 
        prompt: str, 
        schema: type,
        timeout: int = 60000
    ) -> BaseModel:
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
            {
                "role": "user", 
                "content": f"{prompt}\n\n请严格按照以下 JSON 格式返回结果:\n{schema_description}"
            }
        ]
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                response_format={"type": "json_object"},
                temperature=0.7,
                timeout=timeout / 1000
            )
            
            content = response.choices[0].message.content
            
            # 解析 JSON 并转换为 Pydantic 模型
            try:
                data = json.loads(content)
                return schema(**data)
            except json.JSONDecodeError as e:
                logger.error(f"JSON 解析失败: {e}, 内容: {content}")
                raise
            except Exception as e:
                logger.error(f"模型验证失败: {e}, 数据: {data}")
                raise
                
        except Exception as e:
            logger.error(f"AI 调用失败: {e}")
            raise
    
    def _build_schema_description(self, schema: type) -> str:
        """构建 schema 描述字符串"""
        if hasattr(schema, "model_fields"):
            fields = []
            for name, field in schema.model_fields.items():
                # 获取字段类型名称
                field_type = field.annotation.__name__ if hasattr(field.annotation, "__name__") else str(field.annotation)
                # 获取字段描述
                description = field.description or ""
                fields.append(f'  "{name}": <{field_type}>  // {description}')
            
            return "{\n" + "\n".join(fields) + "\n}"
        return "{}"


# ===== 核心函数 =====

async def generate_feedback(
    query: str,
    ai_client: AIClient,
    system_prompt_text: str,
    num_questions: int = 3
) -> List[str]:
    """
    根据用户查询生成后续问题，以澄清研究方向
    
    Args:
        query: 用户的原始查询
        ai_client: AI 客户端实例
        system_prompt_text: 系统提示词文本
        num_questions: 最大生成问题数量，默认为 3
    
    Returns:
        后续问题列表，最多 num_questions 个
    
    Example:
        >>> questions = await generate_feedback(
        ...     query="量子计算在药物发现中的应用",
        ...     ai_client=ai_client,
        ...     system_prompt_text="你是一位资深研究员..."
        ... )
        >>> print(questions)
        ['你关注的是量子硬件还是量子算法？', 
         '你希望了解理论进展还是实际应用案例？',
         '是否有特定的药物靶点或疾病领域你特别感兴趣？']
    """
    # 构建提示词
    prompt = f"""根据用户提供的以下查询，提出一些后续问题来澄清研究方向。最多返回 {num_questions} 个问题，但如果原始查询已经很清晰，可以返回更少:

<query>{query}</query>"""
    
    # 调用 AI 生成问题
    result = ai_client.generate_object(
        system=system_prompt_text,
        prompt=prompt,
        schema=FeedbackQuestions
    )
    
    # 限制返回数量
    questions = result.questions[:num_questions]
    
    logger.info(f"为查询 '{query}' 生成了 {len(questions)} 个后续问题")
    for i, q in enumerate(questions, 1):
        logger.info(f"  问题 {i}: {q}")
    
    return questions


# ===== 同步版本（可选）=====

def generate_feedback_sync(
    query: str,
    ai_client: AIClient,
    system_prompt_text: str,
    num_questions: int = 3
) -> List[str]:
    """
    generate_feedback 的同步版本
    
    Args:
        query: 用户的原始查询
        ai_client: AI 客户端实例
        system_prompt_text: 系统提示词文本
        num_questions: 最大生成问题数量
    
    Returns:
        后续问题列表
    """
    import asyncio
    
    async def run():
        return await generate_feedback(
            query=query,
            ai_client=ai_client,
            system_prompt_text=system_prompt_text,
            num_questions=num_questions
        )
    
    return asyncio.run(run())


# ===== 使用示例 =====

async def example_usage():
    """使用示例"""
    import os
    
    # 初始化 AI 客户端
    ai_client = AIClient(
        api_key=os.environ.get("OPENAI_API_KEY", "your-api-key"),
        model="gpt-4-turbo"
    )
    
    # 系统提示词（从 prompts 模块导入）
    # from deepresearch.prompts import get_feedback_system_prompt
    # system_prompt_text = get_feedback_system_prompt()
    
    # 这里使用一个简单的系统提示词示例
    system_prompt_text = "你是一位资深研究员，擅长帮助用户明确研究方向。"
    
    # 测试用例 1：模糊的查询
    print("=" * 50)
    print("测试 1: 模糊查询")
    questions1 = await generate_feedback(
        query="我想了解人工智能的最新发展",
        ai_client=ai_client,
        system_prompt_text=system_prompt_text,
        num_questions=3
    )
    print(f"生成的问题: {questions1}")
    
    # 测试用例 2：较清晰的查询
    print("\n" + "=" * 50)
    print("测试 2: 较清晰查询")
    questions2 = await generate_feedback(
        query="Transformer 架构在自然语言处理中的优势是什么？",
        ai_client=ai_client,
        system_prompt_text=system_prompt_text,
        num_questions=2
    )
    print(f"生成的问题: {questions2}")
    
    # 测试用例 3：非常清晰的查询（可能返回较少问题）
    print("\n" + "=" * 50)
    print("测试 3: 非常清晰的查询")
    questions3 = await generate_feedback(
        query="请比较 GPT-4 和 Claude 3 在代码生成任务上的性能差异",
        ai_client=ai_client,
        system_prompt_text=system_prompt_text,
        num_questions=5  # 即使设置了 5，如果查询清晰，可能返回更少
    )
    print(f"生成的问题: {questions3}")


# ===== 主函数 =====

if __name__ == "__main__":
    import asyncio
    asyncio.run(example_usage())