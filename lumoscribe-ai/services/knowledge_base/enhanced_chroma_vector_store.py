"""
增强的ChromaDB向量存储
基于LlamaIndex最佳实践的ChromaDB向量存储实现
"""

import logging
import time
import uuid
import json
from typing import Dict, Any, List, Optional, Union
from pathlib import Path

# LlamaIndex相关导入
try:
    # 使用安全导入工具
    from core.utils.llama_index_utils import safe_import_llama_index_core, safe_import_chroma_vector_store
    
    # 导入核心组件
    llama_index_core = safe_import_llama_index_core()
    if llama_index_core:
        Settings = llama_index_core.get('Settings')
        Document = llama_index_core.get('Document')
        StorageContext = llama_index_core.get('StorageContext')
        VectorStoreIndex = llama_index_core.get('VectorStoreIndex')
    else:
        Settings = None
        Document = None
        StorageContext = None
        VectorStoreIndex = None
    
    # 导入向量存储相关组件
    ChromaVectorStore = safe_import_chroma_vector_store()
    
    # 尝试导入其他组件
    try:
        from llama_index.core.vector_stores import (
            VectorStoreQuery,
            VectorStoreQueryResult
        )
        from llama_index.core.schema import TextNode, NodeWithScore
        
        # 定义VectorStore基类
        class VectorStore:
            pass
            
        LLAMAINDEX_AVAILABLE = True
    except ImportError:
        LLAMAINDEX_AVAILABLE = False
        
        # 创建基本类型以避免导入错误
        class VectorStore:
            pass
            
        class VectorStoreQuery:
            pass
            
        class VectorStoreQueryResult:
            pass
            
        class NodeWithScore:
            pass
            
        class TextNode:
            pass
    
    # 创建LlamaDocument别名
    LlamaDocument = Document
    
except ImportError:
    LLAMAINDEX_AVAILABLE = False
    # 创建基本类型以避免导入错误
    class VectorStore:
        pass
    class VectorStoreQuery:
        pass
    class VectorStoreQueryResult:
        pass
    class NodeWithScore:
        pass
    class TextNode:
        pass
    class LlamaDocument:
        pass
    class LlamaChromaVectorStore:
        pass
    Settings = None
    Document = None
    StorageContext = None
    VectorStoreIndex = None
    ChromaVectorStore = None

# ChromaDB相关导入
try:
    import chromadb
    from chromadb.config import Settings as ChromaSettings
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False

# 导入全局配置
try:
    from core.config.llamaindex_settings import get_llamaindex_config
    LLAMAINDEX_CONFIG_AVAILABLE = True
except ImportError:
    LLAMAINDEX_CONFIG_AVAILABLE = False

logger = logging.getLogger(__name__)


class EnhancedChromaVectorStore(VectorStore):
    """
    增强的ChromaDB向量存储
    基于LlamaIndex最佳实践的ChromaDB向量存储实现
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        """初始化增强的ChromaDB向量存储"""
        self.config = config or {}
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # 配置参数
        self.host = self.config.get('host', 'localhost')
        self.port = self.config.get('port', 8000)
        self.collection_name = self.config.get('collection_name', 'documents')
        self.database_path = self.config.get('database_path', './chroma_db')
        self.distance_function = self.config.get('distance_function', 'cosine')
        
        # ChromaDB客户端和集合
        self.client = None
        self.collection = None
        self.llamaindex_store = None
        
        # 降级模式标志
        self.fallback_mode = not (CHROMA_AVAILABLE and LLAMAINDEX_AVAILABLE and LLAMAINDEX_CONFIG_AVAILABLE)
        
        # 初始化存储
        self._init_storage()
    
    def _init_storage(self):
        """初始化存储"""
        if self.fallback_mode:
            self.logger.warning("ChromaDB或LlamaIndex不可用，启用降级模式")
            self._init_fallback()
            return
        
        try:
            # 创建ChromaDB客户端
            self.client = chromadb.PersistentClient(path=self.database_path)
            
            # 获取或创建集合
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": self.distance_function}
            )
            
            # 创建LlamaIndex ChromaVectorStore适配器
            self.llamaindex_store = ChromaVectorStore(chroma_collection=self.collection)
            
            self.logger.info(f"增强的ChromaDB向量存储初始化成功，集合: {self.collection_name}")
            
        except Exception as e:
            self.logger.error(f"增强的ChromaDB向量存储初始化失败: {e}")
            self.fallback_mode = True
            self._init_fallback()
    
    def _init_fallback(self):
        """初始化降级模式"""
        self.logger.warning("ChromaDB或LlamaIndex不可用，启用降级模式")
        # 在降级模式下，使用内存存储
        self.fallback_storage = {}
        self.fallback_metadata = {}
        self.fallback_documents = {}  # 存储完整的文档对象
    
    def add(self, nodes: List[LlamaDocument], **add_kwargs) -> List[str]:
        """添加文档节点"""
        if self.fallback_mode:
            return self._add_fallback(nodes, **add_kwargs)
        
        try:
            # 转换LlamaIndex Document为TextNode
            text_nodes = []
            for doc in nodes:
                # 创建TextNode
                text_node = TextNode(
                    text=doc.text,
                    metadata=doc.metadata or {},
                    id_=doc.doc_id or str(uuid.uuid4())
                )
                text_nodes.append(text_node)
            
            # 使用LlamaIndex ChromaVectorStore添加节点
            ids = self.llamaindex_store.add(text_nodes, **add_kwargs)
            
            self.logger.debug(f"添加了 {len(nodes)} 个文档节点")
            return ids
            
        except Exception as e:
            self.logger.error(f"添加文档节点失败: {e}")
            return []
    
    def _add_fallback(self, nodes: List[LlamaDocument], **add_kwargs) -> List[str]:
        """降级模式：添加文档节点"""
        ids = []
        for doc in nodes:
            doc_id = doc.doc_id or str(uuid.uuid4())
            self.fallback_storage[doc_id] = doc.text
            self.fallback_metadata[doc_id] = doc.metadata or {}
            self.fallback_documents[doc_id] = doc  # 保存完整的文档对象
            ids.append(doc_id)
        
        return ids
    
    def delete(self, ref_doc_id: str, **delete_kwargs) -> None:
        """删除文档节点"""
        if self.fallback_mode:
            return self._delete_fallback(ref_doc_id, **delete_kwargs)
        
        try:
            # 使用LlamaIndex ChromaVectorStore删除节点
            self.llamaindex_store.delete(ref_doc_id, **delete_kwargs)
            self.logger.debug(f"删除了文档节点: {ref_doc_id}")
            
        except Exception as e:
            self.logger.error(f"删除文档节点失败: {e}")
    
    def _delete_fallback(self, ref_doc_id: str, **delete_kwargs) -> None:
        """降级模式：删除文档节点"""
        if ref_doc_id in self.fallback_storage:
            del self.fallback_storage[ref_doc_id]
        if ref_doc_id in self.fallback_metadata:
            del self.fallback_metadata[ref_doc_id]
    
    def query(self, query: VectorStoreQuery, **query_kwargs) -> VectorStoreQueryResult:
        """查询向量存储"""
        if self.fallback_mode:
            return self._query_fallback(query, **query_kwargs)
        
        try:
            # 使用LlamaIndex ChromaVectorStore查询
            result = self.llamaindex_store.query(query, **query_kwargs)
            
            self.logger.debug(f"查询返回 {len(result.nodes)} 个结果")
            return result
            
        except Exception as e:
            self.logger.error(f"查询向量存储失败: {e}")
            return VectorStoreQueryResult(nodes=[])
    
    def _query_fallback(self, query: VectorStoreQuery, **query_kwargs) -> VectorStoreQueryResult:
        """降级模式：查询向量存储"""
        # 简单的文本匹配查询
        query_str = query.query_str if hasattr(query, 'query_str') else ""
        if not query_str:
            return VectorStoreQueryResult(nodes=[])
        
        results = []
        for doc_id, text in self.fallback_storage.items():
            if query_str.lower() in text.lower():
                # 优先使用保存的完整文档对象
                if doc_id in self.fallback_documents:
                    node = self.fallback_documents[doc_id]
                else:
                    # 创建TextNode
                    node = TextNode(
                        text=text,
                        metadata=self.fallback_metadata.get(doc_id, {}),
                        id_=doc_id
                    )
                
                # 创建NodeWithScore
                node_with_score = NodeWithScore(node=node, score=1.0)
                results.append(node_with_score)
        
        return VectorStoreQueryResult(nodes=results)
    
    def persist(self, persist_path: str, **fs_kwargs) -> None:
        """持久化向量存储"""
        if self.fallback_mode:
            self.logger.warning("降级模式不支持持久化")
            return
        
        try:
            # 使用LlamaIndex ChromaVectorStore持久化
            self.llamaindex_store.persist(persist_path, **fs_kwargs)
            self.logger.info(f"向量存储已持久化到: {persist_path}")
            
        except Exception as e:
            self.logger.error(f"持久化向量存储失败: {e}")
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """获取集合统计信息"""
        if self.fallback_mode:
            return self._get_collection_stats_fallback()
        
        try:
            # 获取ChromaDB集合统计
            count = self.collection.count()
            
            return {
                'total_vectors': count,
                'collection_name': self.collection_name,
                'distance_function': self.distance_function,
                'storage_type': 'chromadb'
            }
            
        except Exception as e:
            self.logger.error(f"获取集合统计失败: {e}")
            return {
                'total_vectors': 0,
                'collection_name': self.collection_name,
                'storage_type': 'chromadb',
                'error': str(e)
            }
    
    def _get_collection_stats_fallback(self) -> Dict[str, Any]:
        """降级模式：获取集合统计信息"""
        return {
            'total_vectors': len(self.fallback_storage),
            'collection_name': self.collection_name,
            'storage_type': 'fallback'
        }
    
    def create_index(self, documents: List[LlamaDocument]) -> VectorStoreIndex:
        """创建向量索引"""
        if self.fallback_mode:
            self.logger.warning("降级模式不支持创建索引")
            return None
        
        try:
            # 添加文档到存储
            self.add(documents)
            
            # 创建存储上下文
            storage_context = StorageContext.from_defaults(vector_store=self)
            
            # 创建向量索引
            index = VectorStoreIndex.from_documents(
                documents,
                storage_context=storage_context
            )
            
            self.logger.info(f"创建了包含 {len(documents)} 个文档的向量索引")
            return index
            
        except Exception as e:
            self.logger.error(f"创建向量索引失败: {e}")
            return None
    
    def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        health_info = {
            'storage_type': 'chromadb',
            'collection_name': self.collection_name,
            'health_status': 'unknown'
        }
        
        if self.fallback_mode:
            health_info['health_status'] = 'degraded'
            health_info['fallback_mode'] = True
            return health_info
        
        try:
            # 检查ChromaDB连接
            self.client.heartbeat()
            health_info['health_status'] = 'healthy'
        except Exception as e:
            health_info['health_status'] = 'degraded'
            health_info['error'] = str(e)
        
        return health_info
    
    def close(self):
        """关闭连接"""
        try:
            if self.client and hasattr(self.client, 'close'):
                self.client.close()
            
            self.logger.info("增强的ChromaDB向量存储已关闭")
            
        except Exception as e:
            self.logger.warning(f"关闭增强的ChromaDB向量存储时出错: {e}")


# 工厂函数
def create_enhanced_chroma_vector_store(config: Dict[str, Any] = None) -> EnhancedChromaVectorStore:
    """创建增强的ChromaDB向量存储"""
    return EnhancedChromaVectorStore(config)


# 使用示例
if __name__ == "__main__":
    import logging
    
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建配置
    config = {
        'database_path': './test_chroma_db',
        'collection_name': 'test_collection',
        'distance_function': 'cosine'
    }
    
    # 创建增强的ChromaDB向量存储
    vector_store = create_enhanced_chroma_vector_store(config)
    
    print("增强的ChromaDB向量存储初始化完成")
    print(f"降级模式: {vector_store.fallback_mode}")
    
    # 测试基本功能
    if not vector_store.fallback_mode:
        print("ChromaDB可用，测试基本功能...")
        
        # 测试健康检查
        health = vector_store.health_check()
        print(f"健康检查: {health}")
        
        # 获取统计信息
        stats = vector_store.get_collection_stats()
        print(f"集合统计: {stats}")
    else:
        print("ChromaDB不可用，使用降级模式")