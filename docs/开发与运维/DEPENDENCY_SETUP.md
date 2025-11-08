# Lumoscribe AI 依赖库安装和配置指南

## 概述

本文档提供了 Lumoscribe AI 项目的完整依赖库安装和配置指南，确保开发环境的一致性和可重复性。

## 环境要求

### 系统要求
- **操作系统**: Windows 10/11, macOS 10.15+, 或 Linux (Ubuntu 20.04+)
- **Python 版本**: 3.11.x
- **内存**: 8GB RAM (推荐 16GB)
- **磁盘空间**: 20GB 可用空间

### 开发工具要求
- **Conda** (推荐) 或 **pip**
- **Git** 2.30+
- **Node.js** 16.0+ (用于文档工具)

## 安装步骤

### 1. 克隆项目仓库

```bash
git clone <your-repository-url>
cd lumoscribe-ai
```

### 2. 创建 Conda 环境 (推荐)

#### 使用 Conda 安装

```bash
# 创建并激活 conda 环境
conda env create -f environment.yml
conda activate lumoscribe-ai
```

#### 环境验证

```bash
# 验证 Python 版本
python --version  # 应该显示 Python 3.11.x

# 验证关键依赖
pip list | grep -E "(fastapi|langchain|paddleocr|fastmcp)"
```

### 3. 手动 Pip 安装 (备选方案)

如果无法使用 Conda，可以直接使用 pip 安装：

```bash
# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# 或
.venv\Scripts\activate     # Windows

# 升级 pip
pip install --upgrade pip

# 安装依赖
pip install -r requirements.txt
```

### 4. 配置环境变量

#### 创建环境变量文件

```bash
# 复制模板文件
cp .env.example .env
```

#### 编辑环境变量

```bash
# 使用编辑器打开 .env 文件
code .env  # 或使用其他编辑器
```

根据您的实际配置修改以下关键变量：

```env
# API 密钥配置
OPENAI_API_KEY=your_openai_api_key_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# 数据库配置
POSTGRES_PASSWORD=your_secure_password
REDIS_PASSWORD=your_redis_password
NEO4J_PASSWORD=your_neo4j_password

# JWT 密钥
JWT_SECRET_KEY=your_jwt_secret_key_here
```

## 关键依赖库说明

### 核心框架 (使用最新稳定版本)
- **FastAPI**: 现代高性能 Web 框架
- **Uvicorn**: ASGI 服务器
- **Pydantic**: 数据验证库

### AI/ML 相关 (使用 langchain 最新框架版本)
- **LangChain**: LLM 应用开发框架 (最新版本)
- **PaddleOCR** (2.7.0.3): OCR 引擎
- **OpenAI**: OpenAI API 客户端
- **Anthropic**: Claude API 客户端

### MCP (Model Context Protocol) (使用最新版本)
- **FastMCP**: MCP 服务器框架，基于 FastMCP TypeScript 1.0.0 兼容版本
- **HTTPX**: HTTP 客户端库

### 数据库
- **SQLAlchemy** (2.0.23): ORM 框架
- **Redis** (5.0.1): 缓存和消息队列
- **SQLite-VSS** (0.2.0): 向量数据库扩展
- **ChromaDB** (0.5.0): 向量数据库
- **Neo4j** (5.14.0): 图数据库

### 任务队列
- **Celery** (5.3.4): 分布式任务队列
- **Kombu** (5.3.4): 消息传输库

## 验证安装

### 1. 基本功能测试

```bash
# 测试 Python 导入
python -c "import fastapi, langchain, paddleocr, fastmcp; print('All imports successful')"
```

### 2. 启动开发服务器

```bash
# 启动 FastAPI 开发服务器
uvicorn lumoscribe.main:app --reload --host 0.0.0.0 --port 8000
```

### 3. 运行单元测试

```bash
# 运行测试套件
pytest tests/ -v
```

## 常见问题解决

### 1. 依赖冲突

如果遇到依赖冲突，尝试以下解决方案：

```bash
# 清理 pip 缓存
pip cache purge

# 重新创建环境
conda env remove -n lumoscribe-ai
conda env create -f environment.yml
```

### 2. PaddleOCR 安装问题

```bash
# 卸载并重新安装 PaddleOCR
pip uninstall -y paddleocr opencv-python opencv-contrib-python
pip install opencv-python==4.8.1.78 opencv-contrib-python==4.8.1.78 paddleocr==2.7.0.3
```

### 3. FastMCP 版本兼容性

确保 FastMCP 版本与 TypeScript 版本兼容：

```bash
# 检查 FastMCP 版本
pip show fastmcp

# 如果需要特定版本
pip install fastmcp==2.0.0 --force-reinstall
```

### 4. 网络连接问题

如果遇到网络连接问题，可以使用国内镜像：

```bash
# 使用清华源安装
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple/

# 或使用 Conda 镜像
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/main/
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/free/
```

## 开发环境配置

### IDE 配置

#### VSCode 推荐扩展
- Python
- Pylance
- Black Formatter
- Flake8
- MyPy
- GitLens

#### 代码格式化配置

```json
{
  "python.defaultInterpreterPath": ".venv/bin/python",
  "python.linting.enabled": true,
  "python.linting.flake8Enabled": true,
  "python.formatting.provider": "black",
  "editor.formatOnSave": true
}
```

### 开发工具配置

#### 数据库客户端
- **PostgreSQL**: pgAdmin 或 DBeaver
- **Redis**: Redis Desktop Manager
- **Neo4j**: Neo4j Desktop

#### API 测试工具
- **Postman** 或 **Insomnia**
- **FastAPI Swagger UI**: http://localhost:8000/docs

## 性能优化建议

### 1. 虚拟环境位置
将虚拟环境放在 SSD 上以提高性能：

```bash
# 设置 Conda 环境目录
conda config --set envs_dirs /path/to/ssd/conda/envs
```

### 2. 依赖缓存
启用 pip 缓存以加快后续安装：

```bash
# 启用 pip 缓存
pip config set global.cache-dir ~/.cache/pip
```

### 3. 开发服务器优化
```bash
# 使用多工作进程
uvicorn lumoscribe.main:app --workers 4 --host 0.0.0.0 --port 8000
```

## 安全注意事项

### 1. 环境变量安全
- 不要将 `.env` 文件提交到版本控制
- 使用密码管理器生成强密码
- 定期轮换 API 密钥

### 2. 依赖安全检查
```bash
# 检查依赖安全漏洞
safety check
```

### 3. 代码安全
```bash
# 运行安全检查
bandit -r lumoscribe/
```

## 故障排除

### 1. 环境激活失败
```bash
# 检查 conda 环境列表
conda env list

# 重新创建环境
conda env create -f environment.yml --force
```

### 2. 端口占用
```bash
# 检查端口占用
lsof -i :8000  # macOS/Linux
netstat -ano | findstr :8000  # Windows
```

### 3. 权限问题
```bash
# 修复文件权限
chmod +x scripts/*.sh
```

## 更新日志

### v1.0.0 (2025-10-30)
- 初始版本发布
- 支持 FastAPI、LangChain、PaddleOCR
- 集成 FastMCP 2.0.0 兼容版本
- 完整的环境配置文档

---

**注意**: 本文档会随着项目发展持续更新。如有问题，请在项目仓库中提交 Issue 或联系开发团队。