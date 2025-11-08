"""
LlamaIndex增强检索器
保留现有Unstructured和LangChain架构，使用LlamaIndex进行检索增强和纠错
遵循项目统一配置标准，集成优化配置管理器
"""

import logging
from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass
import asyncio
import time
import os

# LlamaIndex组件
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
    from llama_index.core.evaluation import (
        RetrieverEvaluator,
        generate_qa_embedding_pairs
    )
    from llama_index.core.postprocessor.cohere_rerank import CohereRerank
    from llama_index.embeddings.ollama import OllamaEmbedding
    LLAMAINDEX_AVAILABLE = True
except ImportError:
    LLAMAINDEX_AVAILABLE = False
    Settings = None
    logging.warning("LlamaIndex增强组件不可用")

# 导入全局配置
try:
    from core.config.llamaindex_settings import get_llamaindex_config
    LLAMAINDEX_CONFIG_AVAILABLE = True
except ImportError:
    LLAMAINDEX_CONFIG_AVAILABLE = False

# 导入优化配置管理器
try:
    from core.config.llamaindex_optimized_settings import (
        LlamaIndexOptimizedManager,
        LlamaIndexOptimizedConfig,
        get_optimized_manager
    )
    OPTIMIZED_SETTINGS_AVAILABLE = True
except ImportError:
    OPTIMIZED_SETTINGS_AVAILABLE = False
    logging.warning("LlamaIndex优化配置管理器不可用")

# 导入增强的ChromaDB向量存储
try:
    from services.knowledge_base.enhanced_chroma_vector_store import create_enhanced_chroma_vector_store
    ENHANCED_CHROMA_AVAILABLE = True
except ImportError:
    ENHANCED_CHROMA_AVAILABLE = False

# 导入增强的混合查询处理器
try:
    from services.index_management.enhanced_hybrid_query_processor import (
        EnhancedHybridQueryProcessor,
        HybridSearchConfig,
        create_enhanced_hybrid_query_processor,
        create_hybrid_search_config
    )
    ENHANCED_HYBRID_PROCESSOR_AVAILABLE = True
except ImportError:
    ENHANCED_HYBRID_PROCESSOR_AVAILABLE = False

# 导入性能监控
try:
    from core.monitoring.llamaindex_performance import get_performance_monitor
    PERFORMANCE_MONITOR_AVAILABLE = True
except ImportError:
    PERFORMANCE_MONITOR_AVAILABLE = False

# 现有系统组件
try:
    from services.knowledge_base.chroma_vector_store import ChromaVectorStore
    from services.knowledge_base.query_processor import QueryProcessor
    EXISTING_COMPONENTS_AVAILABLE = True
except ImportError:
    EXISTING_COMPONENTS_AVAILABLE = False
    logging.warning("现有系统组件不可用")

logger = logging.getLogger(__name__)

@dataclass
class RetrievalConfig:
    """检索配置
    遵循项目统一配置标准，支持环境变量配置
    """
    # 检索策略配置
    fusion_strategy: str = "hybrid"  # hybrid, rrf, weighted, query_fusion
    similarity_top_k: int = 10
    similarity_threshold: float = 0.7
    
    # 查询优化配置
    enable_query_expansion: bool = True
    expansion_count: int = 3
    enable_query_transform: bool = True
    
    # 重排序配置
    enable_reranking: bool = True
    rerank_model: str = "cohere-rerank-multilingual-v3.0"
    rerank_top_n: int = 5
    
    # 缓存配置
    enable_cache: bool = True
    cache_ttl: int = 3600
    
    # 性能优化配置
    enable_sentence_optimizer: bool = True
    sentence_optimizer_percentile: float = 0.5
    enable_long_context_reorder: bool = True
    enable_query_fusion: bool = True
    query_fusion_num_queries: int = 4
    enable_auto_merging: bool = True
    
    def __post_init__(self):
        """从环境变量加载配置，遵循项目统一配置标准"""
        # 检索配置
        if os.getenv("ENHANCED_RETRIEVER_FUSION_STRATEGY"):
            self.fusion_strategy = os.getenv("ENHANCED_RETRIEVER_FUSION_STRATEGY")
        
        if os.getenv("ENHANCED_RETRIEVER_SIMILARITY_TOP_K"):
            try:
                self.similarity_top_k = int(os.getenv("ENHANCED_RETRIEVER_SIMILARITY_TOP_K"))
            except ValueError:
                logger.warning(f"无效的相似度Top K: {os.getenv('ENHANCED_RETRIEVER_SIMILARITY_TOP_K')}")
        
        if os.getenv("ENHANCED_RETRIEVER_SIMILARITY_THRESHOLD"):
            try:
                self.similarity_threshold = float(os.getenv("ENHANCED_RETRIEVER_SIMILARITY_THRESHOLD"))
            except ValueError:
                logger.warning(f"无效的相似度阈值: {os.getenv('ENHANCED_RETRIEVER_SIMILARITY_THRESHOLD')}")
        
        # 重排序配置
        if os.getenv("ENHANCED_RETRIEVER_ENABLE_RERANKING"):
            self.enable_reranking = os.getenv("ENHANCED_RETRIEVER_ENABLE_RERANKING").lower() in ("true", "1", "yes")
        
        if os.getenv("ENHANCED_RETRIEVER_RERANK_MODEL"):
            self.rerank_model = os.getenv("ENHANCED_RETRIEVER_RERANK_MODEL")
        
        if os.getenv("ENHANCED_RETRIEVER_RERANK_TOP_N"):
            try:
                self.rerank_top_n = int(os.getenv("ENHANCED_RETRIEVER_RERANK_TOP_N"))
            except ValueError:
                logger.warning(f"无效的重排序Top N: {os.getenv('ENHANCED_RETRIEVER_RERANK_TOP_N')}")
        
        # 缓存配置
        if os.getenv("ENHANCED_RETRIEVER_ENABLE_CACHE"):
            self.enable_cache = os.getenv("ENHANCED_RETRIEVER_ENABLE_CACHE").lower() in ("true", "1", "yes")
        
        if os.getenv("ENHANCED_RETRIEVER_CACHE_TTL"):
            try:
                self.cache_ttl = int(os.getenv("ENHANCED_RETRIEVER_CACHE_TTL"))
            except ValueError:
                logger.warning(f"无效的缓存TTL: {os.getenv('ENHANCED_RETRIEVER_CACHE_TTL')}")
        
        # 性能优化配置
        if os.getenv("ENHANCED_RETRIEVER_ENABLE_SENTENCE_OPTIMIZER"):
            self.enable_sentence_optimizer = os.getenv("ENHANCED_RETRIEVER_ENABLE_SENTENCE_OPTIMIZER").lower() in ("true", "1", "yes")
        
        if os.getenv("ENHANCED_RETRIEVER_SENTENCE_OPTIMIZER_PERCENTILE"):
            try:
                self.sentence_optimizer_percentile = float(os.getenv("ENHANCED_RETRIEVER_SENTENCE_OPTIMIZER_PERCENTILE"))
            except ValueError:
                logger.warning(f"无效的句子优化器百分位: {os.getenv('ENHANCED_RETRIEVER_SENTENCE_OPTIMIZER_PERCENTILE')}")
        
        if os.getenv("ENHANCED_RETRIEVER_ENABLE_LONG_CONTEXT_REORDER"):
            self.enable_long_context_reorder = os.getenv("ENHANCED_RETRIEVER_ENABLE_LONG_CONTEXT_REORDER").lower() in ("true", "1", "yes")
        
        if os.getenv("ENHANCED_RETRIEVER_ENABLE_QUERY_FUSION"):
            self.enable_query_fusion = os.getenv("ENHANCED_RETRIEVER_ENABLE_QUERY_FUSION").lower() in ("true", "1", "yes")
        
        if os.getenv("ENHANCED_RETRIEVER_QUERY_FUSION_NUM_QUERIES"):
            try:
                self.query_fusion_num_queries = int(os.getenv("ENHANCED_RETRIEVER_QUERY_FUSION_NUM_QUERIES"))
            except ValueError:
                logger.warning(f"无效的查询融合数量: {os.getenv('ENHANCED_RETRIEVER_QUERY_FUSION_NUM_QUERIES')}")
        
        if os.getenv("ENHANCED_RETRIEVER_ENABLE_AUTO_MERGING"):
            self.enable_auto_merging = os.getenv("ENHANCED_RETRIEVER_ENABLE_AUTO_MERGING").lower() in ("true", "1", "yes")

class LlamaIndexEnhancedRetriever:
    """LlamaIndex增强检索器
    
    设计原则：
    1. 保留现有Unstructured和LangChain架构
    2. 使用LlamaIndex进行检索增强和纠错
    3. 提供多种检索策略和评估能力
    4. 支持无缝集成和降级
    5. 集成增强的混合查询处理器
    """
    
    def __init__(self, config: RetrievalConfig = None):
        """初始化增强检索器
        遵循项目统一配置标准，支持多种配置源
        """
        self.config = config or RetrievalConfig()
        self.vector_store = None
        self.base_retriever = None
        self.hybrid_retriever = None
        self.query_fusion_retriever = None
        self.auto_merging_retriever = None
        self.reranker = None
        self.query_engine = None
        self.evaluator = None
        self.optimized_manager = None
        self.enhanced_hybrid_processor = None  # 新增增强混合查询处理器
        
        # 初始化缓存
        self.cache = {}
        self.cache_enabled = self.config.enable_cache
        if LLAMAINDEX_CONFIG_AVAILABLE:
            global_config = get_llamaindex_config()
            if global_config:
                self.cache_enabled = global_config.cache_enabled
        
        # 初始化优化配置管理器
        if OPTIMIZED_SETTINGS_AVAILABLE:
            try:
                # 创建优化配置
                optimized_config = LlamaIndexOptimizedConfig(
                    embed_model_name="bge-m3:latest",
                    llm_model_name="qwen3:4b",
                    chunk_size=1000,
                    chunk_overlap=200,
                    similarity_top_k=self.config.similarity_top_k,
                    similarity_threshold=self.config.similarity_threshold,
                    enable_query_transform=self.config.enable_query_transform,
                    enable_sentence_optimizer=self.config.enable_sentence_optimizer,
                    sentence_optimizer_percentile=self.config.sentence_optimizer_percentile,
                    enable_long_context_reorder=self.config.enable_long_context_reorder,
                    enable_query_fusion=self.config.enable_query_fusion,
                    query_fusion_num_queries=self.config.query_fusion_num_queries,
                    enable_auto_merging=self.config.enable_auto_merging,
                    enable_reranking=self.config.enable_reranking,
                    rerank_top_n=self.config.rerank_top_n,
                    rerank_model=self.config.rerank_model,
                    cache_enabled=self.config.enable_cache,
                    cache_ttl=self.config.cache_ttl,
                    token_counter_enabled=True
                )
                
                self.optimized_manager = LlamaIndexOptimizedManager(optimized_config)
                logger.info("LlamaIndex优化配置管理器初始化成功")
                
            except Exception as e:
                logger.warning(f"LlamaIndex优化配置管理器初始化失败: {e}")
        
        # 初始化现有组件
        if EXISTING_COMPONENTS_AVAILABLE:
            try:
                self.vector_store = ChromaVectorStore({
                    'database_path': './data/vector_store',
                    'collection_name': 'documents',
                    'embedding_dim': 1024
                })
                logger.info("现有ChromaVectorStore已连接")
            except Exception as e:
                logger.error(f"连接现有ChromaVectorStore失败: {e}")
                self.vector_store = None
        
        # 初始化LlamaIndex组件
        if LLAMAINDEX_AVAILABLE and self.vector_store:
            self._init_llamaindex_components()
        
        # 初始化增强混合查询处理器
        if ENHANCED_HYBRID_PROCESSOR_AVAILABLE:
            self._init_enhanced_hybrid_processor()
    
    def _init_llamaindex_components(self):
        """初始化LlamaIndex组件
        优先使用优化配置管理器，降级到原有配置
        """
        try:
            # 优先使用优化配置管理器
            if self.optimized_manager and self.optimized_manager.apply_global_settings():
                embeddings = Settings.embed_model if Settings and Settings.embed_model else None
                similarity_top_k = self.config.similarity_top_k
                logger.info("使用LlamaIndex优化配置管理器")
            else:
                # 降级到原有配置
                if LLAMAINDEX_CONFIG_AVAILABLE:
                    global_config = get_llamaindex_config()
                    if global_config:
                        embeddings = Settings.embed_model if Settings and Settings.embed_model else None
                        similarity_top_k = global_config.similarity_top_k
                    else:
                        embeddings = OllamaEmbedding(
                            model_name="bge-m3:latest",
                            base_url="http://localhost:11434"
                        )
                        similarity_top_k = self.config.similarity_top_k
                else:
                    embeddings = OllamaEmbedding(
                        model_name="bge-m3:latest",
                        base_url="http://localhost:11434"
                    )
                    similarity_top_k = self.config.similarity_top_k
            
            # 创建基础向量检索器
            if hasattr(self.vector_store, 'llamaindex_store'):
                # 使用增强的ChromaDB向量存储
                storage_context = self.vector_store._create_storage_context()
                self.base_retriever = VectorIndexRetriever(
                    index=VectorStoreIndex.from_vector_store(
                        vector_store=self.vector_store.llamaindex_store,
                        embed_model=embeddings
                    ),
                    similarity_top_k=similarity_top_k
                )
            else:
                # 使用基本Chroma向量存储
                self.base_retriever = VectorIndexRetriever(
                    index=VectorStoreIndex.from_vector_store(
                        vector_store=self.vector_store.collection,
                        embed_model=embeddings
                    ),
                    similarity_top_k=similarity_top_k
                )
            
            # 创建混合检索器
            if self.config.fusion_strategy == "hybrid":
                self.hybrid_retriever = QueryFusionRetriever(
                    retrievers=[self.base_retriever],
                    similarity_top_k=similarity_top_k
                )
            elif self.config.fusion_strategy == "auto_merging":
                self.auto_merging_retriever = AutoMergingRetriever(
                    retrievers=[self.base_retriever],
                    similarity_top_k=similarity_top_k
                )
            
            # 创建查询融合检索器
            self.query_fusion_retriever = QueryFusionRetriever(
                retrievers=[self.base_retriever],
                similarity_top_k=similarity_top_k
            )
            
            # 初始化重排序器
            if self.config.enable_reranking:
                try:
                    # 从环境变量获取API密钥，遵循项目安全标准
                    api_key = os.getenv("COHERE_API_KEY", "your-cohere-api-key")
                    self.reranker = CohereRerank(
                        api_key=api_key,
                        top_n=self.config.rerank_top_n,
                        model=self.config.rerank_model
                    )
                    logger.info(f"Cohere重排序器初始化成功: {self.config.rerank_model}")
                except Exception as e:
                    logger.warning(f"Cohere重排序器初始化失败，将跳过重排序: {e}")
                    self.reranker = None
            
            # 创建查询引擎
            self.query_engine = RetrieverQueryEngine.from_args(
                retriever=self._get_main_retriever()
            )
            
            # 创建评估器
            self.evaluator = RetrieverEvaluator.from_metric_names(
                ["mrr", "hit_rate", "precision", "recall", "ap", "ndcg"],
                retriever=self._get_main_retriever()
            )
            
            logger.info("LlamaIndex增强组件初始化成功")
            
        except Exception as e:
            logger.error(f"LlamaIndex组件初始化失败: {e}")
    
    def _init_enhanced_hybrid_processor(self):
        """初始化增强混合查询处理器"""
        try:
            # 创建混合搜索配置
            hybrid_config = create_hybrid_search_config(
                search_mode="hybrid" if self.config.fusion_strategy == "hybrid" else self.config.fusion_strategy,
                similarity_top_k=self.config.similarity_top_k,
                alpha=0.75,  # 默认混合权重
                mmr_threshold=0.5,  # 默认MMR阈值
                query_fusion_enabled=self.config.enable_query_fusion
            )
            
            # 获取向量索引
            vector_index = None
            if self.base_retriever and hasattr(self.base_retriever, 'index'):
                vector_index = self.base_retriever.index
            elif self.vector_store and hasattr(self.vector_store, 'llamaindex_store'):
                from llama_index.core import VectorStoreIndex
                vector_index = VectorStoreIndex.from_vector_store(self.vector_store.llamaindex_store)
            
            # 创建增强混合查询处理器
            self.enhanced_hybrid_processor = create_enhanced_hybrid_query_processor(
                vector_index=vector_index,
                fulltext_manager=None,  # 可以根据需要添加
                metadata_manager=None,  # 可以根据需要添加
                config=hybrid_config
            )
            
            logger.info("增强混合查询处理器初始化成功")
            
        except Exception as e:
            logger.error(f"增强混合查询处理器初始化失败: {e}")
    
    def _get_main_retriever(self) -> BaseRetriever:
        """获取主要检索器"""
        if self.config.fusion_strategy == "hybrid":
            return self.hybrid_retriever
        elif self.config.fusion_strategy == "auto_merging":
            return self.auto_merging_retriever
        elif self.config.fusion_strategy == "query_fusion":
            return self.query_fusion_retriever
        elif self.enhanced_hybrid_processor:
            return self.enhanced_hybrid_processor.query_engine.retriever
        else:
            return self.base_retriever
    
    async def retrieve(self, query: str, **kwargs) -> List[Dict[str, Any]]:
        """增强检索方法
        优先使用优化配置管理器的组件，降级到原有实现
        """
        start_time = time.time()
        
        try:
            # 检查缓存
            cache_key = f"{query}_{self.config.similarity_top_k}"
            if self.cache_enabled and cache_key in self.cache:
                logger.debug(f"从缓存返回结果: {query}")
                
                # 记录缓存命中
                if self.performance_monitor:
                    self.performance_monitor.end_query_monitoring(
                        f"cache_{cache_key}",
                        query,
                        result_count=len(self.cache[cache_key]),
                        cache_hit=True
                    )
                
                return self.cache[cache_key]
            
            # 记录查询开始
            query_id = f"retrieve_{int(time.time() * 1000)}"
            if self.performance_monitor:
                self.performance_monitor.start_query_monitoring(query_id, query)
            
            # 优先使用增强混合查询处理器
            if self.enhanced_hybrid_processor:
                try:
                    # 使用增强混合查询处理器
                    result = self.enhanced_hybrid_processor.process_hybrid_query_sync(query)
                    
                    if result['status'] == 'success':
                        # 转换结果为NodeWithScore格式
                        nodes = []
                        for source in result['sources']:
                            from llama_index.core.schema import TextNode, NodeWithScore
                            node = TextNode(
                                text=source['content'],
                                metadata=source.get('metadata', {}),
                                id_=source.get('document_id', '')
                            )
                            node_with_score = NodeWithScore(node=node, score=source.get('score', 0.0))
                            nodes.append(node_with_score)
                        
                        logger.info("使用增强混合查询处理器")
                    else:
                        # 降级到原有检索器
                        nodes = self._get_main_retriever().retrieve(query)
                        logger.warning(f"增强混合查询处理器失败，降级到原有检索器: {result.get('error_message', 'Unknown error')}")
                
                except Exception as e:
                    logger.warning(f"增强混合查询处理器使用失败，降级到原有实现: {e}")
                    nodes = self._get_main_retriever().retrieve(query)
            # 优先使用优化配置管理器的检索器
            elif self.optimized_manager:
                try:
                    # 使用优化的检索器
                    optimized_retriever = self.optimized_manager.create_optimized_retriever(
                        VectorStoreIndex.from_vector_store(
                            vector_store=self.vector_store.llamaindex_store if hasattr(self.vector_store, 'llamaindex_store') else self.vector_store.collection,
                            embed_model=Settings.embed_model if Settings and Settings.embed_model else None
                        )
                    )
                    
                    if optimized_retriever:
                        # 执行优化检索
                        nodes = optimized_retriever.retrieve(query)
                        logger.info("使用LlamaIndex优化检索器")
                    else:
                        # 降级到原有检索器
                        nodes = self._get_main_retriever().retrieve(query)
                        logger.info("降级到原有检索器")
                
                except Exception as e:
                    logger.warning(f"优化检索器使用失败，降级到原有实现: {e}")
                    nodes = self._get_main_retriever().retrieve(query)
            else:
                # 降级到原有检索器
                nodes = self._get_main_retriever().retrieve(query)
                logger.info("使用原有检索器")
            
            # 应用重排序
            if self.reranker and nodes:
                try:
                    # 准备重排序输入
                    texts = [node.text for node in nodes]
                    metadata_list = [node.metadata for node in nodes]
                    
                    # 执行重排序
                    rerank_results = await self.reranker.apost(
                        documents=[
                            {"text": text, "metadata": metadata}
                            for text, metadata in zip(texts, metadata_list)
                        ],
                        query=query
                    )
                    
                    # 应用重排序结果
                    if rerank_results and len(rerank_results.results) > 0:
                        # 重新排序节点
                        reranked_indices = [result.index for result in rerank_results.results]
                        reranked_nodes = [nodes[i] for i in reranked_indices]
                        nodes = reranked_nodes
                        logger.info(f"应用重排序，返回{len(reranked_nodes)}个结果")
                    
                except Exception as e:
                    logger.error(f"重排序失败: {e}")
            
            # 格式化结果
            results = []
            similarity_scores = []
            for i, node in enumerate(nodes[:self.config.similarity_top_k]):
                score = node.score if hasattr(node, 'score') else 0.0
                similarity_scores.append(score)
                
                result = {
                    "content": node.text,
                    "metadata": node.metadata,
                    "score": score,
                    "source": "llamaindex_enhanced",
                    "rank": i + 1
                }
                results.append(result)
            
            # 缓存结果
            if self.cache_enabled:
                self.cache[cache_key] = results
            
            processing_time = time.time() - start_time
            
            # 记录检索结束
            if self.performance_monitor:
                self.performance_monitor.end_retrieval_monitoring(
                    query_id,
                    len(results),
                    similarity_scores,
                    cache_hit=False
                )
            
            logger.info(f"增强检索完成: {len(results)}个结果，耗时{processing_time:.3f}s")
            
            return results
            
        except Exception as e:
            # 记录查询错误
            if self.performance_monitor:
                self.performance_monitor.end_query_monitoring(
                    f"error_{int(time.time() * 1000)}",
                    query,
                    error=str(e)
                )
            
            logger.error(f"增强检索失败: {e}")
            return []
    
    async def retrieve_with_evaluation(self, query: str, expected_ids: List[str] = None) -> Dict[str, Any]:
        """带评估的检索方法"""
        try:
            # 执行检索
            results = await self.retrieve(query)
            
            # 执行评估
            if self.evaluator and expected_ids is not None:
                # 准备评估输入
                retrieved_ids = [node.metadata.get('doc_id', '') for node in results]
                
                # 执行评估
                eval_result = self.evaluator.evaluate(
                    query=query,
                    expected_ids=expected_ids,
                    actual_ids=retrieved_ids
                )
                
                # 添加评估结果到返回值
                return {
                    "results": results,
                    "evaluation": {
                        "mrr": eval_result.metric_vals_dict.get('mrr', 0),
                        "hit_rate": eval_result.metric_vals_dict.get('hit_rate', 0),
                        "precision": eval_result.metric_vals_dict.get('precision', 0),
                        "recall": eval_result.metric_vals_dict.get('recall', 0),
                        "ap": eval_result.metric_vals_dict.get('ap', 0),
                        "ndcg": eval_result.metric_vals_dict.get('ndcg', 0)
                    },
                    "processing_time": eval_result.processing_time
                }
            
            return {"results": results}
            
        except Exception as e:
            logger.error(f"带评估的检索失败: {e}")
            return {"results": [], "error": str(e)}
    
    async def batch_retrieve(self, queries: List[str]) -> Dict[str, List[Dict[str, Any]]]:
        """批量检索方法"""
        results = {}
        
        # 并发执行检索
        tasks = [self.retrieve(query) for query in queries]
        retrieved_lists = await asyncio.gather(*tasks, return_exceptions=True)
        
        for i, query in enumerate(queries):
            if isinstance(retrieved_lists[i], list):
                results[query] = retrieved_lists[i]
            else:
                logger.error(f"查询 '{query}' 检索失败")
                results[query] = []
        
        return results
    
    def create_query_engine(self, llm=None) -> Optional[RetrieverQueryEngine]:
        """创建查询引擎"""
        try:
            if not llm:
                # 使用默认LLM
                llm = OllamaEmbedding(
                    model_name="qwen3:4b",
                    base_url="http://localhost:11434"
                )
            
            retriever = self._get_main_retriever()
            
            return RetrieverQueryEngine.from_args(
                retriever=retriever,
                llm=llm
            )
            
        except Exception as e:
            logger.error(f"创建查询引擎失败: {e}")
            return None
    
    async def evaluate_retriever_performance(self, test_queries: List[str], expected_results: Dict[str, List[str]]) -> Dict[str, Any]:
        """评估检索器性能"""
        if not self.evaluator:
            return {"error": "评估器未初始化"}
        
        evaluation_results = {}
        
        for query, expected_ids in expected_results.items():
            try:
                # 执行检索
                start_time = time.time()
                retrieved_nodes = self._get_main_retriever().retrieve(query)
                retrieval_time = time.time() - start_time
                
                # 获取检索到的ID
                retrieved_ids = [
                    node.metadata.get('doc_id', '') 
                    for node in retrieved_nodes
                ]
                
                # 执行评估
                eval_result = self.evaluator.evaluate(
                    query=query,
                    expected_ids=expected_ids,
                    actual_ids=retrieved_ids
                )
                
                evaluation_results[query] = {
                    "retrieved_count": len(retrieved_nodes),
                    "retrieved_ids": retrieved_ids,
                    "expected_ids": expected_ids,
                    "evaluation_metrics": eval_result.metric_vals_dict,
                    "retrieval_time": retrieval_time,
                    "processing_time": eval_result.processing_time
                }
                
                logger.info(f"查询 '{query}' 评估完成: MRR={eval_result.metric_vals_dict.get('mrr', 0):.3f}")
                
            except Exception as e:
                logger.error(f"查询 '{query}' 评估失败: {e}")
                evaluation_results[query] = {"error": str(e)}
        
        return evaluation_results
    
    def get_retriever_stats(self) -> Dict[str, Any]:
        """获取检索器统计信息"""
        stats = {
            "config": {
                "fusion_strategy": self.config.fusion_strategy,
                "similarity_top_k": self.config.similarity_top_k,
                "enable_reranking": self.config.enable_reranking,
                "rerank_model": self.config.rerank_model,
                "enable_cache": self.config.enable_cache
            },
            "components": {
                "base_retriever": self.base_retriever is not None,
                "hybrid_retriever": self.hybrid_retriever is not None,
                "query_fusion_retriever": self.query_fusion_retriever is not None,
                "auto_merging_retriever": self.auto_merging_retriever is not None,
                "reranker": self.reranker is not None,
                "evaluator": self.evaluator is not None,
                "enhanced_hybrid_processor": self.enhanced_hybrid_processor is not None,
                "optimized_manager": self.optimized_manager is not None
            },
            "cache_stats": {
                "cache_size": len(self.cache),
                "cache_keys": list(self.cache.keys())
            }
        }
        
        return stats
    
    def clear_cache(self):
        """清空缓存"""
        self.cache.clear()
        logger.info("检索缓存已清空")

# 工厂函数
def create_enhanced_retriever(config: RetrievalConfig = None) -> LlamaIndexEnhancedRetriever:
    """创建增强检索器
    遵循项目统一配置标准
    """
    if config is None:
        config = RetrievalConfig()
    
    return LlamaIndexEnhancedRetriever(config)


def create_optimized_enhanced_retriever() -> LlamaIndexEnhancedRetriever:
    """创建使用优化配置的增强检索器
    优先使用LlamaIndex最佳实践配置
    """
    # 创建支持优化配置的检索配置
    config = RetrievalConfig(
        fusion_strategy="query_fusion",
        enable_reranking=True,
        enable_cache=True,
        enable_sentence_optimizer=True,
        enable_query_fusion=True,
        enable_auto_merging=True
    )
    
    return LlamaIndexEnhancedRetriever(config)

# 便捷函数
async def test_retriever_performance(retriever, test_queries: List[str], expected_results: Dict[str, List[str]]) -> Dict[str, Any]:
    """测试检索器性能的便捷函数"""
    enhanced_retriever = create_enhanced_retriever()
    
    return await enhanced_retriever.evaluate_retriever_performance(
        test_queries, expected_results
    )