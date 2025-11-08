# 第二阶段：核心架构搭建详细实施方案

## 📋 实施概述

基于FDD和HLD文档的技术架构设计，本方案详细描述了第二阶段核心架构搭建的具体实施步骤、技术实现和质量保证措施。

## 🎯 实施目标

构建一个模块化的微服务架构，支持：
- 模板管理服务集群（模板解析、格式规则、样式管理）
- 智能生成服务集群（内容生成、多源整合、RAG检索）
- 质量控制服务集群（格式检查、合规评估、质量报告）
- 工作流服务集群（任务调度、批量处理、进度监控）

## 📅 分阶段实施计划

### Phase 1: 基础架构搭建（Week 1: 2025.11.06-2025.11.10）

#### 1.1 项目目录结构创建

```bash
lumoscribe-ai/
├── app/                    # 主应用程序入口
│   ├── main.py            # FastAPI主应用
│   ├── __init__.py        # 应用初始化
│   └── background_tasks.py # 后台任务
├── services/              # 业务服务层
│   ├── template/          # 模板管理服务
│   │   ├── parser.py      # 模板解析器
│   │   ├── rule_manager.py # 格式规则管理
│   │   ├── repository.py  # 模板仓库
│   │   └── __init__.py
│   ├── generation/        # 智能生成服务
│   │   ├── generator.py   # 内容生成器
│   │   ├── integrator.py  # 多源信息整合
│   │   ├── rag_service.py # RAG检索服务
│   │   └── __init__.py
│   ├── quality/           # 质量控制服务
│   │   ├── validator.py   # 格式检查器
│   │   ├── assessor.py    # 合规性评估
│   │   ├── reporter.py    # 质量报告
│   │   └── __init__.py
│   ├── workflow/          # 工作流服务
│   │   ├── scheduler.py   # 任务调度器
│   │   ├── monitor.py     # 进度监控
│   │   ├── processor.py   # 批量处理器
│   │   └── __init__.py
│   └── __init__.py
├── core/                  # 核心组件
│   ├── database/          # 数据库管理
│   │   ├── connection.py  # 数据库连接
│   │   ├── models.py      # 基础模型
│   │   ├── migrations.py  # 迁移管理
│   │   └── __init__.py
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
│   └── __init__.py
├── utils/                 # 工具函数
│   ├── file_utils.py      # 文件处理
│   ├── text_utils.py      # 文本处理
│   ├── validation.py      # 验证工具
│   ├── security.py        # 安全工具
│   └── __init__.py
├── models/                # 数据模型
│   ├── base.py            # 基础模型
│   ├── user.py            # 用户模型
│   ├── project.py         # 项目模型
│   ├── template.py        # 模板模型
│   ├── document.py        # 文档模型
│   ├── format_rule.py     # 格式规则模型
│   ├── quality_check.py   # 质量检查模型
│   └── __init__.py
├── api/                   # API接口
│   ├── v1/                # API v1版本
│   │   ├── __init__.py
│   │   ├── endpoints/     # 端点
│   │   │   ├── template.py    # 模板接口
│   │   │   ├── generation.py  # 生成接口
│   │   │   ├── quality.py     # 质量接口
│   │   │   ├── workflow.py    # 工作流接口
│   │   │   └── health.py      # 健康检查
│   │   ├── middleware/    # 中间件
│   │   └── dependencies.py # 依赖注入
│   └── __init__.py
├── tests/                 # 测试代码
│   ├── conftest.py        # 测试配置
│   ├── test_template.py   # 模板测试
│   ├── test_generation.py # 生成测试
│   ├── test_quality.py    # 质量测试
│   ├── test_workflow.py   # 工作流测试
│   └── __init__.py
├── migrations/            # 数据库迁移
│   ├── versions/          # 迁移版本
│   ├── env.py             # 环境配置
│   └── __init__.py
├── scripts/               # 部署脚本
│   ├── setup.py           # 环境设置
│   ├── migrate.py         # 数据库迁移
│   └── __init__.py
└── requirements/          # 依赖管理
    ├── base.txt           # 基础依赖
    ├── dev.txt            # 开发依赖
    └── prod.txt           # 生产依赖
```

#### 1.2 配置系统实现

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
    REDIS_DB: int = int(os.getenv("REDIS_DB", "0"))
    
    # sqlite-vss配置
    SQLITE_VSS_ENABLED: bool = True
    VSS_DIMENSIONS: int = int(os.getenv("VSS_DIMENSIONS", "1536"))
    
    # Neo4j配置
    NEO4J_URI: str = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    NEO4J_USERNAME: str = os.getenv("NEO4J_USERNAME", "neo4j")
    NEO4J_PASSWORD: str = os.getenv("NEO4J_PASSWORD", "password")
    
    # ========================
    # AI服务配置
    # ========================
    # OpenAI配置
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o")
    OPENAI_EMBEDDING_MODEL: str = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-large")
    
    # Anthropic配置
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    ANTHROPIC_BASE_URL: str = os.getenv("ANTHROPIC_BASE_URL", "https://api.anthropic.com")
    ANTHROPIC_MODEL: str = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20240620")
    
    # 本地模型配置
    LOCAL_MODEL_PATH: str = os.getenv("LOCAL_MODEL_PATH", "")
    MODEL_QUANTIZATION: str = os.getenv("MODEL_QUANTIZATION", "q4_k_m")
    
    # ========================
    # OCR配置
    # ========================
    OCR_CACHE_DIR: str = os.getenv("OCR_CACHE_DIR", "/tmp/ocr_cache")
    OCR_MODELS: List[str] = ["paddleocr", "pp-structure", "pp-chatocr"]
    OCR_DEFAULT_ENGINE: str = os.getenv("OCR_DEFAULT_ENGINE", "auto")
    OCR_CONFIDENCE_THRESHOLD: float = float(os.getenv("OCR_CONFIDENCE_THRESHOLD", "0.8"))
    
    # 图像预处理配置
    IMAGE_DPI: int = int(os.getenv("IMAGE_DPI", "300"))
    IMAGE_QUALITY: int = int(os.getenv("IMAGE_QUALITY", "95"))
    
    # ========================
    # 服务配置
    # ========================
    # API配置
    API_TITLE: str = "Lumoscribe AI API"
    API_DESCRIPTION: str = "智能文档自动化生成平台API"
    API_CONTACT_NAME: str = "Lumoscribe Team"
    API_CONTACT_EMAIL: str = "contact@lumoscribe.ai"
    
    # CORS配置
    CORS_ORIGINS: List[str] = ["*"]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: List[str] = ["*"]
    CORS_ALLOW_HEADERS: List[str] = ["*"]
    
    # 任务队列配置
    TASK_QUEUE_BACKEND: str = os.getenv("TASK_QUEUE_BACKEND", "redis")
    TASK_QUEUE_URL: str = os.getenv("TASK_QUEUE_URL", "redis://localhost:6379/1")
    
    # ========================
    # 安全配置
    # ========================
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-change-this")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    REFRESH_TOKEN_EXPIRE_DAYS: int = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
    
    # JWT配置
    JWT_ALGORITHM: str = "HS256"
    JWT_ISSUER: str = "lumoscribe.ai"
    JWT_AUDIENCE: str = "lumoscribe-users"
    
    # ========================
    # 文件存储配置
    # ========================
    STORAGE_BACKEND: str = os.getenv("STORAGE_BACKEND", "local")
    LOCAL_STORAGE_PATH: str = os.getenv("LOCAL_STORAGE_PATH", "/tmp/lumoscribe")
    MAX_FILE_SIZE: int = int(os.getenv("MAX_FILE_SIZE", "104857600"))  # 100MB
    ALLOWED_EXTENSIONS: List[str] = ["doc", "docx", "pdf", "txt", "md", "jpg", "png", "jpeg"]
    
    # ========================
    # 监控和日志配置
    # ========================
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT: str = os.getenv("LOG_FORMAT", "%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    LOG_FILE_PATH: str = os.getenv("LOG_FILE_PATH", "logs/lumoscribe.log")
    LOG_MAX_SIZE: int = int(os.getenv("LOG_MAX_SIZE", "104857600"))  # 100MB
    LOG_BACKUP_COUNT: int = int(os.getenv("LOG_BACKUP_COUNT", "5"))
    
    # Prometheus配置
    METRICS_ENABLED: bool = True
    METRICS_PORT: int = int(os.getenv("METRICS_PORT", "9091"))
    METRICS_PATH: str = os.getenv("METRICS_PATH", "/metrics")
    
    # ========================
    # 缓存配置
    # ========================
    DEFAULT_CACHE_TTL: int = int(os.getenv("DEFAULT_CACHE_TTL", "300"))  # 5分钟
    TEMPLATE_CACHE_TTL: int = int(os.getenv("TEMPLATE_CACHE_TTL", "3600"))  # 1小时
    OCR_CACHE_TTL: int = int(os.getenv("OCR_CACHE_TTL", "86400"))  # 1天
    
    # ========================
    # 业务配置
    # ========================
    # 模板解析配置
    TEMPLATE_SEGMENTATION_ENABLED: bool = True
    MAX_SEGMENT_LENGTH: int = int(os.getenv("MAX_SEGMENT_LENGTH", "2000"))
    SEGMENT_OVERLAP_RATIO: float = float(os.getenv("SEGMENT_OVERLAP_RATIO", "0.1"))
    
    # 质量控制配置
    FORMAT_COMPLIANCE_THRESHOLD: float = float(os.getenv("FORMAT_COMPLIANCE_THRESHOLD", "0.99"))
    CONTENT_ACCURACY_THRESHOLD: float = float(os.getenv("CONTENT_ACCURACY_THRESHOLD", "0.9"))
    MIN_QUALITY_SCORE: float = float(os.getenv("MIN_QUALITY_SCORE", "0.8"))
    
    # 批量处理配置
    BATCH_SIZE_LIMIT: int = int(os.getenv("BATCH_SIZE_LIMIT", "100"))
    MAX_CONCURRENT_TASKS: int = int(os.getenv("MAX_CONCURRENT_TASKS", "10"))
    TASK_TIMEOUT: int = int(os.getenv("TASK_TIMEOUT", "3600"))  # 1小时
    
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
    
    @validator("OCR_MODELS")
    def validate_ocr_models(cls, v):
        valid_models = ["paddleocr", "pp-structure", "pp-chatocr", "auto"]
        for model in v:
            if model not in valid_models:
                raise ValueError(f"Invalid OCR model: {model}")
        return v
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "allow"

# 全局配置实例
settings = Settings()

## Phase 2: 数据模型与ORM配置（Week 1: 2025.11.10-2025.11.14）

### 2.1 核心数据模型设计

#### 2.1.1 基础模型类

```python
# models/base.py
from sqlalchemy import Column, DateTime, String, UUID, text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.sql import func
import uuid
from typing import Any
from core.database.connection import Base

class TimestampMixin:
    """时间戳混入类"""
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)

class UUIDMixin:
    """UUID主键混入类"""
    id = Column(
        UUID(as_uuid=True) if str(Base.metadata.bind).startswith('postgresql')
        else PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()") if str(Base.metadata.bind).startswith('postgresql') else text("uuid4()"),
        unique=True,
        nullable=False
    )

class BaseModel(UUIDMixin, TimestampMixin):
    """基础模型类"""
    __abstract__ = True
    
    def to_dict(self) -> dict:
        """转换为字典"""
        result = {}
        for column in self.__table__.columns:
            value = getattr(self, column.name)
            if isinstance(value, uuid.UUID):
                value = str(value)
            elif isinstance(value, datetime):
                value = value.isoformat()
            result[column.name] = value
        return result
    
    @classmethod
    def from_dict(cls, data: dict) -> Any:
        """从字典创建实例"""
        return cls(**data)
```

#### 2.1.2 用户模型

```python
# models/user.py
from sqlalchemy import Column, String, Boolean, Enum, Integer
from sqlalchemy.orm import relationship
from core.database.connection import Base
from models.base import BaseModel
import enum

class UserRole(enum.Enum):
    """用户角色枚举"""
    ADMIN = "admin"
    EDITOR = "editor"
    REVIEWER = "reviewer"
    VIEWER = "viewer"
    GUEST = "guest"

class UserStatus(enum.Enum):
    """用户状态枚举"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    PENDING = "pending"
    SUSPENDED = "suspended"

class User(BaseModel):
    """用户模型"""
    __tablename__ = "users"
    
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    full_name = Column(String(100), nullable=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.VIEWER, nullable=False)
    status = Column(Enum(UserStatus), default=UserStatus.PENDING, nullable=False)
    is_verified = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    last_login = Column(DateTime, nullable=True)
    login_attempts = Column(Integer, default=0)
    failed_login_attempts = Column(Integer, default=0)
    
    # 关系定义
    projects = relationship("Project", back_populates="owner", cascade="all, delete-orphan")
    created_templates = relationship("Template", back_populates="created_by", cascade="all, delete-orphan")
    created_documents = relationship("Document", back_populates="created_by", cascade="all, delete-orphan")
    quality_checks = relationship("QualityCheck", back_populates="checked_by", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', email='{self.email}')>"
```

#### 2.1.3 项目模型

```python
# models/project.py
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from core.database.connection import Base
from models.base import BaseModel

class ProjectStatus(enum.Enum):
    """项目状态枚举"""
    PLANNING = "planning"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class ProjectVisibility(enum.Enum):
    """项目可见性枚举"""
    PRIVATE = "private"
    TEAM = "team"
    PUBLIC = "public"

class Project(BaseModel):
    """项目模型"""
    __tablename__ = "projects"
    
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(Enum(ProjectStatus), default=ProjectStatus.PLANNING, nullable=False)
    visibility = Column(Enum(ProjectVisibility), default=ProjectVisibility.PRIVATE, nullable=False)
    start_date = Column(DateTime, nullable=True)
    end_date = Column(DateTime, nullable=True)
    is_archived = Column(Boolean, default=False)
    tags = Column(String(255), nullable=True)  # 逗号分隔的标签
    
    # 外键关系
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    # 关系定义
    owner = relationship("User", back_populates="projects")
    templates = relationship("Template", back_populates="project", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="project", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Project(id={self.id}, name='{self.name}', status='{self.status}')>"
```

#### 2.1.4 模板模型

```python
# models/template.py
from sqlalchemy import Column, String, Text, JSON, ForeignKey, Integer, Boolean, DateTime
from sqlalchemy.orm import relationship
from core.database.connection import Base
from models.base import BaseModel
import uuid

class TemplateType(enum.Enum):
    """模板类型枚举"""
    GJB438C = "gjb438c"
    ISO = "iso"
    IEEE = "ieee"
    CUSTOM = "custom"

class TemplateCategory(enum.Enum):
    """模板分类枚举"""
    SOFTWARE_REQUIREMENTS = "software_requirements"
    DESIGN_SPECIFICATION = "design_specification"
    TEST_PLAN = "test_plan"
    USER_MANUAL = "user_manual"
    OTHER = "other"

class Template(BaseModel):
    """模板模型"""
    __tablename__ = "templates"
    
    name = Column(String(255), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=False)  # 字节
    file_type = Column(String(50), nullable=False)  # docx, pdf, md等
    template_type = Column(Enum(TemplateType), nullable=False)
    category = Column(Enum(TemplateCategory), nullable=False)
    industry_standard = Column(String(50), nullable=False)  # GJB438C, ISO 9001等
    version = Column(Integer, default=1, nullable=False)
    is_active = Column(Boolean, default=True)
    is_public = Column(Boolean, default=False)
    quality_score = Column(Integer, default=0)  # 0-100
    usage_count = Column(Integer, default=0)
    tags = Column(String(255), nullable=True)
    metadata_json = Column(JSON, nullable=True)  # 存储额外的元数据
    
    # 外键关系
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    # 关系定义
    project = relationship("Project", back_populates="templates")
    created_by = relationship("User", back_populates="created_templates")
    format_rules = relationship("FormatRule", back_populates="template", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="template", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Template(id={self.id}, name='{self.name}', type='{self.template_type}')>"
```

#### 2.1.5 格式规则模型

```python
# models/format_rule.py
from sqlalchemy import Column, String, Integer, JSON, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship
from core.database.connection import Base
from models.base import BaseModel

class RuleType(enum.Enum):
    """规则类型枚举"""
    STYLE = "style"
    STRUCTURE = "structure"
    CONTENT = "content"
    VALIDATION = "validation"

class RuleGroup(enum.Enum):
    """规则分组枚举"""
    TITLE = "title"
    HEADING = "heading"
    PARAGRAPH = "paragraph"
    TABLE = "table"
    FIGURE = "figure"
    REFERENCE = "reference"

class ConflictResolution(enum.Enum):
    """冲突解决策略枚举"""
    PRIORITY = "priority"
    LATEST = "latest"
    MANUAL = "manual"

class FormatRule(BaseModel):
    """格式规则模型"""
    __tablename__ = "format_rules"
    
    rule_id = Column(String(100), nullable=False, index=True)  # gjb438c-title-1
    rule_type = Column(Enum(RuleType), nullable=False)
    rule_group = Column(Enum(RuleGroup), nullable=True)
    priority = Column(Integer, default=0, nullable=False)  # 越大优先级越高
    conditions = Column(JSON, nullable=False)  # 触发条件
    actions = Column(JSON, nullable=False)  # 执行动作
    description = Column(Text, nullable=True)
    is_mandatory = Column(Boolean, default=True)  # 是否强制
    version = Column(Integer, default=1, nullable=False)
    conflict_resolution = Column(Enum(ConflictResolution), default=ConflictResolution.PRIORITY, nullable=False)
    
    # 外键关系
    template_id = Column(UUID(as_uuid=True), ForeignKey("templates.id", ondelete="CASCADE"), nullable=False)
    
    # 关系定义
    template = relationship("Template", back_populates="format_rules")
    
    def __repr__(self):
        return f"<FormatRule(id={self.id}, rule_id='{self.rule_id}', type='{self.rule_type}')>"
```

#### 2.1.6 文档模型

```python
# models/document.py
from sqlalchemy import Column, String, Text, JSON, ForeignKey, Integer, Boolean, DateTime
from sqlalchemy.orm import relationship
from core.database.connection import Base
from models.base import BaseModel

class DocumentStatus(enum.Enum):
    """文档状态枚举"""
    PENDING = "pending"
    GENERATING = "generating"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class DocumentFormat(enum.Enum):
    """文档格式枚举"""
    DOCX = "docx"
    PDF = "pdf"
    HTML = "html"
    MD = "md"
    TXT = "txt"

class GenerationMode(enum.Enum):
    """生成模式枚举"""
    TEMPLATE_FILL = "template_fill"
    INSTRUCTION = "instruction"
    HYBRID = "hybrid"
    INCREMENTAL = "incremental"

class Document(BaseModel):
    """文档模型"""
    __tablename__ = "documents"
    
    name = Column(String(255), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=True)  # 字节
    file_format = Column(Enum(DocumentFormat), nullable=False)
    status = Column(Enum(DocumentStatus), default=DocumentStatus.PENDING, nullable=False)
    version = Column(Integer, default=1, nullable=False)
    segment_count = Column(Integer, default=1)  # 分段数量
    is_published = Column(Boolean, default=False)
    published_at = Column(DateTime, nullable=True)
    generated_at = Column(DateTime, nullable=True)
    metadata_json = Column(JSON, nullable=True)  # 存储额外的元数据
    
    # 评分字段
    quality_score = Column(Integer, default=0)  # 0-100
    compliance_score = Column(Integer, default=0)  # 0-100
    content_hash = Column(String(64), nullable=True)  # 内容哈希，用于去重
    
    # 外键关系
    template_id = Column(UUID(as_uuid=True), ForeignKey("templates.id", ondelete="CASCADE"), nullable=False)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    # 生成配置
    generation_mode = Column(Enum(GenerationMode), nullable=True)
    input_sources = Column(JSON, nullable=True)  # 输入源配置
    quality_requirements = Column(JSON, nullable=True)  # 质量要求
    long_document_options = Column(JSON, nullable=True)  # 长文档处理选项
    
    # 关系定义
    template = relationship("Template", back_populates="documents")
    project = relationship("Project", back_populates="documents")
    created_by = relationship("User", back_populates="created_documents")
    quality_checks = relationship("QualityCheck", back_populates="document", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Document(id={self.id}, name='{self.name}', status='{self.status}')>"
```

#### 2.1.7 质量检查模型

```python
# models/quality_check.py
from sqlalchemy import Column, String, Text, JSON, ForeignKey, Integer, DateTime
from sqlalchemy.orm import relationship
from core.database.connection import Base
from models.base import BaseModel

class CheckType(enum.Enum):
    """检查类型枚举"""
    STRUCTURE = "structure"
    FORMATTING = "formatting"
    CONTENT = "content"
    CONSISTENCY = "consistency"
    COMPLIANCE = "compliance"

class QualityCheck(BaseModel):
    """质量检查模型"""
    __tablename__ = "quality_checks"
    
    check_type = Column(Enum(CheckType), nullable=False)
    overall_score = Column(Integer, nullable=False)  # 0-100
    dimension_scores = Column(JSON, nullable=True)  # 各维度得分
    passed_rules = Column(Integer, default=0)  # 通过的规则数量
    failed_rules = Column(Integer, default=0)  # 失败的规则数量
    warnings = Column(Integer, default=0)  # 警告数量
    fix_suggestions = Column(JSON, nullable=True)  # 修复建议
    check_details = Column(JSON, nullable=True)  # 详细检查结果
    is_final = Column(Boolean, default=False)  # 是否为最终检查
    
    # 外键关系
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    checked_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    
    # 关系定义
    document = relationship("Document", back_populates="quality_checks")
    checked_by = relationship("User", back_populates="quality_checks")
    
    def __repr__(self):
        return f"<QualityCheck(id={self.id}, type='{self.check_type}', score={self.overall_score})>"
```

### 2.2 数据库连接和会话管理

```python
# core/database/connection.py
from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from core.config import settings
import logging

# 配置日志
logger = logging.getLogger(__name__)

# 创建元数据
metadata = MetaData()

# 创建基础模型类
Base = declarative_base(metadata=metadata)

# 数据库引擎配置
def create_engine_from_settings():
    """根据配置创建数据库引擎"""
    engine_config = {
        "pool_size": 10,
        "max_overflow": 20,
        "pool_pre_ping": True,
        "pool_recycle": 3600,
        "echo": settings.DEBUG,
    }
    
    if settings.DATABASE_URL.startswith("sqlite"):
        # SQLite配置
        engine_config.update({
            "connect_args": {"check_same_thread": False},
        })
    elif settings.DATABASE_URL.startswith("postgresql"):
        # PostgreSQL配置
        engine_config.update({
            "poolclass": "sqlalchemy.pool.QueuePool",
        })
    
    return create_engine(settings.DATABASE_URL, **engine_config)

# 创建引擎
engine = create_engine_from_settings()

# 创建会话工厂
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    class_=Session
)

def get_db() -> Session:
    """获取数据库会话"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_database():
    """初始化数据库"""
    try:
        # 创建所有表
        Base.metadata.create_all(bind=engine)
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise

def test_connection():
    """测试数据库连接"""
    try:
        with engine.connect() as conn:
            conn.execute("SELECT 1")
        logger.info("Database connection test passed")
        return True
    except Exception as e:
        logger.error(f"Database connection test failed: {e}")
        return False
```

### 2.3 Alembic迁移配置

```python
# migrations/env.py
import os
import sys
from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# 导入模型
from models.user import User
from models.project import Project
from models.template import Template
from models.format_rule import FormatRule
from models.document import Document
from models.quality_check import QualityCheck
from core.database.connection import Base

# 配置日志
config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# 设置目标元数据
target_metadata = Base.metadata

def get_url():
    """获取数据库URL"""
    from core.config import settings
    return settings.DATABASE_URL

def run_migrations_offline():
    """离线迁移"""
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online():
    """在线迁移"""
    configuration = config.get_section(config_ini_section)
    configuration["sqlalchemy.url"] = get_url()
    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
        )

        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

### 2.4 初始迁移文件

```python
# migrations/versions/001_initial.py
"""Initial migration

Revision ID: 001_initial
Revises:
Create Date: 2025-11-10 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001_initial'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    """升级数据库"""
    # 创建users表
    op.create_table('users',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('username', sa.String(length=50), nullable=False),
        sa.Column('email', sa.String(length=100), nullable=False),
        sa.Column('full_name', sa.String(length=100), nullable=True),
        sa.Column('hashed_password', sa.String(length=255), nullable=False),
        sa.Column('role', sa.Enum('admin', 'editor', 'reviewer', 'viewer', 'guest', name='userrole'), nullable=False),
        sa.Column('status', sa.Enum('active', 'inactive', 'pending', 'suspended', name='userstatus'), nullable=False),
        sa.Column('is_verified', sa.Boolean(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('last_login', sa.DateTime(), nullable=True),
        sa.Column('login_attempts', sa.Integer(), nullable=False),
        sa.Column('failed_login_attempts', sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email'),
        sa.UniqueConstraint('username')
    )
    
    # 创建projects表
    op.create_table('projects',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('status', sa.Enum('planning', 'active', 'paused', 'completed', 'cancelled', name='projectstatus'), nullable=False),
        sa.Column('visibility', sa.Enum('private', 'team', 'public', name='projectvisibility'), nullable=False),
        sa.Column('start_date', sa.DateTime(), nullable=True),
        sa.Column('end_date', sa.DateTime(), nullable=True),
        sa.Column('is_archived', sa.Boolean(), nullable=False),
        sa.Column('tags', sa.String(length=255), nullable=True),
        sa.Column('owner_id', sa.UUID(), nullable=False),
        sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    
    # 创建templates表
    op.create_table('templates',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('file_name', sa.String(length=255), nullable=False),
        sa.Column('file_path', sa.String(length=500), nullable=False),
        sa.Column('file_size', sa.Integer(), nullable=False),
        sa.Column('file_type', sa.String(length=50), nullable=False),
        sa.Column('template_type', sa.Enum('gjb438c', 'iso', 'ieee', 'custom', name='templatetype'), nullable=False),
        sa.Column('category', sa.Enum('software_requirements', 'design_specification', 'test_plan', 'user_manual', 'other', name='templatecategory'), nullable=False),
        sa.Column('industry_standard', sa.String(length=50), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('is_public', sa.Boolean(), nullable=False),
        sa.Column('quality_score', sa.Integer(), nullable=False),
        sa.Column('usage_count', sa.Integer(), nullable=False),
        sa.Column('tags', sa.String(length=255), nullable=True),
        sa.Column('metadata_json', sa.JSON(), nullable=True),
        sa.Column('project_id', sa.UUID(), nullable=False),
        sa.Column('created_by_id', sa.UUID(), nullable=False),
        sa.ForeignKeyConstraint(['created_by_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    
    # 创建format_rules表
    op.create_table('format_rules',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('rule_id', sa.String(length=100), nullable=False),
        sa.Column('rule_type', sa.Enum('style', 'structure', 'content', 'validation', name='ruletype'), nullable=False),
        sa.Column('rule_group', sa.Enum('title', 'heading', 'paragraph', 'table', 'figure', 'reference', name='rulegroup'), nullable=True),
        sa.Column('priority', sa.Integer(), nullable=False),
        sa.Column('conditions', sa.JSON(), nullable=False),
        sa.Column('actions', sa.JSON(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_mandatory', sa.Boolean(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('conflict_resolution', sa.Enum('priority', 'latest', 'manual', name='conflictresolution'), nullable=False),
        sa.Column('template_id', sa.UUID(), nullable=False),
        sa.ForeignKeyConstraint(['template_id'], ['templates.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('rule_id', 'template_id')
    )
    
    # 创建documents表
    sa.Enum('pending', 'generating', 'completed', 'failed', 'cancelled', name='documentstatus').create(op.get_bind())
    sa.Enum('docx', 'pdf', 'html', 'md', 'txt', name='documentformat').create(op.get_bind())
    sa.Enum('template_fill', 'instruction', 'hybrid', 'incremental', name='generationmode').create(op.get_bind())
    
    op.create_table('documents',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('file_name', sa.String(length=255), nullable=False),
        sa.Column('file_path', sa.String(length=500), nullable=False),
        sa.Column('file_size', sa.Integer(), nullable=True),
        sa.Column('file_format', sa.Enum('docx', 'pdf', 'html', 'md', 'txt', name='documentformat'), nullable=False),
        sa.Column('status', sa.Enum('pending', 'generating', 'completed', 'failed', 'cancelled', name='documentstatus'), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('segment_count', sa.Integer(), nullable=False),
        sa.Column('is_published', sa.Boolean(), nullable=False),
        sa.Column('published_at', sa.DateTime(), nullable=True),
        sa.Column('generated_at', sa.DateTime(), nullable=True),
        sa.Column('metadata_json', sa.JSON(), nullable=True),
        sa.Column('quality_score', sa.Integer(), nullable=False),
        sa.Column('compliance_score', sa.Integer(), nullable=False),
        sa.Column('content_hash', sa.String(length=64), nullable=True),
        sa.Column('generation_mode', sa.Enum('template_fill', 'instruction', 'hybrid', 'incremental', name='generationmode'), nullable=True),
        sa.Column('input_sources', sa.JSON(), nullable=True),
        sa.Column('quality_requirements', sa.JSON(), nullable=True),
        sa.Column('long_document_options', sa.JSON(), nullable=True),
        sa.Column('template_id', sa.UUID(), nullable=False),
        sa.Column('project_id', sa.UUID(), nullable=False),
        sa.Column('created_by_id', sa.UUID(), nullable=False),
        sa.ForeignKeyConstraint(['created_by_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['template_id'], ['templates.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    
    # 创建quality_checks表
    sa.Enum('structure', 'formatting', 'content', 'consistency', 'compliance', name='checktype').create(op.get_bind())
    
    op.create_table('quality_checks',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('check_type', sa.Enum('structure', 'formatting', 'content', 'consistency', 'compliance', name='checktype'), nullable=False),
        sa.Column('overall_score', sa.Integer(), nullable=False),
        sa.Column('dimension_scores', sa.JSON(), nullable=True),
        sa.Column('passed_rules', sa.Integer(), nullable=False),
        sa.Column('failed_rules', sa.Integer(), nullable=False),
        sa.Column('warnings', sa.Integer(), nullable=False),
        sa.Column('fix_suggestions', sa.JSON(), nullable=True),
        sa.Column('check_details', sa.JSON(), nullable=True),
        sa.Column('is_final', sa.Boolean(), nullable=False),
        sa.Column('document_id', sa.UUID(), nullable=False),
        sa.Column('checked_by_id', sa.UUID(), nullable=True),
        sa.ForeignKeyConstraint(['checked_by_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    
    # 创建索引
    op.create_index('ix_users_username', 'users', ['username'])
    op.create_index('ix_users_email', 'users', ['email'])
    op.create_index('ix_projects_name', 'projects', ['name'])
    op.create_index('ix_templates_name', 'templates', ['name'])
    op.create_index('ix_templates_type', 'templates', ['template_type'])
    op.create_index('ix_documents_name', 'documents', ['name'])
    op.create_index('ix_documents_status', 'documents', ['status'])

def downgrade():
    """降级数据库"""
    # 删除表（按依赖顺序）
    op.drop_table('quality_checks')
    op.drop_table('documents')
    op.drop_table('format_rules')
    op.drop_table('templates')
    op.drop_table('projects')
    op.drop_table('users')
    
    # 删除枚举类型
    sa.Enum('structure', 'formatting', 'content', 'consistency', 'compliance', name='checktype').drop(op.get_bind())
    sa.Enum('pending', 'generating', 'completed', 'failed', 'cancelled', name='documentstatus').drop(op.get_bind())
    sa.Enum('docx', 'pdf', 'html', 'md', 'txt', name='documentformat').drop(op.get_bind())
    sa.Enum('template_fill', 'instruction', 'hybrid', 'incremental', name='generationmode').drop(op.get_bind())
    sa.Enum('priority', 'latest', 'manual', name='conflictresolution').drop(op.get_bind())
    sa.Enum('style', 'structure', 'content', 'validation', name='ruletype').drop(op.get_bind())
    sa.Enum('title', 'heading', 'paragraph', 'table', 'figure', 'reference', name='rulegroup').drop(op.get_bind())
    sa.Enum('gjb438c', 'iso', 'ieee', 'custom', name='templatetype').drop(op.get_bind())
    sa.Enum('software_requirements', 'design_specification', 'test_plan', 'user_manual', 'other', name='templatecategory').drop(op.get_bind())
    sa.Enum('planning', 'active', 'paused', 'completed', 'cancelled', name='projectstatus').drop(op.get_bind())
    sa.Enum('private', 'team', 'public', name='projectvisibility').drop(op.get_bind())
    sa.Enum('admin', 'editor', 'reviewer', 'viewer', 'guest', name='userrole').drop(op.get_bind())
    sa.Enum('active', 'inactive', 'pending', 'suspended', name='userstatus').drop(op.get_bind())
```

## Phase 3: API基础设施搭建（Week 2: 2025.11.14-2025.11.18）

### 3.1 FastAPI主应用配置

```python
# app/main.py
import os
import logging
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.openapi.utils import get_openapi
from starlette.middleware.base import BaseHTTPMiddleware
from core.config import settings
from api.v1 import api_router
from core.logger import setup_logger
from core.database.connection import init_database, test_connection
from core.exceptions import LumoscribeException

# 配置日志
setup_logger()
logger = logging.getLogger(__name__)

def create_app() -> FastAPI:
    """创建FastAPI应用实例"""
    app = FastAPI(
        title=settings.API_TITLE,
        description=settings.API_DESCRIPTION,
        version=settings.API_VERSION,
        debug=settings.DEBUG,
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
        openapi_url="/openapi.json" if settings.DEBUG else None,
    )
    
    # 配置CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
        allow_methods=settings.CORS_ALLOW_METHODS,
        allow_headers=settings.CORS_ALLOW_HEADERS,
    )
    
    # 配置可信主机中间件
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["*"] if settings.DEBUG else settings.CORS_ORIGINS
    )
    
    # 添加自定义中间件
    app.add_middleware(RequestLoggingMiddleware)
    
    # 注册路由
    app.include_router(api_router, prefix=f"/api/{settings.API_VERSION}")
    
    # 健康检查端点
    @app.get("/health", response_model=dict, tags=["Health"])
    async def health_check():
        """健康检查端点"""
        try:
            # 测试数据库连接
            db_connected = test_connection()
            
            # 测试Redis连接（如果配置了的话）
            redis_connected = True
            if settings.REDIS_URL:
                try:
                    import redis.asyncio as redis
                    redis_client = redis.from_url(settings.REDIS_URL)
                    await redis_client.ping()
                except Exception:
                    redis_connected = False
            
            return {
                "status": "healthy" if db_connected and redis_connected else "degraded",
                "version": settings.API_VERSION,
                "database": "connected" if db_connected else "disconnected",
                "redis": "connected" if redis_connected else "disconnected",
                "timestamp": __import__('datetime').datetime.utcnow().isoformat()
            }
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            raise HTTPException(status_code=503, detail="Service unavailable")
    
    # 根路径重定向到健康检查
    @app.get("/", include_in_schema=False)
    async def root():
        return {"message": "Lumoscribe AI API", "version": settings.API_VERSION}
    
    # 全局异常处理器
    @app.exception_handler(LumoscribeException)
    async def lumoscribe_exception_handler(request: Request, exc: LumoscribeException):
        """处理Lumoscribe异常"""
        logger.error(f"LumoscribeException: {exc.message}")
        return JSONResponse(
            status_code=exc.code,
            content={
                "success": False,
                "error": exc.message,
                "code": exc.code,
                "timestamp": __import__('datetime').datetime.utcnow().isoformat()
            }
        )
    
    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        """处理HTTP异常"""
        logger.warning(f"HTTPException: {exc.status_code} - {exc.detail}")
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "error": exc.detail,
                "code": exc.status_code,
                "timestamp": __import__('datetime').datetime.utcnow().isoformat()
            }
        )
    
    # 应用启动事件
    @app.on_event("startup")
    async def startup_event():
        """应用启动时的初始化"""
        logger.info("Starting Lumoscribe AI application...")
        
        # 初始化数据库
        try:
            init_database()
            logger.info("Database initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            raise
        
        # 测试数据库连接
        if not test_connection():
            logger.error("Database connection test failed")
            raise Exception("Database connection test failed")
        
        logger.info("Application startup completed successfully")
    
    # 应用关闭事件
    @app.on_event("shutdown")
    async def shutdown_event():
        """应用关闭时的清理"""
        logger.info("Shutting down Lumoscribe AI application...")
        logger.info("Application shutdown completed")
    
    return app

# 创建应用实例
app = create_app()

# 自定义中间件
class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """请求日志中间件"""
    async def dispatch(self, request, call_next):
        import time
        start_time = time.time()
        
        # 记录请求信息
        logger.info(f"Request: {request.method} {request.url}")
        
        # 处理请求
        response = await call_next(request)
        
        # 记录响应信息
        process_time = time.time() - start_time
        response.headers["X-Process-Time"] = str(process_time)
        logger.info(f"Response: {response.status_code} - {process_time:.3f}s")
        
        return response

# 自定义OpenAPI配置
def custom_openapi():
    """自定义OpenAPI配置"""
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title=settings.API_TITLE,
        version=settings.API_VERSION,
        description=settings.API_DESCRIPTION,
        routes=app.routes,
    )
    
    # 添加安全方案
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT"
        }
    }
    
    # 为所有端点添加安全要求
    for path in openapi_schema["paths"].values():
        for operation in path.values():
            if operation.get("operationId") != "health_check":
                operation["security"] = [{"BearerAuth": []}]
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi
```