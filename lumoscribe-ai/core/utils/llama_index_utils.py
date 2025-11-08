"""
LlamaIndex导入工具模块
提供统一的导入处理，解决不同版本间的兼容性问题
"""

import logging
from typing import Optional, Any

# 配置日志
logger = logging.getLogger(__name__)

# 全局变量，用于跟踪导入状态
LLAMA_INDEX_AVAILABLE = False
CHROMA_VECTOR_STORE_AVAILABLE = False

# 初始化状态跟踪
_OLLAMA_INITIALIZED = False

def safe_import_chroma_vector_store():
    """安全导入ChromaVectorStore"""
    global CHROMA_VECTOR_STORE_AVAILABLE
    
    # 如果已经导入过，直接返回缓存的类
    if CHROMA_VECTOR_STORE_AVAILABLE and hasattr(safe_import_chroma_vector_store, '_cached_chroma_store'):
        logger.debug("使用缓存的 ChromaVectorStore")
        return safe_import_chroma_vector_store._cached_chroma_store
    
    # 尝试多种导入路径
    import_paths = [
        # 根据项目使用的 llama-index-vector-stores-chroma 包
        "llama_index.vector_stores.chroma",
        "llama_index.vector_stores",
        # 降级路径（如果上述路径不可用）
        "llama_index.core.vector_stores.chroma"
    ]
    
    for import_path in import_paths:
        try:
            if import_path == "llama_index.vector_stores.chroma":
                # 直接导入正确的类
                from llama_index.vector_stores.chroma import ChromaVectorStore
            elif import_path == "llama_index.vector_stores":
                # 从模块中导入
                from llama_index.vector_stores.chroma import ChromaVectorStore
            elif import_path == "llama_index.core.vector_stores.chroma":
                # 从旧路径导入
                from llama_index.core.vector_stores.chroma import ChromaVectorStore
            else:
                # 通用方法
                module_path, class_name = import_path.rsplit('.', 1)
                module = __import__(module_path, fromlist=[class_name])
                ChromaVectorStore = getattr(module, class_name)
            
            CHROMA_VECTOR_STORE_AVAILABLE = True
            # 缓存导入的类
            safe_import_chroma_vector_store._cached_chroma_store = ChromaVectorStore
            logger.info(f"成功从 {import_path} 导入 ChromaVectorStore")
            return ChromaVectorStore
            
        except (ImportError, AttributeError) as e:
            logger.debug(f"从 {import_path} 导入失败: {e}")
            continue
    
    CHROMA_VECTOR_STORE_AVAILABLE = False
    logger.error("无法导入 ChromaVectorStore")
    return None

def safe_import_llama_index_core():
    """安全导入llama_index.core"""
    global LLAMA_INDEX_AVAILABLE, _OLLAMA_INITIALIZED
    
    # 如果已经导入过，直接返回缓存的模块
    if LLAMA_INDEX_AVAILABLE and hasattr(safe_import_llama_index_core, '_cached_core'):
        logger.debug("使用缓存的 llama_index.core")
        return safe_import_llama_index_core._cached_core
    
    try:
        # 先导入LlamaIndex核心模块
        from llama_index.core import (
            VectorStoreIndex,
            Document,
            Settings,
            StorageContext
        )
        
        # 只在第一次导入时设置Ollama模型
        if not _OLLAMA_INITIALIZED:
            # 在导入LlamaIndex之前，先设置环境变量
            import os
            import sys
            
            # 从项目配置中获取Ollama设置
            try:
                from core.config.settings import OLLAMA_API_BASE, OLLAMA_MODEL, OLLAMA_EMBEDDING_MODEL
            except ImportError:
                # 如果无法导入配置，使用默认值
                OLLAMA_API_BASE = "http://localhost:11434"
                OLLAMA_MODEL = "qwen3:4b"
                OLLAMA_EMBEDDING_MODEL = "bge-m3:latest"
                logger.warning("无法导入项目配置，使用默认Ollama设置")
            
            # 设置环境变量，防止LlamaIndex自动使用OpenAI
            os.environ['OPENAI_API_KEY'] = 'dummy_key_to_prevent_auto_init'
            
            logger.info("准备设置Ollama模型")
            
            # 清除环境变量中的OpenAI API密钥
            if 'OPENAI_API_KEY' in os.environ:
                del os.environ['OPENAI_API_KEY']
            
            # 尝试导入并设置Ollama相关模块
            try:
                from llama_index.llms.ollama import Ollama
                from llama_index.embeddings.ollama import OllamaEmbedding
                
                # 尝试使用Ollama作为默认LLM，使用项目配置中的模型
                Settings.llm = Ollama(
                    model=OLLAMA_MODEL,
                    base_url=OLLAMA_API_BASE,
                    request_timeout=60.0
                )
                # 确保Ollama嵌入模型使用正确的API端点
                embed_base_url = OLLAMA_API_BASE
                if embed_base_url.endswith('/v1'):
                    embed_base_url = embed_base_url[:-3]  # 移除 /v1 后缀
                
                Settings.embed_model = OllamaEmbedding(
                    model_name=OLLAMA_EMBEDDING_MODEL,
                    base_url=embed_base_url,
                    request_timeout=60.0
                )
                logger.info(f"成功设置Ollama作为默认LLM({OLLAMA_MODEL})和嵌入模型({OLLAMA_EMBEDDING_MODEL})")
                logger.info(f"Ollama嵌入模型API端点: {embed_base_url}")
                
                # 标记为已初始化
                _OLLAMA_INITIALIZED = True
                
            except ImportError as e:
                logger.warning(f"Ollama模块不可用: {e}")
            except Exception as e:
                logger.warning(f"设置Ollama失败: {e}")
        else:
            logger.debug("Ollama模型已初始化，跳过重复设置")
        
        LLAMA_INDEX_AVAILABLE = True
        logger.info("成功导入 llama_index.core")
        
        # 缓存导入的模块
        core_modules = {
            'VectorStoreIndex': VectorStoreIndex,
            'Document': Document,
            'Settings': Settings,
            'StorageContext': StorageContext
        }
        safe_import_llama_index_core._cached_core = core_modules
        
        return core_modules
    except ImportError as e:
        LLAMA_INDEX_AVAILABLE = False
        logger.error(f"导入 llama_index.core 失败: {e}")
        return None
    except Exception as e:
        LLAMA_INDEX_AVAILABLE = False
        logger.error(f"导入 llama_index_core 时发生意外错误: {e}")
        return None

def get_llama_index_import_status():
    """获取LlamaIndex导入状态"""
    return {
        'llama_index_available': LLAMA_INDEX_AVAILABLE,
        'chroma_vector_store_available': CHROMA_VECTOR_STORE_AVAILABLE
    }

# 尝试导入
ChromaVectorStore = safe_import_chroma_vector_store()
llama_index_core = safe_import_llama_index_core()

# 导出常用组件
if llama_index_core:
    VectorStoreIndex = llama_index_core.get('VectorStoreIndex')
    Document = llama_index_core.get('Document')
    Settings = llama_index_core.get('Settings')
    StorageContext = llama_index_core.get('StorageContext')