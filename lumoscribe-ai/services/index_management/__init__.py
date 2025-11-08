"""
索引管理系统
基于Unstructured + LlamaIndex + LangChain 1.0三层架构
实现向量索引、全文索引和元数据索引的统一管理
"""

from .vector_index_manager import VectorIndexManager, VectorIndexConfig, IndexStats, IndexOperationResult
from .fulltext_index_manager import FullTextIndexManager, FullTextIndexConfig, FullTextIndexStats, SearchQuery, SearchResult
from .metadata_index_manager import SimplifiedMetadataIndexManager, MetadataIndexConfig, MetadataIndexStats, MetadataQuery, MetadataResult
from .hybrid_query_processor import SimplifiedHybridQueryProcessor, HybridQueryConfig, HybridQueryResult, SearchResults

__all__ = [
    # 向量索引管理
    'VectorIndexManager',
    'VectorIndexConfig',
    'IndexStats',
    'IndexOperationResult',
    
    # 全文索引管理
    'FullTextIndexManager',
    'FullTextIndexConfig',
    'FullTextIndexStats',
    'SearchQuery',
    'SearchResult',
    
    # 元数据索引管理
    'SimplifiedMetadataIndexManager',
    'MetadataIndexConfig',
    'MetadataIndexStats',
    'MetadataQuery',
    'MetadataResult',
    
    # 混合查询处理
    'SimplifiedHybridQueryProcessor',
    'HybridQueryConfig',
    'HybridQueryResult',
    'SearchResults'
]