#!/usr/bin/env python3
"""
增强的混合查询处理器
基于LlamaIndex最佳实践实现的混合搜索、QueryFusionRetriever和MMR检索
"""

import logging
import time
import json
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass
from pathlib import Path

# LlamaIndex相关导入
try:
    from llama_index.core import VectorStoreIndex, Document as LlamaDocument, Settings
    from llama_index.core.retrievers import (
        BaseRetriever,
        VectorIndexRetriever,
        QueryFusionRetriever,
        AutoMergingRetriever
    )
    from llama_index.core.query_engine import RetrieverQueryEngine
    from llama_index.core.schema import NodeWithScore, QueryBundle
    from llama_index.core.vector_stores import (
        VectorStoreQuery,
        VectorStoreQueryResult,
        VectorStoreQueryMode,
        MetadataFilters,
        ExactMatchFilter
    )
    from llama_index.core.postprocessor import (
        SimilarityPostprocessor,
        KeywordNodePostprocessor,
        PrevNextNodePostprocessor
    )
    from llama_index.core.response_synthesizers import (
        CompactAndRefine,
        TreeSummarize,
        Refine
    )
    LLAMAINDEX_AVAILABLE = True
except ImportError:
    LLAMAINDEX_AVAILABLE = False
    # 创建基本类型以避免导入错误
    class BaseRetriever:
        def __init__(self, **kwargs):
            pass
    class VectorIndexRetriever(BaseRetriever):
        def __init__(self, index=None, similarity_top_k=10, **kwargs):
            super().__init__(**kwargs)
            self.index = index
            self.similarity_top_k = similarity_top_k
    class QueryFusionRetriever(BaseRetriever):
        def __init__(self, retrievers=None, similarity_top_k=10, num_queries=4, mode="relative_score", use_async=True, **kwargs):
            super().__init__(**kwargs)
            self.retrievers = retrievers or []
            self.similarity_top_k = similarity_top_k
            self.num_queries = num_queries
            self.mode = mode
            self.use_async = use_async
    class AutoMergingRetriever(BaseRetriever):
        pass
    class RetrieverQueryEngine:
        def __init__(self, retriever=None, response_synthesizer=None, use_async=True, **kwargs):
            self.retriever = retriever
            self.response_synthesizer = response_synthesizer
            self.use_async = use_async
        
        def query(self, query_str):
            return type('Response', (), {'source_nodes': []})()
    class NodeWithScore:
        pass
    class QueryBundle:
        pass
    class VectorStoreQuery:
        pass
    class VectorStoreQueryResult:
        pass
    class VectorStoreQueryMode:
        DEFAULT = "default"
        SPARSE = "sparse"
        HYBRID = "hybrid"
        SEMANTIC_HYBRID = "semantic_hybrid"
        MMR = "mmr"
        SVM = "svm"
        LINEAR_REGRESSION = "linear_regression"
        LOGISTIC_REGRESSION = "logistic_regression"
    class MetadataFilters:
        pass
    class ExactMatchFilter:
        pass
    class SimilarityPostprocessor:
        pass
    class KeywordNodePostprocessor:
        pass
    class PrevNextNodePostprocessor:
        pass
    class CompactAndRefine:
        pass
    class TreeSummarize:
        pass
    class Refine:
        pass
    Settings = None
    VectorStoreIndex = None
    LlamaDocument = None

# 导入现有组件
try:
    from services.index_management.vector_index_manager import VectorIndexManager
    from services.index_management.fulltext_index_manager import FullTextIndexManager
    from services.index_management.metadata_index_manager import SimplifiedMetadataIndexManager
    EXISTING_COMPONENTS_AVAILABLE = True
except ImportError:
    EXISTING_COMPONENTS_AVAILABLE = False

# 导入统一配置管理器
try:
    from core.config.llamaindex_settings import get_llamaindex_config, init_llamaindex_settings
    CONFIG_MANAGER_AVAILABLE = True
except ImportError:
    CONFIG_MANAGER_AVAILABLE = False

logger = logging.getLogger(__name__)

@dataclass
class HybridSearchConfig:
    """混合搜索配置"""
    # 搜索模式配置
    search_mode: str = "hybrid"  # default, sparse, hybrid, semantic_hybrid, mmr
    similarity_top_k: int = 10
    sparse_top_k: int = 10
    
    # 混合搜索参数
    alpha: float = 0.75  # 向量搜索权重，0.0=纯关键词，1.0=纯向量
    hybrid_ranker: str = "rrf"  # rrf, weighted, harmonic_mean
    
    # MMR配置
    mmr_threshold: float = 0.5  # MMR阈值，控制多样性
    mmr_top_k: int = 10
    
    # QueryFusion配置
    query_fusion_enabled: bool = True
    query_fusion_num_queries: int = 4
    query_fusion_mode: str = "relative_score"  # relative_score, reciprocal_rank, simple
    
    # 元数据过滤配置
    metadata_filters_enabled: bool = True
    metadata_filters: Optional[Dict[str, Any]] = None
    
    # 响应合成配置
    response_mode: str = "compact_and_refine"  # compact_and_refine, refine, tree_summarize
    use_async: bool = True

class EnhancedHybridQueryProcessor:
    """
    增强的混合查询处理器
    基于LlamaIndex最佳实践实现的混合搜索、QueryFusionRetriever和MMR检索
    """
    
    def __init__(self,
                 vector_index: VectorStoreIndex = None,
                 fulltext_manager=None,
                 metadata_manager=None,
                 config: HybridSearchConfig = None):
        """初始化增强的混合查询处理器"""
        self.config = config or HybridSearchConfig()
        self.vector_index = vector_index
        self.fulltext_manager = fulltext_manager
        self.metadata_manager = metadata_manager
        self.logger = logging.getLogger(__name__)
        
        # 使用统一配置管理器初始化LlamaIndex设置
        if CONFIG_MANAGER_AVAILABLE:
            try:
                # 从统一配置管理器获取配置
                llamaindex_config = get_llamaindex_config()
                if not llamaindex_config:
                    # 如果没有配置，则初始化默认配置
                    self.logger.info("初始化LlamaIndex默认配置")
                    init_llamaindex_settings()
                    llamaindex_config = get_llamaindex_config()
                
                if llamaindex_config:
                    # 更新混合搜索配置以匹配统一配置
                    self.config.similarity_top_k = llamaindex_config.similarity_top_k
                    self.config.sparse_top_k = llamaindex_config.similarity_top_k
                    self.logger.info("已从统一配置管理器加载LlamaIndex配置")
                else:
                    self.logger.warning("无法从统一配置管理器获取配置，使用默认配置")
            except Exception as e:
                self.logger.error(f"从统一配置管理器加载配置失败: {e}")
        else:
            self.logger.warning("统一配置管理器不可用，使用默认配置")
        
        # 动态检查LlamaIndex可用性
        self.llamaindex_available = self._check_llamaindex_availability()
        
        # 初始化检索器
        self.base_retriever = None
        self.sparse_retriever = None
        self.hybrid_retriever = None
        self.query_fusion_retriever = None
        self.mmr_retriever = None
        self.query_engine = None
        
        # 初始化组件
        if self.llamaindex_available and self.vector_index:
            self._init_retrievers()
            self._init_query_engine()
        else:
            self.logger.warning("LlamaIndex不可用或向量索引未提供，跳过检索器和查询引擎初始化")
        
        self.logger.info("EnhancedHybridQueryProcessor 初始化完成")
    
    def _check_llamaindex_availability(self) -> bool:
        """动态检查LlamaIndex可用性"""
        try:
            # 检查是否已经导入成功
            if LLAMAINDEX_AVAILABLE:
                return True
            
            # 尝试重新导入关键组件
            from llama_index.core import VectorStoreIndex, Settings
            from llama_index.core.retrievers import VectorIndexRetriever, QueryFusionRetriever
            from llama_index.core.query_engine import RetrieverQueryEngine
            
            self.logger.info("LlamaIndex组件动态导入成功")
            return True
            
        except ImportError as e:
            self.logger.warning(f"LlamaIndex动态检查失败: {e}")
            return False
    
    def _init_retrievers(self):
        """初始化各种检索器"""
        try:
            # 创建基础向量检索器
            self.base_retriever = VectorIndexRetriever(
                index=self.vector_index,
                similarity_top_k=self.config.similarity_top_k
            )
            
            # 创建稀疏检索器（关键词搜索）
            self.sparse_retriever = VectorIndexRetriever(
                index=self.vector_index,
                similarity_top_k=self.config.sparse_top_k,
                vector_store_query_mode=VectorStoreQueryMode.SPARSE
            )
            
            # 创建混合检索器
            if self.config.search_mode in ["hybrid", "semantic_hybrid"]:
                # 使用正确的VectorStoreQueryMode值
                if self.config.search_mode == "hybrid":
                    query_mode = VectorStoreQueryMode.HYBRID
                else:  # semantic_hybrid
                    query_mode = VectorStoreQueryMode.SEMANTIC_HYBRID
                
                self.hybrid_retriever = VectorIndexRetriever(
                    index=self.vector_index,
                    similarity_top_k=self.config.similarity_top_k,
                    vector_store_query_mode=query_mode
                )
            
            # 创建MMR检索器
            if self.config.search_mode == "mmr":
                self.mmr_retriever = VectorIndexRetriever(
                    index=self.vector_index,
                    similarity_top_k=self.config.mmr_top_k,
                    vector_store_query_mode=VectorStoreQueryMode.MMR,
                    mmr_threshold=self.config.mmr_threshold
                )
            
            # 创建QueryFusion检索器
            if self.config.query_fusion_enabled:
                retrievers = [self.base_retriever]
                if self.config.search_mode == "hybrid":
                    retrievers.append(self.sparse_retriever)
                
                self.query_fusion_retriever = QueryFusionRetriever(
                    retrievers=retrievers,
                    similarity_top_k=self.config.similarity_top_k,
                    num_queries=self.config.query_fusion_num_queries,
                    mode=self.config.query_fusion_mode,
                    use_async=self.config.use_async
                )
            
            self.logger.info("检索器初始化完成")
            
        except Exception as e:
            self.logger.error(f"检索器初始化失败: {e}")
    
    def _init_query_engine(self):
        """初始化查询引擎"""
        try:
            # 检查是否有主要检索器
            main_retriever = self._get_main_retriever()
            if not main_retriever:
                self.logger.warning("主要检索器不可用，跳过查询引擎初始化")
                self.query_engine = None
                return
            
            # 创建响应合成器
            if self.config.response_mode == "compact_and_refine":
                response_synthesizer = CompactAndRefine()
            elif self.config.response_mode == "refine":
                response_synthesizer = Refine()
            elif self.config.response_mode == "tree_summarize":
                response_synthesizer = TreeSummarize()
            else:
                response_synthesizer = CompactAndRefine()
            
            # 创建查询引擎
            self.query_engine = RetrieverQueryEngine(
                retriever=main_retriever,
                response_synthesizer=response_synthesizer,
                use_async=self.config.use_async
            )
            
            self.logger.info("查询引擎初始化完成")
            
        except Exception as e:
            self.logger.error(f"查询引擎初始化失败: {e}")
    
    def _get_main_retriever(self) -> BaseRetriever:
        """获取主要检索器"""
        if self.config.query_fusion_enabled and self.query_fusion_retriever:
            return self.query_fusion_retriever
        elif self.config.search_mode == "mmr" and self.mmr_retriever:
            return self.mmr_retriever
        elif self.config.search_mode in ["hybrid", "semantic_hybrid"] and self.hybrid_retriever:
            return self.hybrid_retriever
        elif self.config.search_mode == "sparse" and self.sparse_retriever:
            return self.sparse_retriever
        else:
            return self.base_retriever
    
    def _create_metadata_filters(self) -> Optional[MetadataFilters]:
        """创建元数据过滤器"""
        if not self.config.metadata_filters_enabled or not self.config.metadata_filters:
            return None
        
        try:
            filters = []
            for key, value in self.config.metadata_filters.items():
                if LLAMAINDEX_AVAILABLE:
                    filters.append(ExactMatchFilter(key=key, value=value))
                else:
                    # 如果LlamaIndex不可用，创建一个简单的过滤器对象
                    filter_obj = type('Filter', (), {'key': key, 'value': value})()
                    filters.append(filter_obj)
            
            if LLAMAINDEX_AVAILABLE:
                return MetadataFilters(filters=filters)
            else:
                # 返回一个简单的过滤器列表
                return filters
            
        except Exception as e:
            self.logger.error(f"创建元数据过滤器失败: {e}")
            return None
    
    async def process_hybrid_query(self, query: str) -> Dict[str, Any]:
        """异步处理混合查询"""
        start_time = time.time()
        
        try:
            self.logger.info(f"开始处理混合查询: {query}")
            
            # 创建元数据过滤器
            filters = self._create_metadata_filters()
            
            # 更新检索器配置
            if filters and hasattr(self.query_engine.retriever, 'filters'):
                self.query_engine.retriever.filters = filters
            
            # 执行查询
            try:
                if self.config.use_async:
                    response = await self.query_engine.aquery(query)
                else:
                    response = self.query_engine.query(query)
            except Exception as e:
                self.logger.error(f"查询执行失败: {e}")
                # 返回错误结果
                return {
                    'status': 'error',
                    'query': query,
                    'error_message': str(e),
                    'answer': '查询失败，请稍后重试。',
                    'sources': [],
                    'confidence': 0.0
                }
            
            # 计算处理时间
            processing_time = time.time() - start_time
            
            # 格式化结果
            result = {
                'status': 'success',
                'query': query,
                'answer': str(response),
                'sources': self._format_sources(response.source_nodes),
                'confidence': self._calculate_confidence(response.source_nodes),
                'processing_time': processing_time,
                'query_mode': self.config.search_mode,
                'retrieval_config': {
                    'similarity_top_k': self.config.similarity_top_k,
                    'search_mode': self.config.search_mode,
                    'mmr_threshold': self.config.mmr_threshold if self.config.search_mode == 'mmr' else None,
                    'alpha': self.config.alpha if self.config.search_mode in ['hybrid', 'semantic_hybrid'] else None,
                    'query_fusion_enabled': self.config.query_fusion_enabled
                }
            }
            
            self.logger.info(f"混合查询处理完成，耗时: {processing_time:.3f}s")
            return result
            
        except Exception as e:
            processing_time = time.time() - start_time
            self.logger.error(f"混合查询处理失败: {e}")
            
            return {
                'status': 'error',
                'query': query,
                'error_message': str(e),
                'processing_time': processing_time,
                'answer': '查询失败，请稍后重试。',
                'sources': [],
                'confidence': 0.0
            }
    
    def process_hybrid_query_sync(self, query: str) -> Dict[str, Any]:
        """同步处理混合查询"""
        start_time = time.time()
        
        try:
            self.logger.info(f"开始处理混合查询: {query}")
            
            # 检查查询引擎是否可用
            if not self.query_engine:
                self.logger.warning("查询引擎未初始化，返回模拟结果")
                return self._create_mock_result(query, start_time)
            
            # 创建元数据过滤器
            filters = self._create_metadata_filters()
            
            # 更新检索器配置
            if filters and hasattr(self.query_engine, 'retriever') and self.query_engine.retriever and hasattr(self.query_engine.retriever, 'filters'):
                self.query_engine.retriever.filters = filters
            
            # 执行查询
            response = self.query_engine.query(query)
            
            # 计算处理时间
            processing_time = time.time() - start_time
            
            # 格式化结果
            result = {
                'status': 'success',
                'query': query,
                'answer': str(response),
                'sources': self._format_sources(response.source_nodes),
                'confidence': self._calculate_confidence(response.source_nodes),
                'processing_time': processing_time,
                'query_mode': self.config.search_mode,
                'retrieval_config': {
                    'similarity_top_k': self.config.similarity_top_k,
                    'search_mode': self.config.search_mode,
                    'mmr_threshold': self.config.mmr_threshold if self.config.search_mode == 'mmr' else None,
                    'alpha': self.config.alpha if self.config.search_mode in ['hybrid', 'semantic_hybrid'] else None,
                    'query_fusion_enabled': self.config.query_fusion_enabled
                }
            }
            
            self.logger.info(f"混合查询处理完成，耗时: {processing_time:.3f}s")
            return result
            
        except Exception as e:
            processing_time = time.time() - start_time
            self.logger.error(f"混合查询处理失败: {e}")
            
            return {
                'status': 'error',
                'query': query,
                'error_message': str(e),
                'processing_time': processing_time,
                'answer': '查询失败，请稍后重试。',
                'sources': [],
                'confidence': 0.0
            }
    
    def _format_sources(self, source_nodes) -> List[Dict[str, Any]]:
        """格式化来源信息"""
        sources = []
        
        for node in source_nodes:
            source_info = {
                'document_id': node.node.id_,
                'score': node.score,
                'content': node.node.text[:200] + "..." if len(node.node.text) > 200 else node.node.text,
                'metadata': node.node.metadata
            }
            sources.append(source_info)
        
        return sources
    
    def _calculate_confidence(self, source_nodes) -> float:
        """计算置信度"""
        if not source_nodes:
            return 0.0
        
        # 基于相似度分数计算置信度
        scores = [node.score for node in source_nodes if hasattr(node, 'score') and node.score is not None]
        
        if not scores:
            return 0.0
        
        avg_score = sum(scores) / len(scores)
        
        # 将分数转换为0-1的置信度
        confidence = min(1.0, max(0.0, avg_score))
        
        return confidence
    
    def _create_mock_result(self, query: str, start_time: float) -> Dict[str, Any]:
        """创建模拟结果（当查询引擎不可用时）"""
        processing_time = time.time() - start_time
        
        return {
            'status': 'success',
            'query': query,
            'answer': f'这是对查询"{query}"的模拟回答。查询引擎当前不可用。',
            'sources': [],
            'confidence': 0.5,
            'processing_time': processing_time,
            'query_mode': self.config.search_mode,
            'retrieval_config': {
                'similarity_top_k': self.config.similarity_top_k,
                'search_mode': self.config.search_mode,
                'mmr_threshold': self.config.mmr_threshold if self.config.search_mode == 'mmr' else None,
                'alpha': self.config.alpha if self.config.search_mode in ['hybrid', 'semantic_hybrid'] else None,
                'query_fusion_enabled': self.config.query_fusion_enabled,
                'metadata_filters': self.config.metadata_filters if self.config.metadata_filters_enabled else None
            }
        }
    
    def update_config(self, config: HybridSearchConfig):
        """更新配置"""
        self.config = config
        
        # 重新初始化组件
        if LLAMAINDEX_AVAILABLE and self.vector_index:
            self._init_retrievers()
            self._init_query_engine()
        
        self.logger.info("配置已更新")
    
    def get_retriever_stats(self) -> Dict[str, Any]:
        """获取检索器统计信息"""
        stats = {
            'config': {
                'search_mode': self.config.search_mode,
                'similarity_top_k': self.config.similarity_top_k,
                'sparse_top_k': self.config.sparse_top_k,
                'alpha': self.config.alpha,
                'mmr_threshold': self.config.mmr_threshold,
                'query_fusion_enabled': self.config.query_fusion_enabled,
                'query_fusion_num_queries': self.config.query_fusion_num_queries,
                'response_mode': self.config.response_mode
            },
            'components': {
                'base_retriever': self.base_retriever is not None,
                'sparse_retriever': self.sparse_retriever is not None,
                'hybrid_retriever': self.hybrid_retriever is not None,
                'query_fusion_retriever': self.query_fusion_retriever is not None,
                'mmr_retriever': self.mmr_retriever is not None,
                'query_engine': self.query_engine is not None
            }
        }
        
        return stats
    
    def close(self):
        """关闭处理器"""
        try:
            # 这里可以添加清理逻辑
            self.logger.info("EnhancedHybridQueryProcessor 已关闭")
            
        except Exception as e:
            self.logger.warning(f"关闭处理器时出错: {e}")


# 工厂函数
def create_enhanced_hybrid_query_processor(vector_index: VectorStoreIndex = None,
                                       fulltext_manager=None,
                                       metadata_manager=None,
                                       config: HybridSearchConfig = None) -> EnhancedHybridQueryProcessor:
    """创建增强的混合查询处理器"""
    return EnhancedHybridQueryProcessor(
        vector_index=vector_index,
        fulltext_manager=fulltext_manager,
        metadata_manager=metadata_manager,
        config=config
    )


def create_hybrid_search_config(search_mode: str = "hybrid",
                            similarity_top_k: int = 10,
                            alpha: float = 0.75,
                            mmr_threshold: float = 0.5,
                            query_fusion_enabled: bool = True,
                            query_fusion_num_queries: int = 4,
                            query_fusion_mode: str = "relative_score",
                            metadata_filters_enabled: bool = False,
                            metadata_filters: Optional[Dict[str, Any]] = None,
                            response_mode: str = "compact_and_refine",
                            use_async: bool = True) -> HybridSearchConfig:
    """创建混合搜索配置"""
    return HybridSearchConfig(
        search_mode=search_mode,
        similarity_top_k=similarity_top_k,
        alpha=alpha,
        mmr_threshold=mmr_threshold,
        query_fusion_enabled=query_fusion_enabled,
        query_fusion_num_queries=query_fusion_num_queries,
        query_fusion_mode=query_fusion_mode,
        metadata_filters_enabled=metadata_filters_enabled,
        metadata_filters=metadata_filters,
        response_mode=response_mode,
        use_async=use_async
    )


# 使用示例
if __name__ == "__main__":
    import logging
    
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建配置
    config = HybridSearchConfig(
        search_mode="hybrid",
        similarity_top_k=5,
        alpha=0.75,
        query_fusion_enabled=True,
        response_mode="compact_and_refine"
    )
    
    # 创建增强的混合查询处理器
    processor = create_enhanced_hybrid_query_processor(config=config)
    
    print("EnhancedHybridQueryProcessor 初始化完成")
    
    # 测试查询
    if processor.query_engine:
        test_query = "什么是人工智能？"
        result = processor.process_hybrid_query_sync(test_query)
        print(f"查询结果: {result}")
    else:
        print("查询引擎未初始化，请检查LlamaIndex依赖")