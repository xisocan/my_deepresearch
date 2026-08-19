from dotenv import load_dotenv
import os
from pathlib import Path

# 加载 .env 文件（从项目根目录）
env_path = Path(__file__).parent.parent.parent / '.env'
load_dotenv(env_path)

class Config:
    # API Keys
    DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")

    FIRECRAWL_KEY = os.getenv("FIRECRAWL_KEY")
