#!/usr/bin/env python3
"""
Lumoscribe AI - AI服务配置
基于Phase 1架构设计的AI服务配置管理
"""

from typing import Optional
try:
    from pydantic import Field, validator
    from pydantic_settings import BaseSettings
except ImportError:
    # 兼容旧版本
    from pydantic import Field, validator
    from pydantic import BaseSettings

class AIConfig(BaseSettings):
    """AI服务配置类"""
    
    # 模型提供者配置
    provider: str = Field("ollama", env="LLM_PROVIDER", description="模型提供者(ollama/openai)")
    
    # OpenAI配置
    openai_api_key: str = Field("", env="OPENAI_API_KEY", description="OpenAI API密钥")
    openai_api_base: str = Field("https://api.openai.com/v1", env="OPENAI_API_BASE", description="OpenAI API基础URL")
    openai_model: str = Field("gpt-4o", env="OPENAI_MODEL", description="OpenAI模型名称")
    openai_embedding_model: str = Field("text-embedding-3-large", env="OPENAI_EMBEDDING_MODEL", description="OpenAI嵌入模型")
    
    # Ollama嵌入模型配置
    ollama_embedding_model: str = Field("bge-m3:latest", env="OLLAMA_EMBEDDING_MODEL", description="Ollama嵌入模型")
    
    # Ollama配置
    ollama_api_base: str = Field("http://localhost:11434", env="OLLAMA_API_BASE", description="Ollama API基础URL")
    ollama_model: str = Field("qwen3:4b", env="OLLAMA_MODEL", description="Ollama模型名称")
    
    # 通用模型配置
    temperature: float = Field(0.7, env="LLM_TEMPERATURE", description="模型温度(0.0-2.0)")
    max_tokens: int = Field(4096, env="LLM_MAX_TOKENS", description="最大令牌数")
    timeout: int = Field(60, env="LLM_TIMEOUT", description="请求超时时间(秒)")
    retry_attempts: int = Field(3, env="LLM_RETRY_ATTEMPTS", description="重试次数")
    retry_delay: float = Field(1.0, env="LLM_RETRY_DELAY", description="重试延迟(秒)")
    
    # LangChain配置（已禁用）
    langchain_tracing: bool = Field(False, env="LANGCHAIN_TRACING_V2", description="是否启用LangChain追踪（已禁用）")
    langchain_api_key: str = Field("", env="LANGCHAIN_API_KEY", description="LangChain API密钥（已禁用）")
    langchain_endpoint: str = Field("", env="LANGCHAIN_ENDPOINT", description="LangChain端点（已禁用）")
    
    # 本地追踪配置
    enable_local_tracing: bool = Field(True, env="ENABLE_LOCAL_TRACING", description="是否启用本地追踪")
    local_trace_dir: str = Field("./trace_logs", env="LOCAL_TRACE_DIR", description="本地追踪日志目录")
    enable_metrics_collection: bool = Field(True, env="ENABLE_METRICS_COLLECTION", description="是否启用指标收集")
    metrics_retention_days: int = Field(30, env="METRICS_RETENTION_DAYS", description="指标保留天数")
    
    @validator('provider')
    def validate_provider(cls, v):
        if v not in ['openai', 'ollama']:
            raise ValueError('LLM_PROVIDER必须是"openai"或"ollama"')
        return v
    
    @validator('temperature')
    def validate_temperature(cls, v):
        if not 0.0 <= v <= 2.0:
            raise ValueError('LLM_TEMPERATURE必须在0.0到2.0之间')
        return v
    
    @validator('max_tokens')
    def validate_max_tokens(cls, v):
        if v < 1:
            raise ValueError('LLM_MAX_TOKENS必须大于0')
        return v
    
    class Config:
        env_prefix = "LLM"
        case_sensitive = False

class OCRConfig(BaseSettings):
    """OCR服务配置类"""
    
    # OCR引擎配置
    default_engine: str = Field("auto", env="OCR_DEFAULT_ENGINE", description="默认OCR引擎")
    available_models: list = Field(["paddleocr", "pp-structure", "pp-chatocr", "auto"], env="OCR_MODELS", description="可用OCR模型列表")
    
    # 图像预处理配置
    image_dpi: int = Field(300, env="IMAGE_DPI", description="图像DPI")
    image_quality: int = Field(95, env="IMAGE_QUALITY", description="图像质量(1-100)")
    confidence_threshold: float = Field(0.8, env="OCR_CONFIDENCE_THRESHOLD", description="置信度阈值(0.0-1.0)")
    
    # 缓存配置
    cache_dir: str = Field("/tmp/ocr_cache", env="OCR_CACHE_DIR", description="OCR缓存目录")
    cache_ttl: int = Field(86400, env="OCR_CACHE_TTL", description="OCR缓存TTL(秒)")
    
    @validator('default_engine')
    def validate_default_engine(cls, v):
        if v not in ["paddleocr", "pp-structure", "pp-chatocr", "auto"]:
            raise ValueError('OCR_DEFAULT_ENGINE必须是有效的OCR引擎')
        return v
    
    @validator('confidence_threshold')
    def validate_confidence_threshold(cls, v):
        if not 0.0 <= v <= 1.0:
            raise ValueError('OCR_CONFIDENCE_THRESHOLD必须在0.0到1.0之间')
        return v
    
    class Config:
        env_prefix = "OCR"
        case_sensitive = False

class CacheConfig(BaseSettings):
    """缓存配置类"""
    
    # 基础缓存配置
    default_ttl: int = Field(300, env="DEFAULT_CACHE_TTL", description="默认缓存TTL(秒)")
    template_cache_ttl: int = Field(3600, env="TEMPLATE_CACHE_TTL", description="模板缓存TTL(秒)")
    ocr_cache_ttl: int = Field(86400, env="OCR_CACHE_TTL", description="OCR缓存TTL(秒)")
    
    # L1缓存配置
    l1_cache_max_size: int = Field(1000, env="L1_CACHE_MAX_SIZE", description="L1缓存最大项数")
    l1_cache_max_bytes: int = Field(100 * 1024 * 1024, env="L1_CACHE_MAX_BYTES", description="L1缓存最大字节数")
    l1_cache_ttl: int = Field(60, env="L1_CACHE_TTL", description="L1缓存TTL(秒)")
    
    # L2缓存配置
    l2_cache_ttl: int = Field(3600, env="L2_CACHE_TTL", description="L2缓存TTL(秒)")
    
    @validator('default_ttl')
    def validate_default_ttl(cls, v):
        if v < 1:
            raise ValueError('DEFAULT_CACHE_TTL必须大于0')
        return v
    
    class Config:
        env_prefix = "CACHE"
        case_sensitive = False

class SecurityConfig(BaseSettings):
    """安全配置类"""
    
    # JWT配置
    secret_key: str = Field("", env="SECRET_KEY", description="JWT密钥")
    access_token_expire_minutes: int = Field(30, env="ACCESS_TOKEN_EXPIRE_MINUTES", description="访问令牌过期时间(分钟)")
    refresh_token_expire_days: int = Field(7, env="REFRESH_TOKEN_EXPIRE_DAYS", description="刷新令牌过期时间(天)")
    algorithm: str = Field("HS256", env="JWT_ALGORITHM", description="JWT算法")
    issuer: str = Field("lumoscribe.ai", env="JWT_ISSUER", description="JWT发行者")
    audience: str = Field("lumoscribe-users", env="JWT_AUDIENCE", description="JWT受众")
    
    # CORS配置
    cors_origins: list = Field(["*"], env="CORS_ORIGINS", description="CORS允许的源")
    cors_allow_credentials: bool = Field(True, env="CORS_ALLOW_CREDENTIALS", description="CORS是否允许凭据")
    cors_allow_methods: list = Field(["*"], env="CORS_ALLOW_METHODS", description="CORS允许的方法")
    cors_allow_headers: list = Field(["*"], env="CORS_ALLOW_HEADERS", description="CORS允许的头部")
    
    @validator('secret_key')
    def validate_secret_key(cls, v):
        # 如果SECRET_KEY为空（被注释或未设置），则跳过验证
        if v and len(v) < 32:
            raise ValueError('SECRET_KEY长度必须至少32个字符')
        return v
    
    @validator('access_token_expire_minutes')
    def validate_access_token_expire_minutes(cls, v):
        if v < 1:
            raise ValueError('ACCESS_TOKEN_EXPIRE_MINUTES必须大于0')
        return v
    
    class Config:
        env_prefix = "SECURITY"
        case_sensitive = False

class ServiceConfig(BaseSettings):
    """服务配置类"""
    
    # API配置
    api_title: str = Field("Lumoscribe AI API", env="API_TITLE", description="API标题")
    api_description: str = Field("智能文档自动化生成平台API", env="API_DESCRIPTION", description="API描述")
    api_contact_name: str = Field("Lumoscribe Team", env="API_CONTACT_NAME", description="API联系人名称")
    api_contact_email: str = Field("contact@lumoscribe.ai", env="API_CONTACT_EMAIL", description="API联系人邮箱")
    
    # 任务队列配置
    task_queue_backend: str = Field("redis", env="TASK_QUEUE_BACKEND", description="任务队列后端")
    task_queue_url: str = Field("redis://localhost:6379/1", env="TASK_QUEUE_URL", description="任务队列URL")
    
    # 文件存储配置
    storage_backend: str = Field("local", env="STORAGE_BACKEND", description="存储后端")
    local_storage_path: str = Field("/tmp/lumoscribe", env="LOCAL_STORAGE_PATH", description="本地存储路径")
    max_file_size: int = Field(104857600, env="MAX_FILE_SIZE", description="最大文件大小(字节)")
    allowed_extensions: list = Field(["doc", "docx", "pdf", "txt", "md", "jpg", "png", "jpeg"], env="ALLOWED_EXTENSIONS", description="允许的文件扩展名")
    
    # 监控配置
    metrics_enabled: bool = Field(True, env="METRICS_ENABLED", description="是否启用指标")
    metrics_port: int = Field(9091, env="METRICS_PORT", description="指标端口")
    metrics_path: str = Field("/metrics", env="METRICS_PATH", description="指标路径")
    
    # 日志配置
    log_level: str = Field("INFO", env="LOG_LEVEL", description="日志级别")
    log_format: str = Field("%(asctime)s - %(name)s - %(levelname)s - %(message)s", env="LOG_FORMAT", description="日志格式")
    log_file_path: str = Field("logs/lumoscribe.log", env="LOG_FILE_PATH", description="日志文件路径")
    log_max_size: int = Field(104857600, env="LOG_MAX_SIZE", description="日志文件最大大小(字节)")
    log_backup_count: int = Field(5, env="LOG_BACKUP_COUNT", description="日志备份数量")
    
    # 业务配置
    template_segmentation_enabled: bool = Field(True, env="TEMPLATE_SEGMENTATION_ENABLED", description="是否启用模板分段")
    max_segment_length: int = Field(2000, env="MAX_SEGMENT_LENGTH", description="最大分段长度")
    segment_overlap_ratio: float = Field(0.1, env="SEGMENT_OVERLAP_RATIO", description="分段重叠比例")
    
    format_compliance_threshold: float = Field(0.99, env="FORMAT_COMPLIANCE_THRESHOLD", description="格式合规性阈值")
    content_accuracy_threshold: float = Field(0.9, env="CONTENT_ACCURACY_THRESHOLD", description="内容准确性阈值")
    min_quality_score: float = Field(0.8, env="MIN_QUALITY_SCORE", description="最小质量分数")
    
    # 批量处理配置
    batch_size_limit: int = Field(100, env="BATCH_SIZE_LIMIT", description="批量大小限制")
    max_concurrent_tasks: int = Field(10, env="MAX_CONCURRENT_TASKS", description="最大并发任务数")
    task_timeout: int = Field(3600, env="TASK_TIMEOUT", description="任务超时时间(秒)")
    
    @validator('max_segment_length')
    def validate_max_segment_length(cls, v):
        if v < 100:
            raise ValueError('MAX_SEGMENT_LENGTH必须至少100')
        return v
    
    @validator('segment_overlap_ratio')
    def validate_segment_overlap_ratio(cls, v):
        if not 0.0 <= v <= 1.0:
            raise ValueError('SEGMENT_OVERLAP_RATIO必须在0.0到1.0之间')
        return v
    
    class Config:
        env_prefix = "SERVICE"
        case_sensitive = False