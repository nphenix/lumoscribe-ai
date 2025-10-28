# AI文档生成系统

基于AI技术的自动化文档生成平台，支持RAG、OCR、MCP框架，具备强大的外部集成能力。

## 项目概述

本项目是一个AI驱动的文档生成系统，能够根据项目结构和配置自动生成标准化的文档集合，包括设计文档、用户文档、过程文档等。

## 技术栈

- **编程语言**: Python 3.9+
- **AI框架**: LangChain, TensorFlow/PyTorch
- **文档处理**: OCR, RAG, MCP
- **部署方式**: 本地化部署，支持离线运行
- **版本控制**: Gitee
- **CI/CD**: Gitee Go

## 目录结构

```
ai-docs-project/
├── services/           # 微服务代码
│   ├── rag-service/    # RAG服务
│   ├── ocr-service/    # OCR服务
│   ├── mcp-service/    # MCP框架服务
│   └── doc-generator/  # 文档生成服务
├── deployments/        # 部署配置
│   ├── dev/           # 开发环境配置
│   ├── test/          # 测试环境配置
│   ├── prod/          # 生产环境配置
│   └── scripts/       # 部署脚本
├── pipelines/          # CI/CD配置
│   ├── .gitee/        # Gitee CI/CD配置
│   └── scripts/       # CI/CD脚本
├── docs/              # 技术文档
│   ├── design/        # 设计文档
│   ├── api/           # API文档
│   ├── architecture/  # 架构文档
│   └── process/       # 过程文档
├── templates/         # 文档模板
├── monitoring/        # 监控配置
└── config/            # 配置文件
```

## 快速开始

### 环境要求

- Python 3.9+
- pip
- virtualenv
- Git

### 安装步骤

1. 克隆代码库
```bash
git clone https://gitee.com/your-org/ai-docs-project.git
cd ai-docs-project
```

2. 创建虚拟环境
```bash
python -m venv venv
source venv/bin/activate
```

3. 安装依赖
```bash
pip install -r requirements.txt
```

4. 配置环境变量
```bash
cp .env.example .env
# 编辑 .env 文件配置必要的环境变量
```

5. 运行服务
```bash
python -m services.rag-service
```

## 分支策略

- `main`: 生产环境代码
- `develop`: 开发集成分支
- `feature/*`: 功能开发分支
- `release/*`: 发布准备分支
- `hotfix/*`: 紧急修复分支

## 贡献指南

1. 从 `develop` 分支创建功能分支
2. 完成功能开发后提交 Pull Request
3. 通过代码审查后合并到 `develop` 分支
4. 定期从 `develop` 创建 `release` 分支进行发布

## 许可证

[MIT License](LICENSE)

## 联系方式

- 项目负责人: [您的姓名]
- 邮箱: your-email@example.com