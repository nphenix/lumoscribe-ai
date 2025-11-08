# LlamaIndex优化配置集成指南

## 概述

本文档介绍了如何将LlamaIndex最佳实践集成到Lumoscribe AI项目中，通过`llamaindex_optimized_settings.py`模块实现性能优化、高级检索策略和智能缓存等功能，同时保持与现有Unstructured和LangChain架构的兼容性。

## 核心特性

### 1. 全局配置管理
- 使用LlamaIndex官方推荐的`Settings`全局配置模式
- 支持环境变量配置，遵循项目统一配置标准
- 自动应用嵌入模型、LLM、分块等配置

### 2. 性能优化组件
- **SentenceEmbeddingOptimizer**: 智能句子嵌入优化，提升检索质量
- **LongContextReorder**: 长上下文重排序，改善长文档处理
- **HyDEQueryTransform**: 查询转换，提高查询准确性

### 3. 高级检索策略
- **QueryFusionRetriever**: 查询融合检索，多角度查询提升召回率
- **AutoMergingRetriever**: 自动合并检索，处理层次化文档结构
- **CohereRerank**: 先进的重排序算法，提升结果相关性

### 4. 智能缓存机制
- Redis缓存支持，减少重复计算
- 语义缓存，基于内容相似性缓存
- 可配置的缓存TTL和过期策略

### 5. 性能监控
- Token使用情况追踪
- 检索性能监控
- 实时性能指标收集

## 快速开始

### 1. 基本集成

```python
from core.config.llamaindex_optimized_settings import (
    LlamaIndexOptimizedManager, 
    LlamaIndexOptimizedConfig,
    init_optimized_settings
)

# 创建优化配置
config = LlamaIndexOptimizedConfig(
    embed_model_name="bge-m3:latest",
    llm_model_name="qwen3:4b",
    chunk_size=1000,
    chunk_overlap=200,
    enable_query_transform=True,
    enable_sentence_optimizer=True,
    enable_query_fusion=True,
    enable_reranking=True,
    cache_enabled=True,
    token_counter_enabled=True
)

# 初始化优化管理器
manager = LlamaIndexOptimizedManager(config)

# 应用全局配置
if manager.apply_global_settings():
    print("LlamaIndex优化配置应用成功")
else:
    print("LlamaIndex优化配置应用失败")
```

### 2. 与现有检索器集成

```python
from services.knowledge_base.llamaindex_enhanced_retriever import (
    LlamaIndexEnhancedRetriever, 
    RetrievalConfig,
    create_optimized_enhanced_retriever
)

# 创建支持优化配置的检索器
retriever = create_optimized_enhanced_retriever()

# 执行增强检索
results = await retriever.retrieve("您的查询内容")

# 获取Token使用情况
token_usage = manager.get_token_usage()
print(f"Token使用情况: {token_usage}")
```

### 3. 环境变量配置

```bash
# LlamaIndex优化配置
LLAMAINDEX_EMBED_MODEL=bge-m3:latest
LLAMAINDEX_EMBED_BASE_URL=http://localhost:11434
LLAMAINDEX_LLM_MODEL=qwen3:4b
LLAMAINDEX_LLM_BASE_URL=http://localhost:11434
LLAMAINDEX_CHUNK_SIZE=1000
LLAMAINDEX_CHUNK_OVERLAP=200
LLAMAINDEX_CACHE_ENABLED=true
LLAMAINDEX_CACHE_REDIS_URL=redis://localhost:6379
LLAMAINDEX_CACHE_TTL=3600
LLAMAINDEX_TOKEN_COUNTER_ENABLED=true

# 增强检索器配置
ENHANCED_RETRIEVER_FUSION_STRATEGY=query_fusion
ENHANCED_RETRIEVER_SIMILARITY_TOP_K=10
ENHANCED_RETRIEVER_ENABLE_RERANKING=true
ENHANCED_RETRIEVER_RERANK_MODEL=cohere-rerank-multilingual-v3.0
ENHANCED_RETRIEVER_ENABLE_CACHE=true
ENHANCED_RETRIEVER_CACHE_TTL=3600

# Cohere API配置
COHERE_API_KEY=your-cohere-api-key
```

## 配置详解

### LlamaIndexOptimizedConfig参数说明

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `embed_model_name` | str | "bge-m3:latest" | 嵌入模型名称 |
| `embed_model_base_url` | str | "http://localhost:11434" | 嵌入模型API地址 |
| `llm_model_name` | str | "qwen3:4b" | LLM模型名称 |
| `llm_base_url` | str | "http://localhost:11434" | LLM API地址 |
| `llm_temperature` | float | 0.7 | LLM温度参数 |
| `llm_max_tokens` | int | 2048 | LLM最大Token数 |
| `chunk_size` | int | 1000 | 文档分块大小 |
| `chunk_overlap` | int | 200 | 分块重叠大小 |
| `similarity_top_k` | int | 10 | 相似度Top K |
| `similarity_threshold` | float | 0.7 | 相似度阈值 |
| `enable_query_transform` | bool | True | 启用查询转换 |
| `enable_sentence_optimizer` | bool | True | 启用句子优化器 |
| `sentence_optimizer_percentile` | float | 0.5 | 句子优化器百分位 |
| `enable_long_context_reorder` | bool | True | 启用长上下文重排序 |
| `enable_query_fusion` | bool | True | 启用查询融合 |
| `query_fusion_num_queries` | int | 4 | 查询融合数量 |
| `enable_auto_merging` | bool | True | 启用自动合并 |
| `enable_reranking` | bool | True | 启用重排序 |
| `rerank_top_n` | int | 5 | 重排序Top N |
| `rerank_model` | str | "cohere-rerank-multilingual-v3.0" | 重排序模型 |
| `cache_enabled` | bool | True | 启用缓存 |
| `cache_redis_url` | str | "redis://localhost:6379" | Redis缓存地址 |
| `cache_ttl` | int | 3600 | 缓存TTL（秒） |
| `cache_prefix` | str | "llamaindex" | 缓存前缀 |
| `token_counter_enabled` | bool | True | 启用Token计数器 |

### RetrievalConfig参数说明

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `fusion_strategy` | str | "hybrid" | 融合策略：hybrid, rrf, weighted, query_fusion |
| `similarity_top_k` | int | 10 | 相似度Top K |
| `similarity_threshold` | float | 0.7 | 相似度阈值 |
| `enable_query_expansion` | bool | True | 启用查询扩展 |
| `expansion_count` | int | 3 | 查询扩展数量 |
| `enable_query_transform` | bool | True | 启用查询转换 |
| `enable_reranking` | bool | True | 启用重排序 |
| `rerank_model` | str | "cohere-rerank-multilingual-v3.0" | 重排序模型 |
| `rerank_top_n` | int | 5 | 重排序Top N |
| `enable_cache` | bool | True | 启用缓存 |
| `cache_ttl` | int | 3600 | 缓存TTL（秒） |
| `enable_sentence_optimizer` | bool | True | 启用句子优化器 |
| `sentence_optimizer_percentile` | float | 0.5 | 句子优化器百分位 |
| `enable_long_context_reorder` | bool | True | 启用长上下文重排序 |
| `enable_query_fusion` | bool | True | 启用查询融合 |
| `query_fusion_num_queries` | int | 4 | 查询融合数量 |
| `enable_auto_merging` | bool | True | 启用自动合并 |

## 性能优化建议

### 1. 查询性能优化

```python
# 启用句子嵌入优化
config = LlamaIndexOptimizedConfig(
    enable_sentence_optimizer=True,
    sentence_optimizer_percentile=0.3  # 保留前30%的句子
)

# 启用长上下文重排序
config.enable_long_context_reorder = True

# 使用查询融合
config.enable_query_fusion = True
config.query_fusion_num_queries = 5
```

### 2. 缓存策略优化

```python
# 启用Redis缓存
config = LlamaIndexOptimizedConfig(
    cache_enabled=True,
    cache_redis_url="redis://localhost:6379",
    cache_ttl=7200,  # 2小时缓存
    cache_prefix="lumoscribe_optimized"
)

# 在检索器中启用缓存
retrieval_config = RetrievalConfig(
    enable_cache=True,
    cache_ttl=7200
)
```

### 3. 重排序优化

```python
# 使用Cohere重排序
config = LlamaIndexOptimizedConfig(
    enable_reranking=True,
    rerank_model="cohere-rerank-multilingual-v3.0",
    rerank_top_n=10
)

# 设置环境变量
import os
os.environ["COHERE_API_KEY"] = "your-cohere-api-key"
```

### 4. 检索策略优化

```python
# 使用查询融合策略
retrieval_config = RetrievalConfig(
    fusion_strategy="query_fusion",
    enable_query_fusion=True,
    query_fusion_num_queries=6,
    enable_auto_merging=True
)
```

## 监控和调试

### 1. Token使用监控

```python
from core.config.llamaindex_optimized_settings import get_optimized_manager

# 获取Token使用情况
manager = get_optimized_manager()
if manager:
    token_usage = manager.get_token_usage()
    print(f"总嵌入Token数: {token_usage.get('total_embedding_token_count', 0)}")
    print(f"总LLM Token数: {token_usage.get('total_llm_token_count', 0)}")

# 重置Token计数
manager.reset_token_usage()
```

### 2. 检索性能监控

```python
from services.knowledge_base.llamaindex_enhanced_retriever import create_optimized_enhanced_retriever

# 创建增强检索器
retriever = create_optimized_enhanced_retriever()

# 执行检索并获取性能数据
results = await retriever.retrieve("查询内容")

# 获取检索器统计信息
stats = retriever.get_retriever_stats()
print(f"检索器配置: {stats['config']}")
print(f"组件状态: {stats['components']}")
print(f"缓存大小: {stats['cache_stats']['cache_size']}")
```

### 3. 评估检索效果

```python
# 评估检索器性能
test_queries = ["测试查询1", "测试查询2"]
expected_results = {
    "测试查询1": ["doc_id_1", "doc_id_2"],
    "测试查询2": ["doc_id_3", "doc_id_4"]
}

evaluation_results = await retriever.evaluate_retriever_performance(
    test_queries, expected_results
)

for query, result in evaluation_results.items():
    if "error" not in result:
        print(f"查询 '{query}' 评估结果:")
        print(f"  MRR: {result['evaluation_metrics'].get('mrr', 0):.3f}")
        print(f"  Hit Rate: {result['evaluation_metrics'].get('hit_rate', 0):.3f}")
        print(f"  Precision: {result['evaluation_metrics'].get('precision', 0):.3f}")
        print(f"  Recall: {result['evaluation_metrics'].get('recall', 0):.3f}")
```

## 故障排除

### 1. 常见问题

**Q: LlamaIndex组件导入失败**
A: 检查LlamaIndex相关依赖是否安装：
```bash
pip install llama-index-core llama-index-embeddings-ollama llama-index-llms-ollama
```

**Q: Redis缓存连接失败**
A: 检查Redis服务是否运行，配置是否正确：
```python
config = LlamaIndexOptimizedConfig(
    cache_enabled=True,
    cache_redis_url="redis://localhost:6379",  # 确保URL正确
    cache_ttl=3600
)
```

**Q: Cohere重排序API调用失败**
A: 检查API密钥是否正确设置：
```python
import os
os.environ["COHERE_API_KEY"] = "your-valid-api-key"
```

### 2. 日志调试

```python
import logging

# 设置详细日志
logging.basicConfig(level=logging.DEBUG)

# 查看LlamaIndex优化管理器日志
logger = logging.getLogger("LlamaIndexOptimizedManager")
logger.setLevel(logging.DEBUG)

# 查看增强检索器日志
retriever_logger = logging.getLogger("LlamaIndexEnhancedRetriever")
retriever_logger.setLevel(logging.DEBUG)
```

## 最佳实践

### 1. 配置管理

- 使用环境变量管理敏感信息（如API密钥）
- 在生产环境中禁用调试日志
- 定期监控Token使用情况和缓存命中率

### 2. 性能优化

- 根据实际需求调整`similarity_top_k`和`similarity_threshold`
- 合理设置缓存TTL，平衡性能和数据新鲜度
- 使用查询融合和重排序提升检索质量

### 3. 监控和维护

- 定期重置Token计数器
- 监控缓存命中率，优化缓存策略
- 定期评估检索效果，调整参数配置

## 升级路径

### 从现有配置平滑升级

```python
# 1. 保持现有配置兼容性
from core.config.llamaindex_settings import get_llamaindex_config
from core.config.llamaindex_optimized_settings import LlamaIndexOptimizedManager

# 2. 逐步引入优化配置
existing_config = get_llamaindex_config()
if existing_config:
    optimized_config = LlamaIndexOptimizedConfig(
        embed_model_name=existing_config.embed_model_name,
        llm_model_name=existing_config.llm_model_name,
        chunk_size=existing_config.chunk_size,
        chunk_overlap=existing_config.chunk_overlap,
        # 添加新的优化配置
        enable_sentence_optimizer=True,
        enable_query_fusion=True,
        enable_reranking=True,
        cache_enabled=True
    )
    
    manager = LlamaIndexOptimizedManager(optimized_config)
    manager.apply_global_settings()
```

### 3. 渐进式集成

1. **第一阶段**: 集成基础优化配置
2. **第二阶段**: 启用高级检索策略
3. **第三阶段**: 添加性能监控和评估
4. **第四阶段**: 优化缓存和重排序策略

通过这种方式，可以平滑地将LlamaIndex最佳实践集成到现有系统中，同时保持向后兼容性并持续提升系统性能。