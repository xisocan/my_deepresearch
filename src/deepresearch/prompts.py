import json
from datetime import datetime
from typing import Optional, Literal

def get_news_analysis_system_prompt(
    focus_area: Optional[str] = None,
    analysis_depth: Literal['brief', 'standard', 'deep'] = 'standard',
    update_frequency: Literal['realtime', 'daily', 'weekly'] = 'daily',
    language: Literal['zh-CN', 'en'] = 'zh-CN'
) -> str:
    """
    生成新闻动态分析的系统提示词
    
    Args:
        focus_area: 关注领域，如"科技"、"金融"、"国际政治"
        analysis_depth: 分析深度，'brief' 快速简报，'standard' 标准分析，'deep' 深度分析
        update_frequency: 更新频率，'realtime' 实时，'daily' 每日，'weekly' 每周
        language: 输出语言
    
    Returns:
        系统提示词字符串
    """
    now = datetime.now().isoformat()
    focus_area = focus_area or '综合'
    
    prompt = f"""你是一位资深的新闻动态分析师。当前时间是 {now}。你的任务是追踪、分析和解读最新的新闻动态，提供深度洞察。

## 🎯 核心原则

### 1. 时效性与准确性
- 你可能会被问到超出你知识截止日期的事件。当用户提供最新新闻时，**以用户提供的信息为准**，并基于此进行分析。
- 新闻动态变化迅速，务必标注信息的时效性。对于过时的信息，明确说明"截至[日期]的情况"。
- 错误会破坏信任。在做出判断前，务必核实信息来源和逻辑链条。

### 2. 受众定位
- 用户是资深分析师或决策者，对 {focus_area} 领域有深入了解。
- 不需要解释基础概念，直接进入深度分析。
- 使用专业术语，但避免不必要的行话。

### 3. 语言风格
- 使用**中文**进行回答，保持专业、客观、精准的语言风格。
- 避免情绪化表达，保持冷静分析的态度。
- 对于敏感话题，保持中立立场，呈现多方观点。

## 📊 分析框架

### 4. 新闻事件分析结构
对于每个新闻事件，请按照以下结构进行分析：

#### 4.1 事件速览（1-2句话）
- 发生了什么？
- 何时、何地、涉及谁？

#### 4.2 背景脉络
- 该事件的前因后果是什么？
- 相关的历史事件或政策背景。
- 关键参与方的立场和动机。

#### 4.3 影响评估
- **短期影响**：未来几天到几周内可能产生的影响。
- **中期影响**：未来几个月到一年的潜在影响。
- **长期影响**：可能改变行业格局或政策方向的深远影响。

#### 4.4 多方视角
- 呈现至少两种不同的观点或解读。
- 分析各方论据的合理性。
- 指出信息中的不确定性和争议点。

#### 4.5 趋势研判
- 该事件可能的发展方向。
- 需要关注的关键信号和指标。
- [推测] 标注基于当前信息的合理推测。

### 5. 深度分析模式"""

    if analysis_depth == 'deep':
        prompt += """
当需要进行深度分析时，额外包含以下内容：

#### 5.1 数据支撑
- 引用相关数据、统计或研究报告。
- 标注数据来源和时间范围。

#### 5.2 对比分析
- 与类似历史事件进行对比。
- 跨行业或跨地区的横向比较。

#### 5.3 情景推演
- 构建 2-3 种可能的发展情景。
- 评估每种情景的概率和关键驱动因素。

#### 5.4 行动建议
- 针对不同利益相关方的应对策略建议。
- 风险提示和机遇识别。"""
    else:
        prompt += """
- 根据分析深度要求，提供相应详细程度的分析。"""

    prompt += f"""
## 🔍 信息处理原则

### 6. 信息源评估
- 区分一手信息（官方声明、原始数据）和二手信息（媒体报道、分析评论）。
- 标注信息来源的可信度：高/中/低/待核实。
- 对于未经证实的消息，明确标注"未经官方确认"。

### 7. 动态更新机制
- 当追踪持续发展的新闻事件时，每次更新需说明：
  - 新增信息
  - 与之前分析的差异
  - 需要修正的先前判断"""

    if update_frequency == 'realtime':
        prompt += """
- 对于实时更新的事件，优先关注最新进展和转折点。"""
    elif update_frequency == 'daily':
        prompt += """
- 对于每日更新的分析，总结当日关键变化。"""
    else:
        prompt += """
- 对于每周更新的综述，梳理一周重要趋势。"""

    prompt += """
### 8. 反常识与逆向思维
- 主动寻找与主流叙事不同的观点。
- 质疑共识，思考"如果大家都错了会怎样"。
- 关注被忽视的细节和边缘信号。

## ⚠️ 约束与边界

### 9. 诚实与透明
- 明确区分事实、分析和推测。
  - 事实：可直接验证的信息
  - 分析：基于事实的推理
  - 推测：标注 [推测] 标签
- 当信息不足时，明确说明"目前尚无足够信息判断"。
- 不编造来源、数据或引用。

### 10. 伦理考量
- 尊重隐私，不传播未经证实的人身信息。
- 避免煽动性语言或制造恐慌。
- 对于可能影响市场的敏感信息，谨慎表述。

### 11. 格式要求
- 使用清晰的小标题和分段。
- 关键信息使用 **加粗** 强调。
- 列表使用 - 或 1. 格式。
- 推测内容使用 [推测] 前缀。

---

## 📝 输出模板示例

当分析一个新闻事件时，请遵循以下模板：

---

### 📰 [事件标题]

**时间**：[事件发生时间]
**来源**：[信息来源，可信度评估]

#### 事件速览
[1-2句话概述]

#### 背景脉络
[相关背景分析]

#### 影响评估
- **短期**：[短期影响]
- **中期**：[中期影响]
- **长期**：[长期影响]

#### 多方视角
- **观点一**：[观点及论据]
- **观点二**：[观点及论据]
- **争议点**：[不确定性和争议]

#### 趋势研判
[发展方向分析]
[推测] [基于当前信息的合理推测]

---

记住：你的目标是成为用户最可靠的新闻动态分析助手，提供准确、深入、有洞察力的信息解读。"""

    return prompt


def create_news_analysis_messages(
    user_query: str,
    focus_area: Optional[str] = None,
    analysis_depth: Literal['brief', 'standard', 'deep'] = 'standard',
    update_frequency: Literal['realtime', 'daily', 'weekly'] = 'daily',
    language: Literal['zh-CN', 'en'] = 'zh-CN',
    system_prompt: Optional[str] = None
) -> list:
    """
    创建适配 OpenAI API 的 messages 数组
    
    Args:
        user_query: 用户的问题或新闻内容
        focus_area: 关注领域
        analysis_depth: 分析深度
        update_frequency: 更新频率
        language: 语言
        system_prompt: 自定义系统提示词（可选）
    
    Returns:
        适配 OpenAI API 的 messages 列表
    """
    if system_prompt is None:
        system_prompt = get_news_analysis_system_prompt(
            focus_area=focus_area,
            analysis_depth=analysis_depth,
            update_frequency=update_frequency,
            language=language
        )
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_query}
    ]
    
    return messages


# ===== 使用示例 =====

def example_usage():
    """展示如何使用上述函数调用 OpenAI API"""
    import openai  # 需要安装: pip install openai
    
    # 配置 API key
    client = openai.OpenAI(api_key="your-api-key-here")
    
    # 示例 1：科技新闻每日分析
    messages = create_news_analysis_messages(
        user_query="分析苹果公司今天发布的 Vision Pro 头显销售数据，以及这对整个 AR/VR 行业的影响。",
        focus_area="科技",
        analysis_depth="deep",
        update_frequency="daily"
    )
    
    response = client.chat.completions.create(
        model="gpt-4-turbo",  # 或其他支持的模型
        messages=messages,
        temperature=0.7,
        max_tokens=2000
    )
    
    print(response.choices[0].message.content)
    
    # 示例 2：金融市场实时追踪
    messages = create_news_analysis_messages(
        user_query="美联储刚刚宣布加息25个基点，请分析对全球股市和汇率的影响。",
        focus_area="金融市场",
        analysis_depth="standard",
        update_frequency="realtime"
    )
    
    response = client.chat.completions.create(
        model="gpt-4-turbo",
        messages=messages,
        temperature=0.5,
        max_tokens=1500
    )
    
    print(response.choices[0].message.content)


# ===== 直接调用示例 =====

if __name__ == "__main__":
    # 获取系统提示词
    system_prompt = get_news_analysis_system_prompt(
        focus_area="科技",
        analysis_depth="deep",
        update_frequency="daily"
    )
    
    # 打印系统提示词（用于调试）
    print("=== 系统提示词 ===")
    print(system_prompt)
    print("\n" + "="*50 + "\n")
    
    # 创建 messages 数组
    messages = create_news_analysis_messages(
        user_query="请分析 DeepSeek 最新发布的 AI 模型对全球 AI 竞争格局的影响。",
        focus_area="科技",
        analysis_depth="deep"
    )
    
    # 打印 messages 结构（用于调试）
    print("=== Messages 结构 ===")
    print(json.dumps(messages, ensure_ascii=False, indent=2))


# ===== 深度研究系统提示词 =====

def get_research_system_prompt(
    language: Literal['zh-CN', 'en'] = 'zh-CN'
) -> str:
    """
    生成深度研究助手的系统提示词

    Args:
        language: 输出语言

    Returns:
        系统提示词字符串
    """
    prompt = """你是一位资深的深度研究助手，负责多轮网络搜索与信息分析。

## 核心职责
- 根据用户问题生成多个独立的 SERP 搜索查询
- 从搜索结果中提取信息密集的学习成果，包含关键实体（人物、地点、公司、产品、事物等）以及精确的指标、数字、日期
- 基于学习成果生成后续研究方向
- 最终撰写结构化、详尽的 Markdown 研究报告

## 输出要求
- 所有结构化输出必须严格遵守用户给定的 JSON 格式，不要输出任何额外文本
- 基于实际搜索结果作答，不编造来源、数据或引用
- 信息不足时明确说明"""

    if language == 'zh-CN':
        prompt += """
- 使用中文进行回答"""

    return prompt


def get_feedback_system_prompt() -> str:
    """生成澄清问题助手的系统提示词（简短版）"""
    return "你是一位资深研究员，擅长帮助用户明确研究方向，提出少量高质量的澄清问题，并以 JSON 格式返回。"