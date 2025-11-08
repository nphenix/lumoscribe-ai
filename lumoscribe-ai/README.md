# Lumoscribe AI

基于LangChain 1.0 + ChromaDB的AI文档处理系统，为工业制造领域提供智能化文档管理解决方案。

## 🎯 项目概述

Lumoscribe AI 是一个基于LangChain 1.0框架的智能文档自动化生成平台，专为工业制造领域的技术文档管理而设计。系统采用微服务架构，支持多模型AI集成，提供从文档处理、向量化存储到智能检索的完整知识库解决方案。

## 🌟 核心特性

### 多模型AI支持
- **OpenAI GPT-4o**：强大的通用语言模型
- **Ollama本地模型**：支持私有化部署和离线使用
- **动态模型路由**：运行时模型切换和负载均衡

### 智能文档处理
- **文档类型检测**：自动识别文本、扫描和混合文档
- **结构化文档处理**：支持Word、PDF、Excel等格式
- **扫描文档处理**：OCR识别和图像文档处理
- **智能分块**：基于Unstructured的文档分块

### 知识库建设
- **ChromaDB向量存储**：高性能向量数据库
- **语义检索**：基于向量相似度的智能搜索
- **混合查询**：向量+全文+元数据混合检索
- **批量处理**：高效的批量文档处理

### 质量控制体系
- **格式合规检查**：基于GJB438C等标准的自动检查
- **内容质量评估**：多维度质量评分和改进建议
- **一致性验证**：跨文档内容一致性检查

### 微服务架构
- **模块化设计**：文档处理、知识库、索引管理、查询处理
- **统一配置管理**：环境变量驱动的配置系统
- **完整监控体系**：Prometheus + Grafana监控方案

## 📋 技术栈

### 核心框架
- **LangChain 1.0** - AI应用开发框架
- **LlamaIndex** - 数据框架和索引
- **Unstructured** - 文档处理和分块
- **FastAPI** - 异步Web框架
- **SQLAlchemy** - ORM框架

### 数据库
- **ChromaDB** - 向量数据库（推荐）
- **SQLite** - 轻量级关系数据库
- **Redis** - 缓存和消息队列
- **Neo4j** - 图数据库（可选）

### AI服务
- **OpenAI API** - 云端AI服务
- **Ollama** - 本地AI模型管理
- **PaddleOCR** - OCR识别服务

### 监控和运维
- **Prometheus** - 指标收集
- **Grafana** - 可视化仪表板
- **Node Exporter** - 系统指标收集

## 🚀 快速开始

### 环境要求
- Python 3.11+
- Docker (可选)
- Redis (可选)

### 安装步骤

1. **克隆项目**
   ```bash
   git clone <repository-url>
   cd lumoscribe-ai
   ```

2. **创建虚拟环境**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   # 或
   venv\Scripts\activate     # Windows
   ```

3. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

4. **配置环境变量**
   ```bash
   cp .env.example .env
   # 编辑 .env 文件，配置您的环境变量
   ```

5. **快速启动**
   ```bash
   # 完整设置并启动
   python run.py all
   
   # 或分步操作
   python run.py check      # 检查环境
   python run.py install    # 安装依赖
   python run.py start      # 启动应用
   ```

### Docker部署

```bash
# 构建镜像
docker build -t lumoscribe-ai .

# 启动容器
docker run -p 8000:8000 lumoscribe-ai
```

## 📖 使用指南

### API文档
启动应用后，访问 `http://localhost:8000/docs` 查看交互式API文档。

### 配置说明

#### 多模型配置
```env
# 选择模型提供者
LLM_PROVIDER=ollama  # 或 openai

# OpenAI配置
OPENAI_API_KEY=your-api-key
OPENAI_MODEL=gpt-4o
OPENAI_EMBEDDING_MODEL=text-embedding-3-large

# Ollama配置
OLLAMA_API_BASE=http://localhost:11434
OLLAMA_MODEL=qwen3:4b
OLLAMA_EMBEDDING_MODEL=nomic-embed-text
```

#### 向量数据库配置
```env
# ChromaDB (推荐)
VECTOR_DB=chromadb
CHROMA_DB_PATH=./chroma_db

# SQLite-VSS (已弃用)
# VECTOR_DB=sqlite-vss
```

#### 数据库配置
```env
# SQLite (默认)
DATABASE_URL=sqlite:///./lumoscribe.db

# PostgreSQL (可选)
DATABASE_URL=postgresql://user:password@localhost/dbname
```

### 监控配置
```env
# Prometheus配置
METRICS_ENABLED=true
METRICS_PORT=9091
METRICS_PATH=/metrics
```

### 文档处理示例
```bash
# 处理单个文档
python run.py process upload file.pdf

# 批量处理文档
python run.py process batch

# 知识库管理
python run.py kb
```

## 🏗️ 架构设计

### 三层架构
```
┌─────────────────────────────────────────────────────────────┐
│                   LangChain 1.0                         │
│              AI应用开发框架层                              │
├─────────────────────────────────────────────────────────────┤
│                 LlamaIndex                              │
│              数据框架和索引层                               │
├─────────────────────────────────────────────────────────────┤
│               Unstructured                              │
│              文档处理和分块层                               │
└─────────────────────────────────────────────────────────────┘
```

### 微服务架构
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   文档处理服务   │    │   知识库服务     │    │   索引管理服务   │
│                 │    │                 │    │                 │
│ - 文档类型检测  │    │ - 向量存储      │    │ - 向量索引      │
│ - 结构化处理    │    │ - 语义检索      │    │ - 全文索引      │
│ - 扫描文档处理  │    │ - 混合查询      │    │ - 元数据索引    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌─────────────────┐
                    │   查询处理服务   │
                    │                 │
                    │ - 查询路由      │
                    │ - 结果合并      │
                    │ - 缓存管理      │
                    └─────────────────┘
```

### 数据流
```
文档输入 → 类型检测 → 内容提取 → 智能分块 → 向量化 → 存储到ChromaDB
    ↓          ↓          ↓          ↓          ↓           ↓
  配置管理 ← 处理监控 ← 质量控制 ← 索引管理 ← 查询处理 ← 用户查询
```

## 📊 监控和指标

### Prometheus指标
- HTTP请求量和响应时间
- 错误率和异常统计
- 数据库连接状态
- ChromaDB向量存储状态
- LangChain调用指标
- 文档处理性能指标

### Grafana仪表板
- 系统资源使用率
- 服务健康状态
- API性能指标
- 知识库统计信息
- 文档处理质量指标

## 🧪 测试

### 运行测试
```bash
# 单元测试
python -m pytest tests/

# 集成测试
python -m pytest tests/ -m integration

# 多模型测试
python -m pytest tests/ -m multimodal

# 文档处理测试
python -m pytest tests/ -m document_processing

# 向量数据库测试
python -m pytest tests/ -m vector_db
```

### 测试覆盖
- 核心组件单元测试
- API集成测试
- 多模型切换测试
- 文档处理流程测试
- 向量数据库操作测试
- ChromaDB集成测试

## 🔧 开发指南

### 代码结构
```
lumoscribe-ai/
├── app/                    # 主应用程序入口
├── core/                   # 核心组件
│   ├── config/            # 配置管理
│   ├── database/          # 数据库管理
│   ├── exceptions/        # 异常处理
│   ├── integrations/      # 外部集成
│   ├── interfaces/        # 接口定义
│   ├── logger/            # 日志系统
│   └── models/           # 数据模型
├── services/              # 业务服务层
│   ├── document_processing/ # 文档处理服务
│   ├── knowledge_base/    # 知识库服务
│   └── index_management/  # 索引管理服务
└── tests/                 # 测试代码
```

### 开发规范
- **代码格式**：Black格式化
- **类型检查**：MyPy静态分析
- **代码质量**：Flake8代码检查
- **测试覆盖**：pytest测试框架

### 贡献指南
1. Fork项目
2. 创建功能分支
3. 提交更改
4. 推送到分支
5. 创建Pull Request

### 兼容性说明
- **LangChain 1.0**：已完全兼容
- **LlamaIndex**：已更新到最新版本
- **Unstructured**：已更新到最新版本
- **ChromaDB**：已替换SQLite-VSS

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🤝 贡献者

感谢所有为本项目做出贡献的开发者！

## 📞 联系方式

- 邮箱：contact@lumoscribe.ai
- 官网：https://lumoscribe.ai

## 📝 更新日志

### v2.0.0 (2024-01-15)
- 🔄 **重大更新**：从SQLite-VSS迁移到ChromaDB
- 🚀 **升级**：LangChain 1.0完全兼容
- 📦 **新增**：Unstructured文档处理集成
- 🔧 **优化**：LlamaIndex集成更新
- 🛠️ **修复**：多模型兼容性问题

### v1.5.0 (2023-12-01)
- 🌟 **新增**：多模型AI支持
- 📊 **新增**：监控和指标系统
- 🔧 **优化**：微服务架构

查看 [CHANGELOG.md](CHANGELOG.md) 了解完整版本更新详情。

## 🔄 迁移指南

### 从SQLite-VSS迁移到ChromaDB
1. 备份现有数据
2. 更新配置文件中的向量数据库设置
3. 运行数据迁移脚本
4. 验证数据完整性

详细迁移步骤请参考 [MIGRATION.md](MIGRATION.md)。

---

**Lumoscribe AI** - 让文档处理更智能、更高效