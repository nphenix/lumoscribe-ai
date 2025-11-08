"""
核心接口模块
定义系统各组件的标准接口
"""

from .document_processing_interface import DocumentProcessingInterface
from .knowledge_base_interface import KnowledgeBaseInterface
from .query_interface import QueryInterface

__all__ = [
    'DocumentProcessingInterface',
    'KnowledgeBaseInterface',
    'QueryInterface'
]