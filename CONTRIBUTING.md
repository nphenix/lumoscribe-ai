# 贡献指南

感谢您对 Lumoscribe AI 项目的关注！我们欢迎所有形式的贡献，包括代码改进、文档更新、问题报告和功能建议。

## 🤝 贡献方式

### 1. 报告问题 (Bug Reports)

如果您发现了 bug 或者有功能建议，请在 GitHub Issues 中创建一个新问题：

- **Bug 报告**: 请提供详细的重现步骤、环境信息和错误日志
- **功能请求**: 请描述您希望添加的功能和使用场景
- **技术讨论**: 欢迎就技术方案进行讨论和建议

### 2. 提交代码 (Pull Requests)

我们遵循标准的 Git 工作流程：

#### 前置要求
- 您需要有一个 GitHub 账号
- 熟悉 Git 基本操作
- 了解 Python 编程和相关技术栈

#### 贡献流程

1. **Fork 项目**
   ```bash
   # 在 GitHub 上点击 "Fork" 按钮
   git clone https://github.com/your-username/Lumoscribe-AI.git
   cd Lumoscribe-AI
   ```

2. **创建功能分支**
   ```bash
   # 基于 main 分支创建新分支
   git checkout -b feature/your-feature-name
   # 或修复分支
   git checkout -b fix/your-fix-description
   ```

3. **开发和测试**
   ```bash
   # 创建并激活虚拟环境
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   # 或 venv\Scripts\activate  # Windows
   
   # 安装开发依赖
   pip install -r lumoscribe-ai/requirements.txt
   pip install -r lumoscribe-ai/requirements-dev.txt
   
   # 运行测试确保没有破坏现有功能
   python -m pytest lumoscribe-ai/tests/
   
   # 运行代码格式化
   black lumoscribe-ai/
   isort lumoscribe-ai/
   ```

4. **提交更改**
   ```bash
   # 添加更改
   git add .
   
   # 提交更改（请使用清晰的提交信息）
   git commit -m "feat: add new GJB438C template parser"
   # 或
   git commit -m "fix: resolve document processing error"
   ```

5. **推送分支**
   ```bash
   git push origin feature/your-feature-name
   ```

6. **创建 Pull Request**
   - 在 GitHub 上创建 Pull Request
   - 填写 PR 描述，说明更改内容和原因
   - 等待代码审查

### 3. 文档贡献

文档位于 `docs/` 目录下，欢迎改进：

- 修复拼写错误和语法问题
- 添加新的使用示例
- 完善 API 文档
- 翻译文档

## 📋 代码规范

### Python 代码规范

我们遵循 PEP 8 和项目特定的代码规范：

1. **代码格式化**
   - 使用 `black` 进行代码格式化
   - 使用 `isort` 进行导入排序
   - 行长度限制：120 字符

2. **导入顺序**
   ```python
   # 标准库
   import os
   import sys
   from pathlib import Path
   
   # 第三方库
   import requests
   from fastapi import FastAPI
   
   # 项目内部模块
   from core.config import settings
   from services.document_processing import DocumentProcessor
   ```

3. **类型注解**
   ```python
   from typing import List, Dict, Optional
   from pydantic import BaseModel
   
   def process_document(
       file_path: str, 
       options: Optional[Dict[str, str]] = None
   ) -> List[BaseModel]:
       """处理文档并返回结果列表"""
       pass
   ```

4. **文档字符串**
   ```python
   def parse_template(template_id: str, file_path: str) -> TemplateParseResponse:
       """
       解析 GJB438C 模板文件。
       
       Args:
           template_id: 模板标识符
           file_path: 模板文件路径
       
       Returns:
           TemplateParseResponse: 解析结果
       
       Raises:
           TemplateParseError: 模板解析失败时抛出
       """
       pass
   ```

### 提交信息规范

我们遵循 [Conventional Commits](https://www.conventionalcommits.org/) 规范：

- **feat**: 新功能
- **fix**: 修复 bug
- **docs**: 文档更新
- **style**: 代码格式化（不影响功能）
- **refactor**: 重构代码
- **test**: 测试相关
- **chore**: 构建过程或辅助工具的变动

示例：
```
feat: add support for GJB438C template type 02
fix: resolve memory leak in document processor
docs: update API documentation for compliance checker
```

## 🧪 测试指南

### 测试结构
```
tests/
├── test_gjb438c_batch_generator.py    # GJB438C 批量生成测试
├── test_gjb438c_intelligent_filler.py # 智能填充测试
├── test_gjb438c_phase2_filler.py     # Phase 2 填充器测试
├── test_gjb438c_phase2_integration.py # Phase 2 集成测试
├── test_gjb438c_real_template.py     # 真实模板测试
├── test_gjb438c_template_parser.py   # 模板解析器测试
├── test_llm_integration.py           # LLM 集成测试
├── test_llm_integration_simple.py    # 简单 LLM 集成测试
├── test_phase3_integration.py        # Phase 3 集成测试
├── test_rag_full_pipeline_ollama.py  # RAG 全流程测试
├── test_template_processor.py        # 模板处理器测试
├── test_enhanced_document_processor.py # 增强文档处理器测试
├── test_enhanced_rag_implementation.py # 增强 RAG 实现测试
├── test_enhanced_rag_simple.py       # 简单增强 RAG 测试
└── testdata/                         # 测试数据
    ├── test.docx
    ├── test.pdf
    ├── test.png
    ├── test.txt
    ├── test.xlsx
    └── test1.txt
```

### 运行测试

```bash
# 运行所有测试
python -m pytest lumoscribe-ai/tests/

# 运行特定测试文件
python -m pytest lumoscribe-ai/tests/test_gjb438c_batch_generator.py

# 运行特定测试方法
python -m pytest lumoscribe-ai/tests/test_gjb438c_batch_generator.py::test_batch_generator_initialization

# 运行带有详细输出的测试
python -m pytest lumoscribe-ai/tests/ -v

# 运行性能相关测试
python -m pytest lumoscribe-ai/tests/ -k "performance"

# 生成测试覆盖率报告
python -m pytest lumoscribe-ai/tests/ --cov=lumoscribe-ai --cov-report=html
```

### 编写测试

```python
import pytest
from unittest.mock import Mock, patch
from core.models.gjb438c_models import TemplateParseRequest, TemplateParseResponse
from services.gjb438c_template_parser import GJB438CTemplateParser


class TestGJB438CTemplateParser:
    """测试 GJB438C 模板解析器"""
    
    @pytest.fixture
    def parser(self):
        """创建解析器实例"""
        return GJB438CTemplateParser()
    
    @pytest.fixture
    def sample_request(self):
        """创建测试请求"""
        return TemplateParseRequest(
            template_id="01",
            file_path="./tests/testdata/test.docx"
        )
    
    @pytest.mark.asyncio
    async def test_parse_template_success(self, parser, sample_request):
        """测试模板解析成功"""
        # 执行
        response = await parser.parse_template(sample_request)
        
        # 验证
        assert response is not None
        assert response.success is True
        assert len(response.fields) > 0
        assert response.processing_time > 0
    
    @pytest.mark.asyncio
    async def test_parse_template_invalid_file(self, parser):
        """测试无效文件解析"""
        request = TemplateParseRequest(
            template_id="01",
            file_path="./nonexistent_file.docx"
        )
        
        with pytest.raises(FileNotFoundError):
            await parser.parse_template(request)
```

## 🔧 开发环境设置

### 环境要求
- Python 3.11+
- Git
- Docker (可选，用于部署测试)

### 本地开发设置

1. **克隆项目**
   ```bash
   git clone https://github.com/nphenix/Lumoscribe-AI.git
   cd Lumoscribe-AI
   ```

2. **创建虚拟环境**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   # 或 venv\Scripts\activate  # Windows
   ```

3. **安装依赖**
   ```bash
   # 安装生产依赖
   pip install -r lumoscribe-ai/requirements.txt
   
   # 安装开发依赖
   pip install -r lumoscribe-ai/requirements-dev.txt
   ```

4. **配置环境变量**
   ```bash
   cp lumoscribe-ai/.env.example lumoscribe-ai/.env
   # 编辑 .env 文件，配置您的 API 密钥
   ```

5. **运行测试**
   ```bash
   python -m pytest lumoscribe-ai/tests/
   ```

## 📋 PR 审查清单

在提交 Pull Request 之前，请确保：

- [ ] 代码通过所有测试
- [ ] 新功能有相应的测试覆盖
- [ ] 代码符合项目规范（使用 black 和 isort）
- [ ] 更新了相关文档
- [ ] 提交信息遵循规范
- [ ] 没有引入新的依赖（除非必要）
- [ ] 代码有适当的注释和文档字符串

## 🤔 需要帮助？

如果您在贡献过程中遇到问题：

1. 查看 [项目文档](docs/)
2. 搜索 [现有 Issues](https://github.com/nphenix/Lumoscribe-AI/issues)
3. 创建新的 Issue 描述您的问题
4. 联系项目维护者：18210768480@139.com

## 📄 贡献者协议

通过提交代码，您声明：

1. 您有权贡献此代码
2. 此贡献是您原创的工作，或您有权以相同许可分发它
3. 您授权项目维护者将您的贡献以项目的许可证分发

## 🙏 致谢

感谢所有贡献者的努力！您的贡献让 Lumoscribe AI 变得更好。

---

**注意**: 本指南会随着项目发展而更新。请定期查看最新版本的贡献指南。