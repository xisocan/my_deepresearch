import os
import re
from openai import OpenAI
from .config import Config

# 默认模型（visit_llm 与 run.py 共用，修改此处即可全局生效）
DEFAULT_MODEL = "deepseek-chat"

_client = None


def get_client() -> OpenAI:
    """懒加载 OpenAI 客户端（避免导入时因缺少 API key 报错）"""
    global _client
    if _client is None:
        _client = OpenAI(
            api_key= Config.DEEPSEEK_API_KEY,
            base_url= "https://api.deepseek.com"
        )
    return _client

def visit_llm(
        prompt:str,
        system:str,
        model:str = DEFAULT_MODEL,
        temperature: float=0.7,
        max_tokens: int =4096,
        stream:bool = False
    ):
    messages = [
        {"role":"system","content":system},
        {"role":"user", "content":prompt}
    ]

    client = get_client()

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
        stream = stream
    )

    if stream:
        #流式
        full_text = ""
        for chunk in response:
            if chunk.choices[0].delta.content is not None:
                full_text += chunk.choices[0].delta.content
        return full_text
    else:
        #非流式
        return response.choices[0].message.content

if __name__ == "__main__":
    prompt = """
    请对文档中的内容，逐句解析，随机添加错误，错误类型包括:
    拼写错误: 音近字（的→地/得）、形近字（未→末）、同音字
    字词冗余: 随机重复插入高频字词（"的的"、"了了")
    字词缺失: 随机删除句子中的字词（尤其虚词、量词）
    字词乱序: 交换相邻字词位置
    语法错误: 基于规则替换：把字句/被字句误用、时态错误、主谓不一致
    标点错误: 随机替换/删除/添加标点符号

    随机抽取某些句子添加，不是所有的句子都添加。

    起始位置从1开始计算
    如果一个句子中出现多个错误，前面插入、删除字符会导致后面所有索引错位，从后往前替换。
    
    不连续的错误分开写,连续错误合并为一个span

    输出json格式的数据,示例:
    ###
    [
        {
            source:"我去超市之前，他已经回家了",
            target:"我去超巿之前，他以经回家了",
            edits:[
                {
                    "start":9,
                    "end": 10,
                    "original":"已",
                    "mistake":"以",
                    "type":"拼写错误"
                },
                {
                    "start":4,
                    "end": 5,
                    "original":"市",
                    "mistake":"巿",
                    "type":"拼写错误"
                }
            ]
        },
        {
            source:"他已经做完作业了",
            target:"他以经作完了作业了了",
            edits:[
                {
                    "start":9,
                    "end": 9,
                    "original":"了",
                    "mistake":"了了",
                    "type":"字词冗余"
                },
                {
                    "start":2,
                    "end": 5,
                    "original":"已经做",
                    "mistake":"以经作",
                    "type":"拼写错误"
                }

            ]
        }
    ]

    约束：所有的句子都要输出，不管有没有添加错误，没有添加错误的，edits留空
    """

    print(visit_llm(prompt,))


    