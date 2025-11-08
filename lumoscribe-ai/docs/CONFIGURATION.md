# Lumoscribe AI 配置指南

## 概述

Lumoscribe AI 采用分层配置管理，支持环境变量、配置文件和运行时配置。本文档详细介绍所有配置选项。

## 配置层次

1. **默认配置**: 代码中的默认值
2. **配置文件**: `config/config.yaml`
3. **环境变量**: `.env` 文件或系统环境变量
4. **运行时配置**: API 或 CLI 动态配置

## 核心配置

### AI 服务配置

#### 模型提供者
```env
# 选择模型提供者 (openai, ollama)
LLM_PROVIDER=ollama

# OpenAI 配置
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx
OPENAI_API_BASE=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o
OPENAI_EMBEDDING_MODEL=text-embedding-3-large

# Ollama 配置
OLLAMA_API_BASE=http://localhost:11434
OLLAMA_MODEL=qwen3:4b
OLLAMA_EMBEDDING_MODEL=bge-m3:latest
```

#### 生成参数
```env
# 通用参数
LLM_TEMPERATURE=0.7
LLM_MAX_TOKENS=4096
LLM_TIMEOUT=60
LLM_RETRY_ATTEMPTS=3
LLM_RETRY_DELAY=1.0
```

#### LangChain 配置
```env
# LangChain 追踪（已禁用）
LANGCHAIN_TRACING_V2=false
LANGCHAIN_API_KEY=  # 已禁用，不使用API密钥
LANGCHAIN_ENDPOINT=  # 已禁用，不使用远程端点

# 本地追踪
ENABLE_LOCAL_TRACING=true
LOCAL_TRACE_DIR=./trace_logs
ENABLE_METRICS_COLLECTION=true
METRICS_RETENTION_DAYS=30
```

### 向量数据库配置

#### ChromaDB (推荐)
```env
# 基础配置
VECTOR_DB=chromadb
CHROMA_DB_PATH=./chroma_db
CHROMA_COLLECTION_NAME=documents
CHROMA_DISTANCE_FUNCTION=cosine

# 服务器配置 (可选)
CHROMA_HOST=localhost
CHROMA_PORT=8000
CHROMA_AUTH_TOKEN=your-token
```

#### SQLite-VSS (已弃用)
```env
# 不推荐使用，仅用于向后兼容
SQLITE_VSS_ENABLED=false
VSS_DIMENSIONS=1536
```

### 数据库配置

#### 主数据库
```env
# SQLite (默认)
DATABASE_URL=sqlite:///./lumoscribe.db

# PostgreSQL (推荐用于生产环境)
DATABASE_URL=postgresql://username:password@localhost:5432/lumoscribe

# 连接池配置
DB_POOL_SIZE=10
DB_MAX_OVERFLOW=20
DB_POOL_RECYCLE=3600
DB_POOL_PRE_PING=true
DB_ECHO=false
```

#### Redis 缓存
```env
# Redis 配置
REDIS_URL=redis://localhost:6379/0
REDIS_DB=0
REDIS_PASSWORD=
REDIS_MAX_CONNECTIONS=20
```

#### Neo4j 图数据库 (可选)
```env
# Neo4j 配置
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=password
NEO4J_DATABASE=neo4j
NEO4J_MAX_LIFETIME=3600
NEO4J_TIMEOUT=30
```

### 文档处理配置

#### OCR 配置
```env
# OCR 引擎
OCR_DEFAULT_ENGINE=auto
OCR_MODELS=paddleocr,pp-structure,pp-chatocr,auto

# 图像处理
IMAGE_DPI=300
IMAGE_QUALITY=95
OCR_CONFIDENCE_THRESHOLD=0.8

# OCR 缓存
OCR_CACHE_DIR=/tmp/ocr_cache
OCR_CACHE_TTL=86400
```

#### 文档处理
```env
# 支持的文件类型
ALLOWED_EXTENSIONS=doc,docx,pdf,txt,md,jpg,png,jpeg

# 文件大小限制
MAX_FILE_SIZE=104857600

# 处理配置
TEMPLATE_SEGMENTATION_ENABLED=true
MAX_SEGMENT_LENGTH=2000
SEGMENT_OVERLAP_RATIO=0.1
```

### 缓存配置

#### 多级缓存
```env
# 基础缓存
DEFAULT_CACHE_TTL=300
TEMPLATE_CACHE_TTL=3600
OCR_CACHE_TTL=86400

# L1 缓存 (内存)
L1_CACHE_MAX_SIZE=1000
L1_CACHE_MAX_BYTES=104857600
L1_CACHE_TTL=60

# L2 缓存 (磁盘)
L2_CACHE_TTL=3600
```

### 安全配置

#### JWT 认证
```env
# JWT 配置
SECRET_KEY=your-super-secret-key-at-least-32-characters-long
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
JWT_ALGORITHM=HS256
JWT_ISSUER=lumoscribe.ai
JWT_AUDIENCE=lumoscribe-users
```

#### CORS 配置
```env
# CORS 设置
CORS_ORIGINS=*
CORS_ALLOW_CREDENTIALS=true
CORS_ALLOW_METHODS=GET,POST,PUT,DELETE,OPTIONS
CORS_ALLOW_HEADERS=*
```

### 服务配置

#### API 服务
```env
# API 基本信息
API_TITLE=Lumoscribe AI API
API_DESCRIPTION=智能文档自动化生成平台API
API_CONTACT_NAME=Lumoscribe Team
API_CONTACT_EMAIL=contact@lumoscribe.ai

# 任务队列
TASK_QUEUE_BACKEND=redis
TASK_QUEUE_URL=redis://localhost:6379/1
```

#### 存储配置
```env
# 文件存储
STORAGE_BACKEND=local
LOCAL_STORAGE_PATH=/tmp/lumoscribe

# 云存储 (可选)
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key
AWS_BUCKET_NAME=lumoscribe-docs
AWS_REGION=us-east-1
```

#### 监控配置
```env
# 指标收集
METRICS_ENABLED=true
METRICS_PORT=9091
METRICS_PATH=/metrics

# 日志配置
LOG_LEVEL=INFO
LOG_FORMAT=%(asctime)s - %(name)s - %(levelname)s - %(message)s
LOG_FILE_PATH=logs/lumoscribe.log
LOG_MAX_SIZE=104857600
LOG_BACKUP_COUNT=5
```

### 业务配置

#### 质量控制
```env
# 质量阈值
FORMAT_COMPLIANCE_THRESHOLD=0.99
CONTENT_ACCURACY_THRESHOLD=0.9
MIN_QUALITY_SCORE=0.8
```

#### 批量处理
```env
# 批量处理限制
BATCH_SIZE_LIMIT=100
MAX_CONCURRENT_TASKS=10
TASK_TIMEOUT=3600
```

## 配置文件

### 主配置文件 (config/config.yaml)
```yaml
# 应用基础配置
app:
  name: "Lumoscribe AI"
  version: "2.0.0"
  debug: false
  environment: "production"

# AI 服务配置
ai:
  provider: "ollama"
  models:
    openai:
      api_key: "${OPENAI_API_KEY}"
      api_base: "https://api.openai.com/v1"
      model: "gpt-4o"
      embedding_model: "text-embedding-3-large"
    ollama:
      api_base: "http://localhost:11434"
      model: "qwen3:4b"
      embedding_model: "bge-m3:latest"
  parameters:
    temperature: 0.7
    max_tokens: 4096
    timeout: 60
    retry_attempts: 3
    retry_delay: 1.0

# 向量数据库配置
vector_db:
  type: "chromadb"
  chromadb:
    database_path: "./chroma_db"
    collection_name: "documents"
    distance_function: "cosine"
    host: "localhost"
    port: 8000

# 主数据库配置
database:
  url: "${DATABASE_URL}"
  pool:
    size: 10
    max_overflow: 20
    recycle: 3600
    pre_ping: true
  echo: false

# 缓存配置
cache:
  redis:
    url: "${REDIS_URL}"
    db: 0
    max_connections: 20
  l1:
    max_size: 1000
    max_bytes: 104857600
    ttl: 60
  l2:
    ttl: 3600

# 文档处理配置
document_processing:
  ocr:
    default_engine: "auto"
    models: ["paddleocr", "pp-structure", "pp-chatocr", "auto"]
    image:
      dpi: 300
      quality: 95
    confidence_threshold: 0.8
    cache:
      dir: "/tmp/ocr_cache"
      ttl: 86400
  supported_formats: ["doc", "docx", "pdf", "txt", "md", "jpg", "png", "jpeg"]
  max_file_size: 104857600
  segmentation:
    enabled: true
    max_length: 2000
    overlap_ratio: 0.1

# 安全配置
security:
  jwt:
    secret_key: "${SECRET_KEY}"
    access_token_expire_minutes: 30
    refresh_token_expire_days: 7
    algorithm: "HS256"
    issuer: "lumoscribe.ai"
    audience: "lumoscribe-users"
  cors:
    origins: ["*"]
    allow_credentials: true
    allow_methods: ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
    allow_headers: ["*"]

# 服务配置
services:
  api:
    title: "Lumoscribe AI API"
    description: "智能文档自动化生成平台API"
    contact:
      name: "Lumoscribe Team"
      email: "contact@lumoscribe.ai"
  task_queue:
    backend: "redis"
    url: "redis://localhost:6379/1"
  storage:
    backend: "local"
    local_path: "/tmp/lumoscribe"

# 监控配置
monitoring:
  metrics:
    enabled: true
    port: 9091
    path: "/metrics"
  logging:
    level: "INFO"
    format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    file:
      path: "logs/lumoscribe.log"
      max_size: 104857600
      backup_count: 5

# 业务配置
business:
  quality_control:
    format_compliance_threshold: 0.99
    content_accuracy_threshold: 0.9
    min_quality_score: 0.8
  batch_processing:
    size_limit: 100
    max_concurrent_tasks: 10
    task_timeout: 3600
```

### 环境特定配置

#### 开发环境 (config/development.yaml)
```yaml
app:
  debug: true
  environment: "development"

database:
  echo: true

monitoring:
  logging:
    level: "DEBUG"

services:
  api:
    reload: true
```

#### 生产环境 (config/production.yaml)
```yaml
app:
  debug: false
  environment: "production"

database:
  echo: false

monitoring:
  logging:
    level: "WARNING"

security:
  jwt:
    access_token_expire_minutes: 15
```

#### 测试环境 (config/testing.yaml)
```yaml
app:
  debug: true
  environment: "testing"

database:
  url: "sqlite:///./test.db"

cache:
  redis:
    url: "redis://localhost:6379/15"
```

## 配置验证

### 配置检查命令
```bash
# 检查所有配置
python run.py config check

# 检查特定配置
python run.py config check --section ai
python run.py config check --section database

# 验证配置文件
python run.py config validate --file config/config.yaml
```

### 配置测试
```bash
# 测试数据库连接
python run.py config test --component database

# 测试 AI 服务
python run.py config test --component ai

# 测试向量数据库
python run.py config test --component vector_db
```

## 配置最佳实践

### 1. 安全性
- 使用强密码和长密钥
- 定期轮换 API 密钥
- 不要在代码中硬编码敏感信息
- 使用环境变量存储敏感配置

### 2. 性能优化
- 根据硬件资源调整连接池大小
- 合理设置缓存 TTL
- 启用适当的监控指标

### 3. 可维护性
- 使用版本控制管理配置文件
- 为不同环境创建独立配置
- 定期备份配置文件
- 文档化自定义配置项

### 4. 部署考虑
- 使用容器环境变量
- 实现配置热重载
- 设置配置验证检查
- 提供配置回滚机制

## 故障排除

### 常见配置问题

#### 1. 数据库连接失败
```
Error: Could not connect to database
```
**解决方案**:
- 检查 `DATABASE_URL` 格式
- 验证数据库服务状态
- 确认网络连接和防火墙设置

#### 2. AI 服务不可用
```
Error: AI service connection timeout
```
**解决方案**:
- 检查 `LLM_PROVIDER` 设置
- 验证 API 密钥有效性
- 确认网络连接到 AI 服务

#### 3. 向量数据库初始化失败
```
Error: ChromaDB initialization failed
```
**解决方案**:
- 检查 `CHROMA_DB_PATH` 权限
- 确认磁盘空间充足
- 验证 ChromaDB 版本兼容性

### 配置调试

#### 启用详细日志
```env
LOG_LEVEL=DEBUG
DB_ECHO=true
```

#### 配置诊断命令
```bash
# 显示当前配置
python run.py config show

# 显示配置差异
python run.py config diff --env production

# 导出配置
python run.py config export --format json
```

## 版本兼容性

### 配置版本映射

| 版本 | 配置格式 | 主要变化 |
|------|----------|----------|
| 1.x | .env | 基础环境变量配置 |
| 2.0 | YAML + .env | 结构化配置，支持分层 |
| 2.1 | YAML + .env | 新增 ChromaDB 支持 |

### 迁移配置

#### 从 1.x 迁移到 2.0
```bash
# 自动迁移
python run.py config migrate --from-version 1.x --to-version 2.0

# 手动迁移
cp .env .env.backup
python scripts/migrate_config.py
```

## 技术支持

- **配置文档**: https://docs.lumoscribe.ai/configuration
- **配置示例**: https://github.com/lumoscribe-ai/config-examples
- **支持**: support@lumoscribe.ai
- **社区**: https://community.lumoscribe.ai

---

**注意**: 配置更改后需要重启服务才能生效。生产环境建议先在测试环境验证配置。