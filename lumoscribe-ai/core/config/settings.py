"""
系统设置
定义系统全局配置和常量
"""

import os
from pathlib import Path

# 加载 .env 文件中的环境变量
from dotenv import load_dotenv
load_dotenv()

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent.parent

# 调试模式
DEBUG = os.getenv("DEBUG", "false").lower() == "true"

# 数据库配置
DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    f"sqlite:///{PROJECT_ROOT}/lumoscribe.db"
)

# 日志配置
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = os.getenv("LOG_FILE", f"{PROJECT_ROOT}/logs/lumoscribe.log")
LOG_FORMAT = os.getenv("LOG_FORMAT", "%(asctime)s - %(name)s - %(levelname)s - %(message)s")
LOG_FILE_PATH = LOG_FILE
LOG_MAX_SIZE = int(os.getenv("LOG_MAX_SIZE", "10485760"))  # 10MB
LOG_BACKUP_COUNT = int(os.getenv("LOG_BACKUP_COUNT", "5"))

# API配置
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))
API_TITLE = os.getenv("API_TITLE", "Lumoscribe AI API")
API_DESCRIPTION = os.getenv("API_DESCRIPTION", "Lumoscribe AI - 智能文档生成平台")
API_VERSION = os.getenv("API_VERSION", "v1")

# CORS配置
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*").split(",")
CORS_ALLOW_CREDENTIALS = os.getenv("CORS_ALLOW_CREDENTIALS", "true").lower() == "true"
CORS_ALLOW_METHODS = os.getenv("CORS_ALLOW_METHODS", "GET,POST,PUT,DELETE,OPTIONS").split(",")
CORS_ALLOW_HEADERS = os.getenv("CORS_ALLOW_HEADERS", "*").split(",")

# 文档处理配置
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", "100"))  # MB
SUPPORTED_FILE_TYPES = os.getenv(
    "SUPPORTED_FILE_TYPES", 
    "pdf,docx,txt,md,html"
).split(",")

# 知识库配置
VECTOR_DIMENSION = int(os.getenv("VECTOR_DIMENSION", "1536"))
SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.8"))
MAX_RESULTS = int(os.getenv("MAX_RESULTS", "10"))

# 缓存配置
CACHE_ENABLED = os.getenv("CACHE_ENABLED", "true").lower() == "true"
CACHE_TTL = int(os.getenv("CACHE_TTL", "300"))  # seconds
CACHE_SIZE = int(os.getenv("CACHE_SIZE", "1000"))

# 性能配置
MAX_WORKERS = int(os.getenv("MAX_WORKERS", "4"))
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "32"))

# 安全配置
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-here")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

# 存储配置
STORAGE_PATH = os.getenv("STORAGE_PATH", f"{PROJECT_ROOT}/data")
UPLOAD_PATH = os.getenv("UPLOAD_PATH", f"{PROJECT_ROOT}/uploads")

# LLM配置
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.7"))
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "2048"))

# 模型配置
DEFAULT_EMBEDDING_MODEL = os.getenv(
    "DEFAULT_EMBEDDING_MODEL",
    "bge-m3:latest"
)
DEFAULT_LLM_MODEL = os.getenv(
    "DEFAULT_LLM_MODEL",
    "qwen3:4b"
)

# OpenAI配置（当使用Ollama时，这些应该为空）
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")  # 确保为空以避免意外使用OpenAI
OPENAI_API_BASE = os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")
OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-large")

# Ollama配置
OLLAMA_API_BASE = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:4b")
OLLAMA_EMBEDDING_MODEL = os.getenv("OLLAMA_EMBEDDING_MODEL", "bge-m3:latest")

# GLM-4配置（智谱AI）- 用于GJB438C项目
ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY", "")
ZHIPU_API_BASE = os.getenv("ZHIPU_API_BASE", "https://open.bigmodel.cn/api/paas/v4/")
ZHIPU_MODEL = os.getenv("ZHIPU_MODEL", "glm-4")

# KAT配置（月之暗面）- 用于GJB438C项目（代码解析专用）
KAT_API_KEY = os.getenv("KAT_API_KEY", "")
KAT_API_BASE = os.getenv("KAT_API_BASE", "https://wanqing.streamlakeapi.com/api/gateway/v1/endpoints")
KAT_MODEL = os.getenv("KAT_MODEL", "ep-4mqaf8-1761741031173291830")

# Tavily搜索配置（联网搜索）
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")

# 外部服务配置
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")

# 本地追踪配置
LOCAL_TRACE_DIR = os.getenv("LOCAL_TRACE_DIR", f"{PROJECT_ROOT}/logs/traces")

# Redis配置（可选）
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", "")

# 监控配置
MONITORING_ENABLED = os.getenv("MONITORING_ENABLED", "false").lower() == "true"
METRICS_PORT = int(os.getenv("METRICS_PORT", "9090"))

# 开发配置
RELOAD_ON_CHANGE = os.getenv("RELOAD_ON_CHANGE", "false").lower() == "true"
SHOW_SQL_QUERIES = DEBUG

# 测试配置
TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL", 
    f"sqlite:///{PROJECT_ROOT}/test_lumoscribe.db"
)
TEST_MODE = os.getenv("TEST_MODE", "false").lower() == "true"

# 默认缓存过期时间
DEFAULT_CACHE_TTL = 3600

# 环境变量
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
VERSION = "1.0.0"

# 确保必要的目录存在
def ensure_directories():
    """确保必要的目录存在"""
    directories = [
        STORAGE_PATH,
        UPLOAD_PATH,
        Path(LOG_FILE).parent,
        LOCAL_TRACE_DIR,
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)

# 初始化时确保目录存在
ensure_directories()


class Settings:
    """设置类 - 向后兼容性"""
    
    def __init__(self):
        # 从模块级别导入所有设置
        self.DEBUG = DEBUG
        self.DATABASE_URL = DATABASE_URL
        self.LOG_LEVEL = LOG_LEVEL
        self.LOG_FILE = LOG_FILE
        self.API_HOST = API_HOST
        self.API_PORT = API_PORT
        self.MAX_FILE_SIZE = MAX_FILE_SIZE
        self.SUPPORTED_FILE_TYPES = SUPPORTED_FILE_TYPES
        self.VECTOR_DIMENSION = VECTOR_DIMENSION
        self.SIMILARITY_THRESHOLD = SIMILARITY_THRESHOLD
        self.MAX_RESULTS = MAX_RESULTS
        self.CACHE_ENABLED = CACHE_ENABLED
        self.CACHE_TTL = CACHE_TTL
        self.CACHE_SIZE = CACHE_SIZE
        self.MAX_WORKERS = MAX_WORKERS
        self.BATCH_SIZE = BATCH_SIZE
        self.SECRET_KEY = SECRET_KEY
        self.ACCESS_TOKEN_EXPIRE_MINUTES = ACCESS_TOKEN_EXPIRE_MINUTES
        self.REFRESH_TOKEN_EXPIRE_DAYS = REFRESH_TOKEN_EXPIRE_DAYS
        self.JWT_ALGORITHM = JWT_ALGORITHM
        self.STORAGE_PATH = STORAGE_PATH
        self.UPLOAD_PATH = UPLOAD_PATH
        self.DEFAULT_EMBEDDING_MODEL = DEFAULT_EMBEDDING_MODEL
        self.DEFAULT_LLM_MODEL = DEFAULT_LLM_MODEL
        self.OPENAI_API_KEY = OPENAI_API_KEY
        self.OPENAI_BASE_URL = OPENAI_BASE_URL
        self.REDIS_URL = REDIS_URL
        self.REDIS_PASSWORD = REDIS_PASSWORD
        self.MONITORING_ENABLED = MONITORING_ENABLED
        self.METRICS_PORT = METRICS_PORT
        self.RELOAD_ON_CHANGE = RELOAD_ON_CHANGE
        self.SHOW_SQL_QUERIES = SHOW_SQL_QUERIES
        self.TEST_DATABASE_URL = TEST_DATABASE_URL
        self.TEST_MODE = TEST_MODE
        self.ENVIRONMENT = ENVIRONMENT
        self.VERSION = VERSION
        self.LLM_PROVIDER = LLM_PROVIDER
        self.LLM_TEMPERATURE = LLM_TEMPERATURE
        self.LLM_MAX_TOKENS = LLM_MAX_TOKENS
        self.OPENAI_API_BASE = OPENAI_API_BASE
        self.OPENAI_MODEL = OPENAI_MODEL
        self.OPENAI_EMBEDDING_MODEL = OPENAI_EMBEDDING_MODEL
        self.OLLAMA_API_BASE = OLLAMA_API_BASE
        self.OLLAMA_MODEL = OLLAMA_MODEL
        self.OLLAMA_EMBEDDING_MODEL = OLLAMA_EMBEDDING_MODEL
        self.LOCAL_TRACE_DIR = LOCAL_TRACE_DIR
        
        # GJB438C项目专用配置
        self.ZHIPU_API_KEY = ZHIPU_API_KEY
        self.ZHIPU_API_BASE = ZHIPU_API_BASE
        self.ZHIPU_MODEL = ZHIPU_MODEL
        self.KAT_API_KEY = KAT_API_KEY
        self.KAT_API_BASE = KAT_API_BASE
        self.KAT_MODEL = KAT_MODEL
        self.TAVILY_API_KEY = TAVILY_API_KEY