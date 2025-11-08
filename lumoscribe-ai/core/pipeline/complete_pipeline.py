"""
完整处理管道
集成文档处理、知识库构建和查询功能
"""

import time
import logging
from typing import Dict, Any, List, Optional
from pathlib import Path

# 导入接口
from ..interfaces.document_processing_interface import DocumentProcessingInterface
from ..interfaces.knowledge_base_interface import KnowledgeBaseInterface
from ..interfaces.query_interface import QueryInterface

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CompleteProcessingPipeline:
    """完整处理管道"""
    
    def __init__(self, 
                 document_processor: DocumentProcessingInterface = None,
                 knowledge_base: KnowledgeBaseInterface = None,
                 query_processor: QueryInterface = None):
        """初始化处理管道
        
        Args:
            document_processor: 文档处理器
            knowledge_base: 知识库
            query_processor: 查询处理器
        """
        self.document_processor = document_processor
        self.knowledge_base = knowledge_base
        self.query_processor = query_processor
        
        logger.info("完整处理管道初始化完成")
    
    def process_document_to_knowledge_base(self, file_path: str, options: Dict[str, Any] = None) -> Dict[str, Any]:
        """处理文档并存储到知识库
        
        Args:
            file_path: 文档文件路径
            options: 处理选项
            
        Returns:
            Dict: 处理结果
        """
        start_time = time.time()
        
        try:
            # 验证文件存在
            if not Path(file_path).exists():
                return {
                    'status': 'error',
                    'error_message': f'文件不存在: {file_path}',
                    'processing_time': time.time() - start_time
                }
            
            # 文档处理阶段
            doc_start_time = time.time()
            if self.document_processor:
                content = self.document_processor.process_document(file_path, options)
                doc_processing_time = time.time() - doc_start_time
                
                # 分块处理
                chunks = self._chunk_content(content, options)
            else:
                content = ""
                chunks = []
                doc_processing_time = time.time() - doc_start_time
            
            # 知识库存储阶段
            kb_start_time = time.time()
            successful_stores = 0
            
            if self.knowledge_base and chunks:
                for i, chunk in enumerate(chunks):
                    try:
                        metadata = {
                            'source_file': file_path,
                            'chunk_index': i,
                            'total_chunks': len(chunks)
                        }
                        self.knowledge_base.store_document(chunk, metadata)
                        successful_stores += 1
                    except Exception as e:
                        logger.error(f"存储块 {i} 失败: {e}")
            
            kb_processing_time = time.time() - kb_start_time
            total_time = time.time() - start_time
            
            return {
                'status': 'success',
                'document_processing': {
                    'status': 'success',
                    'content_length': len(content),
                    'chunks': chunks,
                    'chunk_count': len(chunks),
                    'processing_time': doc_processing_time
                },
                'knowledge_base_building': {
                    'status': 'success',
                    'successful_stores': successful_stores,
                    'total_chunks': len(chunks),
                    'processing_time': kb_processing_time
                },
                'total_processing_time': total_time
            }
            
        except Exception as e:
            logger.error(f"处理文档失败: {e}")
            return {
                'status': 'error',
                'error_message': str(e),
                'processing_time': time.time() - start_time
            }
    
    def query_and_get_answer(self, query_text: str, top_k: int = 5, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """查询知识库并生成答案
        
        Args:
            query_text: 查询文本
            top_k: 返回结果数量
            filters: 过滤条件
            
        Returns:
            Dict: 查询结果
        """
        start_time = time.time()
        
        try:
            if not self.query_processor:
                return {
                    'status': 'error',
                    'error_message': '查询处理器未初始化',
                    'processing_time': time.time() - start_time
                }
            
            # 执行查询
            query_result = self.query_processor.query_and_answer(query_text, top_k, filters)
            query_time = time.time() - start_time
            
            return {
                'status': 'success',
                'query': query_text,
                'answer': query_result.get('answer', ''),
                'query_result': {
                    'processed_results': query_result.get('context', []),
                    'metadata': query_result.get('metadata', {})
                },
                'processing_time': query_time
            }
            
        except Exception as e:
            logger.error(f"查询失败: {e}")
            return {
                'status': 'error',
                'error_message': str(e),
                'processing_time': time.time() - start_time
            }
    
    def _chunk_content(self, content: str, options: Dict[str, Any] = None) -> List[str]:
        """分块处理
        
        Args:
            content: 文档内容
            options: 分块选项
            
        Returns:
            List[str]: 分块列表
        """
        if not content:
            return []
        
        # 默认分块参数
        chunk_size = options.get('chunk_size', 1000) if options else 1000
        overlap = options.get('chunk_overlap', 200) if options else 200
        
        # 简单的分块实现
        chunks = []
        start = 0
        
        while start < len(content):
            end = start + chunk_size
            chunk = content[start:end]
            
            if chunk.strip():  # 只添加非空块
                chunks.append(chunk.strip())
            
            # 计算下一个起始位置（考虑重叠）
            start = max(start + 1, end - overlap)
        
        return chunks
    
    def batch_process_documents(self, file_paths: List[str], options: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """批量处理文档
        
        Args:
            file_paths: 文件路径列表
            options: 处理选项
            
        Returns:
            List[Dict]: 处理结果列表
        """
        results = []
        
        for file_path in file_paths:
            result = self.process_document_to_knowledge_base(file_path, options)
            results.append(result)
        
        return results
    
    def get_pipeline_status(self) -> Dict[str, Any]:
        """获取管道状态
        
        Returns:
            Dict: 管道状态信息
        """
        status = {
            'document_processor': self.document_processor is not None,
            'knowledge_base': self.knowledge_base is not None,
            'query_processor': self.query_processor is not None
        }
        
        # 获取知识库统计
        if self.knowledge_base:
            status['knowledge_base_stats'] = self.knowledge_base.get_statistics()
        
        return status
    
    def update_components(self, 
                      document_processor: DocumentProcessingInterface = None,
                      knowledge_base: KnowledgeBaseInterface = None,
                      query_processor: QueryInterface = None):
        """更新管道组件
        
        Args:
            document_processor: 文档处理器
            knowledge_base: 知识库
            query_processor: 查询处理器
        """
        if document_processor:
            self.document_processor = document_processor
            logger.info("文档处理器已更新")
        
        if knowledge_base:
            self.knowledge_base = knowledge_base
            logger.info("知识库已更新")
        
        if query_processor:
            self.query_processor = query_processor
            logger.info("查询处理器已更新")


# 使用示例
if __name__ == "__main__":
    # 创建模拟组件
    class MockDocumentProcessor(DocumentProcessingInterface):
        def process_document(self, file_path: str, options: Dict[str, Any] = None) -> str:
            return f"处理文档: {file_path}"
        
        def get_supported_formats(self) -> List[str]:
            return ['txt', 'pdf']
        
        def validate_file(self, file_path: str) -> bool:
            return Path(file_path).exists()
    
    class MockKnowledgeBase(KnowledgeBaseInterface):
        def __init__(self):
            self.documents = {}
            self.next_id = 1
        
        def store_document(self, content: str, metadata: Dict[str, Any] = None) -> str:
            doc_id = str(self.next_id)
            self.next_id += 1
            self.documents[doc_id] = {
                'content': content,
                'metadata': metadata or {}
            }
            return doc_id
        
        def search(self, query: str, top_k: int = 5, filters: Dict[str, Any] = None) -> List[Dict[str, Any]]:
            return [{'id': k, 'content': v['content'], 'score': 0.9} 
                   for k, v in self.documents.items()][:top_k]
        
        def delete_document(self, doc_id: str) -> bool:
            if doc_id in self.documents:
                del self.documents[doc_id]
                return True
            return False
        
        def update_document(self, doc_id: str, content: str = None, metadata: Dict[str, Any] = None) -> bool:
            if doc_id in self.documents:
                if content is not None:
                    self.documents[doc_id]['content'] = content
                if metadata is not None:
                    self.documents[doc_id]['metadata'] = metadata
                return True
            return False
    
    class MockQueryProcessor(QueryInterface):
        def query(self, query_text: str, top_k: int = 5, filters: Dict[str, Any] = None) -> Dict[str, Any]:
            return {
                'status': 'success',
                'results': [{'content': f'模拟结果: {query_text}', 'score': 0.9}],
                'metadata': {}
            }
        
        def generate_answer(self, query: str, context: List[Dict[str, Any]]) -> str:
            return f"关于'{query}'的答案：基于上下文生成的回答。"
    
    # 创建处理管道
    pipeline = CompleteProcessingPipeline(
        document_processor=MockDocumentProcessor(),
        knowledge_base=MockKnowledgeBase(),
        query_processor=MockQueryProcessor()
    )
    
    # 测试文档处理
    result = pipeline.process_document_to_knowledge_base("test.txt")
    print(f"文档处理结果: {result}")
    
    # 测试查询
    query_result = pipeline.query_and_get_answer("什么是人工智能？")
    print(f"查询结果: {query_result}")
    
    # 获取管道状态
    status = pipeline.get_pipeline_status()
    print(f"管道状态: {status}")