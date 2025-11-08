#!/usr/bin/env python3
"""
完整处理管道
基于Unstructured + LlamaIndex + LangChain 1.0三层架构
实现从文档处理到知识库构建的完整工作流
"""

import logging
import time
import json
from typing import Dict, Any, List, Optional, Union
from pathlib import Path

# 导入相关模块
from services.document_processing.document_type_detector import DocumentTypeDetector
from services.document_processing.structured_processor import StructuredDocumentProcessor
from services.document_processing.scanned_processor import ScannedDocumentProcessor
from services.document_processing.chunker import UnstructuredNativeChunker
from services.knowledge_base.unstructured_vectorizer import UnstructuredDirectVectorizer
from services.knowledge_base.storage_router import SimplifiedKnowledgeBaseStorageRouter
from services.index_management.hybrid_query_processor import SimplifiedHybridQueryProcessor
from services.index_management.enhanced_hybrid_query_processor import (
    EnhancedHybridQueryProcessor,
    HybridSearchConfig,
    create_enhanced_hybrid_query_processor,
    create_hybrid_search_config
)
from services.index_management.vector_index_manager import VectorIndexManager
from services.index_management.fulltext_index_manager import FullTextIndexManager
from services.index_management.metadata_index_manager import SimplifiedMetadataIndexManager

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CompleteProcessingPipeline:
    """
    完整处理管道
    实现从文档输入到知识库查询的端到端处理
    """
    def __init__(self):
        """初始化完整处理管道"""
        self.logger = logging.getLogger(__name__)
        # 确保LlamaIndex配置正确（在初始化其他组件之前）
        self._ensure_llamaindex_config()
        # 初始化各个组件
        self.document_detector = DocumentTypeDetector()
        self.structured_processor = StructuredDocumentProcessor()
        self.scanned_processor = ScannedDocumentProcessor()
        self.chunker = UnstructuredNativeChunker()
        self.vectorizer = UnstructuredDirectVectorizer()
        # 知识库存储组件
        self.storage_router = SimplifiedKnowledgeBaseStorageRouter()
        # 索引管理组件
        self.vector_index_manager = VectorIndexManager()
        
        # 尝试使用Whoosh作为全文索引引擎
        from services.index_management.fulltext_index_manager import FullTextIndexConfig, WHOOSH_AVAILABLE
        if WHOOSH_AVAILABLE:
            fulltext_config = FullTextIndexConfig(index_type="whoosh")
        else:
            fulltext_config = FullTextIndexConfig(index_type="sqlite")
        self.fulltext_index_manager = FullTextIndexManager(fulltext_config)
        self.metadata_index_manager = SimplifiedMetadataIndexManager()
        
        # 查询处理组件
        self.hybrid_query_processor = None  # 懒加载
        self.enhanced_hybrid_query_processor = None  # 增强混合查询处理器
        self.logger.info("CompleteProcessingPipeline 初始化完成")

    def _ensure_llamaindex_config(self):
        """确保LlamaIndex配置已正确设置"""
        try:
            # 使用安全导入工具
            from core.utils.llama_index_utils import safe_import_llama_index_core
            
            # 导入核心组件
            llama_index_core = safe_import_llama_index_core()
            if llama_index_core:
                Settings = llama_index_core.get('Settings')
                
                # 检查是否已设置嵌入模型
                if Settings and Settings.embed_model is None:
                    from core.config.llamaindex_settings import get_llamaindex_config
                    config = get_llamaindex_config()
                    if config:
                        config.apply_settings()
            else:
                self.logger.warning("LlamaIndex不可用，跳过配置检查")
                   
        except ImportError:
            self.logger.warning("无法导入LlamaIndex配置工具，跳过配置检查")
    
    def _get_hybrid_query_processor(self):
        """获取混合查询处理器（懒加载）"""
        if self.hybrid_query_processor is None:
            # 确保LlamaIndex配置正确
            self._ensure_llamaindex_config()
           
            # 使用安全导入工具
            from core.utils.llama_index_utils import safe_import_llama_index_core
            
            # 导入核心组件
            llama_index_core = safe_import_llama_index_core()
            VectorStoreIndex = None
            
            if llama_index_core:
                VectorStoreIndex = llama_index_core.get('VectorStoreIndex')
                
                # 获取向量索引
                vector_index = None
                try:
                    # 使用正确的创建方法
                    storage_context = self.storage_router.get_storage_context()
                    if storage_context:
                        vector_index = VectorStoreIndex.from_documents(
                            [],  # 空文档列表，使用现有的向量存储
                            storage_context=storage_context
                        )
                except Exception as e:
                    self.logger.warning(f"无法创建向量索引: {e}")
                    # 尝试直接从向量存储创建
                    try:
                        if hasattr(self.storage_router, 'vector_store') and self.storage_router.vector_store:
                            vector_index = VectorStoreIndex.from_vector_store(
                                self.storage_router.vector_store
                            )
                    except Exception as e2:
                        self.logger.warning(f"无法从向量存储创建索引: {e2}")
            else:
                self.logger.warning("LlamaIndex不可用，无法创建向量索引")
                vector_index = None
           
            # 创建混合查询处理器
            from services.index_management.hybrid_query_processor import SimplifiedHybridQueryProcessor
           
            self.hybrid_query_processor = SimplifiedHybridQueryProcessor(
                vector_index=vector_index,
                fulltext_manager=self.fulltext_index_manager,
                metadata_manager=self.metadata_index_manager
            )
       
        return self.hybrid_query_processor
    
    def _get_enhanced_hybrid_query_processor(self, config: HybridSearchConfig = None):
        """获取增强的混合查询处理器（懒加载）"""
        if self.enhanced_hybrid_query_processor is None:
            # 确保LlamaIndex配置正确
            self._ensure_llamaindex_config()
           
            # 使用安全导入工具
            from core.utils.llama_index_utils import safe_import_llama_index_core
            
            # 导入核心组件
            llama_index_core = safe_import_llama_index_core()
            VectorStoreIndex = None
            
            if llama_index_core:
                VectorStoreIndex = llama_index_core.get('VectorStoreIndex')
                
                # 获取向量索引
                vector_index = None
                try:
                    # 首先尝试从现有的向量存储创建索引
                    if hasattr(self.storage_router, 'vector_store') and self.storage_router.vector_store:
                        # 直接从向量存储创建索引
                        vector_index = VectorStoreIndex.from_vector_store(
                            self.storage_router.vector_store
                        )
                    else:
                        # 使用存储上下文创建空索引
                        storage_context = self.storage_router.get_storage_context()
                        if storage_context:
                            vector_index = VectorStoreIndex.from_documents(
                                [],  # 空文档列表，使用现有的向量存储
                                storage_context=storage_context
                            )
                except Exception as e:
                    self.logger.warning(f"无法创建向量索引: {e}")
            else:
                self.logger.warning("LlamaIndex不可用，无法创建向量索引")
                vector_index = None
           
            # 创建增强的混合查询处理器
            config = config or create_hybrid_search_config(
                search_mode="hybrid",
                similarity_top_k=10,
                alpha=0.75,
                query_fusion_enabled=True
            )
           
            self.enhanced_hybrid_query_processor = create_enhanced_hybrid_query_processor(
                vector_index=vector_index,
                fulltext_manager=self.fulltext_index_manager,
                metadata_manager=self.metadata_index_manager,
                config=config
            )
       
        return self.enhanced_hybrid_query_processor
    
    def process_document_to_knowledge_base(self, file_path: str) -> Dict[str, Any]:
        """
        处理文档并存储到知识库
        
        Args:
            file_path: 文档文件路径
        Returns:
            Dict: 处理结果，包含状态和详细信息
        """
        start_time = time.time()
        
        # 设置超时时间（30秒）
        timeout_seconds = 30
        
        try:
            self.logger.info(f"开始处理文档: {file_path}")
            # 步骤1: 检测文档类型
            try:
                doc_type_info = self.document_detector.detect_document_type(file_path)
                doc_type = doc_type_info.document_type
                self.logger.info(f"检测到文档类型: {doc_type_info}")
            except Exception as e:
                self.logger.error(f"文档类型检测失败: {e}")
                # 尝试使用文件扩展名进行基本检测
                file_ext = Path(file_path).suffix.lower().lstrip('.')
                if file_ext in ['docx', 'xlsx', 'pptx', 'csv', 'xml', 'json']:
                    doc_type = 'structured'
                    self.logger.info(f"使用文件扩展名推断文档类型: {doc_type}")
                elif file_ext in ['pdf', 'jpg', 'jpeg', 'png', 'tiff', 'bmp', 'gif']:
                    doc_type = 'scanned'
                    self.logger.info(f"使用文件扩展名推断文档类型: {doc_type}")
                elif file_ext in ['txt', 'md', 'html']:
                    doc_type = 'txt'
                    self.logger.info(f"使用文件扩展名推断文档类型: {doc_type}")
                else:
                    raise ValueError(f"无法处理的文档类型: {file_path}")
            
            # 步骤2: 处理文档
            if doc_type == 'structured':
                # 结构化文档处理
                try:
                    import asyncio
                    processing_result = asyncio.run(
                        self.structured_processor.process_document(file_path)
                    )
                    content = self.structured_processor.extract_text_content(processing_result.elements)
                except ValueError as e:
                    if "Unsupported structured format" in str(e):
                        # 如果是不支持的结构化格式，尝试作为普通文本处理
                        self.logger.warning(f"结构化处理器不支持的格式: {e}")
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                    else:
                        raise
            elif doc_type == 'scanned':
                # 扫描文档处理
                import asyncio
                processing_result = asyncio.run(
                    self.scanned_processor.process_document(file_path)
                )
                content = self.scanned_processor.extract_text_from_ocr(processing_result.ocr_results)
            elif doc_type in ['txt', 'md', 'html']:
                # 简单文本文件处理
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                except Exception as e:
                    self.logger.error(f"读取文本文件失败: {e}")
                    raise ValueError(f"无法读取文本文件: {e}")
            else:
                # 未知类型，尝试作为文本处理
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                except Exception:
                    raise ValueError(f"无法处理的文档类型: {doc_type}")
            
            if not content.strip():
                raise ValueError(f"文档内容为空: {file_path}")
            
            self.logger.info(f"文档内容提取完成，长度: {len(content)} 字符")
            # 步骤3: 分块处理
            from services.document_processing.chunker import ChunkingOptions
            chunk_options = ChunkingOptions(chunk_size=1000, chunk_overlap=100)
            chunking_result = self.chunker.chunk_document([content], strategy="title", options=chunk_options)
            chunks = chunking_result.chunks if hasattr(chunking_result, 'chunks') else chunking_result
            self.logger.info(f"文档分块完成，生成 {len(chunks)} 个块")
            # 步骤4: 向量化
            # 确保chunks是字符串列表
            text_chunks = []
            for chunk in chunks:
                if hasattr(chunk, 'text'):
                    text_chunks.append(str(chunk.text))
                elif isinstance(chunk, str):
                    text_chunks.append(chunk)
                else:
                    text_chunks.append(str(chunk))
            vectorize_results = self.vectorizer.vectorize_texts(text_chunks)
            vectors = [result for result in vectorize_results] if vectorize_results else []
            self.logger.info(f"向量化完成，生成 {len(vectors)} 个向量")
            # 步骤5: 存储到知识库
            successful_stores = 0
            for i, chunk in enumerate(chunks):
                try:
                    # 使用安全导入工具
                    from core.utils.llama_index_utils import safe_import_llama_index_core
                    
                    # 导入核心组件
                    llama_index_core = safe_import_llama_index_core()
                    Document = None
                    
                    if llama_index_core:
                        Document = llama_index_core.get('Document')
                    else:
                        self.logger.warning(f"LlamaIndex不可用，跳过存储块 {i}")
                        continue
                    
                    # 获取chunk的文本内容
                    chunk_text = ""
                    if hasattr(chunk, 'text'):
                        chunk_text = str(chunk.text)
                    elif isinstance(chunk, str):
                        chunk_text = chunk
                    else:
                        chunk_text = str(chunk)
                    
                    # 创建文档对象
                    doc = Document(
                        text=chunk_text,
                        doc_id=f"{Path(file_path).stem}_chunk_{i}",
                        metadata={
                            'file_path': file_path,
                            'file_type': doc_type,
                            'chunk_index': i,
                            'total_chunks': len(chunks),
                            'source': 'complete_pipeline'
                        }
                    )
                    # 存储文档
                    doc_id = self.storage_router.store_document(doc)
                    successful_stores += 1
                   
                except Exception as e:
                    self.logger.warning(f"存储块 {i} 失败: {e}")
                    continue
            self.logger.info(f"知识库存储完成，成功存储 {successful_stores}/{len(chunks)} 个块")
            
            # 计算处理时间
            processing_time = time.time() - start_time
            
            # 检查是否超时
            if processing_time > timeout_seconds:
                self.logger.warning(f"处理时间超时: {processing_time:.2f}s > {timeout_seconds}s")
            # 返回成功结果
            result = {
                'status': 'success',
                'processing_time': processing_time,
                'document_processing': {
                    'status': 'success',
                    'doc_type': doc_type,
                    'content_length': len(content),
                    'chunks': len(chunks),
                    'processing_time': processing_time * 0.6  # 估算
                },
                'knowledge_base_building': {
                    'status': 'success',
                    'successful_stores': successful_stores,
                    'total_chunks': len(chunks),
                    'store_rate': successful_stores / len(chunks) if len(chunks) > 0 else 0,
                    'processing_time': processing_time * 0.4  # 估算
                }
            }
            
            self.logger.info(f"文档处理完成，总耗时: {processing_time:.2f}s")
            return result
            
        except Exception as e:
            processing_time = time.time() - start_time
            error_result = {
                'status': 'error',
                'error_message': str(e),
                'processing_time': processing_time,
                'document_processing': {
                    'status': 'error',
                    'error_message': str(e),
                    'file_path': file_path
                },
                'knowledge_base_building': {
                    'status': 'error',
                    'error_message': str(e)
                }
            }
            self.logger.error(f"文档处理失败: {e} (文件: {file_path})")
            return error_result
    
    def query_and_get_answer(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        """
        执行查询并获取答案
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            
        Returns:
            Dict: 查询结果
        """
        start_time = time.time()
        
        try:
            self.logger.info(f"开始查询: {query}")
            
            # 获取增强的混合查询处理器
            enhanced_hybrid_processor = self._get_enhanced_hybrid_query_processor()
            
            # 执行增强的混合查询
            result = enhanced_hybrid_processor.process_hybrid_query_sync(query)
            
            # 计算查询时间
            query_time = time.time() - start_time
            
            # 返回查询结果
            query_result = {
                'status': result.get('status', 'success'),
                'query': query,
                'answer': result.get('answer', ''),
                'sources': result.get('sources', []),
                'confidence': result.get('confidence', 0.0),
                'query_time': query_time,
                'processing_time': result.get('processing_time', 0.0),
                'query_mode': result.get('query_mode', 'unknown'),
                'retrieval_config': result.get('retrieval_config', {}),
                'query_result': {
                    'processed_results': result.get('detailed_results', []),
                    'query_id': result.get('query_id', '')
                }
            }

            self.logger.info(f"查询完成，耗时: {query_time:.2f}s")
            return query_result
        except Exception as e:
            query_time = time.time() - start_time
            error_result = {
                'status': 'error',
                'query': query,
                'error_message': str(e),
                'query_time': query_time,
                'answer': '查询失败，请稍后重试。',
                'sources': [],
                'confidence': 0.0
            }
            self.logger.error(f"查询失败: {e}")
            return error_result
    def get_pipeline_stats(self) -> Dict[str, Any]:
        """
        获取管道统计信息
        
        Returns:
            Dict: 管道统计信息
        """
        try:
            # 获取存储统计
            storage_stats = self.storage_router.get_storage_stats()
            
            # 获取索引统计
            index_stats = self.vector_index_manager.get_index_stats(None)  # 可能需要实际的索引对象
            
            stats = {
                'storage_stats': storage_stats.to_dict(),
                'index_stats': index_stats.to_dict(),
                'pipeline_info': {
                    'components_initialized': True,
                    'last_updated': storage_stats.last_updated
                }
            }
            
            return stats
            
        except Exception as e:
            self.logger.warning(f"获取管道统计失败: {e}")
            return {'error': str(e)}
    
    def close(self):
        """关闭管道组件"""
        try:
            if hasattr(self, 'storage_router'):
                self.storage_router.close()
            
            if hasattr(self, 'hybrid_query_processor') and self.hybrid_query_processor:
                self.hybrid_query_processor.close()
            
            if hasattr(self, 'enhanced_hybrid_query_processor') and self.enhanced_hybrid_query_processor:
                self.enhanced_hybrid_query_processor.close()
            self.logger.info("CompleteProcessingPipeline 已关闭")
            
        except Exception as e:
            self.logger.warning(f"关闭管道时出错: {e}")
# 为了向后兼容，创建别名
DocumentProcessingPipeline = CompleteProcessingPipeline

if __name__ == "__main__":
    import logging
    
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建完整处理管道
    pipeline = CompleteProcessingPipeline()
    print("CompleteProcessingPipeline 初始化完成")
    print("可以使用 process_document_to_knowledge_base() 和 query_and_get_answer() 方法")