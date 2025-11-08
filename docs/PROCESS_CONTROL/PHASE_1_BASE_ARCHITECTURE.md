# Phase 1: 基础架构搭建 (2025.11.06-2025.11.10)

## 🎯 阶段目标

完成项目基础架构的搭建，包括目录结构、配置系统、核心工具和基础服务，并集成LangChain 1.0框架。

## 📋 实施计划

### Day 1-2: 项目目录结构创建 (2025.11.06-2025.11.07)

#### 1.1 核心目录结构

```bash
lumoscribe-ai/
├── app/                    # 主应用程序入口
│   ├── main.py            # FastAPI主应用
│   ├── __init__.py        # 应用初始化
│   └── background_tasks.py # 后台任务
├── core/                  # 核心组件
│   ├── config/            # 配置管理
│   │   ├── __init__.py
│   │   ├── settings.py    # 设置类
│   │   └── validators.py  # 验证器
│   ├── logger/            # 日志系统
│   │   ├── __init__.py
│   │   ├── logger.py      # 日志器
│   │   └── formatter.py   # 格式化器
│   ├── exceptions/        # 异常处理
│   │   ├── __init__.py
│   │   └── base.py        # 基础异常
│   ├── cache/             # 缓存系统
│   │   ├── __init__.py
│   │   └── manager.py     # 缓存管理
│   ├── communication/     # 通信机制
│   │   ├── __init__.py
│   │   ├── bus.py         # 服务总线
│   │   └── events.py      # 事件系统
│   ├── integrations/      # 外部集成
│   │   ├── __init__.py
│   │   ├── langchain.py   # LangChain 1.0集成
│   │   ├── openai.py      # OpenAI集成
│   │   └── paddleocr.py   # PaddleOCR集成
│   └── __init__.py
├── utils/                 # 工具函数
│   ├── file_utils.py      # 文件处理
│   ├── text_utils.py      # 文本处理
│   ├── validation.py      # 验证工具
│   ├── security.py        # 安全工具
│   └── __init__.py
├── requirements/          # 依赖管理
│   ├── base.txt           # 基础依赖
│   ├── dev.txt            # 开发依赖
│   └── prod.txt           # 生产依赖
└── README.md              # 项目说明
```

### Day 3-4: 配置系统实现 (2025.11.08-2025.11.09)

#### 1.2 配置系统

**核心配置文件：**

```python
# core/config/settings.py
import os
from pydantic import BaseSettings, validator
from typing import List, Optional

class Settings(BaseSettings):
    """应用配置类"""
    
    # ========================
    # 基础配置
    # ========================
    APP_NAME: str = "Lumoscribe AI"
    API_VERSION: str = "v1"
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    
    # ========================
    # 数据库配置
    # ========================
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./lumoscribe.db")
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379")
    
    # ========================
    # AI服务配置（多模型支持）
    # ========================
    # 模型提供者选择（ollama/openai）
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "ollama")
    
    # OpenAI配置（兼容模式）
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_API_BASE: str = os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o")
    
    # Ollama配置（默认本地模式）
    OLLAMA_API_BASE: str = os.getenv("OLLAMA_API_BASE", "http://localhost:11434/v1")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
    
    # 通用配置
    LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.7"))
    LLM_MAX_TOKENS: int = int(os.getenv("LLM_MAX_TOKENS", "4096"))
    
    # ========================
    # LangChain 1.0 配置（离线版本）
    # ========================
    # 禁用云端服务
    LANGCHAIN_TRACING_V2: str = os.getenv("LANGCHAIN_TRACING_V2", "false")  # 禁用云端追踪
    LANGCHAIN_API_KEY: str = os.getenv("LANGCHAIN_API_KEY", "")  # 不需要API密钥
    LANGCHAIN_ENDPOINT: str = os.getenv("LANGCHAIN_ENDPOINT", "")  # 空值
    
    # 本地追踪配置
    ENABLE_LOCAL_TRACING: bool = os.getenv("ENABLE_LOCAL_TRACING", "true")
    LOCAL_TRACE_DIR: str = os.getenv("LOCAL_TRACE_DIR", "./trace_logs")
    ENABLE_METRICS_COLLECTION: bool = os.getenv("ENABLE_METRICS_COLLECTION", "true")
    METRICS_RETENTION_DAYS: int = int(os.getenv("METRICS_RETENTION_DAYS", "30"))
    
    # ========================
    # OCR配置
    # ========================
    OCR_CACHE_DIR: str = os.getenv("OCR_CACHE_DIR", "/tmp/ocr_cache")
    OCR_MODELS: List[str] = ["paddleocr", "pp-structure", "pp-chatocr"]
    
    # ========================
    # 服务配置
    # ========================
    # API配置
    API_TITLE: str = "Lumoscribe AI API"
    API_DESCRIPTION: str = "智能文档自动化生成平台API"
    
    # CORS配置
    CORS_ORIGINS: List[str] = ["*"]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: List[str] = ["*"]
    CORS_ALLOW_HEADERS: List[str] = ["*"]
    
    # ========================
    # 安全配置
    # ========================
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-change-this")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    
    # ========================
    # 文件存储配置
    # ========================
    STORAGE_BACKEND: str = os.getenv("STORAGE_BACKEND", "local")
    MAX_FILE_SIZE: int = int(os.getenv("MAX_FILE_SIZE", "104857600"))  # 100MB
    
    # ========================
    # 监控和日志配置
    # ========================
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT: str = os.getenv("LOG_FORMAT", "%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    
    # ========================
    # 缓存配置
    # ========================
    DEFAULT_CACHE_TTL: int = int(os.getenv("DEFAULT_CACHE_TTL", "300"))  # 5分钟
    
    # ========================
    # 验证器
    # ========================
    
    @validator("DATABASE_URL", pre=True)
    def validate_database_url(cls, v):
        if not v:
            raise ValueError("DATABASE_URL cannot be empty")
        return v
    
    @validator("SECRET_KEY")
    def validate_secret_key(cls, v):
        if v == "your-secret-key-change-this":
            raise ValueError("SECRET_KEY must be changed from default")
        if len(v) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters long")
        return v
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "allow"

# 全局配置实例
settings = Settings()
```

**环境变量文件：**

```bash
# .env.example - 多模型支持配置
DEBUG=true
ENVIRONMENT=development

# Database
DATABASE_URL=sqlite:///./lumoscribe.db
REDIS_URL=redis://localhost:6379

# AI Services（多模型支持）
# 模型提供者选择（ollama/openai），默认使用ollama
LLM_PROVIDER=ollama

# OpenAI配置（在线模式）
OPENAI_API_KEY=your-openai-api-key
OPENAI_API_BASE=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o

# Ollama配置（默认本地模式）
OLLAMA_API_BASE=http://localhost:11434/v1
OLLAMA_MODEL=llama3.2:3b

# 通用模型配置
LLM_TEMPERATURE=0.7
LLM_MAX_TOKENS=4096

# LangChain 1.0（离线配置）
# 禁用云端服务
LANGCHAIN_TRACING_V2=false
LANGCHAIN_API_KEY=  # 空值，不需要API密钥
LANGCHAIN_ENDPOINT=

# 本地追踪配置
ENABLE_LOCAL_TRACING=true
LOCAL_TRACE_DIR=./trace_logs
ENABLE_METRICS_COLLECTION=true
METRICS_RETENTION_DAYS=30

# OCR
OCR_CACHE_DIR=/tmp/ocr_cache

# Security
SECRET_KEY=your-super-secret-key-min-32-chars
ACCESS_TOKEN_EXPIRE_MINUTES=30

# File Storage
MAX_FILE_SIZE=104857600

# Logging
LOG_LEVEL=INFO
```

### Day 5: 基础服务和工具 (2025.11.10)

#### 1.3 基础服务实现

**异常处理系统：**

```python
# core/exceptions/base.py
class LumoscribeException(Exception):
    """基础异常类"""
    def __init__(self, message: str, code: int = 500):
        super().__init__(message)
        self.message = message
        self.code = code

class ValidationError(LumoscribeException):
    """验证错误"""
    def __init__(self, message: str):
        super().__init__(message, 400)

class DatabaseError(LumoscribeException):
    """数据库错误"""
    def __init__(self, message: str):
        super().__init__(message, 500)

class AIServiceError(LumoscribeException):
    """AI服务错误"""
    def __init__(self, message: str):
        super().__init__(message, 503)

class OCRServiceError(LumoscribeException):
    """OCR服务错误"""
    def __init__(self, message: str):
        super().__init__(message, 503)

class LangChainError(LumoscribeException):
    """LangChain服务错误（离线版本）"""
    def __init__(self, message: str):
        super().__init__(message, 503)
```

**日志系统：**

```python
# core/logger/logger.py
import logging
import sys
from logging.handlers import RotatingFileHandler
from core.config import settings

def setup_logger():
    """设置日志配置"""
    # 创建日志格式
    formatter = logging.Formatter(
        fmt=settings.LOG_FORMAT,
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 配置根日志器
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, settings.LOG_LEVEL.upper()))
    
    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # 文件处理器
    if settings.LOG_FILE_PATH:
        file_handler = RotatingFileHandler(
            settings.LOG_FILE_PATH,
            maxBytes=settings.LOG_MAX_SIZE,
            backupCount=settings.LOG_BACKUP_COUNT
        )
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

def get_logger(name: str) -> logging.Logger:
    """获取命名日志器"""
    return logging.getLogger(name)
```

**缓存管理器：**

```python
# core/cache/manager.py
import redis.asyncio as redis
from functools import wraps
import json
import logging
from core.config import settings

logger = logging.getLogger(__name__)

class CacheManager:
    """缓存管理器"""
    
    def __init__(self, redis_url: str):
        self.redis_client = redis.from_url(redis_url)
    
    async def get(self, key: str) -> any:
        """获取缓存值"""
        try:
            value = await self.redis_client.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error(f"Cache get error for key {key}: {e}")
            return None
    
    async def set(self, key: str, value: any, ttl: int = None):
        """设置缓存值"""
        try:
            ttl = ttl or settings.DEFAULT_CACHE_TTL
            await self.redis_client.setex(key, ttl, json.dumps(value))
        except Exception as e:
            logger.error(f"Cache set error for key {key}: {e}")
    
    async def delete(self, key: str):
        """删除缓存值"""
        try:
            await self.redis_client.delete(key)
        except Exception as e:
            logger.error(f"Cache delete error for key {key}: {e}")
    
    def cache_result(self, ttl: int = None):
        """缓存装饰器"""
        def decorator(func):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                # 生成缓存键
                cache_key = f"{func.__name__}:{hash(str(args) + str(kwargs))}"
                
                # 尝试从缓存获取
                cached_result = await self.get(cache_key)
                if cached_result is not None:
                    logger.debug(f"Cache hit for {cache_key}")
                    return cached_result
                
                # 执行函数并缓存结果
                result = await func(*args, **kwargs)
                await self.set(cache_key, result, ttl)
                logger.debug(f"Cache set for {cache_key}")
                return result
            return wrapper
        return decorator
```

**LangChain 1.0集成模块（多模型支持）：**

```python
# core/integrations/langchain.py
import os
import json
import logging
from datetime import datetime
from typing import Any, Dict, Optional
from langchain_core.runnables import Runnable
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.exceptions import LangChainError
from core.config import settings
from core.exceptions import LangChainError as LumoscribeLangChainError

def initialize_langchain_multimodal():
    """多模型支持环境初始化LangChain 1.0"""
    # 禁用所有云端服务（离线模式）
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
    os.environ["LANGSMITH_TRACING_V2"] = "false"
    os.environ["LANGCHAIN_API_KEY"] = ""
    
    # 启用本地日志记录
    logging.basicConfig(level=logging.INFO)
    print(f"✅ LangChain 1.0 已初始化为多模型支持模式")
    print(f"   当前模型提供者: {settings.LLM_PROVIDER}")

class LocalTracingCallback(BaseCallbackHandler):
    """本地追踪回调处理器"""
    
    def __init__(self, trace_dir: str = None):
        self.trace_dir = trace_dir or settings.LOCAL_TRACE_DIR
        self.logger = logging.getLogger(__name__)
        self._ensure_trace_dir()
    
    def _ensure_trace_dir(self):
        """确保追踪目录存在"""
        if not os.path.exists(self.trace_dir):
            os.makedirs(self.trace_dir, exist_ok=True)
    
    def on_chain_start(self, serialized, inputs, **kwargs):
        """链开始执行"""
        self.logger.info(f"Chain started: {serialized.get('name', 'unknown')}")
        self._log_event({
            "event": "chain_start",
            "chain_name": serialized.get('name', 'unknown'),
            "inputs": str(inputs)[:200] + "..." if len(str(inputs)) > 200 else str(inputs),
            "timestamp": datetime.now().isoformat()
        })
    
    def on_llm_start(self, serialized, prompts, **kwargs):
        """LLM开始执行"""
        self.logger.info(f"LLM started: {serialized.get('name', 'unknown')}")
        self._log_event({
            "event": "llm_start",
            "model": serialized.get('name', 'unknown'),
            "prompts_count": len(prompts),
            "timestamp": datetime.now().isoformat()
        })
    
    def on_chain_end(self, outputs, **kwargs):
        """链结束执行"""
        self.logger.info(f"Chain ended with output type: {type(outputs)}")
        self._log_event({
            "event": "chain_end",
            "output_type": str(type(outputs)),
            "timestamp": datetime.now().isoformat()
        })
    
    def on_chain_error(self, error, **kwargs):
        """链执行错误"""
        self.logger.error(f"Chain error: {error}")
        self._log_event({
            "event": "chain_error",
            "error": str(error),
            "timestamp": datetime.now().isoformat()
        })
    
    def _log_event(self, data: dict):
        """将事件写入本地文件"""
        try:
            log_file = os.path.join(
                self.trace_dir,
                f"trace_{datetime.now().strftime('%Y%m%d')}.log"
            )
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(data, ensure_ascii=False) + '\n')
        except Exception as e:
            self.logger.error(f"Failed to write trace log: {e}")

def create_chat_model(provider: str = None, model_config: Dict[str, Any] = None):
    """根据配置创建对应的聊天模型"""
    provider = provider or settings.LLM_PROVIDER.lower()
    
    # 模型配置默认值
    config = model_config or {}
    temperature = config.get('temperature', settings.LLM_TEMPERATURE)
    max_tokens = config.get('max_tokens', settings.LLM_MAX_TOKENS)
    
    if provider == "openai":
        # 使用OpenAI兼容API
        return ChatOpenAI(
            model=config.get('model', settings.OPENAI_MODEL),
            openai_api_key=config.get('api_key', settings.OPENAI_API_KEY),
            openai_api_base=config.get('api_base', settings.OPENAI_API_BASE),
            temperature=temperature,
            max_tokens=max_tokens
        )
    elif provider == "ollama":
        # 使用Ollama（OpenAI兼容API）
        return ChatOpenAI(
            model=config.get('model', settings.OLLAMA_MODEL),
            openai_api_key=config.get('api_key', "ollama"),  # Ollama不需要API key
            openai_api_base=config.get('api_base', settings.OLLAMA_API_BASE),
            temperature=temperature,
            max_tokens=max_tokens
        )
    else:
        # 默认使用Ollama
        return ChatOpenAI(
            model="llama3.2:3b",
            openai_api_key="ollama",
            openai_api_base="http://localhost:11434/v1",
            temperature=0.7,
            max_tokens=4096
        )

class DynamicModelRouter:
    """动态模型路由器，支持运行时模型切换"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._model_cache = {}
        self._current_provider = settings.LLM_PROVIDER
    
    async def switch_model(self, provider: str, model_config: Dict[str, Any] = None) -> bool:
        """动态切换模型提供者"""
        try:
            # 验证模型配置
            if provider not in ['openai', 'anthropic', 'ollama']:
                raise ValueError(f"不支持的模型提供者: {provider}")
            
            # 创建测试模型以验证配置
            test_model = create_chat_model(provider, model_config)
            
            # 更新当前配置
            self._current_provider = provider
            self._model_cache[provider] = test_model
            
            self.logger.info(f"成功切换到模型提供者: {provider}")
            return True
            
        except Exception as e:
            self.logger.error(f"模型切换失败: {e}")
            return False
    
    def get_current_model(self) -> Any:
        """获取当前模型实例"""
        if self._current_provider not in self._model_cache:
            self._model_cache[self._current_provider] = create_chat_model()
        
        return self._model_cache[self._current_provider]
    
    def get_model_info(self) -> Dict[str, Any]:
        """获取当前模型信息"""
        return {
            "provider": self._current_provider,
            "model": getattr(settings, f"{self._current_provider.upper()}_MODEL", "unknown"),
            "temperature": settings.LLM_TEMPERATURE,
            "max_tokens": settings.LLM_MAX_TOKENS,
            "supported_providers": ["openai", "ollama"]
        }

class BaseLumoscribeRunnable(Runnable):
    """基础Runnable类，集成Lumoscribe核心功能（多模型支持）"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.trace_callback = LocalTracingCallback()
        self.model_router = DynamicModelRouter()
        self.chat_model = self.model_router.get_current_model()
    
    async def ainvoke(self, input, config=None, **kwargs):
        """异步执行方法（多模型支持）"""
        try:
            # 添加本地追踪回调
            if config is None:
                config = {}
            if 'callbacks' not in config:
                config['callbacks'] = []
            config['callbacks'].append(self.trace_callback)
            
            return await self._execute(input, config, **kwargs)
        except LangChainError as e:
            self.logger.error(f"LangChain error: {e}")
            raise LumoscribeLangChainError(f"LangChain执行错误: {e}")
        except Exception as e:
            self.logger.error(f"Unexpected error: {e}")
            raise LumoscribeLangChainError(f"未知错误: {e}")
    
    async def _execute(self, input, config=None, **kwargs):
        """子类实现的具体执行逻辑"""
        raise NotImplementedError

def create_document_generation_chain(provider: str = None, model_config: Dict[str, Any] = None):
    """创建文档生成链（支持动态模型配置）"""
    prompt = ChatPromptTemplate.from_template(
        "Based on the following requirements, generate a structured document:\n\n{requirements}"
    )
    
    # 使用配置的模型
    model = create_chat_model(provider, model_config)
    parser = StrOutputParser()
    
    return prompt | model | parser

def get_model_info():
    """获取当前模型信息（兼容性函数）"""
    router = DynamicModelRouter()
    return router.get_model_info()
```

**服务总线：**

```python
# core/communication/bus.py
import json
from typing import Any, Dict, List
import redis.asyncio as redis
import logging

logger = logging.getLogger(__name__)

class ServiceBus:
    """服务间通信总线"""
    
    def __init__(self, redis_url: str):
        self.redis_client = redis.from_url(redis_url)
    
    async def publish(self, channel: str, message: Dict[str, Any]):
        """发布消息到指定频道"""
        try:
            await self.redis_client.publish(channel, json.dumps(message))
            logger.debug(f"Published message to {channel}: {message}")
        except Exception as e:
            logger.error(f"Failed to publish message to {channel}: {e}")
    
    async def subscribe(self, channels: List[str]):
        """订阅多个频道"""
        try:
            pubsub = self.redis_client.pubsub()
            await pubsub.subscribe(*channels)
            return pubsub
        except Exception as e:
            logger.error(f"Failed to subscribe to channels {channels}: {e}")
            raise
    
    async def publish_template_parsed(self, template_id: str, result: Dict[str, Any]):
        """发布模板解析完成事件"""
        await self.publish("template.parsed", {
            "template_id": template_id,
            "result": result,
            "timestamp": __import__('datetime').datetime.utcnow().isoformat()
        })
    
    async def publish_document_generated(self, document_id: str, status: str, result: Dict[str, Any] = None):
        """发布文档生成事件"""
        await self.publish("document.generated", {
            "document_id": document_id,
            "status": status,
            "result": result,
            "timestamp": __import__('datetime').datetime.utcnow().isoformat()
        })
```

**工具函数：**

```python
# utils/file_utils.py
import os
import tempfile
from pathlib import Path
from typing import Optional
import logging

logger = logging.getLogger(__name__)

def get_file_info(file_path: str) -> Dict[str, any]:
    """获取文件信息"""
    try:
        stat = os.stat(file_path)
        return {
            "size": stat.st_size,
            "created": stat.st_ctime,
            "modified": stat.st_mtime,
            "extension": Path(file_path).suffix.lower(),
            "name": Path(file_path).stem
        }
    except Exception as e:
        logger.error(f"Failed to get file info for {file_path}: {e}")
        return {}

def create_temp_file(suffix: str = None) -> str:
    """创建临时文件"""
    try:
        temp_file = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
        return temp_file.name
    except Exception as e:
        logger.error(f"Failed to create temp file: {e}")
        raise

def ensure_directory(path: str) -> bool:
    """确保目录存在"""
    try:
        Path(path).mkdir(parents=True, exist_ok=True)
        return True
    except Exception as e:
        logger.error(f"Failed to create directory {path}: {e}")
        return False

# utils/validation.py
from typing import Any, List
import logging

logger = logging.getLogger(__name__)

def validate_required_fields(data: Dict[str, Any], required_fields: List[str]) -> List[str]:
    """验证必需字段"""
    missing_fields = []
    for field in required_fields:
        if field not in data or data[field] is None:
            missing_fields.append(field)
    
    if missing_fields:
        logger.error(f"Missing required fields: {missing_fields}")
    
    return missing_fields

def validate_file_size(file_path: str, max_size: int) -> bool:
    """验证文件大小"""
    try:
        file_size = os.path.getsize(file_path)
        if file_size > max_size:
            logger.error(f"File {file_path} exceeds max size {max_size}")
            return False
        return True
    except Exception as e:
        logger.error(f"Failed to validate file size for {file_path}: {e}")
        return False

def validate_file_extension(file_path: str, allowed_extensions: List[str]) -> bool:
    """验证文件扩展名"""
    try:
        extension = Path(file_path).suffix.lower()
        if extension not in allowed_extensions:
            logger.error(f"File {file_path} has invalid extension {extension}")
            return False
        return True
    except Exception as e:
        logger.error(f"Failed to validate file extension for {file_path}: {e}")
        return False
```

## 🚀 实施里程碑

| 日期 | 完成内容 | 验收标准 |
|------|----------|----------|
| 2025.11.07 | 目录结构创建 | 完整的模块化目录结构✅ |
| 2025.11.09 | 配置系统 | 环境变量管理、配置文件✅ |
| 2025.11.10 | 基础服务 | 异常处理、日志、缓存✅ |
| 2025.11.10 | LangChain 1.0多模型集成 | LangChain 1.0多模型支持集成✅ |
| 2025.11.10 | 动态模型路由 | 支持运行时模型切换✅ |

## 📊 质量保证

### 代码质量检查

```python
# pyproject.toml
[tool.black]
line-length = 88
target-version = ['py311']
include = '\.pyi?$'

[tool.flake8]
max-line-length = 88
extend-ignore = ["E203", "W503"]

[tool.mypy]
python_version = "3.11"
warn_return_any = true
warn_unused_configs = true
```

### 测试策略

```python
# tests/conftest.py
import pytest
from core.config import settings

@pytest.fixture
def sample_config():
    return {
        "APP_NAME": "Test Lumoscribe",
        "DEBUG": True,
        "DATABASE_URL": "sqlite:///:memory:"
    }

@pytest.fixture
def temp_file(tmp_path):
    temp_file = tmp_path / "test_file.txt"
    temp_file.write_text("test content")
    return str(temp_file)

@pytest.fixture
def langchain_config():
    return {
        "LANGCHAIN_API_KEY": "",  # 离线模式，不需要API密钥
        "LANGCHAIN_PROJECT": "test-project",
        "LANGCHAIN_TRACING_V2": "false",  # 离线模式，禁用云端追踪
        "ENABLE_LOCAL_TRACING": True,
        "LOCAL_TRACE_DIR": "./test_trace_logs"
    }

@pytest.fixture
def multimodal_config():
    return {
        "LLM_PROVIDER": "ollama",  # 默认使用Ollama
        "OLLAMA_API_BASE": "http://localhost:11434/v1",
        "OLLAMA_MODEL": "llama3.2:3b",
        "OPENAI_API_KEY": "",
        "OPENAI_MODEL": "gpt-4o",
        "ANTHROPIC_API_KEY": "",
        "ANTHROPIC_MODEL": "claude-3-haiku-20240307",
        "LLM_TEMPERATURE": 0.7,
        "LLM_MAX_TOKENS": 4096
    }
```

## 🎯 LangChain 1.0 集成亮点

### 1. Runnable协议集成
LangChain 1.0的核心是Runnable协议，所有组件都实现统一接口：
- 支持同步、异步、批处理和流式操作
- 提供一致的`.invoke()`, `.stream()`, `.batch()`方法
- 内置错误处理和重试机制

### 2. LangChain Expression Language (LCEL)
声明式语法，使用`|`操作符进行链式组合：
```python
# 简单链式组合
chain = prompt | model | parser

# 并行执行
parallel_chain = {
    "joke": joke_prompt | model | parser,
    "poem": poem_prompt | model | parser
}
```

### 3. 多模型支持特性
- **动态模型路由**: 支持OpenAI、Ollama两种模型提供者
- **运行时切换**: 支持在不重启服务的情况下动态切换模型
- **配置化管理**: 通过环境变量灵活配置不同模型的API端点和参数
- **本地可观测性**: 自定义回调处理器，支持完整的本地链路追踪
- **配置化**: 支持运行时参数配置和模型切换
- **工具调用**: 支持函数调用和本地API集成
- **缓存**: 内置结果缓存和智能缓存策略
- **安全合规**: 数据不出内网，满足严格的安全要求

## 🎯 下一步计划

完成Phase 1后，将进入Phase 2：数据模型与ORM配置，开始构建数据库层和数据模型。

## 📝 备注

Phase 1是整个项目的基础，需要确保：
1. 目录结构清晰，便于后续扩展
2. 配置系统灵活，支持不同环境
3. 基础服务稳定，提供良好的开发体验
4. LangChain 1.0离线集成成功，为AI功能开发奠定基础
5. 本地追踪系统完善，满足安全和审计要求
6. 代码质量高，便于维护和测试