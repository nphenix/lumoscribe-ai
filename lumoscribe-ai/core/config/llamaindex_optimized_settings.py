"""
LlamaIndex优化配置模块
基于LlamaIndex最佳实践的优化配置实现
遵循项目统一配置标准
"""

import logging
from typing import Optional, Dict, Any, List, Union
from dataclasses import dataclass, field

# LlamaIndex相关导入
try:
    from llama_index.core import Settings
    from llama_index.embeddings.ollama import OllamaEmbedding
    from llama_index.llms.ollama import Ollama
    from llama_index.core.callbacks import CallbackManager, TokenCountingHandler
    from llama_index.core.cache import RedisCache
    from llama_index.core.postprocessor import SentenceEmbeddingOptimizer, LongContextReorder
    from llama_index.core.query_transforms import HyDEQueryTransform
    from llama_index.core.retrievers import QueryFusionRetriever, AutoMergingRetriever
    from llama_index.postprocessor.cohere_rerank import CohereRerank
    from llama_index.core.query_engine import RetrieverQueryEngine
    from llama_index.vector_stores.chroma import ChromaVectorStore
    from llama_index.core import StorageContext
    LLAMAINDEX_AVAILABLE = True
except ImportError:
    LLAMAINDEX_AVAILABLE = False
    # 创建基本类型以避免导入错误
    Settings = None
    OllamaEmbedding = None
    Ollama = None
    CallbackManager = None
    TokenCountingHandler = None
    RedisCache = None
    SentenceEmbeddingOptimizer = None
    LongContextReorder = None
    HyDEQueryTransform = None
    QueryFusionRetriever = None
    AutoMergingRetriever = None
    CohereRerank = None
    RetrieverQueryEngine = None
    ChromaVectorStore = None
    StorageContext = None

logger = logging.getLogger(__name__)


@dataclass
class LlamaIndexOptimizedConfig:
    """LlamaIndex优化配置类
    遵循项目统一配置标准，与settings.py保持一致
    """
    # 嵌入模型配置 - 与settings.py保持一致
    embed_model_name: str = "bge-m3:latest"
    embed_model_base_url: str = "http://localhost:11434"
    embed_model_kwargs: Dict[str, Any] = field(default_factory=dict)
    
    # LLM配置 - 与settings.py保持一致
    llm_model_name: str = "qwen3:4b"
    llm_base_url: str = "http://localhost:11434"
    llm_temperature: float = 0.7
    llm_max_tokens: int = 2048
    llm_kwargs: Dict[str, Any] = field(default_factory=dict)
    
    # 分块配置 - 与现有配置保持一致
    chunk_size: int = 1000
    chunk_overlap: int = 200
    
    # 检索配置 - 与现有配置保持一致
    similarity_top_k: int = 10
    similarity_threshold: float = 0.7
    
    # 查询优化配置
    enable_query_transform: bool = True
    enable_sentence_optimizer: bool = True
    sentence_optimizer_percentile: float = 0.5
    enable_long_context_reorder: bool = True
    
    # 检索策略配置
    enable_query_fusion: bool = True
    query_fusion_num_queries: int = 4
    enable_auto_merging: bool = True
    enable_reranking: bool = True
    rerank_top_n: int = 5
    rerank_model: str = "cohere-rerank-multilingual-v3.0"
    
    # 缓存配置 - 与settings.py保持一致
    cache_enabled: bool = True
    cache_redis_url: str = "redis://localhost:6379"
    cache_ttl: int = 3600
    cache_prefix: str = "llamaindex"
    
    # 性能监控配置 - 与现有配置保持一致
    token_counter_enabled: bool = True


class LlamaIndexOptimizedManager:
    """
    LlamaIndex优化管理器
    实现LlamaIndex最佳实践的配置和应用
    遵循项目统一配置标准
    """
    
    def __init__(self, config: LlamaIndexOptimizedConfig = None):
        """初始化优化管理器"""
        self.config = config or LlamaIndexOptimizedConfig()
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # 组件缓存
        self._token_counter = None
        self._query_transform = None
        self._postprocessors = None
        self._reranker = None
        
        self.logger.info("LlamaIndex优化管理器初始化完成")
    
    def apply_global_settings(self) -> bool:
        """应用全局设置到LlamaIndex
        遵循项目统一配置标准
        """
        if not LLAMAINDEX_AVAILABLE:
            self.logger.warning("LlamaIndex不可用，无法应用配置")
            return False
        
        try:
            # 设置嵌入模型
            Settings.embed_model = OllamaEmbedding(
                model_name=self.config.embed_model_name,
                base_url=self.config.embed_model_base_url,
                **self.config.embed_model_kwargs
            )
            self.logger.info(f"设置嵌入模型: {self.config.embed_model_name}")
            
            # 设置LLM
            Settings.llm = Ollama(
                model=self.config.llm_model_name,
                base_url=self.config.llm_base_url,
                temperature=self.config.llm_temperature,
                max_tokens=self.config.llm_max_tokens,
                **self.config.llm_kwargs
            )
            self.logger.info(f"设置LLM: {self.config.llm_model_name}")
            
            # 设置分块配置
            Settings.chunk_size = self.config.chunk_size
            Settings.chunk_overlap = self.config.chunk_overlap
            self.logger.info(f"设置分块配置: size={self.config.chunk_size}, overlap={self.config.chunk_overlap}")
            
            # 设置回调管理器
            if self.config.token_counter_enabled:
                self._token_counter = TokenCountingHandler()
                Settings.callback_manager = CallbackManager([self._token_counter])
                self.logger.info("启用Token计数器")
            
            # 设置缓存
            if self.config.cache_enabled:
                try:
                    redis_cache = RedisCache(
                        redis_url=self.config.cache_redis_url,
                        ttl=self.config.cache_ttl,
                        prefix=self.config.cache_prefix
                    )
                    Settings.cache = redis_cache
                    self.logger.info(f"启用Redis缓存: {self.config.cache_redis_url}")
                except Exception as e:
                    self.logger.warning(f"Redis缓存初始化失败: {e}")
            
            self.logger.info("LlamaIndex优化配置应用成功")
            return True
            
        except Exception as e:
            self.logger.error(f"应用LlamaIndex优化配置失败: {e}")
            return False
    
    def get_query_transform(self):
        """获取查询转换器"""
        if not LLAMAINDEX_AVAILABLE:
            return None
        
        if self._query_transform is None and self.config.enable_query_transform:
            self._query_transform = HyDEQueryTransform(include_original=True)
            self.logger.info("创建HyDE查询转换器")
        
        return self._query_transform
    
    def get_postprocessors(self) -> List:
        """获取后处理器列表"""
        if not LLAMAINDEX_AVAILABLE:
            return []
        
        if self._postprocessors is None:
            self._postprocessors = []
            
            # 添加句子嵌入优化器
            if self.config.enable_sentence_optimizer:
                self._postprocessors.append(
                    SentenceEmbeddingOptimizer(
                        percentile_cutoff=self.config.sentence_optimizer_percentile
                    )
                )
                self.logger.info("添加句子嵌入优化器")
            
            # 添加长上下文重排序
            if self.config.enable_long_context_reorder:
                self._postprocessors.append(LongContextReorder())
                self.logger.info("添加长上下文重排序")
        
        return self._postprocessors
    
    def get_reranker(self):
        """获取重排序器"""
        if not LLAMAINDEX_AVAILABLE or not self.config.enable_reranking:
            return None
        
        if self._reranker is None:
            # 从环境变量获取API密钥，遵循项目安全标准
            import os
            api_key = os.getenv("COHERE_API_KEY", "your-cohere-api-key")
            
            self._reranker = CohereRerank(
                api_key=api_key,
                top_n=self.config.rerank_top_n,
                model=self.config.rerank_model
            )
            self.logger.info(f"创建Cohere重排序器: {self.config.rerank_model}")
        
        return self._reranker
    
    def create_optimized_retriever(self, index):
        """创建优化的检索器"""
        if not LLAMAINDEX_AVAILABLE:
            return None
        
        try:
            # 创建基础检索器
            base_retriever = index.as_retriever(
                similarity_top_k=self.config.similarity_top_k
            )
            
            # 创建查询融合检索器
            if self.config.enable_query_fusion:
                retriever = QueryFusionRetriever(
                    retriever=base_retriever,
                    similarity_top_k=self.config.similarity_top_k,
                    num_queries=self.config.query_fusion_num_queries,
                    use_async=True
                )
                self.logger.info("创建查询融合检索器")
            else:
                retriever = base_retriever
            
            # 创建自动合并检索器
            if self.config.enable_auto_merging:
                retriever = AutoMergingRetriever(
                    retriever=retriever,
                    verbose=True
                )
                self.logger.info("创建自动合并检索器")
            
            return retriever
            
        except Exception as e:
            self.logger.error(f"创建优化检索器失败: {e}")
            return None
    
    def create_optimized_query_engine(self, index):
        """创建优化的查询引擎"""
        if not LLAMAINDEX_AVAILABLE:
            return None
        
        try:
            # 创建优化的检索器
            retriever = self.create_optimized_retriever(index)
            
            # 准备后处理器
            postprocessors = self.get_postprocessors()
            
            # 添加重排序器
            reranker = self.get_reranker()
            if reranker:
                postprocessors.append(reranker)
            
            # 创建查询引擎
            query_engine = RetrieverQueryEngine.from_args(
                retriever=retriever,
                query_transform=self.get_query_transform(),
                node_postprocessors=postprocessors,
                response_mode="tree_summarize"
            )
            
            self.logger.info("创建优化查询引擎")
            return query_engine
            
        except Exception as e:
            self.logger.error(f"创建优化查询引擎失败: {e}")
            return None
    
    def create_optimized_vector_store(self, chroma_collection):
        """创建优化的向量存储"""
        if not LLAMAINDEX_AVAILABLE:
            return None
        
        try:
            # 创建LlamaIndex ChromaVectorStore适配器
            vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
            
            self.logger.info("创建优化的向量存储")
            return vector_store
            
        except Exception as e:
            self.logger.error(f"创建优化向量存储失败: {e}")
            return None
    
    def create_optimized_storage_context(self, vector_store):
        """创建优化的存储上下文"""
        if not LLAMAINDEX_AVAILABLE:
            return None
        
        try:
            # 创建存储上下文
            storage_context = StorageContext.from_defaults(vector_store=vector_store)
            
            self.logger.info("创建优化的存储上下文")
            return storage_context
            
        except Exception as e:
            self.logger.error(f"创建优化存储上下文失败: {e}")
            return None
    
    def get_token_usage(self) -> Dict[str, int]:
        """获取Token使用情况"""
        if not self._token_counter:
            return {}
        
        return {
            "total_embedding_token_count": self._token_counter.total_embedding_token_count,
            "prompt_llm_token_count": self._token_counter.prompt_llm_token_count,
            "completion_llm_token_count": self._token_counter.completion_llm_token_count,
            "total_llm_token_count": self._token_counter.total_llm_token_count
        }
    
    def reset_token_usage(self):
        """重置Token使用计数"""
        if self._token_counter:
            self._token_counter.reset_counts()
            self.logger.info("Token使用计数已重置")


# 全局优化管理器实例
_global_optimized_manager: Optional[LlamaIndexOptimizedManager] = None


def get_optimized_manager() -> Optional[LlamaIndexOptimizedManager]:
    """获取全局优化管理器"""
    return _global_optimized_manager


def create_optimized_manager(config: LlamaIndexOptimizedConfig = None) -> LlamaIndexOptimizedManager:
    """创建优化管理器"""
    global _global_optimized_manager
    _global_optimized_manager = LlamaIndexOptimizedManager(config)
    return _global_optimized_manager


def init_optimized_settings(config_dict: Dict[str, Any] = None) -> bool:
    """初始化优化设置
    遵循项目统一配置标准，支持环境变量和配置文件
    """
    if config_dict is None:
        config_dict = {}
    
    # 从环境变量加载配置，优先级更高
    env_config = _load_config_from_env()
    config_dict = {**config_dict, **env_config}
    
    # 创建配置实例
    config = LlamaIndexOptimizedConfig(**config_dict)
    
    # 创建优化管理器
    manager = create_optimized_manager(config)
    
    # 应用全局设置
    return manager.apply_global_settings()


def _load_config_from_env() -> Dict[str, Any]:
    """从环境变量加载配置
    遵循项目统一配置标准
    """
    import os
    
    config = {}
    
    # 嵌入模型配置
    if os.getenv("LLAMAINDEX_EMBED_MODEL"):
        config["embed_model_name"] = os.getenv("LLAMAINDEX_EMBED_MODEL")
    
    if os.getenv("LLAMAINDEX_EMBED_BASE_URL"):
        config["embed_model_base_url"] = os.getenv("LLAMAINDEX_EMBED_BASE_URL")
    
    # LLM配置
    if os.getenv("LLAMAINDEX_LLM_MODEL"):
        config["llm_model_name"] = os.getenv("LLAMAINDEX_LLM_MODEL")
    
    if os.getenv("LLAMAINDEX_LLM_BASE_URL"):
        config["llm_base_url"] = os.getenv("LLAMAINDEX_LLM_BASE_URL")
    
    if os.getenv("LLAMAINDEX_LLM_TEMPERATURE"):
        try:
            config["llm_temperature"] = float(os.getenv("LLAMAINDEX_LLM_TEMPERATURE"))
        except ValueError:
            logger.warning(f"无效的LLM温度值: {os.getenv('LLAMAINDEX_LLM_TEMPERATURE')}")
    
    if os.getenv("LLAMAINDEX_LLM_MAX_TOKENS"):
        try:
            config["llm_max_tokens"] = int(os.getenv("LLAMAINDEX_LLM_MAX_TOKENS"))
        except ValueError:
            logger.warning(f"无效的LLM最大Token数: {os.getenv('LLAMAINDEX_LLM_MAX_TOKENS')}")
    
    # 分块配置
    if os.getenv("LLAMAINDEX_CHUNK_SIZE"):
        try:
            config["chunk_size"] = int(os.getenv("LLAMAINDEX_CHUNK_SIZE"))
        except ValueError:
            logger.warning(f"无效的分块大小: {os.getenv('LLAMAINDEX_CHUNK_SIZE')}")
    
    if os.getenv("LLAMAINDEX_CHUNK_OVERLAP"):
        try:
            config["chunk_overlap"] = int(os.getenv("LLAMAINDEX_CHUNK_OVERLAP"))
        except ValueError:
            logger.warning(f"无效的分块重叠: {os.getenv('LLAMAINDEX_CHUNK_OVERLAP')}")
    
    # 检索配置
    if os.getenv("LLAMAINDEX_SIMILARITY_TOP_K"):
        try:
            config["similarity_top_k"] = int(os.getenv("LLAMAINDEX_SIMILARITY_TOP_K"))
        except ValueError:
            logger.warning(f"无效的相似度Top K: {os.getenv('LLAMAINDEX_SIMILARITY_TOP_K')}")
    
    if os.getenv("LLAMAINDEX_SIMILARITY_THRESHOLD"):
        try:
            config["similarity_threshold"] = float(os.getenv("LLAMAINDEX_SIMILARITY_THRESHOLD"))
        except ValueError:
            logger.warning(f"无效的相似度阈值: {os.getenv('LLAMAINDEX_SIMILARITY_THRESHOLD')}")
    
    # 缓存配置
    if os.getenv("LLAMAINDEX_CACHE_ENABLED"):
        config["cache_enabled"] = os.getenv("LLAMAINDEX_CACHE_ENABLED").lower() in ("true", "1", "yes")
    
    if os.getenv("LLAMAINDEX_CACHE_REDIS_URL"):
        config["cache_redis_url"] = os.getenv("LLAMAINDEX_CACHE_REDIS_URL")
    
    if os.getenv("LLAMAINDEX_CACHE_TTL"):
        try:
            config["cache_ttl"] = int(os.getenv("LLAMAINDEX_CACHE_TTL"))
        except ValueError:
            logger.warning(f"无效的缓存TTL: {os.getenv('LLAMAINDEX_CACHE_TTL')}")
    
    # 性能监控配置
    if os.getenv("LLAMAINDEX_TOKEN_COUNTER_ENABLED"):
        config["token_counter_enabled"] = os.getenv("LLAMAINDEX_TOKEN_COUNTER_ENABLED").lower() in ("true", "1", "yes")
    
    return config


# 使用示例 - 遵循项目统一配置标准
if __name__ == "__main__":
    import logging
    
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建配置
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
    
    # 创建优化管理器
    manager = LlamaIndexOptimizedManager(config)
    
    # 应用全局设置
    if manager.apply_global_settings():
        print("LlamaIndex优化配置应用成功")
        
        # 获取Token使用情况
        token_usage = manager.get_token_usage()
        print(f"Token使用情况: {token_usage}")
    else:
        print("LlamaIndex优化配置应用失败")