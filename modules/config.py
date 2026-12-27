"""
配置模块（config = 集中存放全局设置的地方）

为什么需要它？
    1. 数据库密码、大模型 API Key 属于敏感信息，绝不能写死在业务代码里：
       - 代码要上传 git，一旦泄露密码就麻烦了
       - 每台电脑的 MySQL 密码都不一样，写死就没法在别人电脑上跑
       → 所以放进 .env 文件，每人一份，代码里只写"从 .env 读取"这个动作
    2. 各模块都要用到的公共设置（如模型名、最大轮数）集中在一处，
       改配置不用满工程找代码
"""
import os

from dotenv import load_dotenv
from openai import OpenAI

# 项目根目录 = 本文件所在目录(modules)的上一级
# 为什么动态计算而不是写死路径：把项目放哪个盘符都行
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 读取项目根目录下的 .env 文件，把里面的配置装进环境变量
load_dotenv(os.path.join(BASE_DIR, ".env"))


# ############################# 大模型配置 #############################
API_KEY = os.getenv("API_KEY", "")
BASE_URL = os.getenv("BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
TEXT_MODEL = os.getenv("TEXT_MODEL", "qwen3.8-flash")   # 文本模型
VL_MODEL = os.getenv("VL_MODEL", "qwen3.8-flash")   # 视觉模型（看图用）

# 用 OpenAI 官方 SDK 连接阿里云百炼（OpenAI 兼容协议）：
# SDK 不关心对面是谁，只认 base_url + api_key，这就是"兼容协议"的好处
client = OpenAI(api_key=API_KEY or "not-configured", base_url=BASE_URL)

# ############################# JWT 配置 #############################
JWT_SECRET = os.getenv("JWT_SECRET", "ai-interview-secret")
JWT_EXPIRE_HOURS = int(os.getenv("JWT_EXPIRE_HOURS", "24"))

# ############################# MySQL 配置 #############################
MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DB = os.getenv("MYSQL_DB", "ai_interview")

# ############################# Redis 配置 #############################
REDIS_HOST = os.getenv("REDIS_HOST", "127.0.0.1")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", "")
REDIS_DB = int(os.getenv("REDIS_DB", "1"))

# ############################# 业务配置 #############################
MAX_INTERVIEW_ROUNDS = int(os.getenv("MAX_INTERVIEW_ROUNDS", "20"))