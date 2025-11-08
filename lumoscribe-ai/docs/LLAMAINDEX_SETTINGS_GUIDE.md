# LlamaIndex全局配置指南

## 概述

本指南详细说明如何使用Lumoscribe AI项目中的LlamaIndex全局配置系统。该系统基于LlamaIndex推荐的Settings全局配置模式，提供了统一的配置管理、性能监控和缓存功能。

## 核心组件

### 1. LlamaIndexConfig类

`LlamaIndexConfig`类是LlamaIndex配置的核心，包含以下配置项：

```python
@dataclass
class LlamaIndexConfig:
    # 嵌入模型配置
    embed_model_name: str = "bge-m3:latest"
    embed_model_base_url: str = "http://localhost:11434"
    embed_model_kwargs: Dict[str, Any] = None
    
    # LLM配置
    llm_model_name: str = "qwen3:4b"
    llm_base_url: str = "http://localhost:11434"
    llm_temperature: float = 0.7
    llm_max_tokens: int = 2048
    llm_kwargs: Dict[str, Any] = None
    
    # 分块配置
    chunk_size: int = 1000
    chunk_overlap: int = 200
    
    # 检索配置
    similarity_top_k: int = 10
    similarity_threshold: float = 0.7
    
    # 缓存配置
    cache_enabled: bool = True
    cache_redis_url: str = "redis://localhost:6379"
    cache_ttl: int = 3600
    
    # 性能监控配置
    token_counter_enabled: bool = True
```

### 2. 全局配置管理

全局配置管理提供了以下功能：

- `get_llamaindex_config()`: 获取全局LlamaIndex配置
- `set_llamaindex_config(config)`: 设置全局LlamaIndex配置
- `init_llamaindex_settings(config_dict)`: 初始化LlamaIndex设置
- `reset_llamaindex_settings()`: 重置LlamaIndex设置

### 3. 应用初始化

应用初始化提供了以下功能：

- `initialize_app(config)`: 初始化应用
- `get_app_metrics()`: 获取应用指标
- `load_config_from_env()`: 从环境变量加载配置
- `load_config_from_settings()`: 从应用设置加载配置

## 使用方法

### 1. 基本使用

```python
from core.config.llamaindex_settings import LlamaIndexConfig, set_llamaindex_config

# 创建配置
config = LlamaIndexConfig(
    embed_model_name="bge-m3:latest",
    llm_model_name="qwen3:4b",
    chunk_size=1000,
    cache_enabled=True
)

# 应用配置
if set_llamaindex_config(config):
    print("LlamaIndex配置应用成功")
else:
    print("LlamaIndex配置应用失败")
```

### 2. 使用环境变量

```python
from core.config.llamaindex_init import initialize_llamaindex

# 设置环境变量
os.environ["LLAMAINDEX_EMBED_MODEL"] = "bge-m3:latest"
os.environ["LLAMAINDEX_LLM_MODEL"] = "qwen3:4b"
os.environ["LLAMAINDEX_CHUNK_SIZE"] = "1000"
os.environ["LLAMAINDEX_CACHE_ENABLED"] = "true"

# 初始化LlamaIndex
if initialize_llamaindex():
    print("LlamaIndex初始化成功")
else:
    print("LlamaIndex初始化失败")
```

### 3. 应用初始化

```python
from core.config.app_init import initialize_app, get_app_metrics

# 初始化应用
if initialize_app():
    print("应用初始化成功")
    
    # 获取应用指标
    metrics = get_app_metrics()
    print(f"应用指标: {metrics}")
else:
    print("应用初始化失败")
```

### 4. Token使用监控

```python
from core.config.llamaindex_settings import get_llamaindex_config

# 获取全局配置
config = get_llamaindex_config()
if config:
    # 获取Token使用情况
    token_usage = config.get_token_usage()
    print(f"Token使用情况: {token_usage}")
    
    # 重置Token使用计数
    config.reset_token_usage()
    print("Token使用计数已重置")
```

## 环境变量

以下环境变量可用于配置LlamaIndex：

| 环境变量 | 描述 | 默认值 |
|-----------|------|--------|
| `LLAMAINDEX_EMBED_MODEL` | 嵌入模型名称 | `bge-m3:latest` |
| `LLAMAINDEX_EMBED_BASE_URL` | 嵌入模型基础URL | `http://localhost:11434` |
| `LLAMAINDEX_LLM_MODEL` | LLM模型名称 | `qwen3:4b` |
| `LLAMAINDEX_LLM_BASE_URL` | LLM基础URL | `http://localhost:11434` |
| `LLAMAINDEX_LLM_TEMPERATURE` | LLM温度 | `0.7` |
| `LLAMAINDEX_LLM_MAX_TOKENS` | LLM最大Token数 | `2048` |
| `LLAMAINDEX_CHUNK_SIZE` | 分块大小 | `1000` |
| `LLAMAINDEX_CHUNK_OVERLAP` | 分块重叠 | `200` |
| `LLAMAINDEX_SIMILARITY_TOP_K` | 相似度Top K | `10` |
| `LLAMAINDEX_SIMILARITY_THRESHOLD` | 相似度阈值 | `0.7` |
| `LLAMAINDEX_CACHE_ENABLED` | 是否启用缓存 | `true` |
| `LLAMAINDEX_CACHE_REDIS_URL` | Redis缓存URL | `redis://localhost:6379` |
| `LLAMAINDEX_CACHE_TTL` | 缓存TTL（秒） | `3600` |
| `LLAMAINDEX_TOKEN_COUNTER_ENABLED` | 是否启用Token计数器 | `true` |

## 集成到现有组件

### 1. LlamaIndex增强检索器

```python
from services.knowledge_base.llamaindex_enhanced_retriever import LlamaIndexEnhancedRetriever

# 创建增强检索器
retriever = LlamaIndexEnhancedRetriever(config)

# 检索器将自动使用全局配置
results = await retriever.retrieve("查询内容")
```

### 2. 查询处理器

```python
from services.knowledge_base.query_processor import QueryProcessor

# 创建查询处理器
processor = QueryProcessor()

# 处理器将自动使用全局配置
result = processor.process_query_sync("查询内容")
```

### 3. Unstructured向量化器

```python
from services.knowledge_base.unstructured_vectorizer import UnstructuredDirectVectorizer

# 创建向量化器
vectorizer = UnstructuredDirectVectorizer()

# 向量化器将自动使用全局配置
documents = vectorizer.vectorize_file("文档路径")
```

## 最佳实践

### 1. 应用启动时初始化

在应用启动时，应该调用`initialize_app()`来初始化所有配置：

```python
from core.config.app_init import initialize_app

# 在应用启动时初始化
if not initialize_app():
    raise RuntimeError("应用初始化失败")
```

### 2. 使用环境变量进行配置

对于生产环境，建议使用环境变量进行配置：

```bash
# 设置环境变量
export LLAMAINDEX_EMBED_MODEL="bge-m3:latest"
export LLAMAINDEX_LLM_MODEL="qwen3:4b"
export LLAMAINDEX_CACHE_ENABLED="true"
export LLAMAINDEX_CACHE_REDIS_URL="redis://redis-server:6379"

# 启动应用
python app.py
```

### 3. 监控Token使用

定期监控Token使用情况，以便优化成本：

```python
from core.config.llamaindex_settings import get_llamaindex_config

# 获取Token使用情况
config = get_llamaindex_config()
if config:
    token_usage = config.get_token_usage()
    logger.info(f"Token使用情况: {token_usage}")
```

### 4. 定期重置Token计数

在适当的时候重置Token计数，例如每天开始时：

```python
import schedule
from core.config.llamaindex_settings import get_llamaindex_config

def reset_daily_token_usage():
    config = get_llamaindex_config()
    if config:
        config.reset_token_usage()
        logger.info("每日Token使用计数已重置")

# 每天凌晨重置Token计数
schedule.every().day.at("00:00").do(reset_daily_token_usage)
```

## 故障排除

### 1. 配置不生效

如果配置不生效，检查以下几点：

1. 确保在创建组件之前调用了`initialize_app()`
2. 检查环境变量是否正确设置
3. 查看日志中是否有配置相关的错误信息

### 2. Token计数不准确

如果Token计数不准确，检查以下几点：

1. 确保启用了Token计数器：`token_counter_enabled=True`
2. 检查是否所有组件都使用了全局配置
3. 查看日志中是否有Token计数相关的错误信息

### 3. 缓存不工作

如果缓存不工作，检查以下几点：

1. 确保启用了缓存：`cache_enabled=True`
2. 检查Redis服务是否正常运行
3. 验证Redis连接URL是否正确

## 示例应用

以下是一个完整的示例应用，展示如何使用LlamaIndex全局配置：

```python
#!/usr/bin/env python3
"""
LlamaIndex全局配置示例应用
"""

import os
import logging
from core.config.app_init import initialize_app, get_app_metrics
from services.knowledge_base.llamaindex_enhanced_retriever import LlamaIndexEnhancedRetriever
from services.knowledge_base.query_processor import QueryProcessor

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    """主函数"""
    # 初始化应用
    if not initialize_app():
        logger.error("应用初始化失败")
        return 1
    
    logger.info("应用�成功")
    
    # 创建增强检索器
    retriever_config = {
        "fusion_strategy": "hybrid",
        "similarity_top_k": 10,
        "enable_reranking": True,
        "enable_cache": True
    }
    retriever = LlamaIndexEnhancedRetriever(retriever_config)
    
    # 创建查询处理器
    processor = QueryProcessor()
    
    # 执行查询
    query = "什么是人工智能？"
    logger.info(f"执行查询: {query}")
    
    # 使用增强检索器
    results = await retriever.retrieve(query)
    logger.info(f"增强检索结果: {len(results)}个")
    
    # 使用查询处理器
    result = processor.process_query_sync(query)
    logger.info(f"查询处理结果: {result}")
    
    # 获取应用指标
    metrics = get_app_metrics()
    logger.info(f"应用指标: {metrics}")
    
    return 0

if __name__ == "__main__":
    exit(main())
```

## 总结

LlamaIndex全局配置系统提供了统一的配置管理、性能监控和缓存功能，使LlamaIndex的使用更加简单和高效。通过遵循本指南中的最佳实践，可以确保LlamaIndex在Lumoscribe AI项目中的最佳性能和稳定性。