"""
链式调用示例
基于Unstructured + LlamaIndex + LangChain 1.0三层架构
展示完整的文档处理、知识库构建和查询链式调用
"""

import logging
import time
import json
from typing import Dict, Any, List, Optional
from pathlib import Path
import sys

# 添加项目根目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from lumoscribe_ai.core.interfaces.knowledge_base_interface import KnowledgeBaseInterface
from lumoscribe_ai.core.interfaces.document_processing_interface import DocumentProcessingInterface
from lumoscribe_ai.core.interfaces.query_interface import QueryInterface
from lumoscribe_ai.core.registry.interface_registry import InterfaceRegistry
from lumoscribe_ai.core.config.config_manager import ConfigManager
from lumoscribe_ai.services.document_processing.document_type_detector import DocumentTypeDetector
from lumoscribe_ai.services.document_processing.structured_processor import StructuredDocumentProcessor
from lumoscribe_ai.services.document_processing.scanned_processor import ScannedDocumentProcessor
from lumoscribe_ai.services.document_processing.chunker import UnstructuredNativeChunker
from lumoscribe_ai.services.knowledge_base.unstructured_vectorizer import UnstructuredDirectVectorizer
from lumoscribe_ai.services.knowledge_base.storage_router import SimplifiedKnowledgeBaseStorageRouter
from lumoscribe_ai.services.knowledge_base.query_processor import SimplifiedLangChainQueryProcessor
from lumoscribe_ai.services.index_management.vector_index_manager import VectorIndexManager
from lumoscribe_ai.services.index_management.fulltext_index_manager import FullTextIndexManager
from lumoscribe_ai.services.index_management.hybrid_query_processor import SimplifiedHybridQueryProcessor


class DocumentProcessingChain:
    """
    文档处理链
    实现从文档输入到知识库构建的完整链式处理
    """
    
    def __init__(self, config_manager: ConfigManager):
        """初始化文档处理链"""
        self.config_manager = config_manager
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # 初始化组件
        self.document_detector = DocumentTypeDetector()
        self.structured_processor = StructuredDocumentProcessor()
        self.scanned_processor = ScannedDocumentProcessor()
        self.chunker = UnstructuredNativeChunker()
        
        self.logger.info("文档处理链初始化完成")
    
    def process_document(self, document_path: str) -> Dict[str, Any]:
        """
        处理文档
        
        Args:
            document_path: 文档路径
            
        Returns:
            Dict[str, Any]: 处理结果
        """
        start_time = time.time()
        self.logger.info(f"开始处理文档: {document_path}")
        
        try:
            # 步骤1: 检测文档类型
            self.logger.info("步骤1: 检测文档类型")
            doc_type = self.document_detector.detect_document_type(document_path)
            self.logger.info(f"文档类型: {doc_type}")
            
            # 步骤2: 选择处理器并处理文档
            self.logger.info("步骤2: 处理文档内容")
            if doc_type in ['pdf', 'docx', 'pptx', 'xlsx']:
                processor = self.structured_processor
            else:
                processor = self.scanned_processor
            
            raw_content = processor.process_document(document_path)
            self.logger.info(f"原始内容长度: {len(raw_content)} 字符")
            
            # 步骤3: 分块处理
            self.logger.info("步骤3: 分块处理")
            chunks = self.chunker.chunk_document(raw_content, chunk_size=1000, chunk_overlap=100)
            self.logger.info(f"分块数量: {len(chunks)}")
            
            # 步骤4: 提取元数据
            self.logger.info("步骤4: 提取元数据")
            metadata = self._extract_metadata(document_path, doc_type, chunks)
            
            # 构建处理结果
            result = {
                'document_path': document_path,
                'document_type': doc_type,
                'raw_content': raw_content,
                'chunks': chunks,
                'metadata': metadata,
                'processing_time': time.time() - start_time,
                'status': 'success'
            }
            
            self.logger.info(f"文档处理完成，耗时: {result['processing_time']:.2f}秒")
            return result
            
        except Exception as e:
            error_msg = f"文档处理失败: {e}"
            self.logger.error(error_msg)
            
            return {
                'document_path': document_path,
                'status': 'error',
                'error_message': error_msg,
                'processing_time': time.time() - start_time
            }
    
    def _extract_metadata(self, document_path: str, doc_type: str, chunks: List[str]) -> Dict[str, Any]:
        """提取文档元数据"""
        import os
        import datetime
        
        try:
            stat = os.stat(document_path)
            
            return {
                'file_path': document_path,
                'file_name': Path(document_path).name,
                'file_size': stat.st_size,
                'file_type': doc_type,
                'created_time': datetime.datetime.fromtimestamp(stat.st_ctime).isoformat(),
                'modified_time': datetime.datetime.fromtimestamp(stat.st_mtime).isoformat(),
                'chunk_count': len(chunks),
                'total_characters': sum(len(chunk) for chunk in chunks),
                'processing_timestamp': datetime.datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.warning(f"元数据提取失败: {e}")
            return {
                'file_path': document_path,
                'file_name': Path(document_path).name,
                'file_type': doc_type,
                'chunk_count': len(chunks),
                'processing_timestamp': datetime.datetime.now().isoformat()
            }


class KnowledgeBaseChain:
    """
    知识库存储链
    实现从文档块到知识库存储的链式处理
    """
    
    def __init__(self, config_manager: ConfigManager):
        """初始化知识库存储链"""
        self.config_manager = config_manager
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # 初始化组件
        self.vectorizer = UnstructuredDirectVectorizer()
        self.storage_router = SimplifiedKnowledgeBaseStorageRouter()
        
        self.logger.info("知识库存储链初始化完成")
    
    def build_knowledge_base(self, processing_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        构建知识库
        
        Args:
            processing_result: 文档处理结果
            
        Returns:
            Dict[str, Any]: 知识库构建结果
        """
        start_time = time.time()
        self.logger.info("开始构建知识库")
        
        try:
            document_path = processing_result['document_path']
            chunks = processing_result['chunks']
            metadata = processing_result['metadata']
            
            # 步骤1: 向量化
            self.logger.info("步骤1: 向量化处理")
            vectors = []
            for i, chunk in enumerate(chunks):
                vector = self.vectorizer.vectorize_text(chunk)
                vectors.append({
                    'id': f"{document_path}_{i}",
                    'text': chunk,
                    'vector': vector,
                    'metadata': {
                        **metadata,
                        'chunk_index': i,
                        'chunk_text': chunk[:100] + "..." if len(chunk) > 100 else chunk
                    }
                })
                if (i + 1) % 10 == 0:
                    self.logger.info(f"已处理 {i + 1}/{len(chunks)} 个块")
            
            self.logger.info(f"向量化完成，生成 {len(vectors)} 个向量")
            
            # 步骤2: 存储到知识库
            self.logger.info("步骤2: 存储到知识库")
            storage_results = []
            for vector_data in vectors:
                storage_result = self.storage_router.store_vector(
                    vector_data['id'],
                    vector_data['vector'],
                    vector_data['metadata']
                )
                storage_results.append(storage_result)
            
            success_count = sum(1 for r in storage_results if r.get('success', False))
            self.logger.info(f"存储完成，成功 {success_count}/{len(storage_results)} 个")
            
            # 构建知识库结果
            result = {
                'document_path': document_path,
                'vector_count': len(vectors),
                'successful_stores': success_count,
                'storage_results': storage_results,
                'build_time': time.time() - start_time,
                'status': 'success' if success_count > 0 else 'error'
            }
            
            self.logger.info(f"知识库构建完成，耗时: {result['build_time']:.2f}秒")
            return result
            
        except Exception as e:
            error_msg = f"知识库构建失败: {e}"
            self.logger.error(error_msg)
            
            return {
                'document_path': processing_result['document_path'],
                'status': 'error',
                'error_message': error_msg,
                'build_time': time.time() - start_time
            }


class QueryChain:
    """
    查询链
    实现从用户查询到结果返回的链式处理
    """
    
    def __init__(self, config_manager: ConfigManager):
        """初始化查询链"""
        self.config_manager = config_manager
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # 初始化组件
        self.query_processor = SimplifiedLangChainQueryProcessor()
        self.hybrid_query_processor = SimplifiedHybridQueryProcessor()
        
        self.logger.info("查询链初始化完成")
    
    def query_knowledge_base(self, query_text: str, top_k: int = 5) -> Dict[str, Any]:
        """
        查询知识库
        
        Args:
            query_text: 查询文本
            top_k: 返回结果数量
            
        Returns:
            Dict[str, Any]: 查询结果
        """
        start_time = time.time()
        self.logger.info(f"开始查询知识库: {query_text}")
        
        try:
            # 步骤1: 生成查询向量
            self.logger.info("步骤1: 生成查询向量")
            query_vector = self.query_processor.generate_query_vector(query_text)
            self.logger.info("查询向量生成完成")
            
            # 步骤2: 执行混合查询
            self.logger.info("步骤2: 执行混合查询")
            query_results = self.hybrid_query_processor.hybrid_query(
                query_text=query_text,
                query_vector=query_vector,
                top_k=top_k
            )
            
            self.logger.info(f"混合查询完成，返回 {len(query_results)} 个结果")
            
            # 步骤3: 结果处理和排序
            self.logger.info("步骤3: 结果处理和排序")
            processed_results = self._process_query_results(query_results)
            
            # 构建查询结果
            result = {
                'query_text': query_text,
                'query_vector': query_vector,
                'raw_results': query_results,
                'processed_results': processed_results,
                'query_time': time.time() - start_time,
                'status': 'success'
            }
            
            self.logger.info(f"查询完成，耗时: {result['query_time']:.2f}秒")
            return result
            
        except Exception as e:
            error_msg = f"查询失败: {e}"
            self.logger.error(error_msg)
            
            return {
                'query_text': query_text,
                'status': 'error',
                'error_message': error_msg,
                'query_time': time.time() - start_time
            }
    
    def _process_query_results(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """处理查询结果"""
        processed = []
        
        for result in results:
            processed_result = {
                'id': result.get('id', ''),
                'text': result.get('text', ''),
                'score': result.get('score', 0.0),
                'metadata': result.get('metadata', {}),
                'source_document': result.get('metadata', {}).get('file_name', 'Unknown'),
                'chunk_index': result.get('metadata', {}).get('chunk_index', 0),
                'relevance': self._calculate_relevance(result.get('score', 0.0))
            }
            
            processed.append(processed_result)
        
        # 按相关性排序
        processed.sort(key=lambda x: x['relevance'], reverse=True)
        
        return processed
    
    def _calculate_relevance(self, score: float) -> float:
        """计算相关性分数"""
        # 简单的相关性计算，可以根据实际需求调整
        return min(max(score, 0.0), 1.0)


class CompleteProcessingPipeline:
    """
    完整处理管道
    整合文档处理、知识库存储和查询的完整链式调用
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """初始化完整处理管道"""
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # 初始化配置管理器
        self.config_manager = ConfigManager()
        if config_path:
            self.config_manager.load_config(config_path)
        
        # 初始化各处理链
        self.document_chain = DocumentProcessingChain(self.config_manager)
        self.knowledge_base_chain = KnowledgeBaseChain(self.config_manager)
        self.query_chain = QueryChain(self.config_manager)
        
        # 处理历史
        self.processing_history: List[Dict[str, Any]] = []
        
        self.logger.info("完整处理管道初始化完成")
    
    def process_document_to_knowledge_base(self, document_path: str) -> Dict[str, Any]:
        """
        从文档到知识库的完整处理
        
        Args:
            document_path: 文档路径
            
        Returns:
            Dict[str, Any]: 完整处理结果
        """
        start_time = time.time()
        self.logger.info(f"开始完整文档处理流程: {document_path}")
        
        try:
            # 阶段1: 文档处理
            self.logger.info("阶段1: 文档处理")
            document_result = self.document_chain.process_document(document_path)
            
            if document_result['status'] != 'success':
                raise Exception(f"文档处理失败: {document_result.get('error_message', 'Unknown error')}")
            
            # 阶段2: 知识库存储
            self.logger.info("阶段2: 知识库存储")
            knowledge_base_result = self.knowledge_base_chain.build_knowledge_base(document_result)
            
            if knowledge_base_result['status'] != 'success':
                raise Exception(f"知识库存储失败: {knowledge_base_result.get('error_message', 'Unknown error')}")
            
            # 构建完整结果
            complete_result = {
                'document_path': document_path,
                'document_processing': document_result,
                'knowledge_base_building': knowledge_base_result,
                'total_time': time.time() - start_time,
                'status': 'success',
                'timestamp': time.strftime("%Y-%m-%d %H:%M:%S")
            }
            
            # 保存到处理历史
            self.processing_history.append(complete_result)
            
            self.logger.info(f"完整处理流程完成，总耗时: {complete_result['total_time']:.2f}秒")
            return complete_result
            
        except Exception as e:
            error_msg = f"完整处理流程失败: {e}"
            self.logger.error(error_msg)
            
            return {
                'document_path': document_path,
                'status': 'error',
                'error_message': error_msg,
                'total_time': time.time() - start_time,
                'timestamp': time.strftime("%Y-%m-%d %H:%M:%S")
            }
    
    def query_and_get_answer(self, query_text: str, top_k: int = 5) -> Dict[str, Any]:
        """
        查询并获取答案
        
        Args:
            query_text: 查询文本
            top_k: 返回结果数量
            
        Returns:
            Dict[str, Any]: 查询和答案结果
        """
        start_time = time.time()
        self.logger.info(f"开始查询和答案生成: {query_text}")
        
        try:
            # 执行查询
            query_result = self.query_chain.query_knowledge_base(query_text, top_k)
            
            if query_result['status'] != 'success':
                raise Exception(f"查询失败: {query_result.get('error_message', 'Unknown error')}")
            
            # 生成答案（简化实现）
            answer = self._generate_answer(query_text, query_result['processed_results'])
            
            # 构建结果
            result = {
                'query_text': query_text,
                'query_result': query_result,
                'answer': answer,
                'total_time': time.time() - start_time,
                'status': 'success',
                'timestamp': time.strftime("%Y-%m-%d %H:%M:%S")
            }
            
            self.logger.info(f"查询和答案生成完成，总耗时: {result['total_time']:.2f}秒")
            return result
            
        except Exception as e:
            error_msg = f"查询和答案生成失败: {e}"
            self.logger.error(error_msg)
            
            return {
                'query_text': query_text,
                'status': 'error',
                'error_message': error_msg,
                'total_time': time.time() - start_time,
                'timestamp': time.strftime("%Y-%m-%d %H:%M:%S")
            }
    
    def _generate_answer(self, query_text: str, results: List[Dict[str, Any]]) -> str:
        """生成答案（简化实现）"""
        if not results:
            return "抱歉，没有找到相关的信息。"
        
        # 简单的答案生成逻辑
        # 实际应用中可以使用更复杂的LLM生成
        best_result = results[0]
        source_doc = best_result.get('source_document', 'Unknown')
        chunk_text = best_result.get('text', '')[:200] + "..." if len(best_result.get('text', '')) > 200 else best_result.get('text', '')
        
        return f"根据 {source_doc} 的内容，相关的信息是：{chunk_text}"
    
    def get_pipeline_stats(self) -> Dict[str, Any]:
        """
        获取管道统计信息
        
        Returns:
            Dict[str, Any]: 统计信息
        """
        total_documents = len(self.processing_history)
        total_processing_time = sum(result.get('total_time', 0) for result in self.processing_history)
        successful_processes = sum(1 for result in self.processing_history if result.get('status') == 'success')
        
        return {
            'total_documents_processed': total_documents,
            'total_processing_time': total_processing_time,
            'successful_processes': successful_processes,
            'success_rate': successful_processes / total_documents if total_documents > 0 else 0,
            'average_processing_time': total_processing_time / total_documents if total_documents > 0 else 0,
            'pipeline_status': 'active' if total_documents > 0 else 'idle'
        }


# 使用示例和测试
def main():
    """主函数 - 演示链式调用"""
    print("=" * 60)
    print("Lumoscribe AI - 链式调用示例")
    print("=" * 60)
    
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    try:
        # 创建完整处理管道
        pipeline = CompleteProcessingPipeline()
        
        print("\n1. 初始化完成，开始测试链式调用...")
        
        # 测试文档处理（需要实际的测试文档）
        test_document = "test_document.pdf"  # 这里需要替换为实际的测试文档路径
        if Path(test_document).exists():
            print(f"\n2. 测试文档处理: {test_document}")
            doc_result = pipeline.document_chain.process_document(test_document)
            print(f"   文档处理结果: {doc_result['status']}")
            print(f"   处理时间: {doc_result.get('processing_time', 0):.2f}秒")
        else:
            print(f"\n2. 跳过文档处理测试（文件不存在: {test_document}）")
        
        # 测试查询（需要先有知识库数据）
        print("\n3. 测试查询功能")
        query_text = "什么是人工智能？"
        query_result = pipeline.query_chain.query_knowledge_base(query_text, top_k=3)
        print(f"   查询结果: {query_result['status']}")
        print(f"   查询时间: {query_result.get('query_time', 0):.2f}秒")
        
        # 测试答案生成
        print("\n4. 测试答案生成")
        answer_result = pipeline.query_and_get_answer(query_text, top_k=3)
        print(f"   答案生成结果: {answer_result['status']}")
        print(f"   答案: {answer_result.get('answer', 'No answer')}")
        
        # 显示管道统计
        print("\n5. 管道统计信息")
        stats = pipeline.get_pipeline_stats()
        for key, value in stats.items():
            print(f"   {key}: {value}")
        
        print("\n" + "=" * 60)
        print("链式调用示例完成！")
        print("=" * 60)
        
    except Exception as e:
        print(f"链式调用示例执行失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()