"""
Chroma 向量存储
基于 Chroma 向量数据库的专用实现
提供高性能的向量存储和检索功能
"""

import logging
import time
from typing import Dict, Any, List, Optional, Union
from pathlib import Path
import uuid
import json

# 尝试导入 Chroma，如果失败则提供降级处理
try:
    import chromadb
    from chromadb.config import Settings
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False
    logging.warning("Chroma 依赖未安装，将使用模拟实现")

# 导入增强的ChromaDB向量存储
try:
    from services.knowledge_base.enhanced_chroma_vector_store import EnhancedChromaVectorStore
    ENHANCED_CHROMA_AVAILABLE = True
except ImportError:
    ENHANCED_CHROMA_AVAILABLE = False


class ChromaVectorStore:
    """
    Chroma 向量存储
    提供基于 Chroma 的向量存储和检索功能
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        """初始化 Chroma 向量存储"""
        self.config = config or {}
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # 配置参数
        self.host = self.config.get('host', 'localhost')
        self.port = self.config.get('port', 8000)
        self.collection_name = self.config.get('collection_name', 'documents')
        self.database_path = self.config.get('database_path', './chroma_db')
        self.distance_function = self.config.get('distance_function', 'cosine')
        
        # Chroma 客户端
        self.client = None
        self.collection = None
        
        # 增强的ChromaDB向量存储
        self.enhanced_store = None
        
        # 降级模式标志
        self.fallback_mode = not CHROMA_AVAILABLE
        
        # 尝试使用增强的ChromaDB向量存储
        if ENHANCED_CHROMA_AVAILABLE:
            try:
                self.enhanced_store = EnhancedChromaVectorStore(self.config)
                self.client = self.enhanced_store.client
                self.collection = self.enhanced_store.collection
                self.logger.info("使用增强的ChromaDB向量存储")
                return
            except Exception as e:
                self.logger.warning(f"增强的ChromaDB向量存储初始化失败，使用基本实现: {e}")
        
        if CHROMA_AVAILABLE:
            self._initialize_chroma()
        else:
            self.logger.warning("Chroma 不可用，启用降级模式")
            self._initialize_fallback()
    
    def _initialize_chroma(self):
        """初始化 Chroma 客户端"""
        try:
            # 创建持久化客户端
            self.client = chromadb.PersistentClient(path=self.database_path)
            
            # 获取或创建集合
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": self.distance_function}
            )
            
            self.logger.info(f"Chroma 初始化成功，集合: {self.collection_name}")
            
        except Exception as e:
            self.logger.error(f"Chroma 初始化失败: {e}")
            self.fallback_mode = True
            self._initialize_fallback()
    
    def _initialize_fallback(self):
        """初始化降级模式"""
        self.logger.info("启用 Chroma 降级模式")
        # 在降级模式下，使用内存存储
        self.fallback_storage = {}
        self.fallback_metadata = {}
    
    def store_vector(self, vector_id: str, vector: List[float], metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        存储向量
        
        Args:
            vector_id: 向量ID
            vector: 向量数据
            metadata: 元数据
            
        Returns:
            Dict[str, Any]: 存储结果
        """
        start_time = time.time()
        
        try:
            # 尝试使用增强的ChromaDB向量存储
            if self.enhanced_store:
                # 创建LlamaIndex Document
                from llama_index.core import Document as LlamaDocument
                doc = LlamaDocument(
                    text=metadata.get('content', '') if metadata else '',
                    metadata=metadata or {},
                    doc_id=vector_id
                )
                
                # 使用增强的ChromaDB向量存储添加文档
                ids = self.enhanced_store.add([doc])
                processing_time = time.time() - start_time
                
                return {
                    'success': True,
                    'vector_id': vector_id,
                    'processing_time': processing_time,
                    'storage_type': 'enhanced_chroma'
                }
            
            if self.fallback_mode:
                return self._store_vector_fallback(vector_id, vector, metadata)
            
            # 添加到 Chroma 集合
            self.collection.add(
                ids=[vector_id],
                embeddings=[vector],
                metadatas=[metadata] if metadata else [{}]
            )
            
            processing_time = time.time() - start_time
            
            return {
                'success': True,
                'vector_id': vector_id,
                'processing_time': processing_time,
                'storage_type': 'chroma'
            }
            
        except Exception as e:
            self.logger.error(f"向量存储失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'vector_id': vector_id
            }
    
    def add_documents(self, documents: List[Any]) -> Dict[str, Any]:
        """
        添加文档到向量存储（兼容LlamaIndex接口）
        
        Args:
            documents: 文档列表
            
        Returns:
            Dict[str, Any]: 操作结果
        """
        start_time = time.time()
        
        try:
            if self.fallback_mode:
                return self._add_documents_fallback(documents)
            
            # 准备批量数据
            ids = []
            embeddings = []
            metadatas = []
            documents_text = []
            
            for doc in documents:
                # 检查文档是否有预定义的ID
                if isinstance(doc, dict) and 'doc_id' in doc:
                    doc_id = doc['doc_id']
                elif hasattr(doc, 'doc_id'):
                    doc_id = doc.doc_id
                else:
                    doc_id = str(uuid.uuid4())
                
                # 提取文档的文本内容
                if isinstance(doc, dict) and 'content' in doc:
                    content = doc['content']
                elif hasattr(doc, 'text'):
                    content = doc.text
                elif hasattr(doc, 'get_content'):
                    content = doc.get_content()
                else:
                    content = str(doc)
                
                # 提取元数据
                if isinstance(doc, dict) and 'metadata' in doc:
                    metadata = doc['metadata']
                elif hasattr(doc, 'metadata'):
                    metadata = doc.metadata
                else:
                    metadata = {}
                
                ids.append(doc_id)
                documents_text.append(content)
                metadatas.append(metadata)
            
            # 使用embedding模型生成向量（这里需要根据实际的embedding模型调整）
            # 暂时使用随机向量作为占位符
            import numpy as np
            embedding_dim = self.config.get('embedding_dim', 1536)
            embeddings = np.random.random((len(documents), embedding_dim)).tolist()
            
            # 批量添加到 Chroma（确保元数据不为空）
            # ChromaDB要求元数据不能为空字典，所以我们添加一个默认字段
            safe_metadatas = []
            for metadata in metadatas:
                if not metadata:
                    safe_metadatas.append({"source": "unknown"})
                else:
                    safe_metadatas.append(metadata)
            
            self.collection.add(
                ids=ids,
                embeddings=embeddings,
                metadatas=safe_metadatas,
                documents=documents_text
            )
            
            processing_time = time.time() - start_time
            
            return {
                'success': True,
                'added_count': len(documents),
                'processing_time': processing_time,
                'storage_type': 'chroma'
            }
            
        except Exception as e:
            self.logger.error(f"添加文档失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'added_count': 0
            }
    
    def store_vectors(self, vectors_data: List[tuple]) -> List[Dict[str, Any]]:
        """
        批量存储向量
        
        Args:
            vectors_data: 向量数据列表，格式为 (id, vector, metadata)
            
        Returns:
            List[Dict[str, Any]]: 存储结果列表
        """
        start_time = time.time()
        results = []
        
        try:
            if self.fallback_mode:
                return self._store_vectors_fallback(vectors_data)
            
            # 准备批量数据
            ids = []
            embeddings = []
            metadatas = []
            
            for vector_id, vector, metadata in vectors_data:
                ids.append(vector_id)
                embeddings.append(vector)
                metadatas.append(metadata if metadata else {})
            
            # 批量添加到 Chroma
            self.collection.add(
                ids=ids,
                embeddings=embeddings,
                metadatas=metadatas
            )
            
            processing_time = time.time() - start_time
            batch_size = len(vectors_data)
            
            for i, (vector_id, _, _) in enumerate(vectors_data):
                results.append({
                    'success': True,
                    'vector_id': vector_id,
                    'processing_time': processing_time / batch_size,
                    'storage_type': 'chroma'
                })
            
            self.logger.info(f"批量存储完成: {batch_size} 个向量")
            return results
            
        except Exception as e:
            self.logger.error(f"批量向量存储失败: {e}")
            return [{'success': False, 'error': str(e)} for _ in vectors_data]
    
    def retrieve_vector(self, vector_id: str) -> Optional[Dict[str, Any]]:
        """
        检索向量
        
        Args:
            vector_id: 向量ID
            
        Returns:
            Optional[Dict[str, Any]]: 向量数据，如果不存在返回None
        """
        try:
            if self.fallback_mode:
                return self._retrieve_vector_fallback(vector_id)
            
            # 从 Chroma 检索
            results = self.collection.get(
                ids=[vector_id],
                include=['embeddings', 'metadatas', 'documents']
            )
            
            if not results['ids']:
                return None
            
            return {
                'id': results['ids'][0],
                'vector': results['embeddings'][0],
                'metadata': results['metadatas'][0] if results['metadatas'] else {},
                'document': results['documents'][0] if results['documents'] else None
            }
            
        except Exception as e:
            self.logger.error(f"向量检索失败: {e}")
            return None
    
    def search_similar_vectors(self, query_vector: List[float], top_k: int = 5, 
                              metadata_filter: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        搜索相似向量
        
        Args:
            query_vector: 查询向量
            top_k: 返回结果数量
            metadata_filter: 元数据过滤器
            
        Returns:
            List[Dict[str, Any]]: 相似向量列表
        """
        start_time = time.time()
        
        try:
            if self.fallback_mode:
                return self._search_similar_vectors_fallback(query_vector, top_k, metadata_filter)
            
            # 构建查询参数
            query_params = {
                'query_embeddings': [query_vector],
                'n_results': top_k,
                'include': ['metadatas', 'documents', 'distances']
            }
            
            if metadata_filter:
                query_params['where'] = metadata_filter
            
            # 执行相似性搜索
            results = self.collection.query(**query_params)
            
            # 格式化结果
            formatted_results = []
            for i in range(len(results['ids'][0])):
                document_content = results['documents'][0][i] if results['documents'][0] else None
                formatted_results.append({
                    'id': results['ids'][0][i],
                    'score': 1.0 - results['distances'][0][i],  # 转换为相似度分数
                    'metadata': results['metadatas'][0][i] if results['metadatas'][0] else {},
                    'document': document_content,
                    'content': document_content,  # 添加 'content' 字段以兼容测试
                    'distance': results['distances'][0][i]
                })
            
            search_time = time.time() - start_time
            
            self.logger.debug(f"相似性搜索完成: {len(formatted_results)} 个结果，耗时: {search_time:.3f}s")
            return formatted_results
            
        except Exception as e:
            self.logger.error(f"相似性搜索失败: {e}")
            return []
    
    def delete_vector(self, vector_id: str) -> bool:
        """
        删除向量
        
        Args:
            vector_id: 向量ID
            
        Returns:
            bool: 删除是否成功
        """
        try:
            if self.fallback_mode:
                return self._delete_vector_fallback(vector_id)
            
            # 从 Chroma 删除
            self.collection.delete(ids=[vector_id])
            return True
            
        except Exception as e:
            self.logger.error(f"向量删除失败: {e}")
            return False
    
    def delete_vectors_by_metadata(self, metadata_filter: Dict[str, Any]) -> bool:
        """
        根据元数据删除向量
        
        Args:
            metadata_filter: 元数据过滤器
            
        Returns:
            bool: 删除是否成功
        """
        try:
            if self.fallback_mode:
                return self._delete_vectors_by_metadata_fallback(metadata_filter)
            
            # 从 Chroma 删除
            self.collection.delete(where=metadata_filter)
            return True
            
        except Exception as e:
            self.logger.error(f"批量删除向量失败: {e}")
            return False
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """
        获取集合统计信息
        
        Returns:
            Dict[str, Any]: 统计信息
        """
        try:
            if self.fallback_mode:
                return self._get_collection_stats_fallback()
            
            # 获取集合信息
            collection_info = self.collection.get()
            
            return {
                'total_vectors': len(collection_info['ids']),
                'collection_name': self.collection_name,
                'distance_function': self.distance_function,
                'metadata': self.collection.metadata,
                'storage_type': 'chroma'
            }
            
        except Exception as e:
            self.logger.error(f"获取集合统计失败: {e}")
            return {
                'total_vectors': 0,
                'collection_name': self.collection_name,
                'storage_type': 'chroma',
                'error': str(e)
            }
    
    def update_vector(self, vector_id: str, vector: List[float] = None, 
                     metadata: Dict[str, Any] = None) -> bool:
        """
        更新向量
        
        Args:
            vector_id: 向量ID
            vector: 新的向量数据（可选）
            metadata: 新的元数据（可选）
            
        Returns:
            bool: 更新是否成功
        """
        try:
            if self.fallback_mode:
                return self._update_vector_fallback(vector_id, vector, metadata)
            
            # 准备更新数据
            update_data = {}
            
            if vector is not None:
                update_data['embeddings'] = [vector]
            
            if metadata is not None:
                update_data['metadatas'] = [metadata]
            
            if update_data:
                self.collection.update(
                    ids=[vector_id],
                    **update_data
                )
            
            return True
            
        except Exception as e:
            self.logger.error(f"向量更新失败: {e}")
            return False
    
    def clear_collection(self) -> bool:
        """
        清空集合
        
        Returns:
            bool: 清空是否成功
        """
        try:
            if self.fallback_mode:
                return self._clear_collection_fallback()
            
            # 清空集合
            self.collection.delete()
            return True
            
        except Exception as e:
            self.logger.error(f"清空集合失败: {e}")
            return False
    
    # 降级模式实现
    def _store_vector_fallback(self, vector_id: str, vector: List[float], metadata: Dict[str, Any]) -> Dict[str, Any]:
        """降级模式：存储向量"""
        self.fallback_storage[vector_id] = vector
        self.fallback_metadata[vector_id] = metadata or {}
        return {
            'success': True,
            'vector_id': vector_id,
            'storage_type': 'fallback'
        }
    
    def _store_vectors_fallback(self, vectors_data: List[tuple]) -> List[Dict[str, Any]]:
        """降级模式：批量存储向量"""
        results = []
        for vector_id, vector, metadata in vectors_data:
            result = self._store_vector_fallback(vector_id, vector, metadata)
            results.append(result)
        return results
    
    def _retrieve_vector_fallback(self, vector_id: str) -> Optional[Dict[str, Any]]:
        """降级模式：检索向量"""
        if vector_id not in self.fallback_storage:
            return None
        
        return {
            'id': vector_id,
            'vector': self.fallback_storage[vector_id],
            'metadata': self.fallback_metadata.get(vector_id, {}),
            'storage_type': 'fallback'
        }
    
    def _search_similar_vectors_fallback(self, query_vector: List[float], top_k: int, 
                                       metadata_filter: Dict[str, Any]) -> List[Dict[str, Any]]:
        """降级模式：相似性搜索"""
        import numpy as np
        
        if not self.fallback_storage:
            return []
        
        # 计算余弦相似度
        query_array = np.array(query_vector)
        results = []
        
        for vector_id, vector_data in self.fallback_storage.items():
            # 检查元数据过滤
            if metadata_filter:
                metadata = self.fallback_metadata.get(vector_id, {})
                if not self._match_metadata(metadata, metadata_filter):
                    continue
            
            vector_array = np.array(vector_data)
            
            # 计算余弦相似度
            cosine_similarity = np.dot(query_array, vector_array) / (
                np.linalg.norm(query_array) * np.linalg.norm(vector_array)
            )
            
            # 获取文档内容（在降级模式下，我们可能没有存储原始文档内容）
            # 尝试从元数据中获取，如果没有则使用空字符串
            metadata = self.fallback_metadata.get(vector_id, {})
            document_content = metadata.get('content', metadata.get('text', ''))
            
            results.append({
                'id': vector_id,
                'score': float(cosine_similarity),
                'metadata': metadata,
                'document': document_content,
                'content': document_content,  # 添加 'content' 字段以兼容测试
                'storage_type': 'fallback'
            })
        
        # 按相似度排序并返回前top_k个
        results.sort(key=lambda x: x['score'], reverse=True)
        return results[:top_k]
    
    def _delete_vector_fallback(self, vector_id: str) -> bool:
        """降级模式：删除向量"""
        if vector_id in self.fallback_storage:
            del self.fallback_storage[vector_id]
            if vector_id in self.fallback_metadata:
                del self.fallback_metadata[vector_id]
            return True
        return False
    
    def _delete_vectors_by_metadata_fallback(self, metadata_filter: Dict[str, Any]) -> bool:
        """降级模式：根据元数据删除向量"""
        deleted_count = 0
        vector_ids_to_delete = []
        
        for vector_id, metadata in self.fallback_metadata.items():
            if self._match_metadata(metadata, metadata_filter):
                vector_ids_to_delete.append(vector_id)
        
        for vector_id in vector_ids_to_delete:
            self._delete_vector_fallback(vector_id)
            deleted_count += 1
        
        self.logger.info(f"降级模式删除了 {deleted_count} 个向量")
        return deleted_count > 0
    
    def _get_collection_stats_fallback(self) -> Dict[str, Any]:
        """降级模式：获取集合统计"""
        return {
            'total_vectors': len(self.fallback_storage),
            'collection_name': self.collection_name,
            'storage_type': 'fallback'
        }
    
    def _update_vector_fallback(self, vector_id: str, vector: List[float], metadata: Dict[str, Any]) -> bool:
        """降级模式：更新向量"""
        if vector_id not in self.fallback_storage:
            return False
        
        if vector is not None:
            self.fallback_storage[vector_id] = vector
        
        if metadata is not None:
            self.fallback_metadata[vector_id] = metadata
        
        return True
    
    def _add_documents_fallback(self, documents: List[Any]) -> Dict[str, Any]:
        """降级模式：添加文档"""
        added_count = 0
        for doc in documents:
            # 检查文档是否有预定义的ID
            if isinstance(doc, dict) and 'doc_id' in doc:
                doc_id = doc['doc_id']
            elif hasattr(doc, 'doc_id'):
                doc_id = doc.doc_id
            else:
                doc_id = str(uuid.uuid4())
            
            # 提取文档内容
            if isinstance(doc, dict) and 'content' in doc:
                content = doc['content']
            elif hasattr(doc, 'text'):
                content = doc.text
            elif hasattr(doc, 'get_content'):
                content = doc.get_content()
            else:
                content = str(doc)
            
            # 提取元数据
            if isinstance(doc, dict) and 'metadata' in doc:
                metadata = doc['metadata']
            elif hasattr(doc, 'metadata'):
                metadata = doc.metadata
            else:
                metadata = {}
            
            # 确保元数据中包含文档内容，以便搜索时可以返回
            if 'content' not in metadata and 'text' not in metadata:
                metadata['content'] = content
            
            # 生成随机向量
            import numpy as np
            embedding_dim = self.config.get('embedding_dim', 1536)
            vector = np.random.random(embedding_dim).tolist()
            
            # 存储到降级模式
            self.fallback_storage[doc_id] = vector
            self.fallback_metadata[doc_id] = metadata
            
            added_count += 1
        
        return {
            'success': True,
            'added_count': added_count,
            'storage_type': 'fallback'
        }
    
    def delete_documents(self, document_ids: List[str]) -> Dict[str, Any]:
        """
        删除文档（兼容LlamaIndex接口）
        
        Args:
            document_ids: 文档ID列表
            
        Returns:
            Dict[str, Any]: 删除结果
        """
        start_time = time.time()
        
        try:
            if self.fallback_mode:
                return self._delete_documents_fallback(document_ids)
            
            # 从 Chroma 删除
            self.collection.delete(ids=document_ids)
            
            processing_time = time.time() - start_time
            
            return {
                'success': True,
                'deleted_count': len(document_ids),
                'processing_time': processing_time,
                'storage_type': 'chroma'
            }
            
        except Exception as e:
            self.logger.error(f"文档删除失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'deleted_count': 0
            }
    
    def search(self, query: str, top_k: int = 5, **kwargs) -> List[Dict[str, Any]]:
        """
        搜索接口（兼容LlamaIndex）
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            
        Returns:
            List[Dict[str, Any]]: 搜索结果
        """
        # 生成查询向量（这里使用随机向量作为占位符）
        import numpy as np
        embedding_dim = self.config.get('embedding_dim', 1536)
        query_vector = np.random.random(embedding_dim).tolist()
        
        return self.search_similar_vectors(query_vector, top_k, **kwargs)
    
    def _delete_documents_fallback(self, document_ids: List[str]) -> Dict[str, Any]:
        """降级模式：删除文档"""
        deleted_count = 0
        for doc_id in document_ids:
            if self._delete_vector_fallback(doc_id):
                deleted_count += 1
        
        return {
            'success': True,
            'deleted_count': deleted_count,
            'storage_type': 'fallback'
        }
    
    def _clear_collection_fallback(self) -> bool:
        """降级模式：清空集合"""
        self.fallback_storage.clear()
        self.fallback_metadata.clear()
        return True
    
    def _match_metadata(self, metadata: Dict[str, Any], filter_dict: Dict[str, Any]) -> bool:
        """检查元数据是否匹配过滤器"""
        for key, value in filter_dict.items():
            if key not in metadata or metadata[key] != value:
                return False
        return True
    
    def close(self):
        """关闭连接"""
        if self.client and hasattr(self.client, 'close'):
            self.client.close()
        self.logger.info("Chroma 连接已关闭")


# 使用示例
if __name__ == "__main__":
    # 创建配置
    config = {
        'host': 'localhost',
        'port': 8000,
        'collection_name': 'test_collection',
        'database_path': './test_chroma_db'
    }
    
    # 创建向量存储
    vector_store = ChromaVectorStore(config)
    
    print("ChromaVectorStore 初始化完成")
    print(f"降级模式: {vector_store.fallback_mode}")
    
    # 测试基本功能
    if not vector_store.fallback_mode:
        print("Chroma 可用，测试基本功能...")
        
        # 测试向量存储
        test_vector = [0.1, 0.2, 0.3, 0.4, 0.5]
        test_metadata = {'source': 'test', 'type': 'test'}
        
        store_result = vector_store.store_vector('test_1', test_vector, test_metadata)
        print(f"存储结果: {store_result}")
        
        # 测试向量检索
        retrieved_vector = vector_store.retrieve_vector('test_1')
        print(f"检索结果: {retrieved_vector}")
        
        # 测试相似性搜索
        search_results = vector_store.search_similar_vectors(test_vector, top_k=1)
        print(f"搜索结果: {search_results}")
        
        # 获取统计信息
        stats = vector_store.get_collection_stats()
        print(f"集合统计: {stats}")
        
        # 关闭连接
        vector_store.close()
    else:
        print("Chroma 不可用，使用降级模式")