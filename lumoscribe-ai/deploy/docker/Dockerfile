# Lumoscribe AI Dockerfile
# 基于Unstructured + LlamaIndex + LangChain 1.0三层架构
# 企业级文档处理和智能知识库系统Docker镜像

# 使用Python 3.11作为基础镜像
FROM python:3.11-slim as base

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    --no-install-recommends \
    gcc \
    g++ \
    git \
    curl \
    wget \
    unzip \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libfontconfig1 \
    libice6 \
    && rm -rf /var/lib/apt/lists/*

# 复制项目文件
COPY . .

# 安装Python依赖
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# 创建应用用户
RUN groupadd -r appuser && \
    useradd -r -g appuser appuser && \
    mkdir -p /app/logs /app/data /app/temp && \
    chown -R appuser:appuser /app

# 暴露端口
EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# 切换到应用用户
USER appuser

# 启动命令
CMD ["python", "lumoscribe-ai/run.py"]

# 多阶段构建 - 开发环境
FROM base as development
ENV PYTHONPATH=/app
ENV DEBUG=1
CMD ["python", "-m", "uvicorn", "lumoscribe-ai.app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# 多阶段构建 - 生产环境
FROM base as production
ENV PYTHONPATH=/app
ENV DEBUG=0
CMD ["python", "lumoscribe-ai/run.py"]