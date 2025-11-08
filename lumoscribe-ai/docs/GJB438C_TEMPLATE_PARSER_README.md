# GJB438C模板解析器

## 概述

GJB438C模板解析器是基于Unstructured高精度解析 + LangChain 1.0代理的智能模板解析系统，专门用于解析GJB438C标准的技术文档模板。

## 核心特性

### 1. 高精度文档解析
- **Unstructured集成**: 使用`strategy="hi_res"`和表格推断进行高精度解析
- **多格式支持**: 支持DOCX、PDF、TXT、MD等多种格式
- **语义分块**: 基于`chunk_by_title`保持文档结构
- **备用解析**: 当Unstructured不可用时提供备用解析方法

### 2. 智能字段识别
- **多模式识别**: 支持花括号、双花括号、美元符号、中文字段等多种占位符模式
- **规则引擎**: 可配置的字段提取规则，支持优先级和自定义模式
- **类型推断**: 自动推断字段类型（字符串、数字、日期、布尔等）
- **约束提取**: 自动识别字段约束和验证规则

### 3. LangChain 1.0代理集成
- **多模型协作**: GLM-4（通用推理）+ KAT（代码解析）
- **专业化代理**: 通用分析、字段提取、验证检查、合规性审计等专用代理
- **结构化输出**: 使用LangChain 1.0的ToolStrategy和结构化输出
- **工具集成**: 丰富的工具集支持各种分析任务

### 4. 错误处理和性能监控
- **统一错误处理**: 智能错误分类和处理策略
- **性能监控**: 实时监控处理时间、内存使用、CPU使用率
- **健康检查**: 完整的系统健康状态监控
- **结构化日志**: 详细的日志记录和错误追踪

## 架构设计

```
┌─────────────────┐
│   服务层        │
├─────────────────┤
│   分析层        │
├─────────────────┤
│   解析层        │ ← GJB438CTemplateParser
├─────────────────┤
│ LangChain 1.0   │ ← GJB438CLangChainAgent
└─────────────────┘
```

## 文件结构

```
lumoscribe-ai/
├── core/
│   ├── models/
│   │   └── gjb438c_models.py          # Pydantic数据模型
│   └── integrations/
│       ├── langchain.py              # LangChain 1.0集成
│       └── langchain_api.py          # LangChain API服务
└── services/
    ├── gjb438c_template_parser.py    # 核心解析器
    ├── gjb438c_langchain_agent.py   # LangChain代理系统
    ├── gjb438c_error_handler.py      # 错误处理和性能监控
    └── template_parser_service.py    # 原有服务（兼容性）
└── tests/
    ├── test_gjb438c_template_parser.py  # 完整测试用例
    └── test_gjb438c_simple.py          # 简化测试用例
```

## 使用方法

### 基本使用

```python
from services.gjb438c_template_parser import GJB438CTemplateParser
from core.models.gjb438c_models import TemplateParseRequest, TemplateParserConfig

# 创建解析器
config = TemplateParserConfig(
    enable_ai_enhancement=True,  # 启用AI增强
    enable_cache=True,              # 启用缓存
    strategy="hi_res",            # 高精度解析策略
    infer_table_structure=True,     # 推断表格结构
    chunk_by_title=True           # 按标题分块
)

parser = GJB438CTemplateParser(config)

# 解析模板
request = TemplateParseRequest(
    template_content=template_content,  # 模板内容（字符串或字节）
    file_format="docx",             # 文件格式
    template_id="my_template",        # 可选的模板ID
    use_ai_enhancement=True,        # 是否使用AI增强
    use_cache=True,                 # 是否使用缓存
    options={                      # 额外选项
        "template_name": "我的模板",
        "template_version": "1.0.0",
        "gjb438c_standard": "GJB438C-2022"
    }
)

response = await parser.parse_template(request)

if response.success:
    template = response.template
    print(f"解析成功！识别到 {len(template.fields)} 个字段")
    print(f"处理时间: {response.processing_time:.2f}秒")
else:
    print(f"解析失败: {response.message}")
```

### 高级配置

```python
# 自定义字段提取规则
from core.models.gjb438c_models import FieldExtractionRule, FieldType

custom_rules = [
    FieldExtractionRule(
        rule_id="custom_field",
        rule_name="自定义字段",
        pattern=r'\[自定义字段\]',
        field_type=FieldType.STRING,
        priority=1,
        description="识别自定义字段格式"
    )
]

config = TemplateParserConfig(
    field_patterns=custom_rules,  # 添加自定义规则
    confidence_threshold=0.8,     # AI置信度阈值
    max_file_size=50*1024*1024,  # 最大文件大小（50MB）
    timeout=300,                   # 超时时间（秒）
    max_concurrent_tasks=10       # 最大并发任务数
)
```

### 错误处理和监控

```python
from services.gjb438c_error_handler import get_error_handler, handle_template_error

# 获取错误处理器
error_handler = get_error_handler()

# 处理错误
try:
    # 你的代码
    result = await some_operation()
except Exception as e:
    error_info = await handle_template_error(e, {
        "operation": "template_parsing",
        "template_id": template_id
    })
    
    # 记录性能
    from services.gjb438c_error_handler import start_monitoring, end_monitoring
    
    monitor_id = start_monitoring("my_operation", "op_123")
    # ... 执行操作 ...
    metric = end_monitoring(monitor_id, True)
    
    print(f"操作耗时: {metric.duration:.3f}秒")

# 获取健康状态
health = await parser.health_check()
print(f"系统健康分数: {health['health_score']}")
```

## 数据模型

### 核心模型

1. **TemplateParseRequest**: 解析请求
2. **TemplateParseResponse**: 解析响应
3. **TemplateField**: 模板字段
4. **DocumentElement**: 文档元素
5. **TableInfo**: 表格信息
6. **ProcessingMetrics**: 处理指标
7. **TemplateMetadata**: 模板元数据

### 枚举类型

- **FieldType**: 字段类型（STRING, NUMBER, DATE, BOOLEAN等）
- **ConstraintType**: 约束类型（REQUIRED, OPTIONAL, READ_ONLY等）
- **ValidationRule**: 验证规则（EMAIL, PHONE, URL等）
- **DocumentElementType**: 元素类型（PARAGRAPH, HEADING, TABLE等）
- **ProcessingStatus**: 处理状态（PENDING, PROCESSING, COMPLETED等）

## LangChain代理

### 代理类型

1. **GENERAL_ANALYZER**: 通用分析代理（GLM-4）
2. **CODE_ANALYZER**: 代码分析代理（KAT）
3. **FIELD_EXTRACTOR**: 字段提取代理
4. **VALIDATION_CHECKER**: 验证检查代理
5. **COMPLIANCE_AUDITOR**: 合规性审计代理

### 工具集成

- 字段提取工具
- 验证规则检查工具
- 表格解析工具
- 技术术语提取工具
- 合规性检查工具
- 性能分析工具

## 性能优化

### 缓存机制
- **智能缓存**: 基于内容哈希的缓存系统
- **TTL管理**: 可配置的缓存生存时间
- **缓存清理**: 自动清理过期缓存
- **缓存统计**: 详细的缓存命中率统计

### 并发处理
- **异步处理**: 全异步架构支持高并发
- **批量优化**: 支持批量模板处理
- **资源管理**: 智能的资源使用控制
- **负载均衡**: 任务分发和负载均衡

## 测试

### 运行测试

```bash
# 运行完整测试套件
python -m pytest tests/test_gjb438c_template_parser.py -v

# 运行简化测试
python -m pytest tests/test_gjb438c_simple.py -v

# 运行特定测试
python -m pytest tests/test_gjb438c_template_parser.py::TestGJB438CTemplateParser::test_parse_text_template -v
```

### 测试覆盖

- **单元测试**: 核心功能单元测试
- **集成测试**: 完整流水线集成测试
- **性能测试**: 大文档和并发性能测试
- **错误处理测试**: 各种错误场景测试
- **兼容性测试**: 与现有系统的兼容性测试

## 配置选项

### 解析配置

```python
TemplateParserConfig(
    # 解析策略
    strategy="hi_res",                    # "hi_res", "fast", "auto"
    infer_table_structure=True,         # 是否推断表格结构
    chunk_by_title=True,               # 是否按标题分块
    
    # AI配置
    enable_ai_enhancement=True,         # 是否启用AI增强
    ai_models={                        # AI模型配置
        "general": "glm-4",
        "code": "kat"
    },
    confidence_threshold=0.8,            # AI置信度阈值
    
    # 缓存配置
    enable_cache=True,                   # 是否启用缓存
    cache_ttl=3600,                    # 缓存TTL（秒）
    
    # 性能配置
    max_file_size=100*1024*1024,      # 最大文件大小
    timeout=300,                        # 超时时间（秒）
    max_concurrent_tasks=5,             # 最大并发任务数
    
    # 日志配置
    log_level="INFO",                  # 日志级别
    enable_metrics=True,               # 是否启用指标收集
)
```

### 环境变量

```bash
# AI模型配置
export ZHIPU_API_KEY="your-zhipu-api-key"
export ZHIPU_API_BASE="https://open.bigmodel.cn/api/paas/v4/"
export ZHIPU_MODEL="glm-4"

export KAT_API_KEY="your-kat-api-key"
export KAT_API_BASE="https://wanqing.streamlakeapi.com/api/gateway/v1/endpoints"
export KAT_MODEL="ep-4mqaf8-1761741031173291830"

# 解析器配置
export GJB438C_CACHE_ENABLED="true"
export GJB438C_AI_ENHANCED="true"
export GJB438C_STRATEGY="hi_res"
export GJB438C_MAX_FILE_SIZE="104857600"  # 100MB
```

## 故障排除

### 常见问题

1. **Unstructured导入失败**
   ```bash
   pip install unstructured==0.18.15 unstructured-docx==0.18.15
   ```

2. **LangChain代理初始化失败**
   - 检查API密钥配置
   - 确认网络连接
   - 查看详细错误日志

3. **字段识别不准确**
   - 调整字段提取规则优先级
   - 添加自定义模式
   - 启用AI增强功能

4. **性能问题**
   - 调整并发任务数量
   - 增加超时时间
   - 检查系统资源使用

5. **缓存问题**
   - 检查缓存目录权限
   - 调整缓存TTL设置
   - 清理损坏的缓存文件

### 调试模式

```python
# 启用详细日志
import logging
logging.getLogger("gjb438c_parser").setLevel(logging.DEBUG)

# 禁用AI增强以专注于基础功能
config = TemplateParserConfig(
    enable_ai_enhancement=False,
    enable_cache=False
)
```

## 扩展开发

### 添加新的字段提取规则

```python
from core.models.gjb438c_models import FieldExtractionRule, FieldType

# 创建自定义规则
custom_rule = FieldExtractionRule(
    rule_id="my_custom_rule",
    rule_name="我的自定义规则",
    pattern=r'\[MY_FIELD\]',
    field_type=FieldType.STRING,
    priority=1,
    description="识别我的自定义字段格式"
)

# 添加到配置
config.field_patterns.append(custom_rule)
```

### 添加新的LangChain代理

```python
from services.gjb438c_langchain_agent import GJB438CLangChainAgent

# 扩展现有代理或创建新代理
agent = GJB438CLangChainAgent()

# 使用代理进行特定分析
result = await agent.analyze_template_with_agents(content, fields, elements)
```

## 版本历史

### v1.0.0 (当前版本)
- 初始版本发布
- 完整的GJB438C模板解析功能
- Unstructured高精度解析集成
- LangChain 1.0代理系统
- 完整的错误处理和性能监控
- 全面的测试套件

### 计划功能
- v1.1.0: 增强字段类型推断
- v1.2.0: 支持更多文档格式
- v1.3.0: 机器学习字段识别
- v2.0.0: 分布式解析支持

## 许可证

本项目采用MIT许可证，详见LICENSE文件。

## 贡献指南

1. Fork项目
2. 创建功能分支
3. 提交代码更改
4. 编写测试
5. 创建Pull Request

## 联系方式

- 项目维护者: [维护者邮箱]
- 技术支持: [技术支持邮箱]
- 问题反馈: [GitHub Issues]

---

*本文档最后更新时间: 2025-11-06*