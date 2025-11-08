"""
LlamaIndex初始化脚本
在应用启动时初始化LlamaIndex全局配置
"""

import logging
import os
from typing import Dict, Any, Optional

# 导入配置模块
try:
    from .llamaindex_settings import init_llamaindex_settings, get_llamaindex_config
    from .settings import settings
    LLAMAINDEX_CONFIG_AVAILABLE = True
except ImportError:
    LLAMAINDEX_CONFIG_AVAILABLE = False

logger = logging.getLogger(__name__)


def load_config_from_env() -> Dict[str, Any]:
    """从环境变量加载配置"""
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


def load_config_from_settings() -> Dict[str, Any]:
    """从应用设置加载配置"""
    if not hasattr(settings, 'LLAMAINDEX'):
        return {}
    
    return settings.LLAMAINDEX


def initialize_llamaindex() -> bool:
    """初始化LlamaIndex全局配置"""
    if not LLAMAINDEX_CONFIG_AVAILABLE:
        logger.warning("LlamaIndex配置模块不可用，跳过初始化")
        return False
    
    try:
        # 加载配置
        env_config = load_config_from_env()
        settings_config = load_config_from_settings()
        
        # 合并配置，环境变量优先
        config = {**settings_config, **env_config}
        
        # 如果没有配置，使用默认配置
        if not config:
            logger.info("未找到LlamaIndex配置，使用默认配置")
            config = {
                "embed_model_name": "bge-m3:latest",
                "embed_model_base_url": "http://localhost:11434",
                "llm_model_name": "qwen3:4b",
                "llm_base_url": "http://localhost:11434",
                "llm_temperature": 0.7,
                "llm_max_tokens": 2048,
                "chunk_size": 1000,
                "chunk_overlap": 200,
                "similarity_top_k": 10,
                "similarity_threshold": 0.7,
                "cache_enabled": True,
                "cache_redis_url": "redis://localhost:6379",
                "cache_ttl": 3600,
                "token_counter_enabled": True
            }
        
        # 初始化LlamaIndex设置
        success = init_llamaindex_settings(config)
        
        if success:
            logger.info("LlamaIndex全局配置初始化成功")
            
            # 打印配置摘要
            global_config = get_llamaindex_config()
            if global_config:
                logger.info(f"LlamaIndex配置摘要:")
                logger.info(f"  嵌入模型: {global_config.embed_model_name}")
                logger.info(f"  LLM模型: {global_config.llm_model_name}")
                logger.info(f"  分块大小: {global_config.chunk_size}")
                logger.info(f"  相似度Top K: {global_config.similarity_top_k}")
                logger.info(f"  缓存启用: {global_config.cache_enabled}")
                logger.info(f"  Token计数器启用: {global_config.token_counter_enabled}")
        else:
            logger.error("LlamaIndex全局配置初始化失败")
        
        return success
        
    except Exception as e:
        logger.error(f"初始化LlamaIndex配置时出错: {e}")
        return False


def get_token_usage() -> Optional[Dict[str, int]]:
    """获取Token使用情况"""
    if not LLAMAINDEX_CONFIG_AVAILABLE:
        return None
    
    try:
        global_config = get_llamaindex_config()
        if global_config:
            return global_config.get_token_usage()
    except Exception as e:
        logger.error(f"获取Token使用情况时出错: {e}")
    
    return None


def reset_token_usage() -> bool:
    """重置Token使用计数"""
    if not LLAMAINDEX_CONFIG_AVAILABLE:
        return False
    
    try:
        global_config = get_llamaindex_config()
        if global_config:
            global_config.reset_token_usage()
            logger.info("Token使用计数已重置")
            return True
    except Exception as e:
        logger.error(f"重置Token使用计数时出错: {e}")
    
    return False


# 使用示例
if __name__ == "__main__":
    import logging
    
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 初始化LlamaIndex
    if initialize_llamaindex():
        print("LlamaIndex初始化成功")
        
        # 获取Token使用情况
        token_usage = get_token_usage()
        if token_usage:
            print(f"Token使用情况: {token_usage}")
    else:
        print("LlamaIndex初始化失败")