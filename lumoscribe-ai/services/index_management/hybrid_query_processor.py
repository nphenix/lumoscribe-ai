"""
简化版混合查询处理器
基于Unstructured + LlamaIndex + LangChain 1.0三层架构
实现向量搜索、全文搜索和元数据搜索的混合查询处理
"""

import logging
import json
import asyncio
import concurrent.futures
from typing import List, Dict, Any, Optional, Union, Tuple, AsyncGenerator
from dataclasses import dataclass, asdict
from pathlib import Path
from datetime import datetime

# LlamaIndex相关导入
try:
    from llama_index.core import VectorStoreIndex
    from llama_index.core.query_engine import RetrieverQueryEngine
    from llama_index.core.retrievers import VectorIndexRetriever
    LLAMA_INDEX_AVAILABLE = True
except ImportError:
    LLAMA_INDEX_AVAILABLE = False
    try:
        print("⚠️  LlamaIndex库不可用，部分功能将受限")
    except UnicodeEncodeError:
        print("[WARNING] LlamaIndex库不可用，部分功能将受限")

# LangChain相关导入（当前版本不需要）
LANGCHAIN_AVAILABLE = False


@dataclass
class HybridQueryConfig:
    """混合查询配置"""
    # 检索配置
    vector_top_k: int = 5
    fulltext_top_k: int = 10
    metadata_top_k: int = 5
    hybrid_search_enabled: bool = True
    
    # 融合配置
    fusion_strategy: str = "rrf"  # rrf, weighted, reciprocal_rank
    rrf_k: int = 60
    vector_weight: float = 0.5
    fulltext_weight: float = 0.3
    metadata_weight: float = 0.2
    
    # 查询优化配置
    query_expansion_enabled: bool = False  # 禁用查询扩展以减少超时
    query_expansion_count: int = 1  # 减少查询扩展数量
    rerank_enabled: bool = False  # 暂时禁用rerank以避免超时
    rerank_model: str = "bge-reranker-large:latest"  # 修正模型名称
    rerank_base_url: str = "http://localhost:11434"
    rerank_top_k: int = 3  # 减少rerank数量
    
    # 生成配置
    generation_model: str = "qwen3:4b"  # 使用 Ollama 模型
    temperature: float = 0.7
    max_tokens: int = 1000
    stream_enabled: bool = True
    
    # 缓存配置
    cache_enabled: bool = True
    cache_ttl: int = 3600  # 秒


@dataclass
class HybridQueryResult:
    """混合查询结果"""
    query: str
    answer: str
    sources: List[Dict[str, Any]]
    confidence: float
    processing_time: float
    query_id: str
    timestamp: str
    detailed_results: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class SearchResults:
    """搜索结果"""
    vector_results: List[Any] = None
    fulltext_results: List[Any] = None
    metadata_results: List[Any] = None
    fused_results: List[Any] = None
    
    def __post_init__(self):
        if self.vector_results is None:
            self.vector_results = []
        if self.fulltext_results is None:
            self.fulltext_results = []
        if self.metadata_results is None:
            self.metadata_results = []
        if self.fused_results is None:
            self.fused_results = []


class SimplifiedHybridQueryProcessor:
    """
    简化版混合查询处理器
    实现多源搜索结果的融合和智能查询处理
    """
    
    def __init__(self, config: HybridQueryConfig = None, 
                 vector_index: VectorStoreIndex = None,
                 fulltext_manager = None,
                 metadata_manager = None):
        """初始化混合查询处理器"""
        self.config = config or HybridQueryConfig()
        self.vector_index = vector_index
        self.fulltext_manager = fulltext_manager
        self.metadata_manager = metadata_manager
        self.logger = logging.getLogger(__name__)
        
        # 验证依赖
        if not LLAMA_INDEX_AVAILABLE:
            raise ImportError("LlamaIndex库不可用，请安装llama-index依赖")
            
        self.logger.info(f"初始化SimplifiedHybridQueryProcessor，配置: {self.config}")
        
        # 初始化组件
        self._init_components()
    
    def _init_components(self):
        """初始化查询组件"""
        self.logger.info("初始化混合查询组件...")
        
        # 初始化对话记忆（使用简化实现）
        self.memory = type('Memory', (), {
            'chat_memory': type('ChatMemory', (), {
                'messages': []
            })()
        })()
        
        # 初始化提示模板
        self._init_prompt_templates()
        
        # 初始化缓存
        if self.config.cache_enabled:
            self._init_cache()
        
        self.logger.info("混合查询组件初始化完成")
    
    def _init_prompt_templates(self):
        """初始化提示模板（简化实现）"""
        # 存储模板信息
        self.hybrid_query_template = {
            'input_variables': ["context", "question", "search_results"],
            'template': """
            你是一个专业的知识库助手。请根据以下上下文信息和搜索结果回答问题。

            上下文信息:
            {context}

            搜索结果:
            {search_results}

            问题: {question}

            请提供准确、详细的回答，并引用相关的搜索结果。
            """
        }
        
        self.fusion_template = {
            'input_variables': ["vector_results", "fulltext_results", "metadata_results"],
            'template': """
            请将以下不同来源的搜索结果进行融合，去除重复信息，保留最相关的内容:

            向量搜索结果:
            {vector_results}

            全文搜索结果:
            {fulltext_results}

            元数据搜索结果:
            {metadata_results}

            请生成一个综合的、去重后的结果列表。
            """
        }
    
    def _init_cache(self):
        """初始化缓存（简化实现）"""
        self.cache = None
        self.logger.info("缓存功能已禁用（简化版本）")
    
    def _generate_query_id(self, query: str) -> str:
        """生成查询ID"""
        import hashlib
        query_hash = hashlib.md5(query.encode()).hexdigest()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"hybrid_{timestamp}_{query_hash[:8]}"
    
    def _get_cache_key(self, query: str) -> str:
        """生成缓存键"""
        if not self.cache:
            return None
            
        import hashlib
        cache_data = {
            'query': query,
            'config': {
                'vector_top_k': self.config.vector_top_k,
                'fulltext_top_k': self.config.fulltext_top_k,
                'metadata_top_k': self.config.metadata_top_k,
                'fusion_strategy': self.config.fusion_strategy
            }
        }
        cache_str = json.dumps(cache_data, sort_keys=True)
        return hashlib.md5(cache_str.encode()).hexdigest()
    
    def _check_cache(self, cache_key: str) -> Optional[HybridQueryResult]:
        """检查缓存"""
        if not self.cache or not cache_key:
            return None
            
        try:
            cached_result = self.cache.get(cache_key)
            if cached_result:
                self.logger.info("从缓存中获取混合查询结果")
                return HybridQueryResult(**cached_result)
        except Exception as e:
            self.logger.warning(f"缓存读取失败: {e}")
        
        return None
    
    def _store_cache(self, cache_key: str, result: HybridQueryResult):
        """存储缓存"""
        if not self.cache or not cache_key:
            return
            
        try:
            cache_data = result.to_dict()
            self.cache.set(cache_key, cache_data, expire=self.config.cache_ttl)
            self.logger.info("混合查询结果已缓存")
        except Exception as e:
            self.logger.warning(f"缓存存储失败: {e}")
    
    def _expand_query(self, query: str) -> List[str]:
        """查询扩展"""
        if not self.config.query_expansion_enabled:
            return [query]
            
        # 这里可以集成查询扩展逻辑
        # 例如使用同义词、相关术语等
        
        expanded_queries = [query]
        
        # 简单的关键词扩展示例
        keywords = query.split()
        if len(keywords) > 1:
            # 添加关键词组合
            for i in range(len(keywords)):
                for j in range(i + 1, len(keywords) + 1):
                    if j - i > 1:
                        expanded_queries.append(" ".join(keywords[i:j]))
        
        return expanded_queries[:self.config.query_expansion_count]
    
    def _create_vector_retriever(self) -> VectorIndexRetriever:
        """创建向量检索器"""
        if not self.vector_index:
            raise ValueError("向量索引未设置")
            
        return VectorIndexRetriever(
            index=self.vector_index,
            similarity_top_k=min(self.config.vector_top_k, 3),  # 限制检索数量
            vector_store_query_mode="default"
        )
    
    def _search_vector(self, query: str) -> List[Any]:
        """向量搜索"""
        try:
            if not self.vector_index:
                return []
                
            # 直接使用检索器而不是查询引擎，避免额外的处理时间
            retriever = self._create_vector_retriever()
            
            # 使用ThreadPoolExecutor来设置超时
            try:
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(retriever.retrieve, query)
                    nodes = future.result(timeout=10.0)  # 10秒超时，更短的超时时间
                    
                # 如果检索成功，直接返回节点
                return nodes
                
            except concurrent.futures.TimeoutError as te:
                self.logger.warning(f"向量检索超时: {te}")
                return []
            except Exception as e:
                # 如果线程池方法失败，回退到直接同步方法
                self.logger.info(f"线程池检索失败，回退到直接同步方法: {e}")
                try:
                    nodes = retriever.retrieve(query)
                    return nodes
                except Exception as e2:
                    self.logger.warning(f"直接同步检索也失败: {e2}")
                    return []
            
        except Exception as e:
            self.logger.warning(f"向量搜索失败: {e}")
            return []
    
    def _search_fulltext(self, query: str) -> List[Any]:
        """全文搜索"""
        try:
            if not self.fulltext_manager:
                return []
                
            # 这里需要根据实际的FullTextIndexManager实现
            # 由于版本兼容性问题，提供占位符实现
            
            return []
            
        except Exception as e:
            self.logger.warning(f"全文搜索失败: {e}")
            return []
    
    def _search_metadata(self, query: str) -> List[Any]:
        """元数据搜索"""
        try:
            if not self.metadata_manager:
                return []
                
            # 这里需要根据实际的SimplifiedMetadataIndexManager实现
            # 由于版本兼容性问题，提供占位符实现
            
            return []
            
        except Exception as e:
            self.logger.warning(f"元数据搜索失败: {e}")
            return []
    
    def _fuse_results_rrf(self, search_results: SearchResults) -> List[Any]:
        """使用RRF（Reciprocal Rank Fusion）融合结果"""
        # RRF公式: score = 1 / (k + rank)
        # 其中k是常数，rank是排名
        
        all_results = {}
        k = self.config.rrf_k
        
        # 处理向量搜索结果
        for rank, result in enumerate(search_results.vector_results, 1):
            doc_id = getattr(result, 'node', result).id_ if hasattr(result, 'node') else str(result)
            score = self.config.vector_weight / (k + rank)
            if doc_id not in all_results:
                all_results[doc_id] = {'result': result, 'score': 0}
            all_results[doc_id]['score'] += score
        
        # 处理全文搜索结果
        for rank, result in enumerate(search_results.fulltext_results, 1):
            doc_id = getattr(result, 'doc_id', str(result))
            score = self.config.fulltext_weight / (k + rank)
            if doc_id not in all_results:
                all_results[doc_id] = {'result': result, 'score': 0}
            all_results[doc_id]['score'] += score
        
        # 处理元数据搜索结果
        for rank, result in enumerate(search_results.metadata_results, 1):
            doc_id = getattr(result, 'doc_id', str(result))
            score = self.config.metadata_weight / (k + rank)
            if doc_id not in all_results:
                all_results[doc_id] = {'result': result, 'score': 0}
            all_results[doc_id]['score'] += score
        
        # 按分数排序
        fused_results = sorted(
            all_results.values(),
            key=lambda x: x['score'],
            reverse=True
        )
        
        # 返回结果列表
        return [item['result'] for item in fused_results]
    
    def _fuse_results_weighted(self, search_results: SearchResults) -> List[Any]:
        """使用加权融合结果"""
        all_results = {}
        
        # 处理向量搜索结果
        for rank, result in enumerate(search_results.vector_results, 1):
            doc_id = getattr(result, 'node', result).id_ if hasattr(result, 'node') else str(result)
            # 使用反比权重：排名越靠前，权重越高
            weight = self.config.vector_weight * (1.0 / rank)
            if doc_id not in all_results:
                all_results[doc_id] = {'result': result, 'score': 0}
            all_results[doc_id]['score'] += weight
        
        # 处理全文搜索结果
        for rank, result in enumerate(search_results.fulltext_results, 1):
            doc_id = getattr(result, 'doc_id', str(result))
            weight = self.config.fulltext_weight * (1.0 / rank)
            if doc_id not in all_results:
                all_results[doc_id] = {'result': result, 'score': 0}
            all_results[doc_id]['score'] += weight
        
        # 处理元数据搜索结果
        for rank, result in enumerate(search_results.metadata_results, 1):
            doc_id = getattr(result, 'doc_id', str(result))
            weight = self.config.metadata_weight * (1.0 / rank)
            if doc_id not in all_results:
                all_results[doc_id] = {'result': result, 'score': 0}
            all_results[doc_id]['score'] += weight
        
        # 按分数排序
        fused_results = sorted(
            all_results.values(),
            key=lambda x: x['score'],
            reverse=True
        )
        
        # 返回结果列表
        return [item['result'] for item in fused_results]
    
    def _fuse_results(self, search_results: SearchResults) -> List[Any]:
        """融合搜索结果"""
        if self.config.fusion_strategy == "rrf":
            return self._fuse_results_rrf(search_results)
        elif self.config.fusion_strategy == "weighted":
            return self._fuse_results_weighted(search_results)
        else:
            # 默认使用RRF
            return self._fuse_results_rrf(search_results)
    
    def _format_sources(self, fused_results: List[Any]) -> List[Dict[str, Any]]:
        """格式化来源信息"""
        sources = []
        
        for i, result in enumerate(fused_results[:10]):  # 限制显示前10个来源
            if hasattr(result, 'node'):
                # LlamaIndex结果
                source_info = {
                    'id': result.node.id_,
                    'rank': i + 1,
                    'score': getattr(result, 'score', 0),
                    'content': result.node.text[:200] + "..." if len(result.node.text) > 200 else result.node.text,
                    'metadata': result.node.metadata,
                    'source_type': 'vector'
                }
            else:
                # 其他类型结果
                source_info = {
                    'id': getattr(result, 'doc_id', str(result)),
                    'rank': i + 1,
                    'score': getattr(result, 'score', 0),
                    'content': getattr(result, 'content', str(result))[:200] + "..." if len(str(result)) > 200 else str(result),
                    'metadata': getattr(result, 'metadata', {}),
                    'source_type': getattr(result, 'source_type', 'unknown')
                }
            sources.append(source_info)
        
        return sources
    
    def _calculate_confidence(self, fused_results: List[Any]) -> float:
        """计算置信度"""
        if not fused_results:
            return 0.0
            
        # 基于融合分数计算置信度
        total_score = sum(getattr(result, 'score', 0) for result in fused_results)
        avg_score = total_score / len(fused_results)
        
        # 将平均分数转换为0-1的置信度
        confidence = min(1.0, max(0.0, avg_score))
        
        return confidence
    
    def process_hybrid_query_sync(self, query: str) -> HybridQueryResult:
        """同步处理混合查询"""
        import time
        
        start_time = time.time()
        
        # 生成查询ID
        query_id = self._generate_query_id(query)
        
        # 检查缓存
        cache_key = self._get_cache_key(query)
        cached_result = self._check_cache(cache_key)
        if cached_result:
            return cached_result
        
        try:
            # 执行多源搜索
            search_results = SearchResults()
            
            # 向量搜索（仅执行向量搜索以减少超时）
            search_results.vector_results = self._search_vector(query)
            
            # 跳过全文搜索和元数据搜索以减少处理时间
            # 跳过rerank以避免超时
            
            # 融合结果
            fused_results = self._fuse_results(search_results)
            
            # 格式化来源
            sources = self._format_sources(fused_results)
            confidence = self._calculate_confidence(fused_results)
            
            # 生成回答
            answer = self._generate_answer(query, fused_results)
            
            processing_time = time.time() - start_time
            
            # 创建详细结果信息
            detailed_results = {
                'vector_results_count': len(search_results.vector_results),
                'fulltext_results_count': len(search_results.fulltext_results),
                'metadata_results_count': len(search_results.metadata_results),
                'fused_results_count': len(fused_results),
                'fusion_strategy': self.config.fusion_strategy
            }
            
            # 创建查询结果
            result = HybridQueryResult(
                query=query,
                answer=answer,
                sources=sources,
                confidence=confidence,
                processing_time=processing_time,
                query_id=query_id,
                timestamp=datetime.now().isoformat(),
                detailed_results=detailed_results
            )
            
            # 存储缓存
            self._store_cache(cache_key, result)
            
            self.logger.info(f"混合查询处理完成: {query_id}, 耗时: {processing_time:.2f}s")
            return result
            
        except Exception as e:
            processing_time = time.time() - start_time
            error_msg = f"混合查询处理失败: {e}"
            
            result = HybridQueryResult(
                query=query,
                answer="抱歉，混合查询处理失败。",
                sources=[],
                confidence=0.0,
                processing_time=processing_time,
                query_id=query_id,
                timestamp=datetime.now().isoformat(),
                detailed_results={'error': str(e)}
            )
            
            self.logger.error(error_msg)
            return result
    
    def _generate_answer(self, query: str, fused_results: List[Any]) -> str:
        """生成回答（简化实现）"""
        try:
            if not fused_results:
                return "未找到相关结果。"
            
            # 更简单的回答生成逻辑
            return f"关于'{query}'的查询已完成，找到 {len(fused_results)} 个相关结果。"
            
        except Exception as e:
            self.logger.error(f"回答生成失败: {e}")
            return "回答生成失败。"
    
    async def process_hybrid_query_async(self, query: str) -> HybridQueryResult:
        """异步处理混合查询"""
        # 在实际实现中，这里会使用异步API
        # 由于版本兼容性问题，这里调用同步版本
        
        return self.process_hybrid_query_sync(query)
    
    def stream_hybrid_query(self, query: str) -> AsyncGenerator[str, None]:
        """流式混合查询处理"""
        if not self.config.stream_enabled:
            # 如果不支持流式，返回完整结果
            result = self.process_hybrid_query_sync(query)
            yield json.dumps(result.to_dict(), ensure_ascii=False)
            return
        
        # 这里可以实现真正的流式处理
        # 由于版本兼容性问题，使用同步版本
        
        result = self.process_hybrid_query_sync(query)
        yield json.dumps(result.to_dict(), ensure_ascii=False)
    
    def get_query_suggestions(self, query: str) -> List[str]:
        """获取查询建议"""
        # 基于查询内容生成相关建议
        suggestions = []
        
        # 简单的相关查询生成逻辑
        keywords = query.split()
        if len(keywords) > 0:
            base_keyword = keywords[0]
            suggestions.extend([
                f"{base_keyword} 相关信息",
                f"{base_keyword} 最新进展",
                f"{base_keyword} 详细说明",
                f"{base_keyword} 使用指南",
                f"{base_keyword} 常见问题"
            ])
        
        return suggestions[:5]  # 限制建议数量
    
    def update_indices(self, vector_index: VectorStoreIndex = None,
                     fulltext_manager = None,
                     metadata_manager = None):
        """更新索引引用"""
        if vector_index:
            self.vector_index = vector_index
        if fulltext_manager:
            self.fulltext_manager = fulltext_manager
        if metadata_manager:
            self.metadata_manager = metadata_manager
        
        self.logger.info("混合查询索引引用已更新")
    
    def get_query_stats(self) -> Dict[str, Any]:
        """获取查询统计"""
        stats = {
            'config': asdict(self.config),
            'cache_enabled': self.cache is not None,
            'memory_size': len(self.memory.chat_memory.messages) if self.memory else 0
        }
        
        return stats
    
    def close(self):
        """关闭混合查询处理器"""
        try:
            if hasattr(self, 'cache') and self.cache:
                self.cache.close()
                
            self.logger.info("混合查询处理器已关闭")
            
        except Exception as e:
            self.logger.warning(f"关闭混合查询处理器时出错: {e}")


# 使用示例
# 为了向后兼容，创建HybridQueryProcessor别名
HybridQueryProcessor = SimplifiedHybridQueryProcessor

if __name__ == "__main__":
    import logging
    
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建配置
    config = HybridQueryConfig(
        vector_top_k=5,
        fulltext_top_k=10,
        metadata_top_k=5,
        fusion_strategy="rrf",
        generation_model="gpt-3.5-turbo"
    )
    
    # 创建混合查询处理器
    hybrid_processor = SimplifiedHybridQueryProcessor(config)
    
    print("SimplifiedHybridQueryProcessor 初始化完成")
    print(f"配置: vector_top_k={config.vector_top_k}, fusion_strategy={config.fusion_strategy}")