"""
增强文档处理器集成模块

整合增强分块器和增强结构化处理器，提供统一的文档处理接口：
1. 统一的文档处理入口
2. 智能策略选择
3. 完整的处理流程（解析→分块→输出）
4. 支持GJB438C模板感知
5. 多语言和OCR支持

文件路径：lumoscribe-ai/services/document_processing/enhanced_document_processor.py
"""

import os
import asyncio
import logging
from typing import Dict, Any, List, Optional, Union, Tuple
from dataclasses import dataclass
from pathlib import Path

# 导入增强处理器
from .enhanced_chunker import (
    EnhancedDocumentChunker, 
    EnhancedChunkingOptions, 
    EnhancedChunkingResult
)
from .enhanced_structured_processor import (
    EnhancedStructuredDocumentProcessor,
    EnhancedProcessingOptions,
    EnhancedProcessingResult
)

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class UnifiedProcessingOptions:
    """统一处理选项配置类"""
    # 基础选项
    document_type: str = "auto"  # auto, pdf, docx, xlsx, etc.
    language: str = "zh"
    gjb438c_template_aware: bool = False
    
    # 分块选项
    chunk_size: int = 1500
    chunk_overlap: int = 100
    chunking_strategy: str = "auto"  # auto, enhanced_title, gjb438c_template, multilingual_ocr
    
    # 文档处理选项
    processing_strategy: str = "hi_res"  # fast, hi_res, auto
    enable_ocr: bool = True
    ocr_languages: str = "eng+chi_sim"
    
    # 表格和图像处理
    infer_table_structure: bool = True
    extract_tables: bool = True
    extract_images: bool = True
    preserve_table_html: bool = True
    
    # 输出选项
    extract_text: bool = True
    include_metadata: bool = True
    
    # 高级选项
    pdf_password: Optional[str] = None
    extract_forms: bool = False
    hi_res_model_name: str = "yolox"
    
    def to_chunking_options(self) -> EnhancedChunkingOptions:
        """转换为分块选项"""
        return EnhancedChunkingOptions(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            strategy=self.chunking_strategy,
            language=self.language,
            gjb438c_template_aware=self.gjb438c_template_aware,
            enable_ocr=self.enable_ocr,
            ocr_languages=self.ocr_languages,
            extract_images=self.extract_images,
            infer_table_structure=self.infer_table_structure,
            preserve_table_html=self.preserve_table_html,
            hi_res_model_name=self.hi_res_model_name
        )
    
    def to_processing_options(self) -> EnhancedProcessingOptions:
        """转换为处理选项"""
        return EnhancedProcessingOptions(
            strategy=self.processing_strategy,
            enable_ocr=self.enable_ocr,
            ocr_languages=self.ocr_languages,
            infer_table_structure=self.infer_table_structure,
            extract_images=self.extract_images,
            preserve_table_html=self.preserve_table_html,
            pdf_password=self.pdf_password,
            extract_forms=self.extract_forms,
            hi_res_model_name=self.hi_res_model_name,
            gjb438c_template_aware=self.gjb438c_template_aware
        )


@dataclass
class UnifiedProcessingResult:
    """统一处理结果数据类"""
    # 原始处理结果
    processing_result: EnhancedProcessingResult
    chunking_result: EnhancedChunkingResult
    
    # 统一属性
    file_path: str
    document_type: str
    total_processing_time: float
    
    # 便捷访问属性
    chunks: List[Any]
    tables: List[Dict[str, Any]]
    images: List[Dict[str, Any]]
    extracted_text: str
    language_detected: str
    
    # 元数据
    metadata: Dict[str, Any]
    
    def __post_init__(self):
        # 设置便捷访问属性
        self.chunks = self.chunking_result.chunks
        self.tables = self.processing_result.tables
        self.images = self.processing_result.images
        self.extracted_text = self.processing_result.extracted_text
        self.language_detected = self.processing_result.language_detected
        
        # 合并元数据
        self.metadata = {
            "processing": self.processing_result.metadata,
            "chunking": self.chunking_result.metadata,
            "file_path": self.file_path,
            "document_type": self.document_type,
            "total_processing_time": self.total_processing_time,
            "chunk_count": len(self.chunks),
            "table_count": len(self.tables),
            "image_count": len(self.images),
            "language_detected": self.language_detected,
            "gjb438c_template_aware": self.processing_result.gjb438c_metadata.get("template_detected", False)
        }


class EnhancedDocumentProcessor:
    """增强文档处理器主类 - 统一处理入口"""
    
    def __init__(self):
        """初始化增强文档处理器"""
        self.chunker = EnhancedDocumentChunker()
        self.structured_processor = EnhancedStructuredDocumentProcessor()
        
        # 支持的文件格式
        self.supported_formats = self.structured_processor.get_supported_formats()
    
    async def process_document(self, file_path: str, 
                              options: UnifiedProcessingOptions = None) -> UnifiedProcessingResult:
        """统一文档处理入口
        
        Args:
            file_path: 文档文件路径
            options: 统一处理选项
            
        Returns:
            UnifiedProcessingResult: 统一处理结果
        """
        if not file_path:
            raise ValueError("文件路径不能为空")
        
        if not os.path.exists(file_path):
            raise ValueError(f"文件不存在: {file_path}")
        
        # 使用默认选项
        options = options or UnifiedProcessingOptions()
        
        import time
        start_time = time.time()
        
        logger.info(f"开始统一处理文档: {file_path}")
        
        try:
            # 1. 智能检测文档类型
            detected_type = self._detect_document_type(file_path, options.document_type)
            options.document_type = detected_type
            
            # 2. 智能选择处理策略
            processing_options = self._optimize_processing_options(options)
            chunking_options = self._optimize_chunking_options(options)
            
            # 3. 处理文档
            logger.info(f"使用 {processing_options.strategy} 策略处理文档")
            processing_result = await self.structured_processor.process_document(
                file_path, processing_options
            )
            
            # 4. 分块处理
            logger.info(f"使用 {chunking_options.strategy} 策略进行分块")
            chunking_result = self.chunker.chunk_documents(
                processing_result.elements, chunking_options
            )
            
            total_processing_time = time.time() - start_time
            
            # 5. 构建统一结果
            result = UnifiedProcessingResult(
                processing_result=processing_result,
                chunking_result=chunking_result,
                file_path=file_path,
                document_type=detected_type,
                total_processing_time=total_processing_time,
                chunks=[],  # 将在__post_init__中设置
                tables=[],  # 将在__post_init__中设置
                images=[],  # 将在__post_init__中设置
                extracted_text="",  # 将在__post_init__中设置
                language_detected="",  # 将在__post_init__中设置
                metadata={}  # 将在__post_init__中设置
            )
            
            logger.info(f"文档处理完成: {file_path} "
                       f"({len(result.chunks)} 个分块, {len(result.tables)} 个表格, "
                       f"{len(result.images)} 个图像, 耗时 {total_processing_time:.2f}s)")
            
            return result
            
        except Exception as e:
            logger.error(f"统一处理文档时发生错误: {e}")
            raise RuntimeError(f"文档处理失败: {e}")
    
    async def batch_process_documents(self, file_paths: List[str], 
                                   options: UnifiedProcessingOptions = None) -> List[UnifiedProcessingResult]:
        """批量处理文档
        
        Args:
            file_paths: 文件路径列表
            options: 统一处理选项
            
        Returns:
            List[UnifiedProcessingResult]: 处理结果列表
        """
        results = []
        
        for file_path in file_paths:
            try:
                result = await self.process_document(file_path, options)
                results.append(result)
            except Exception as e:
                logger.error(f"批量处理文件 {file_path} 时发生错误: {e}")
                # 继续处理其他文件，不中断批量处理
                # 创建错误结果
                error_result = UnifiedProcessingResult(
                    processing_result=EnhancedProcessingResult(
                        elements=[], element_count=0, element_types=[],
                        document_type="error", processing_strategy="failed",
                        metadata={"error": str(e)}, processing_time=0.0
                    ),
                    chunking_result=EnhancedChunkingResult(
                        chunks=[], chunk_count=0, chunk_strategy="failed",
                        metadata={"error": str(e)}, processing_time=0.0
                    ),
                    file_path=file_path,
                    document_type="error",
                    total_processing_time=0.0,
                    chunks=[],
                    tables=[],
                    images=[],
                    extracted_text="",
                    language_detected="",
                    metadata={"error": str(e)}
                )
                results.append(error_result)
        
        return results
    
    def _detect_document_type(self, file_path: str, specified_type: str) -> str:
        """智能检测文档类型"""
        if specified_type and specified_type != "auto":
            return specified_type
        
        # 基于文件扩展名检测
        file_ext = os.path.splitext(file_path)[1].lower().lstrip('.')
        
        ext_mapping = {
            'pdf': 'pdf',
            'docx': 'word',
            'doc': 'word',
            'xlsx': 'excel',
            'xls': 'excel',
            'csv': 'excel'
        }
        
        return ext_mapping.get(file_ext, 'unknown')
    
    def _optimize_processing_options(self, options: UnifiedProcessingOptions) -> EnhancedProcessingOptions:
        """优化处理选项"""
        processing_options = options.to_processing_options()
        
        # 根据文档类型优化策略
        if options.document_type == "pdf":
            # PDF文档使用高分辨率策略
            processing_options.strategy = "hi_res"
            processing_options.enable_ocr = options.enable_ocr
            processing_options.ocr_languages = options.ocr_languages
        elif options.document_type == "word":
            # Word文档通常不需要OCR
            processing_options.strategy = "hi_res"
            processing_options.enable_ocr = False
        elif options.document_type == "excel":
            # Excel文档使用快速策略
            processing_options.strategy = "fast"
            processing_options.enable_ocr = False
        
        return processing_options
    
    def _optimize_chunking_options(self, options: UnifiedProcessingOptions) -> EnhancedChunkingOptions:
        """优化分块选项"""
        chunking_options = options.to_chunking_options()
        
        # 智能选择分块策略
        if options.chunking_strategy == "auto":
            if options.gjb438c_template_aware:
                chunking_options.strategy = "gjb438c_template"
            elif options.language != "en":
                chunking_options.strategy = "multilingual_ocr"
            else:
                chunking_options.strategy = "enhanced_title"
        
        # 根据文档类型调整参数
        if options.document_type == "excel":
            # Excel文档（表格）使用较小的分块
            chunking_options.chunk_size = min(options.chunk_size, 1000)
            chunking_options.combine_text_under_n_chars = 200
        elif options.document_type == "pdf":
            # PDF文档可能需要更大的重叠
            chunking_options.chunk_overlap = max(options.chunk_overlap, 150)
        
        return chunking_options
    
    def get_supported_formats(self) -> List[str]:
        """获取支持的文件格式"""
        return self.supported_formats.copy()
    
    def export_results_to_json(self, result: UnifiedProcessingResult, 
                              output_path: str) -> str:
        """将处理结果导出为JSON文件
        
        Args:
            result: 处理结果
            output_path: 输出文件路径
            
        Returns:
            str: 输出文件路径
        """
        import json
        
        # 构建可序列化的结果数据
        export_data = {
            "file_path": result.file_path,
            "document_type": result.document_type,
            "total_processing_time": result.total_processing_time,
            "language_detected": result.language_detected,
            "chunk_count": len(result.chunks),
            "table_count": len(result.tables),
            "image_count": len(result.images),
            "extracted_text": result.extracted_text,
            "metadata": result.metadata,
            "chunks": [
                {
                    "text": getattr(chunk, 'text', str(chunk)) if not isinstance(chunk, str) else chunk,
                    "category": getattr(chunk, 'category', 'Unknown') if not isinstance(chunk, str) else 'Text',
                    "metadata": getattr(chunk, 'metadata', {}).__dict__ if hasattr(chunk, 'metadata') and not isinstance(chunk, str) else {}
                }
                for chunk in result.chunks[:10]  # 只导出前10个分块作为示例
            ],
            "tables": result.tables,
            "gjb438c_metadata": result.processing_result.gjb438c_metadata
        }
        
        # 确保输出目录存在
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # 写入JSON文件
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False, default=str)
        
        logger.info(f"处理结果已导出到: {output_path}")
        return output_path
    
    def export_tables_to_csv(self, result: UnifiedProcessingResult, 
                           output_dir: str) -> List[str]:
        """将表格导出为CSV文件"""
        return self.structured_processor.extract_tables_to_csv(
            result.processing_result, output_dir
        )
    
    def export_images_to_files(self, result: UnifiedProcessingResult, 
                              output_dir: str) -> List[str]:
        """将图像导出为文件"""
        return self.structured_processor.save_images_to_files(
            result.processing_result, output_dir
        )


# 使用示例
if __name__ == "__main__":
    import asyncio
    import json
    
    async def main():
        # 创建增强文档处理器
        processor = EnhancedDocumentProcessor()
        
        print("支持的文档格式:")
        print(processor.get_supported_formats())
        
        # 处理示例文件（如果存在）
        test_files = [
            "test.pdf",
            "test.docx",
            "test.xlsx"
        ]
        
        for file_path in test_files:
            if os.path.exists(file_path):
                try:
                    print(f"\n处理文件: {file_path}")
                    
                    # 创建统一处理选项
                    options = UnifiedProcessingOptions(
                        language="zh",
                        gjb438c_template_aware=True,
                        chunk_size=1500,
                        chunk_overlap=100,
                        enable_ocr=True,
                        ocr_languages="eng+chi_sim",
                        extract_tables=True,
                        extract_images=True,
                        infer_table_structure=True
                    )
                    
                    result = await processor.process_document(file_path, options)
                    
                    print(f"  文档类型: {result.document_type}")
                    print(f"  检测语言: {result.language_detected}")
                    print(f"  分块数量: {len(result.chunks)}")
                    print(f"  表格数量: {len(result.tables)}")
                    print(f"  图像数量: {len(result.images)}")
                    print(f"  处理时间: {result.total_processing_time:.2f}s")
                    
                    # 导出结果
                    output_dir = f"output_{os.path.splitext(os.path.basename(file_path))[0]}"
                    os.makedirs(output_dir, exist_ok=True)
                    
                    # 导出JSON结果
                    json_path = processor.export_results_to_json(
                        result, os.path.join(output_dir, "result.json")
                    )
                    print(f"  JSON结果: {json_path}")
                    
                    # 导出表格
                    if result.tables:
                        csv_files = processor.export_tables_to_csv(result, output_dir)
                        print(f"  CSV表格: {csv_files}")
                    
                    # 导出图像
                    if result.images:
                        image_files = processor.export_images_to_files(result, output_dir)
                        print(f"  图像文件: {image_files}")
                    
                except Exception as e:
                    print(f"  处理失败: {e}")
            else:
                print(f"文件不存在，跳过: {file_path}")
    
    # 运行示例
    asyncio.run(main())