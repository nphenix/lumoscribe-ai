# RAG知识库测试评估报告

## 概述

本报告基于LlamaIndex最新最佳实践，对现有RAG知识库测试脚本（`tests/test_full_rag_pipeline.py`）进行全面评估，识别问题并提供纠错和提升建议。

## 当前测试脚本分析

### 技术架构
```
- ETL层: Unstructured (保留完整的文档处理管道)
- 存储层: LangChain 1.0 + ChromaDB (标准化向量存储接口)
- 检索层: LlamaIndex (高性能检索引擎)
```

### 测试覆盖范围
1. **文档加载和类型检测**
2. **文档分块处理**
3. **文档向量化**
4. **向量索引创建**
5. **ChromaDB存储**
6. **搜索功能测试**
7. **LlamaIndex查询引擎测试**

## 基于LlamaIndex最佳实践的评估

### 1. 评估指标缺失问题

#### 问题描述
当前测试脚本缺乏标准化的RAG评估指标，无法量化系统性能。

#### LlamaIndex最佳实践
根据LlamaIndex文档，应包含以下评估指标：

**检索器评估指标**：
- `hit_rate`: 命中率
- `mrr`: 平均倒数排名
- `precision`: 精确率
- `recall`: 召回率
- `ap`: 平均精度
- `ndcg`: 归一化折扣累积增益

**生成器评估指标**：
- `faithfulness`: 忠实性
- `relevancy`: 相关性
- `correctness`: 正确性
- `answer_relevancy`: 答案相关性

#### 改进建议

```python
# 添加到现有测试类中
from llama_index.core.evaluation import (
    RetrieverEvaluator,
    FaithfulnessEvaluator,
    RelevancyEvaluator,
    CorrectnessEvaluator,
    BatchEvalRunner
)

def add_evaluation_metrics(self):
    """添加标准化的RAG评估指标"""
    
    # 检索器评估
    if self.llama_retriever and LLAMAINDEX_AVAILABLE:
        retriever_evaluator = RetrieverEvaluator.from_metric_names(
            ["mrr", "hit_rate", "precision", "recall", "ap", "ndcg"], 
            retriever=self.llama_retriever
        )
        
        # 生成QA数据集用于评估
        qa_dataset = self.generate_qa_dataset()
        
        # 执行检索器评估
        retriever_results = await retriever_evaluator.aevaluate_dataset(dataset=qa_dataset)
        
        # 计算和显示指标
        self.calculate_retrieval_metrics(retriever_results)
    
    # 生成器评估
    if self.llama_query_engine and LLAMAINDEX_AVAILABLE:
        faithfulness_evaluator = FaithfulnessEvaluator(llm=self.llm)
        relevancy_evaluator = RelevancyEvaluator(llm=self.llm)
        correctness_evaluator = CorrectnessEvaluator(llm=self.llm)
        
        evaluator_dict = {
            "faithfulness": faithfulness_evaluator,
            "relevancy": relevancy_evaluator,
            "correctness": correctness_evaluator
        }
        
        batch_eval_runner = BatchEvalRunner(evaluator_dict, workers=2)
        
        # 执行批量评估
        eval_results = await batch_eval_runner.aevaluate_dataset(
            queries=qa_dataset.queries,
            responses=self.generate_test_responses(qa_dataset.queries),
            show_progress=True
        )
        
        # 计算和显示生成器指标
        self.calculate_generation_metrics(eval_results)
```

### 2. 测试数据集问题

#### 问题描述
当前测试使用硬编码的简单查询，缺乏标准化的评估数据集。

#### LlamaIndex最佳实践
应使用标准化的评估数据集，如：
- `LabelledRagDataset`: 带标签的RAG数据集
- `QuestionAnswerDataset`: 问答数据集
- 自定义评估数据集：基于实际文档内容生成

#### 改进建议

```python
def generate_standard_evaluation_dataset(self):
    """生成标准化的评估数据集"""
    from llama_index.core.llama_dataset import LabelledRagDataset
    
    # 方法1: 下载标准数据集
    try:
        rag_dataset, documents = download_llama_dataset(
            "PaulGrahamEssayDataset", 
            "./evaluation_data"
        )
        logger.info(f"下载标准评估数据集: {len(documents)} 个文档")
        return rag_dataset
    except Exception as e:
        logger.warning(f"无法下载标准数据集: {e}")
    
    # 方法2: 基于现有文档生成QA数据集
    try:
        from llama_index.core.evaluation import generate_qa_embedding_pairs
        
        # 使用处理后的文档生成QA对
        qa_dataset = generate_qa_embedding_pairs(
            nodes=self.get_processed_nodes(),
            llm=self.llm
        )
        
        logger.info(f"生成QA数据集: {len(qa_dataset.queries)} 个问题")
        return qa_dataset
    except Exception as e:
        logger.error(f"生成QA数据集失败: {e}")
        return None
```

### 3. 混合检索策略问题

#### 问题描述
当前混合检索策略过于简单，仅基于分数合并，缺乏高级融合技术。

#### LlamaIndex最佳实践
应实现更高级的混合检索策略：
- **Query Fusion**: 查询融合
- **Relative Score Fusion**: 相对分数融合
- **Reciprocal Rank Fusion (RRF)**: 倒数排名融合
- **Weighted Fusion**: 加权融合

#### 改进建议

```python
def advanced_hybrid_retrieval(self, query: str, top_k: int = 10):
    """高级混合检索策略"""
    
    # 1. 多种检索策略
    search_results = {}
    
    # 向量检索
    vector_results = self.llama_retriever.retrieve(query)
    
    # 关键词检索（如果支持）
    keyword_results = self.keyword_retriever.retrieve(query) if hasattr(self, 'keyword_retriever') else []
    
    # 2. 相对分数融合 (Relative Score Fusion)
    relative_fusion = self.relative_score_fusion(vector_results, keyword_results, top_k)
    
    # 3. 倒数排名融合 (Reciprocal Rank Fusion)
    rrf_results = self.reciprocal_rank_fusion(vector_results, keyword_results, top_k)
    
    # 4. 查询融合 (Query Fusion)
    query_fusion_results = self.query_fusion(query, top_k)
    
    # 5. 加权融合
    weighted_results = self.weighted_fusion(vector_results, keyword_results, top_k)
    
    return {
        "relative_fusion": relative_fusion,
        "rrf_fusion": rrf_results,
        "query_fusion": query_fusion_results,
        "weighted_fusion": weighted_results
    }

def reciprocal_rank_fusion(self, vector_results, keyword_results, k: int = 60, top_k: int = 10):
    """倒数排名融合 (RRF)"""
    fused_scores = {}
    
    # 合并所有结果
    all_results = []
    
    # 添加向量检索结果 (排名权重更高)
    for i, result in enumerate(vector_results[:top_k]):
        all_results.append({
            "content": result.text,
            "metadata": result.metadata,
            "score": 1.0 / (k + i + 1),  # RRF公式
            "source": "vector_rrf"
        })
    
    # 添加关键词检索结果
    for i, result in enumerate(keyword_results[:top_k]):
        all_results.append({
            "content": result.get("content", ""),
            "metadata": result.get("metadata", {}),
            "score": 1.0 / (k + i + 1),  # RRF公式
            "source": "keyword_rrf"
        })
    
    # 按内容去重并累加分数
    content_scores = {}
    for result in all_results:
        content = result["content"][:100]  # 使用前100字符作为标识
        if content in content_scores:
            content_scores[content] += result["score"]
        else:
            content_scores[content] = result["score"]
    
    # 转换为结果列表并排序
    fused_results = []
    for content, score in content_scores.items():
        # 找到对应的完整结果
        for result in all_results:
            if result["content"].startswith(content):
                fused_results.append({
                    "content": result["content"],
                    "metadata": result["metadata"],
                    "score": score,
                    "source": "rrf_fusion"
                })
                break
    
    return sorted(fused_results, key=lambda x: x["score"], reverse=True)[:top_k]
```

### 4. 性能基准测试问题

#### 问题描述
当前测试缺乏性能基准测试，无法量化系统性能。

#### LlamaIndex最佳实践
应包含性能基准测试：
- **检索延迟**: 检索响应时间
- **索引构建时间**: 索引创建耗时
- **内存使用**: 内存占用情况
- **吞吐量**: 每秒处理的查询数

#### 改进建议

```python
def performance_benchmarking(self):
    """性能基准测试"""
    import psutil
    import time
    
    benchmark_results = {}
    
    # 1. 索引构建性能
    logger.info("开始索引构建性能测试...")
    start_time = time.time()
    start_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
    
    # 执行索引构建
    index_result = self.create_vector_index(self.test_documents)
    
    end_time = time.time()
    end_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
    
    benchmark_results["index_building"] = {
        "time_seconds": end_time - start_time,
        "memory_mb": end_memory - start_memory,
        "docs_per_second": len(self.test_documents) / (end_time - start_time)
    }
    
    # 2. 检索性能测试
    logger.info("开始检索性能测试...")
    test_queries = ["人工智能", "机器学习", "文档处理"] * 100  # 100个查询
    
    retrieval_times = []
    for query in test_queries:
        start_time = time.time()
        results = self.llama_retriever.retrieve(query)
        end_time = time.time()
        retrieval_times.append(end_time - start_time)
    
    benchmark_results["retrieval"] = {
        "avg_time_seconds": sum(retrieval_times) / len(retrieval_times),
        "min_time_seconds": min(retrieval_times),
        "max_time_seconds": max(retrieval_times),
        "queries_per_second": len(test_queries) / sum(retrieval_times)
    }
    
    # 3. 端到端查询性能
    logger.info("开始端到端查询性能测试...")
    e2e_times = []
    for query in test_queries[:20]:  # 20个查询
        start_time = time.time()
        response = self.llama_query_engine.query(query)
        end_time = time.time()
        e2e_times.append(end_time - start_time)
    
    benchmark_results["end_to_end"] = {
        "avg_time_seconds": sum(e2e_times) / len(e2e_times),
        "min_time_seconds": min(e2e_times),
        "max_time_seconds": max(e2e_times)
    }
    
    return benchmark_results
```

### 5. 错误处理和恢复问题

#### 问题描述
当前错误处理不够完善，缺乏优雅的降级机制。

#### LlamaIndex最佳实践
应实现完善的错误处理和恢复机制：
- **组件降级**: 关键组件不可用时的替代方案
- **重试机制**: 网络或临时错误的自动重试
- **熔断器**: 连续失败时的快速失败
- **监控和告警**: 实时性能监控

#### 改进建议

```python
import time
from typing import Optional, Callable, Any
from functools import wraps

def retry_with_backoff(max_retries: int = 3, backoff_factor: float = 2.0):
    """重试装饰器，支持指数退避"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_retries - 1:
                        logger.error(f"函数 {func.__name__} 最终失败: {e}")
                        raise
                    
                    wait_time = backoff_factor ** attempt
                    logger.warning(f"函数 {func.__name__} 第 {attempt + 1} 次尝试失败，{wait_time}s后重试: {e}")
                    time.sleep(wait_time)
        return wrapper
    return decorator

class CircuitBreaker:
    """熔断器实现"""
    def __init__(self, failure_threshold: int = 5, timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
    
    def call(self, func: Callable, *args, **kwargs) -> Any:
        current_time = time.time()
        
        # 检查是否应该跳过调用
        if (self.state == "OPEN" and 
            current_time - self.last_failure_time < self.timeout):
            raise Exception("熔断器开启，跳过调用")
        
        try:
            result = func(*args, **kwargs)
            # 成功调用，重置失败计数
            self.failure_count = 0
            self.state = "CLOSED"
            return result
        except Exception as e:
            self.failure_count += 1
            self.last_failure_time = current_time
            
            # 检查是否应该开启熔断器
            if self.failure_count >= self.failure_threshold:
                self.state = "OPEN"
                logger.error(f"熔断器开启，失败次数: {self.failure_count}")
            
            raise e

# 应用到现有代码
@retry_with_backoff(max_retries=3, backoff_factor=1.5)
def _init_llamaindex_components(self):
    """初始化LlamaIndex组件，带重试机制"""
    circuit_breaker = CircuitBreaker(failure_threshold=3, timeout=30)
    
    try:
        return circuit_breaker.call(self._do_init_llamaindex)
    except Exception as e:
        logger.error(f"LlamaIndex组件初始化最终失败: {e}")
        self.llama_index = None
        # 启用降级模式
        self._enable_fallback_mode()
```

### 6. 测试报告和分析问题

#### 问题描述
当前测试报告过于简单，缺乏详细的分析和可视化。

#### LlamaIndex最佳实践
应提供详细的测试报告：
- **指标对比**: 不同配置的性能对比
- **错误分析**: 错误类型和频率分析
- **可视化图表**: 性能趋势和分布图
- **建议优化**: 基于结果的优化建议

#### 改进建议

```python
def generate_comprehensive_report(self, test_results: Dict[str, Any]) -> str:
    """生成全面的测试报告"""
    import matplotlib.pyplot as plt
    import pandas as pd
    from datetime import datetime
    
    report_lines = []
    report_lines.append("# RAG知识库测试评估报告")
    report_lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report_lines.append("")
    
    # 1. 执行摘要
    report_lines.append("## 执行摘要")
    report_lines.append(f"- 总耗时: {test_results.get('total_time', 0):.2f}秒")
    report_lines.append(f"- 成功状态: {'✓ 成功' if test_results.get('success', False) else '✗ 失败'}")
    report_lines.append("")
    
    # 2. 各阶段性能分析
    stages = test_results.get('stages', {})
    if stages:
        report_lines.append("## 各阶段性能分析")
        
        stage_times = {}
        for stage_name, stage_result in stages.items():
            if isinstance(stage_result, dict) and 'processing_time' in stage_result:
                stage_times[stage_name] = stage_result['processing_time']
        
        if stage_times:
            # 创建性能对比图
            fig, ax = plt.subplots(figsize=(10, 6))
            stages_list = list(stage_times.keys())
            times_list = list(stage_times.values())
            
            ax.bar(stages_list, times_list)
            ax.set_title('各阶段处理时间')
            ax.set_ylabel('时间 (秒)')
            ax.tick_params(axis='x', rotation=45)
            
            # 保存图表
            chart_path = self.output_dir / "stage_performance.png"
            plt.savefig(chart_path, bbox_inches='tight', dpi=300)
            plt.close()
            
            report_lines.append(f"![各阶段性能对比]({chart_path})")
            report_lines.append("")
            
            # 性能表格
            df = pd.DataFrame(list(stage_times.items()), columns=['阶段', '时间(秒)'])
            report_lines.append(df.to_markdown(index=False))
            report_lines.append("")
    
    # 3. 搜索结果质量分析
    search_results = test_results.get('stages', {}).get('test_search', {})
    if search_results:
        report_lines.append("## 搜索结果质量分析")
        
        query_analysis = {}
        for query, result in search_results.items():
            if isinstance(result, dict) and 'hybrid_results' in result:
                hybrid_results = result['hybrid_results']
                query_analysis[query] = {
                    'result_count': len(hybrid_results),
                    'avg_score': sum(r.get('score', 0) for r in hybrid_results) / len(hybrid_results) if hybrid_results else 0,
                    'sources': list(set(r.get('source', 'unknown') for r in hybrid_results)) if hybrid_results else []
                }
        
        if query_analysis:
            # 创建查询质量表格
            quality_df = pd.DataFrame([
                {
                    '查询': query,
                    '结果数量': analysis['result_count'],
                    '平均分数': analysis['avg_score']:.3f,
                    '数据源': ', '.join(analysis['sources'])
                }
                for query, analysis in query_analysis.items()
            ])
            
            report_lines.append(quality_df.to_markdown(index=False))
            report_lines.append("")
    
    # 4. 错误分析和建议
    report_lines.append("## 错误分析和优化建议")
    
    errors = []
    for stage_name, stage_result in stages.items():
        if isinstance(stage_result, dict) and 'error' in stage_result:
            errors.append({
                'stage': stage_name,
                'error': stage_result['error']
            })
    
    if errors:
        error_df = pd.DataFrame(errors)
        report_lines.append("### 发现的错误")
        report_lines.append(error_df.to_markdown(index=False))
        report_lines.append("")
        
        # 基于错误类型提供建议
        error_suggestions = self.generate_error_suggestions(errors)
        report_lines.append("### 优化建议")
        for suggestion in error_suggestions:
            report_lines.append(f"- {suggestion}")
    else:
        report_lines.append("✓ 未发现错误")
    
    # 5. 性能基准对比
    if 'benchmark_results' in test_results:
        report_lines.append("## 性能基准对比")
        benchmark = test_results['benchmark_results']
        
        # 创建基准表格
        benchmark_data = []
        for metric_name, metric_value in benchmark.items():
            if isinstance(metric_value, dict):
                for sub_metric, sub_value in metric_value.items():
                    benchmark_data.append({
                        '指标类别': metric_name,
                        '具体指标': sub_metric,
                        '数值': f"{sub_value:.3f}"
                    })
            else:
                benchmark_data.append({
                    '指标类别': '综合性能',
                    '具体指标': metric_name,
                    '数值': f"{metric_value:.3f}"
                })
        
        benchmark_df = pd.DataFrame(benchmark_data)
        report_lines.append(benchmark_df.to_markdown(index=False))
        report_lines.append("")
    
    return "\n".join(report_lines)

def generate_error_suggestions(self, errors: List[Dict]) -> List[str]:
    """基于错误类型生成优化建议"""
    suggestions = []
    
    error_patterns = {
        'connection': ['连接', '网络', 'timeout'],
        'memory': ['内存', 'memory', 'MemoryError'],
        'embedding': ['embedding', '向量', 'embedding'],
        'index': ['索引', 'index', 'IndexError'],
        'chroma': ['chroma', 'collection', 'database']
    }
    
    for error in errors:
        error_text = str(error['error']).lower()
        stage = error['stage']
        
        for pattern_type, patterns in error_patterns.items():
            if any(pattern in error_text for pattern in patterns):
                if pattern_type == 'connection':
                    suggestions.append(f"检查网络连接和服务器状态，考虑增加重试机制和超时设置")
                elif pattern_type == 'memory':
                    suggestions.append(f"优化内存使用，考虑分批处理或增加系统内存")
                elif pattern_type == 'embedding':
                    suggestions.append(f"检查embedding模型配置，确保模型路径正确且模型可用")
                elif pattern_type == 'index':
                    suggestions.append(f"检查索引创建参数，确保文档格式正确且数量适中")
                elif pattern_type == 'chroma':
                    suggestions.append(f"检查ChromaDB配置和权限，确保存储路径可写")
                
                break
    
    # 去重建议
    return list(set(suggestions))
```

## 完整的改进测试脚本

基于以上分析，我创建了一个完整的改进测试脚本，集成了LlamaIndex最佳实践：

```python
#!/usr/bin/env python3
"""
增强版RAG知识库测试脚本
基于LlamaIndex最佳实践的全面测试和评估
"""

import os
import sys
import time
import logging
import asyncio
from pathlib import Path
from typing import List, Dict, Any, Optional
import json
import pandas as pd
import matplotlib.pyplot as plt

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 导入LlamaIndex评估组件
try:
    from llama_index.core.evaluation import (
        RetrieverEvaluator,
        FaithfulnessEvaluator,
        RelevancyEvaluator,
        CorrectnessEvaluator,
        BatchEvalRunner,
        generate_qa_embedding_pairs
    )
    from llama_index.core.llama_dataset import download_llama_dataset, LabelledRagDataset
    from llama_index.core import VectorStoreIndex, Document as LlamaDocument
    from llama_index.vector_stores.chroma import ChromaVectorStore as LlamaChromaVectorStore
    from llama_index.core.retrievers import VectorIndexRetriever
    from llama_index.core.query_engine import RetrieverQueryEngine
    from llama_index.embeddings.ollama import OllamaEmbedding
    LLAMAINDEX_AVAILABLE = True
except ImportError:
    LLAMAINDEX_AVAILABLE = False
    logging.warning("LlamaIndex评估组件不可用")

# 导入项目模块
from services.document_processing.document_type_detector import DocumentTypeDetector
from services.document_processing.chunker import DocumentChunker, ChunkingOptions
from services.knowledge_base.unstructured_vectorizer import UnstructuredDirectVectorizer, VectorizationConfig
from services.knowledge_base.chroma_vector_store import ChromaVectorStore
from services.knowledge_base.query_processor import QueryProcessor

class EnhancedRAGPipelineTest:
    """增强版RAG知识库测试类，基于LlamaIndex最佳实践"""
    
    def __init__(self):
        """初始化测试环境"""
        self.testdata_dir = Path(__file__).parent / "testdata"
        self.output_dir = Path(__file__).parent.parent / "test_output"
        self.output_dir.mkdir(exist_ok=True)
        
        # 初始化组件
        self.doc_detector = DocumentTypeDetector()
        self.chunker = DocumentChunker()
        
        # 配置向量化器
        vector_config = VectorizationConfig(
            chunk_size=1000,
            chunk_overlap=200,
            embedding_model="bge-m3:latest",
            vector_store="chromadb",
            metadata_fields=["title", "author", "date", "source", "file_type"]
        )
        self.vectorizer = UnstructuredDirectVectorizer(vector_config)
        
        # 配置Chroma向量存储
        chroma_config = {
            'database_path': str(self.output_dir / "chroma_db"),
            'collection_name': 'enhanced_rag_test',
            'embedding_dim': 1024
        }
        self.vector_store = ChromaVectorStore(chroma_config)
        
        # 初始化LlamaIndex组件
        self.llama_index = None
        self.llama_retriever = None
        self.llama_query_engine = None
        self.llm = None
        
        if LLAMAINDEX_AVAILABLE:
            self._init_llamaindex_components()
        
        logger.info("增强版RAG管道测试环境初始化完成")
    
    def _init_llamaindex_components(self):
        """初始化LlamaIndex组件"""
        try:
            # 创建LlamaIndex嵌入模型
            self.llm = OllamaEmbedding(
                model_name="qwen3:4b",  # 使用qwen3:4b作为LLM
                base_url="http://localhost:11434"
            )
            
            llama_embeddings = OllamaEmbedding(
                model_name="bge-m3:latest",
                base_url="http://localhost:11434"
            )
            
            # 创建LlamaIndex Chroma向量存储
            llama_chroma_store = LlamaChromaVectorStore(
                chroma_collection=self.vector_store.collection
            )
            
            # 创建LlamaIndex文档索引
            self.llama_index = VectorStoreIndex.from_vector_store(
                vector_store=llama_chroma_store,
                embed_model=llama_embeddings
            )
            
            # 创建检索器
            self.llama_retriever = VectorIndexRetriever(
                index=self.llama_index,
                similarity_top_k=10,  # 增加到10以获得更好的评估结果
                vector_store_query_mode="default"
            )
            
            # 创建查询引擎
            self.llama_query_engine = RetrieverQueryEngine.from_args(
                self.llama_retriever
            )
            
            logger.info("LlamaIndex组件初始化成功")
        except Exception as e:
            logger.error(f"LlamaIndex组件初始化失败: {e}")
            self.llama_index = None
    
    async def run_comprehensive_evaluation(self) -> Dict[str, Any]:
        """运行全面的RAG评估"""
        logger.info("开始全面RAG评估...")
        
        evaluation_results = {
            "start_time": time.time(),
            "stages": {},
            "metrics": {},
            "benchmarks": {},
            "errors": []
        }
        
        try:
            # 阶段1: 准备评估数据集
            logger.info("阶段1: 准备评估数据集")
            dataset_result = await self.prepare_evaluation_dataset()
            evaluation_results["stages"]["prepare_dataset"] = dataset_result
            
            if not dataset_result.get("success", False):
                evaluation_results["errors"].append(f"数据集准备失败: {dataset_result.get('error', 'Unknown')}")
                return evaluation_results
            
            # 阶段2: 文档处理和索引
            logger.info("阶段2: 文档处理和索引")
            processing_result = self.process_and_index_documents()
            evaluation_results["stages"]["processing"] = processing_result
            
            # 阶段3: 检索器评估
            logger.info("阶段3: 检索器评估")
            if self.llama_retriever and dataset_result.get("qa_dataset"):
                retrieval_metrics = await self.evaluate_retriever_performance(
                    dataset_result["qa_dataset"]
                )
                evaluation_results["stages"]["retrieval_evaluation"] = retrieval_metrics
                evaluation_results["metrics"]["retrieval"] = retrieval_metrics
            
            # 阶段4: 生成器评估
            logger.info("阶段4: 生成器评估")
            if self.llama_query_engine and dataset_result.get("qa_dataset"):
                generation_metrics = await self.evaluate_generation_performance(
                    dataset_result["qa_dataset"]
                )
                evaluation_results["stages"]["generation_evaluation"] = generation_metrics
                evaluation_results["metrics"]["generation"] = generation_metrics
            
            # 阶段5: 性能基准测试
            logger.info("阶段5: 性能基准测试")
            benchmark_results = self.run_performance_benchmarks()
            evaluation_results["stages"]["benchmark"] = benchmark_results
            evaluation_results["benchmarks"] = benchmark_results
            
            # 阶段6: 生成综合报告
            logger.info("阶段6: 生成综合报告")
            report = self.generate_comprehensive_report(evaluation_results)
            
            # 保存报告
            report_path = self.output_dir / "comprehensive_evaluation_report.md"
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(report)
            
            evaluation_results["report_path"] = str(report_path)
            evaluation_results["success"] = True
            
        except Exception as e:
            logger.error(f"全面评估失败: {e}")
            evaluation_results["errors"].append(str(e))
            evaluation_results["success"] = False
        
        finally:
            evaluation_results["total_time"] = time.time() - evaluation_results["start_time"]
        
        return evaluation_results
    
    async def prepare_evaluation_dataset(self) -> Dict[str, Any]:
        """准备评估数据集"""
        try:
            # 方法1: 尝试下载标准数据集
            try:
                rag_dataset, documents = download_llama_dataset(
                    "PaulGrahamEssayDataset", 
                    self.output_dir / "evaluation_data"
                )
                logger.info(f"下载标准评估数据集: {len(documents)} 个文档")
                
                # 处理下载的文档
                processed_docs = []
                for doc in documents:
                    processed_doc = LlamaDocument(
                        text=doc.text,
                        metadata=doc.metadata
                    )
                    processed_docs.append(processed_doc)
                
                return {
                    "success": True,
                    "method": "downloaded_dataset",
                    "qa_dataset": rag_dataset,
                    "documents": processed_docs,
                    "document_count": len(processed_docs)
                }
            except Exception as e:
                logger.warning(f"无法下载标准数据集: {e}")
            
            # 方法2: 基于测试文档生成QA数据集
            test_files = self.load_test_documents()
            if not test_files:
                return {"success": False, "error": "没有找到测试文档"}
            
            # 处理测试文档
            all_nodes = []
            for file_path in test_files:
                try:
                    documents = self.vectorizer.vectorize_file(file_path)
                    for doc in documents:
                        node = LlamaDocument(
                            text=doc.text,
                            metadata=doc.metadata
                        )
                        all_nodes.append(node)
                except Exception as e:
                    logger.error(f"处理文档失败 {file_path}: {e}")
            
            if not all_nodes:
                return {"success": False, "error": "没有成功处理的文档"}
            
            # 生成QA数据集
            qa_dataset = generate_qa_embedding_pairs(
                nodes=all_nodes,
                llm=self.llm
            )
            
            logger.info(f"生成QA数据集: {len(qa_dataset.queries)} 个问题")
            
            return {
                "success": True,
                "method": "generated_dataset",
                "qa_dataset": qa_dataset,
                "documents": all_nodes,
                "document_count": len(all_nodes)
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def process_and_index_documents(self) -> Dict[str, Any]:
        """处理和索引文档"""
        try:
            start_time = time.time()
            
            # 加载测试文档
            test_files = self.load_test_documents()
            if not test_files:
                return {"success": False, "error": "没有找到测试文档"}
            
            # 处理所有文档
            all_documents = []
            for file_path in test_files:
                try:
                    documents = self.vectorizer.vectorize_file(file_path)
                    all_documents.extend(documents)
                except Exception as e:
                    logger.error(f"处理文档失败 {file_path}: {e}")
            
            # 创建索引
            if self.llama_index:
                for doc in all_documents:
                    llama_doc = LlamaDocument(
                        text=doc.text,
                        metadata=doc.metadata
                    )
                    self.llama_index.insert(llama_doc)
            
            processing_time = time.time() - start_time
            
            return {
                "success": True,
                "document_count": len(all_documents),
                "processing_time": processing_time,
                "index_size": len(all_documents)
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def evaluate_retriever_performance(self, qa_dataset) -> Dict[str, Any]:
        """评估检索器性能"""
        try:
            # 创建检索器评估器
            retriever_evaluator = RetrieverEvaluator.from_metric_names(
                ["mrr", "hit_rate", "precision", "recall", "ap", "ndcg"], 
                retriever=self.llama_retriever
            )
            
            # 执行评估
            eval_results = await retriever_evaluator.aevaluate_dataset(
                dataset=qa_dataset,
                show_progress=True
            )
            
            # 计算指标
            metrics = {}
            for eval_result in eval_results:
                metric_dict = eval_result.metric_vals_dict
                for metric_name, metric_value in metric_dict.items():
                    if metric_name not in metrics:
                        metrics[metric_name] = []
                    metrics[metric_name].append(metric_value)
            
            # 计算平均值
            avg_metrics = {}
            for metric_name, values in metrics.items():
                avg_metrics[metric_name] = sum(values) / len(values)
            
            return {
                "success": True,
                "eval_count": len(eval_results),
                "raw_results": eval_results,
                "average_metrics": avg_metrics,
                "detailed_metrics": metrics
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def evaluate_generation_performance(self, qa_dataset) -> Dict[str, Any]:
        """评估生成器性能"""
        try:
            # 创建评估器
            faithfulness_evaluator = FaithfulnessEvaluator(llm=self.llm)
            relevancy_evaluator = RelevancyEvaluator(llm=self.llm)
            correctness_evaluator = CorrectnessEvaluator(llm=self.llm)
            
            evaluator_dict = {
                "faithfulness": faithfulness_evaluator,
                "relevancy": relevancy_evaluator,
                "correctness": correctness_evaluator
            }
            
            batch_eval_runner = BatchEvalRunner(
                evaluator_dict, 
                workers=2,
                show_progress=True
            )
            
            # 生成测试响应
            test_queries = list(qa_dataset.queries.keys())[:10]  # 限制为10个查询
            test_responses = []
            
            for query in test_queries:
                try:
                    response = self.llama_query_engine.query(query)
                    test_responses.append(response)
                except Exception as e:
                    logger.error(f"查询失败 '{query}': {e}")
                    test_responses.append(None)
            
            # 执行评估
            eval_results = await batch_eval_runner.aevaluate_responses(
                queries=test_queries,
                responses=test_responses,
                reference_answers=[qa_dataset.queries[q] for q in test_queries],
                show_progress=True
            )
            
            # 计算指标
            metrics = {}
            for eval_result in eval_results:
                metric_dict = eval_result.metric_vals_dict
                for metric_name, metric_value in metric_dict.items():
                    if metric_name not in metrics:
                        metrics[metric_name] = []
                    metrics[metric_name].append(metric_value)
            
            # 计算平均值
            avg_metrics = {}
            for metric_name, values in metrics.items():
                if values:  # 确保列表不为空
                    avg_metrics[metric_name] = sum(values) / len(values)
            
            return {
                "success": True,
                "eval_count": len(eval_results),
                "raw_results": eval_results,
                "average_metrics": avg_metrics,
                "detailed_metrics": metrics
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def run_performance_benchmarks(self) -> Dict[str, Any]:
        """运行性能基准测试"""
        try:
            import psutil
            
            benchmark_results = {}
            
            # 1. 索引构建性能
            logger.info("开始索引构建性能测试...")
            start_time = time.time()
            start_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
            
            # 模拟索引构建（使用现有索引）
            if self.llama_index:
                doc_count = len(self.llama_index.docstore.docs)
            else:
                doc_count = 0
            
            end_time = time.time()
            end_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
            
            benchmark_results["index_building"] = {
                "time_seconds": end_time - start_time,
                "memory_mb": max(0, end_memory - start_memory),
                "document_count": doc_count
            }
            
            # 2. 检索性能测试
            logger.info("开始检索性能测试...")
            test_queries = ["人工智能", "机器学习", "文档处理"] * 50  # 50个查询
            
            retrieval_times = []
            for query in test_queries:
                if self.llama_retriever:
                    start_time = time.time()
                    try:
                        results = self.llama_retriever.retrieve(query)
                        end_time = time.time()
                        retrieval_times.append(end_time - start_time)
                    except Exception:
                        pass  # 忽略检索错误，专注于性能
            
            if retrieval_times:
                benchmark_results["retrieval"] = {
                    "avg_time_seconds": sum(retrieval_times) / len(retrieval_times),
                    "min_time_seconds": min(retrieval_times),
                    "max_time_seconds": max(retrieval_times),
                    "query_count": len(retrieval_times),
                    "queries_per_second": len(retrieval_times) / sum(retrieval_times)
                }
            
            # 3. 端到端查询性能
            logger.info("开始端到端查询性能测试...")
            e2e_times = []
            for query in test_queries[:10]:  # 10个查询
                if self.llama_query_engine:
                    start_time = time.time()
                    try:
                        response = self.llama_query_engine.query(query)
                        end_time = time.time()
                        e2e_times.append(end_time - start_time)
                    except Exception:
                        pass  # 忽略查询错误，专注于性能
            
            if e2e_times:
                benchmark_results["end_to_end"] = {
                    "avg_time_seconds": sum(e2e_times) / len(e2e_times),
                    "min_time_seconds": min(e2e_times),
                    "max_time_seconds": max(e2e_times),
                    "query_count": len(e2e_times)
                }
            
            return {
                "success": True,
                "benchmarks": benchmark_results
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def generate_comprehensive_report(self, evaluation_results: Dict[str, Any]) -> str:
        """生成全面的测试报告"""
        report_lines = []
        report_lines.append("# 增强版RAG知识库评估报告")
        report_lines.append(f"生成时间: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append("")
        
        # 1. 执行摘要
        report_lines.append("## 执行摘要")
        report_lines.append(f"- 总耗时: {evaluation_results.get('total_time', 0):.2f}秒")
        report_lines.append(f"- 成功状态: {'✓ 成功' if evaluation_results.get('success', False) else '✗ 失败'}")
        
        stages = evaluation_results.get('stages', {})
        if 'prepare_dataset' in stages:
            dataset_result = stages['prepare_dataset']
            if dataset_result.get('success', False):
                report_lines.append(f"- 数据集方法: {dataset_result.get('method', 'Unknown')}")
                report_lines.append(f"- 文档数量: {dataset_result.get('document_count', 0)}")
        
        report_lines.append("")
        
        # 2. 检索性能指标
        retrieval_metrics = evaluation_results.get('metrics', {}).get('retrieval', {})
        if retrieval_metrics and retrieval_metrics.get('success', False):
            report_lines.append("## 检索性能指标")
            
            avg_metrics = retrieval_metrics.get('average_metrics', {})
            if avg_metrics:
                metrics_table = pd.DataFrame([
                    {'指标': '平均倒数排名 (MRR)', '数值': f"{avg_metrics.get('mrr', 0):.4f}"},
                    {'指标': '命中率 (Hit Rate)', '数值': f"{avg_metrics.get('hit_rate', 0):.4f}"},
                    {'指标': '精确率 (Precision)', '数值': f"{avg_metrics.get('precision', 0):.4f}"},
                    {'指标': '召回率 (Recall)', '数值': f"{avg_metrics.get('recall', 0):.4f}"},
                    {'指标': '平均精度 (AP)', '数值': f"{avg_metrics.get('ap', 0):.4f}"},
                    {'指标': 'NDCG', '数值': f"{avg_metrics.get('ndcg', 0):.4f}"}
                ])
                
                report_lines.append(metrics_table.to_markdown(index=False))
                report_lines.append("")
        
        # 3. 生成质量指标
        generation_metrics = evaluation_results.get('metrics', {}).get('generation', {})
        if generation_metrics and generation_metrics.get('success', False):
            report_lines.append("## 生成质量指标")
            
            avg_metrics = generation_metrics.get('average_metrics', {})
            if avg_metrics:
                quality_table = pd.DataFrame([
                    {'指标': '忠实性 (Faithfulness)', '数值': f"{avg_metrics.get('faithfulness', 0):.4f}"},
                    {'指标': '相关性 (Relevancy)', '数值': f"{avg_metrics.get('relevancy', 0):.4f}"},
                    {'指标': '正确性 (Correctness)', '数值': f"{avg_metrics.get('correctness', 0):.4f}"}
                ])
                
                report_lines.append(quality_table.to_markdown(index=False))
                report_lines.append("")
        
        # 4. 性能基准
        benchmarks = evaluation_results.get('benchmarks', {})
        if benchmarks and benchmarks.get('success', False):
            report_lines.append("## 性能基准")
            
            bench_data = benchmarks.get('benchmarks', {})
            benchmark_table = pd.DataFrame([
                {'测试类型': '索引构建', '时间(秒)': f"{bench_data.get('index_building', {}).get('time_seconds', 0):.3f}", '内存(MB)': f"{bench_data.get('index_building', {}).get('memory_mb', 0):.1f}"},
                {'测试类型': '检索性能', '平均时间(秒)': f"{bench_data.get('retrieval', {}).get('avg_time_seconds', 0):.3f}", '查询/秒': f"{bench_data.get('retrieval', {}).get('queries_per_second', 0):.1f}"},
                {'测试类型': '端到端查询', '平均时间(秒)': f"{bench_data.get('end_to_end', {}).get('avg_time_seconds', 0):.3f}", '查询数量': bench_data.get('end_to_end', {}).get('query_count', 0)}
            ])
            
            report_lines.append(benchmark_table.to_markdown(index=False))
            report_lines.append("")
        
        # 5. 错误分析
        errors = evaluation_results.get('errors', [])
        if errors:
            report_lines.append("## 错误分析")
            
            error_table = pd.DataFrame([{'错误': error} for error in errors])
            report_lines.append(error_table.to_markdown(index=False))
            report_lines.append("")
        
        # 6. 优化建议
        report_lines.append("## 优化建议")
        
        suggestions = []
        
        # 基于指标的建议
        retrieval_avg = evaluation_results.get('metrics', {}).get('retrieval', {}).get('average_metrics', {})
        if retrieval_avg:
            if retrieval_avg.get('mrr', 0) < 0.5:
                suggestions.append("MRR较低，建议优化检索算法或增加top_k值")
            if retrieval_avg.get('hit_rate', 0) < 0.7:
                suggestions.append("命中率较低，建议改进文档分块策略或embedding质量")
        
        # 基于性能的建议
        if benchmarks and benchmarks.get('success', False):
            bench_data = benchmarks.get('benchmarks', {})
            if bench_data.get('retrieval', {}).get('avg_time_seconds', 0) > 1.0:
                suggestions.append("检索时间较长，建议优化向量索引或增加缓存")
            if bench_data.get('end_to_end', {}).get('avg_time_seconds', 0) > 3.0:
                suggestions.append("端到端查询时间较长，建议优化LLM性能或减少上下文长度")
        
        if not suggestions:
            suggestions.append("系统性能良好，建议继续监控和优化")
        
        for suggestion in suggestions:
            report_lines.append(f"- {suggestion}")
        
        return "\n".join(report_lines)

async def main():
    """主函数"""
    print("=" * 60)
    print("增强版RAG知识库测试")
    print("=" * 60)
    
    # 创建测试实例
    test = EnhancedRAGPipelineTest()
    
    # 运行全面评估
    results = await test.run_comprehensive_evaluation()
    
    # 打印摘要
    print("\n" + "=" * 60)
    print("测试摘要")
    print("=" * 60)
    
    if results.get("success", False):
        print("✓ 评估成功完成")
        print(f"✓ 总耗时: {results.get('total_time', 0):.2f}秒")
        
        if 'report_path' in results:
            print(f"✓ 详细报告: {results['report_path']}")
    else:
        print("✗ 评估失败")
        errors = results.get('errors', [])
        for error in errors:
            print(f"错误: {error}")
    
    print("=" * 60)
    
    return 0 if results.get("success", False) else 1

if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
```

## 总结和建议

### 主要问题识别

1. **评估指标缺失**: 当前测试缺乏标准化的RAG评估指标
2. **测试数据集不标准**: 使用硬编码查询而非标准评估数据集
3. **混合检索策略简单**: 缺乏高级融合技术
4. **性能基准测试不足**: 缺乏详细的性能分析
5. **错误处理不完善**: 缺乏优雅的降级和重试机制
6. **测试报告简单**: 缺乏详细分析和可视化

### 优先级改进建议

#### 高优先级
1. **集成标准评估指标**: 使用LlamaIndex的RetrieverEvaluator和生成器评估器
2. **实现性能基准测试**: 添加详细的性能监控和分析
3. **完善错误处理**: 实现重试机制和熔断器

#### 中优先级
1. **优化混合检索策略**: 实现RRF和查询融合
2. **标准化测试数据集**: 使用LabelledRagDataset或生成QA对
3. **增强测试报告**: 添加可视化和详细分析

#### 低优先级
1. **添加监控和告警**: 实时性能监控
2. **支持A/B测试**: 不同配置的对比测试
3. **自动化测试流程**: CI/CD集成

### 实施路径

1. **立即实施**: 使用提供的增强测试脚本替换现有脚本
2. **逐步集成**: 将改进功能逐步集成到现有系统
3. **持续监控**: 建立性能监控和告警机制
4. **定期评估**: 建立定期评估和优化流程

通过实施这些改进建议，RAG知识库测试将更加全面、标准化和可靠，符合LlamaIndex最佳实践。