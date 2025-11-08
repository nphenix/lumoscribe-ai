"""
LlamaIndex全局配置模块
实现LlamaIndex推荐的Settings全局配置模式
"""

import logging
from typing import Optional, Dict, Any
from dataclasses import dataclass

# 使用安全导入工具
try:
    from core.utils.llama_index_utils import safe_import_llama_index_core, get_llama_index_import_status
    llama_index_core = safe_import_llama_index_core()
    import_status = get_llama_index_import_status()
    
    if llama_index_core:
        Settings = llama_index_core.get('Settings')
        LLAMAINDEX_AVAILABLE = True
    else:
        Settings = None
        LLAMAINDEX_AVAILABLE = False
    
    # 尝试直接导入Ollama相关模块
    try:
        from llama_index.embeddings.ollama import OllamaEmbedding
    except ImportError:
        OllamaEmbedding = None
        
    try:
        from llama_index.llms.ollama import Ollama
    except ImportError:
        Ollama = None
    # 尝试导入其他组件
    try:
        from llama_index.core.callbacks import CallbackManager, TokenCountingHandler
    except ImportError:
        CallbackManager = None
        TokenCountingHandler = None
        
    # 在LlamaIndex 0.14.7中，Redis缓存可能需要额外的包或不存在
    # 暂时禁用Redis缓存，避免导入错误
    RedisCache = None
except ImportError:
    Settings = None
    OllamaEmbedding = None
    Ollama = None
    CallbackManager = None
    TokenCountingHandler = None
    RedisCache = None
    LLAMAINDEX_AVAILABLE = False
logger = logging.getLogger(__name__)


@dataclass
class LlamaIndexConfig:
    """LlamaIndex配置类"""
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
    
    # Rerank模型配置
    rerank_enabled: bool = True
    rerank_model_name: str = "qllama/bge-reranker-large:latest"
    rerank_base_url: str = "http://localhost:11434"
    rerank_top_k: int = 5
    rerank_kwargs: Dict[str, Any] = None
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
    
    # GPU加速配置
    use_gpu: bool = True  # 启用GPU加速
    gpu_layers: int = 50  # GPU层数（适用于支持的模型）
    
    def __post_init__(self):
        """初始化后处理"""
        if self.embed_model_kwargs is None:
            self.embed_model_kwargs = {}
        
        if self.llm_kwargs is None:
            self.llm_kwargs = {}
        
        if self.rerank_kwargs is None:
            self.rerank_kwargs = {}
        # 如果启用了GPU加速，添加GPU参数
        if self.use_gpu:
            # 为嵌入模型添加GPU参数
            if 'num_gpu' not in self.embed_model_kwargs:
                self.embed_model_kwargs['num_gpu'] = self.gpu_layers
            
            # 为LLM添加GPU参数
            if 'num_gpu' not in self.llm_kwargs:
                self.llm_kwargs['num_gpu'] = self.gpu_layers
    def apply_settings(self) -> bool:
        """应用配置到LlamaIndex Settings"""
        if not LLAMAINDEX_AVAILABLE:
            logger.warning("LlamaIndex不可用，无法应用配置")
            return False
        
        try:
            # 设置嵌入模型
            if OllamaEmbedding:
                Settings.embed_model = OllamaEmbedding(
                    model_name=self.embed_model_name,
                    base_url=self.embed_model_base_url,
                    request_timeout=60.0,  # 添加60秒超时
                    **self.embed_model_kwargs
                )
                logger.info(f"设置嵌入模型: {self.embed_model_name}")
            
            # 设置LLM
            if Ollama:
                Settings.llm = Ollama(
                    model=self.llm_model_name,
                    base_url=self.llm_base_url,
                    temperature=self.llm_temperature,
                    max_tokens=self.llm_max_tokens,
                    request_timeout=60.0,  # 添加60秒超时
                    **self.llm_kwargs
                )
                logger.info(f"设置LLM: {self.llm_model_name}")
            
            # 设置分块配置
            Settings.chunk_size = self.chunk_size
            Settings.chunk_overlap = self.chunk_overlap
            logger.info(f"设置分块配置: size={self.chunk_size}, overlap={self.chunk_overlap}")
            # 设置回调管理器
            if self.token_counter_enabled:
                token_counter = TokenCountingHandler()
                Settings.callback_manager = CallbackManager([token_counter])
                logger.info("启用Token计数器")
            
            # 设置缓存（当前版本不支持Redis缓存，禁用缓存功能）
            if self.cache_enabled:
                logger.warning("缓存功能已启用，但当前LlamaIndex版本不支持Redis缓存，跳过缓存初始化")
            logger.info("LlamaIndex配置应用成功")
            return True
            
        except Exception as e:
            logger.error(f"应用LlamaIndex配置失败: {e}")
            return False
    def get_token_counter(self) -> Optional[TokenCountingHandler]:
        """获取Token计数器"""
        if not LLAMAINDEX_AVAILABLE or not Settings.callback_manager:
            return None
        for handler in Settings.callback_manager.handlers:
            if isinstance(handler, TokenCountingHandler):
                return handler
        
        return None
    
    def get_token_usage(self) -> Dict[str, int]:
        """获取Token使用情况"""
        token_counter = self.get_token_counter()
        if not token_counter:
            return {}
        
        return {
            "total_embedding_token_count": token_counter.total_embedding_token_count,
            "prompt_llm_token_count": token_counter.prompt_llm_token_count,
            "completion_llm_token_count": token_counter.completion_llm_token_count,
            "total_llm_token_count": token_counter.total_llm_token_count
        }
    
    def reset_token_usage(self):
        """重置Token使用计数"""
        token_counter = self.get_token_counter()
        if token_counter:
            token_counter.reset_counts()
            logger.info("Token使用计数已重置")


# 全局配置实例
_global_config: Optional[LlamaIndexConfig] = None
_config_applied: bool = False  # 跟踪配置是否已应用

def get_llamaindex_config() -> Optional[LlamaIndexConfig]:
    """获取全局LlamaIndex配置"""
    return _global_config


def set_llamaindex_config(config: LlamaIndexConfig) -> bool:
    """设置全局LlamaIndex配置"""
    global _global_config, _config_applied
    
    # 如果配置已应用且配置相同，跳过重复应用
    if _config_applied and _global_config and config and (
        config.embed_model_name == _global_config.embed_model_name and
        config.llm_model_name == _global_config.llm_model_name and
        config.embed_model_base_url == _global_config.embed_model_base_url and
        config.llm_base_url == _global_config.llm_base_url
    ):
        logger.debug("LlamaIndex配置已应用，跳过重复设置")
        return True
    
    _global_config = config
    result = config.apply_settings()
    if result:
        _config_applied = True
    return result


def init_llamaindex_settings(config_dict: Dict[str, Any] = None) -> bool:
    """初始化LlamaIndex设置"""
    if config_dict is None:
        config_dict = {}
    
    # 如果配置已应用，跳过重复初始化
    if _config_applied and _global_config:
        logger.debug("LlamaIndex设置已初始化，跳过重复初始化")
        return True
    
    # 创建配置实例
    config = LlamaIndexConfig(**config_dict)
    
    # 应用配置
    return set_llamaindex_config(config)


def reset_llamaindex_settings():
    """重置LlamaIndex设置"""
    global _global_config, _config_applied
    _global_config = None
    _config_applied = False
    if LLAMAINDEX_AVAILABLE:
        # 重置Settings到默认值
        Settings.embed_model = None
        Settings.llm = None
        Settings.callback_manager = None
        Settings.cache = None
        Settings.chunk_size = None
        Settings.chunk_overlap = None
        logger.info("LlamaIndex设置已重置")


# 使用示例
if __name__ == "__main__":
    import logging
    
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建配置
    config = LlamaIndexConfig(
        embed_model_name="bge-m3:latest",
        llm_model_name="qwen3:4b",
        chunk_size=1000,
        chunk_overlap=200,
        cache_enabled=True,
        token_counter_enabled=True
    )
    # 应用配置
    if set_llamaindex_config(config):
        print("LlamaIndex配置应用成功")
        # 获取Token使用情况
        token_usage = config.get_token_usage()
        print(f"Token使用情况: {token_usage}")
    else:
        print("LlamaIndex配置应用失败")