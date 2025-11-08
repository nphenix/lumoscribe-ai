"""
知识库接口
定义知识库操作的标准接口
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional


class KnowledgeBaseInterface(ABC):
    """知识库接口"""
    
    @abstractmethod
    def store_document(self, content: str, metadata: Dict[str, Any] = None) -> str:
        """存储文档到知识库
        
        Args:
            content: 文档内容
            metadata: 文档元数据
            
        Returns:
            str: 文档ID
        """
        pass
    
    @abstractmethod
    def search(self, query: str, top_k: int = 5, filters: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """搜索知识库
        
        Args:
            query: 查询字符串
            top_k: 返回结果数量
            filters: 过滤条件
            
        Returns:
            List[Dict]: 搜索结果列表
        """
        pass
    
    @abstractmethod
    def delete_document(self, doc_id: str) -> bool:
        """删除文档
        
        Args:
            doc_id: 文档ID
            
        Returns:
            bool: 删除是否成功
        """
        pass
    
    @abstractmethod
    def update_document(self, doc_id: str, content: str = None, metadata: Dict[str, Any] = None) -> bool:
        """更新文档
        
        Args:
            doc_id: 文档ID
            content: 新内容
            metadata: 新元数据
            
        Returns:
            bool: 更新是否成功
        """
        pass
    
    def get_document(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """获取文档
        
        Args:
            doc_id: 文档ID
            
        Returns:
            Dict: 文档信息，不存在返回None
        """
        return None
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取知识库统计信息
        
        Returns:
            Dict: 统计信息
        """
        return {
            'total_documents': 0,
            'total_vectors': 0,
            'storage_size': 0
        }
    
    def batch_store_documents(self, documents: List[Dict[str, Any]]) -> List[str]:
        """批量存储文档
        
        Args:
            documents: 文档列表，每个文档包含content和metadata
            
        Returns:
            List[str]: 文档ID列表
        """
        doc_ids = []
        for doc in documents:
            doc_id = self.store_document(
                doc.get('content', ''),
                doc.get('metadata', {})
            )
            doc_ids.append(doc_id)
        return doc_ids
    
    def clear_knowledge_base(self) -> bool:
        """清空知识库
        
        Returns:
            bool: 清空是否成功
        """
        return False