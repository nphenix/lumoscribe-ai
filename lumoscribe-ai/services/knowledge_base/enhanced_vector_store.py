#!/usr/bin/env python3
"""
增强的向量存储
基于LlamaIndex最佳实践实现的向量存储，支持混合搜索、MMR和元数据过滤
"""

import logging
import time
import uuid
import json
from typing import Dict, Any, List, Optional, Union
from pathlib import Path

# LlamaIndex相关导入
try:
    from llama_index.core import VectorStoreIndex, Document as LlamaDocument, Settings
    from llama_index.core.vector_stores import (
        VectorStore,
        VectorStoreQuery,
        VectorStoreQueryResult,
        VectorStoreQueryMode,
        MetadataFilters,
        ExactMatchFilter,
        MetadataInfo
    )
    from llama_index.core.schema import TextNode, NodeWithScore
    from llama_index.core.storage.docstore import SimpleDocumentStore
    from llama_index.core.storage.index_store import SimpleIndexStore
    from llama_index.core.storage import StorageContext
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
    class MetadataInfo:
            pass
    class TextNode:
            pass
    class NodeWithScore:
            pass
    class SimpleDocumentStore:
            pass
    class SimpleIndexStore:
            pass
    class StorageContext:
            pass
    Settings = None
    VectorStoreIndex = None
    LlamaDocument = None

# ChromaDB相关导入
try:
    import chromadb
    from chromadb.config import Settings as ChromaSettings
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False

# 导入现有的向量存储
try:
    from services.knowledge_base.chroma_vector_store import ChromaVectorStore
    from services.knowledge_base.enhanced_chroma_vector_store import EnhancedChromaVectorStore
    EXISTING_VECTOR_STORE_AVAILABLE = True
except ImportError:
    EXISTING_VECTOR_STORE_AVAILABLE = False

logger = logging.getLogger(__name__)

class EnhancedVectorStore(VectorStore):
    """
    增强的向量存储
    基于LlamaIndex最佳实践实现的向量存储，支持混合搜索、MMR和元数据过滤
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        """初始化增强的向量存储"""
        self.config = config or {}
        self.logger = logging.getLogger(__name__)
        
        # 配置参数
        self.host = self.config.get('host', 'localhost')
        self.port = self.config.get('port', 8000)
        self.collection_name = self.config.get('collection_name', 'documents')
        self.database_path = self.config.get('database_path', './data/vector_store')
        self.distance_function = self.config.get('distance_function', 'cosine')
        self.embedding_dim = self.config.get('embedding_dim', 1536)
        
        # 混合搜索配置
        self.hybrid_search_enabled = self.config.get('hybrid_search_enabled', True)
        self.mmr_enabled = self.config.get('mmr_enabled', True)
        self.sparse_search_enabled = self.config.get('sparse_search_enabled', True)
        
        # 向量存储组件
        self.client = None
        self.collection = None
        self.vector_store = None
        self.docstore = None
        self.index_store = None
        self.storage_context = None
        
        # 降级模式标志
        self.fallback_mode = not (CHROMA_AVAILABLE and LLAMAINDEX_AVAILABLE)
        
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
            if EXISTING_VECTOR_STORE_AVAILABLE:
                # 使用现有的增强ChromaDB向量存储
                enhanced_store = EnhancedChromaVectorStore(self.config)
                # 确保llamaindex_store属性可用
                if hasattr(enhanced_store, 'llamaindex_store'):
                    self.vector_store = enhanced_store.llamaindex_store
                elif hasattr(enhanced_store, 'vector_store'):
                    self.vector_store = enhanced_store.vector_store
                else:
                    # 降级到基本的LlamaIndex ChromaVectorStore
                    from llama_index.vector_stores.chroma import ChromaVectorStore as LlamaChromaVectorStore
                    self.vector_store = LlamaChromaVectorStore(chroma_collection=self.collection)
            else:
                # 创建基本的LlamaIndex ChromaVectorStore
                from llama_index.vector_stores.chroma import ChromaVectorStore as LlamaChromaVectorStore
                self.vector_store = LlamaChromaVectorStore(chroma_collection=self.collection)
            
            # 创建文档存储和索引存储
            self.docstore = SimpleDocumentStore()
            self.index_store = SimpleIndexStore()
            
            # 创建存储上下文
            self.storage_context = StorageContext.from_defaults(
                vector_store=self.vector_store,
                docstore=self.docstore,
                index_store=self.index_store
            )
            
            self.logger.info(f"增强的向量存储初始化成功，集合: {self.collection_name}")
            
        except Exception as e:
            self.logger.error(f"增强的向量存储初始化失败: {e}")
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
            ids = self.vector_store.add(text_nodes, **add_kwargs)
            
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
            self.vector_store.delete(ref_doc_id, **delete_kwargs)
            self.logger.debug(f"删除了文档节点: {ref_doc_id}")
            
        except Exception as e:
            self.logger.error(f"删除文档节点失败: {e}")
    
    def _delete_fallback(self, ref_doc_id: str, **delete_kwargs) -> None:
        """降级模式：删除文档节点"""
        if ref_doc_id in self.fallback_storage:
            del self.fallback_storage[ref_doc_id]
        if ref_doc_id in self.fallback_metadata:
            del self.fallback_metadata[ref_doc_id]
        if ref_doc_id in self.fallback_documents:
            del self.fallback_documents[ref_doc_id]
    
    def query(self, query: VectorStoreQuery, **query_kwargs) -> VectorStoreQueryResult:
        """查询向量存储"""
        if self.fallback_mode:
            return self._query_fallback(query, **query_kwargs)
        
        try:
            # 确定查询模式
            query_mode = getattr(query, 'mode', VectorStoreQueryMode.DEFAULT)
            
            # 根据查询模式执行不同的查询策略
            if query_mode == VectorStoreQueryMode.HYBRID:
                result = self._query_hybrid(query, **query_kwargs)
            elif query_mode == VectorStoreQueryMode.SPARSE:
                result = self._query_sparse(query, **query_kwargs)
            elif query_mode == VectorStoreQueryMode.MMR:
                result = self._query_mmr(query, **query_kwargs)
            else:
                result = self._query_default(query, **query_kwargs)
            
            self.logger.debug(f"查询返回 {len(result.nodes)} 个结果，模式: {query_mode}")
            return result
            
        except Exception as e:
            self.logger.error(f"查询向量存储失败: {e}")
            return VectorStoreQueryResult(nodes=[])
    
    def _query_hybrid(self, query: VectorStoreQuery, **query_kwargs) -> VectorStoreQueryResult:
        """执行混合查询"""
        try:
            # 混合查询结合向量和关键词搜索
            alpha = query_kwargs.get('alpha', 0.75)  # 向量搜索权重
            
            # 执行向量搜索
            vector_query = VectorStoreQuery(
                query_embedding=query.query_embedding,
                similarity_top_k=query.similarity_top_k,
                mode=VectorStoreQueryMode.DEFAULT,
                filters=query.filters
            )
            vector_result = self.vector_store.query(vector_query)
            
            # 执行稀疏搜索（关键词搜索）
            sparse_query = VectorStoreQuery(
                query_str=query.query_str,
                similarity_top_k=query.similarity_top_k,
                mode=VectorStoreQueryMode.SPARSE,
                filters=query.filters
            )
            sparse_result = self.vector_store.query(sparse_query)
            
            # 合并结果
            combined_nodes = self._combine_hybrid_results(
                vector_result.nodes, 
                sparse_result.nodes, 
                alpha
            )
            
            return VectorStoreQueryResult(nodes=combined_nodes)
            
        except Exception as e:
            self.logger.error(f"混合查询失败: {e}")
            return VectorStoreQueryResult(nodes=[])
    
    def _query_sparse(self, query: VectorStoreQuery, **query_kwargs) -> VectorStoreQueryResult:
        """执行稀疏查询（关键词搜索）"""
        try:
            # 直接使用稀疏模式查询
            sparse_query = VectorStoreQuery(
                query_str=query.query_str,
                similarity_top_k=query.similarity_top_k,
                mode=VectorStoreQueryMode.SPARSE,
                filters=query.filters
            )
            return self.vector_store.query(sparse_query)
            
        except Exception as e:
            self.logger.error(f"稀疏查询失败: {e}")
            return VectorStoreQueryResult(nodes=[])
    
    def _query_mmr(self, query: VectorStoreQuery, **query_kwargs) -> VectorStoreQueryResult:
        """执行MMR查询"""
        try:
            mmr_threshold = query_kwargs.get('mmr_threshold', 0.5)
            
            # 使用MMR模式查询
            mmr_query = VectorStoreQuery(
                query_embedding=query.query_embedding,
                similarity_top_k=query.similarity_top_k,
                mode=VectorStoreQueryMode.MMR,
                filters=query.filters,
                mmr_threshold=mmr_threshold
            )
            return self.vector_store.query(mmr_query)
            
        except Exception as e:
            self.logger.error(f"MMR查询失败: {e}")
            return VectorStoreQueryResult(nodes=[])
    
    def _query_default(self, query: VectorStoreQuery, **query_kwargs) -> VectorStoreQueryResult:
        """执行默认查询（向量搜索）"""
        try:
            # 使用默认模式查询
            default_query = VectorStoreQuery(
                query_embedding=query.query_embedding,
                similarity_top_k=query.similarity_top_k,
                mode=VectorStoreQueryMode.DEFAULT,
                filters=query.filters
            )
            return self.vector_store.query(default_query)
            
        except Exception as e:
            self.logger.error(f"默认查询失败: {e}")
            return VectorStoreQueryResult(nodes=[])
    
    def _combine_hybrid_results(self, vector_nodes: List[NodeWithScore], 
                              sparse_nodes: List[NodeWithScore], 
                              alpha: float = 0.75) -> List[NodeWithScore]:
        """合并混合搜索结果"""
        try:
            # 创建节点ID到分数的映射
            node_scores = {}
            
            # 添加向量搜索结果
            for node in vector_nodes:
                node_id = node.node.id_
                if node_id not in node_scores:
                    node_scores[node_id] = {'node': node, 'vector_score': node.score or 0.0, 'sparse_score': 0.0}
                else:
                    node_scores[node_id]['vector_score'] = node.score or 0.0
            
            # 添加稀疏搜索结果
            for node in sparse_nodes:
                node_id = node.node.id_
                if node_id not in node_scores:
                    node_scores[node_id] = {'node': node, 'vector_score': 0.0, 'sparse_score': node.score or 0.0}
                else:
                    node_scores[node_id]['sparse_score'] = node.score or 0.0
            
            # 计算混合分数
            combined_nodes = []
            for node_id, scores in node_scores.items():
                vector_score = scores['vector_score']
                sparse_score = scores['sparse_score']
                
                # 加权平均
                combined_score = alpha * vector_score + (1 - alpha) * sparse_score
                
                # 创建新的NodeWithScore
                combined_node = NodeWithScore(
                    node=scores['node'].node,
                    score=combined_score
                )
                combined_nodes.append(combined_node)
            
            # 按分数排序
            combined_nodes.sort(key=lambda x: x.score, reverse=True)
            
            return combined_nodes
            
        except Exception as e:
            self.logger.error(f"合并混合搜索结果失败: {e}")
            return vector_nodes  # 降级到向量搜索结果
    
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
            self.vector_store.persist(persist_path, **fs_kwargs)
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
                'embedding_dim': self.embedding_dim,
                'hybrid_search_enabled': self.hybrid_search_enabled,
                'mmr_enabled': self.mmr_enabled,
                'sparse_search_enabled': self.sparse_search_enabled,
                'storage_type': 'enhanced_chroma'
            }
            
        except Exception as e:
            self.logger.error(f"获取集合统计失败: {e}")
            return {
                'total_vectors': 0,
                'collection_name': self.collection_name,
                'storage_type': 'enhanced_chroma',
                'error': str(e)
            }
    
    def _get_collection_stats_fallback(self) -> Dict[str, Any]:
        """降级模式：获取集合统计信息"""
        return {
            'total_vectors': len(self.fallback_storage),
            'collection_name': self.collection_name,
            'hybrid_search_enabled': False,
            'mmr_enabled': False,
            'sparse_search_enabled': False,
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
            
            # 创建向量索引
            index = VectorStoreIndex.from_documents(
                documents,
                storage_context=self.storage_context
            )
            
            self.logger.info(f"创建了包含 {len(documents)} 个文档的向量索引")
            return index
            
        except Exception as e:
            self.logger.error(f"创建向量索引失败: {e}")
            return None
    
    def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        health_info = {
            'storage_type': 'enhanced_chroma',
            'collection_name': self.collection_name,
            'health_status': 'unknown',
            'hybrid_search_enabled': self.hybrid_search_enabled,
            'mmr_enabled': self.mmr_enabled,
            'sparse_search_enabled': self.sparse_search_enabled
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
            
            self.logger.info("增强的向量存储已关闭")
            
        except Exception as e:
            self.logger.warning(f"关闭增强的向量存储时出错: {e}")


# 工厂函数
def create_enhanced_vector_store(config: Dict[str, Any] = None) -> EnhancedVectorStore:
    """创建增强的向量存储"""
    return EnhancedVectorStore(config)


def create_hybrid_vector_store_config(database_path: str = './data/vector_store',
                                 collection_name: str = 'documents',
                                 embedding_dim: int = 1536,
                                 hybrid_search_enabled: bool = True,
                                 mmr_enabled: bool = True,
                                 sparse_search_enabled: bool = True) -> Dict[str, Any]:
    """创建混合向量存储配置"""
    return {
        'database_path': database_path,
        'collection_name': collection_name,
        'embedding_dim': embedding_dim,
        'hybrid_search_enabled': hybrid_search_enabled,
        'mmr_enabled': mmr_enabled,
        'sparse_search_enabled': sparse_search_enabled,
        'distance_function': 'cosine'
    }


# 使用示例
if __name__ == "__main__":
    import logging
    
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建配置
    config = create_hybrid_vector_store_config(
        database_path='./test_enhanced_vector_store',
        collection_name='test_collection',
        hybrid_search_enabled=True,
        mmr_enabled=True,
        sparse_search_enabled=True
    )
    
    # 创建增强的向量存储
    vector_store = create_enhanced_vector_store(config)
    
    print("增强的向量存储初始化完成")
    print(f"降级模式: {vector_store.fallback_mode}")
    
    # 测试基本功能
    if not vector_store.fallback_mode:
        print("ChromaDB和LlamaIndex可用，测试基本功能...")
        
        # 测试健康检查
        health = vector_store.health_check()
        print(f"健康检查: {health}")
        
        # 获取统计信息
        stats = vector_store.get_collection_stats()
        print(f"集合统计: {stats}")
    else:
        print("ChromaDB或LlamaIndex不可用，使用降级模式")