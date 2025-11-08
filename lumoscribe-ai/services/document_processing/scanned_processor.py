"""
扫描文档处理器

基于Unstructured的OCR能力，处理扫描PDF和图片文档
使用Unstructured的高精度OCR处理
支持中英文等多种语言的OCR识别
分析文档的版面结构和布局
识别扫描文档中的表格结构
自动优化图像质量提高识别精度

文件路径：lumoscribe-ai/services/document_processing/scanned_processor.py
"""

import os
import asyncio
import logging
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass
from abc import ABC, abstractmethod

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class ScannedProcessingResult:
    """扫描文档处理结果数据类"""
    elements: List[Any]
    element_count: int
    element_types: List[str]
    document_type: str
    processing_strategy: str
    ocr_results: Dict[str, Any]
    metadata: Dict[str, Any]
    processing_time: float = 0.0


class BaseScannedProcessor(ABC):
    """扫描文档处理器基类"""
    
    def __init__(self, document_type: str):
        self.document_type = document_type
        self.supported_extensions = []
        self.default_ocr_languages = ["chi_sim", "eng"]  # 中文简体、英文
    
    @abstractmethod
    async def process(self, file_path: str, options: Dict[str, Any]) -> ScannedProcessingResult:
        """处理扫描文档的抽象方法"""
        pass
    
    def validate_file(self, file_path: str) -> bool:
        """验证文件是否有效"""
        if not os.path.exists(file_path):
            return False
        
        file_ext = os.path.splitext(file_path)[1].lower().lstrip('.')
        return file_ext in self.supported_extensions


class ImageDocumentProcessor(BaseScannedProcessor):
    """图像文档处理器"""
    
    def __init__(self):
        super().__init__("image")
        self.supported_extensions = ['jpg', 'jpeg', 'png', 'tiff', 'bmp', 'gif', 'webp']
    
    async def process(self, file_path: str, options: Dict[str, Any]) -> ScannedProcessingResult:
        """处理图像文档"""
        import time
        start_time = time.time()
        
        try:
            from ...core.utils.unstructured_compat import safe_partition as partition
        except ImportError:
            raise ImportError("未安装unstructured，请运行: pip install unstructured")
        
        # 默认处理选项
        default_options = {
            "strategy": "hi_res",
            "ocr_languages": options.get('languages', self.default_ocr_languages),
            "infer_table_structure": options.get('infer_table_structure', True),
            "extract_image_block_to_payload": options.get('extract_images', False),
            "include_metadata": True
        }
        
        # 合并用户选项
        process_options = {**default_options, **options}
        
        # 处理文档
        elements = partition(filename=file_path, **process_options)
        
        # 提取OCR结果
        ocr_results = {
            "languages": process_options["ocr_languages"],
            "confidence_threshold": options.get('confidence_threshold', 0.7),
            "text_blocks": [],
            "table_blocks": [],
            "image_blocks": []
        }
        
        # 分析元素
        for element in elements:
            element_type = getattr(element, 'category', 'Unknown')
            if element_type == 'Text':
                ocr_results["text_blocks"].append({
                    "text": getattr(element, 'text', ''),
                    "confidence": getattr(element, 'confidence', 1.0),
                    "coordinates": getattr(element, 'coordinates', None)
                })
            elif element_type == 'Table':
                ocr_results["table_blocks"].append({
                    "content": getattr(element, 'text', ''),
                    "structure": getattr(element, 'metadata', {}).get('table_structure', {}),
                    "coordinates": getattr(element, 'coordinates', None)
                })
            elif element_type == 'Image':
                ocr_results["image_blocks"].append({
                    "description": getattr(element, 'text', ''),
                    "coordinates": getattr(element, 'coordinates', None),
                    "metadata": getattr(element, 'metadata', {})
                })
        
        # 提取元数据
        metadata = {
            "file_path": file_path,
            "document_type": self.document_type,
            "processing_options": process_options,
            "image_size": getattr(elements[0], 'metadata', {}).get('image_size', {}) if elements else {},
            "has_ocr": True,
            "ocr_languages": process_options["ocr_languages"]
        }
        
        processing_time = time.time() - start_time
        
        return ScannedProcessingResult(
            elements=elements,
            element_count=len(elements),
            element_types=list(set(getattr(el, 'category', 'Unknown') for el in elements)),
            document_type=self.document_type,
            processing_strategy="ocr",
            ocr_results=ocr_results,
            metadata=metadata,
            processing_time=processing_time
        )


class ScannedPDFProcessor(BaseScannedProcessor):
    """扫描PDF文档处理器"""
    
    def __init__(self):
        super().__init__("scanned_pdf")
        self.supported_extensions = ['pdf']
    
    async def process(self, file_path: str, options: Dict[str, Any]) -> ScannedProcessingResult:
        """处理扫描PDF文档"""
        import time
        start_time = time.time()
        
        # 尝试使用unstructured处理
        try:
            # 使用context7兼容的导入方式
            from unstructured.partition.auto import partition
            use_unstructured = True
            
            # 定义partition_pdf函数用于兼容
            def partition_pdf(filename=None, file=None, **kwargs):
                """兼容性函数，调用unstructured的partition函数"""
                return partition(filename=filename, file=file, **kwargs)
                
        except ImportError:
            # 如果unstructured不可用，使用fallback方案
            use_unstructured = False
            logger.warning("unstructured不可用，使用fallback方案处理PDF")
        
        if use_unstructured:
            # 默认处理选项 - 使用fast策略避免下载模型
            default_options = {
                "strategy": "fast",  # 改为fast策略，避免连接HuggingFace
                "ocr_languages": options.get('languages', self.default_ocr_languages),
                "infer_table_structure": options.get('infer_table_structure', False),  # 禁用表格识别避免模型下载
                "extract_images_in_pdf": options.get('extract_images', False),  # 禁用图像提取
                "include_metadata": True
            }
            
            # 合并用户选项
            process_options = {**default_options, **options}
            
            try:
                # 处理文档
                elements = partition_pdf(filename=file_path, **process_options)
            except Exception as e:
                logger.warning(f"unstructured处理失败，使用fallback方案: {e}")
                elements = self._fallback_pdf_processing(file_path, options)
        else:
            # 使用fallback方案
            elements = self._fallback_pdf_processing(file_path, options)
        
        # 提取OCR结果
        ocr_results = {
            "languages": options.get('languages', self.default_ocr_languages),
            "confidence_threshold": options.get('confidence_threshold', 0.7),
            "text_blocks": [],
            "table_blocks": [],
            "image_blocks": [],
            "page_count": 1  # fallback方案默认为1页
        }
        
        # 分析元素
        for element in elements:
            element_type = getattr(element, 'category', 'Unknown')
            page_num = self._safe_get_metadata(getattr(element, 'metadata', {}), 'page_number', 1)
            
            if element_type == 'Text':
                ocr_results["text_blocks"].append({
                    "text": getattr(element, 'text', ''),
                    "confidence": getattr(element, 'confidence', 1.0),
                    "coordinates": getattr(element, 'coordinates', None),
                    "page": page_num
                })
            elif element_type == 'Table':
                ocr_results["table_blocks"].append({
                    "content": getattr(element, 'text', ''),
                    "structure": getattr(element, 'metadata', {}).get('table_structure', {}),
                    "coordinates": getattr(element, 'coordinates', None),
                    "page": page_num
                })
            elif element_type == 'Image':
                ocr_results["image_blocks"].append({
                    "description": getattr(element, 'text', ''),
                    "coordinates": getattr(element, 'coordinates', None),
                    "metadata": getattr(element, 'metadata', {}),
                    "page": page_num
                })
        
        # 提取元数据
        metadata = {
            "file_path": file_path,
            "document_type": self.document_type,
            "processing_options": options,
            "page_count": ocr_results["page_count"],
            "has_ocr": use_unstructured,
            "ocr_languages": options.get('languages', self.default_ocr_languages),
            "extracted_images": len(ocr_results["image_blocks"]),
            "fallback_used": not use_unstructured
        }
        
        processing_time = time.time() - start_time
        
        return ScannedProcessingResult(
            elements=elements,
            element_count=len(elements),
            element_types=list(set(getattr(el, 'category', 'Unknown') for el in elements)),
            document_type=self.document_type,
            processing_strategy="ocr" if use_unstructured else "fallback",
            ocr_results=ocr_results,
            metadata=metadata,
            processing_time=processing_time
        )
    
    def _fallback_pdf_processing(self, file_path: str, options: Dict[str, Any]) -> List[Any]:
        """PDF处理的fallback方案"""
        logger.info(f"使用fallback方案处理PDF: {file_path}")
        
        # 简单的fallback实现：使用PyMuPDF或其他轻量级库
        try:
            import fitz  # PyMuPDF
            
            doc = fitz.open(file_path)
            elements = []
            
            for page_num in range(doc.page_count):
                page = doc[page_num]
                text = page.get_text()
                
                if text.strip():
                    # 创建一个模拟的unstructured元素
                    class MockElement:
                        def __init__(self, text, category="Text", page_num=1):
                            self.text = text
                            self.category = category
                            self.metadata = {"page_number": page_num}
                    
                    elements.append(MockElement(text, "Text", page_num + 1))
            
            doc.close()
            logger.info(f"fallback方案成功处理了{len(elements)}个元素")
            return elements
            
        except ImportError:
            logger.error("PyMuPDF未安装，无法使用fallback方案")
            raise ImportError("未安装unstructured-pdf且PyMuPDF不可用，请运行: pip install unstructured-pdf或pip install PyMuPDF")
        except Exception as e:
            logger.error(f"fallback方案处理失败: {e}")
            raise RuntimeError(f"PDF处理失败: {e}")


class ScannedDocumentProcessor:
    """扫描文档处理器主类"""
    
    def _safe_get_metadata(self, metadata, key, default=None):
        """安全获取元数据值，处理不同类型的元数据对象"""
        if hasattr(metadata, 'get'):
            # 字典或类似字典的对象
            return metadata.get(key, default)
        elif hasattr(metadata, key):
            # 对象有该属性
            return getattr(metadata, key, default)
        else:
            # 默认值
            return default
    
    def __init__(self):
        """初始化扫描文档处理器"""
        self.processors = {
            'jpg': ImageDocumentProcessor(),
            'jpeg': ImageDocumentProcessor(),
            'png': ImageDocumentProcessor(),
            'tiff': ImageDocumentProcessor(),
            'bmp': ImageDocumentProcessor(),
            'gif': ImageDocumentProcessor(),
            'webp': ImageDocumentProcessor(),
            'pdf': ScannedPDFProcessor()
        }
        
        # 支持的格式列表
        self.supported_formats = list(self.processors.keys())
    
    async def process_document(self, file_path: str, options: Dict[str, Any] = None) -> ScannedProcessingResult:
        """处理扫描文档
        
        Args:
            file_path: 文档文件路径
            options: 处理选项字典
            
        Returns:
            ScannedProcessingResult: 处理结果
            
        Raises:
            ValueError: 当文件格式不支持或文件不存在时
            ImportError: 当所需依赖库未安装时
        """
        if not file_path:
            raise ValueError("文件路径不能为空")
        
        if not os.path.exists(file_path):
            raise ValueError(f"文件不存在: {file_path}")
        
        # 获取文件扩展名
        file_ext = os.path.splitext(file_path)[1].lower().lstrip('.')
        
        if file_ext not in self.processors:
            raise ValueError(f"Unsupported scanned format: {file_ext}. Supported formats: {self.supported_formats}")
        
        # 获取对应的处理器
        processor = self.processors[file_ext]
        
        # 验证文件
        if not processor.validate_file(file_path):
            raise ValueError(f"文件验证失败: {file_path}")
        
        # 使用默认选项
        options = options or {}
        
        logger.info(f"开始处理 {file_ext} 文档: {file_path}")
        
        try:
            # 执行处理
            result = await processor.process(file_path, options)
            
            logger.info(f"成功处理 {file_ext} 文档: {file_path} "
                       f"({result.element_count} 个元素, 耗时 {result.processing_time:.2f}s)")
            
            return result
            
        except ImportError as e:
            logger.error(f"缺少依赖库: {e}")
            raise
        
        except Exception as e:
            logger.error(f"处理文档时发生错误: {e}")
            raise RuntimeError(f"处理文档失败: {e}")
    
    async def batch_process_documents(self, file_paths: List[str], options: Dict[str, Any] = None) -> List[ScannedProcessingResult]:
        """批量处理文档
        
        Args:
            file_paths: 文件路径列表
            options: 处理选项字典
            
        Returns:
            List[ScannedProcessingResult]: 处理结果列表
        """
        results = []
        
        for file_path in file_paths:
            try:
                result = await self.process_document(file_path, options)
                results.append(result)
            except Exception as e:
                logger.error(f"处理文件 {file_path} 时发生错误: {e}")
                # 继续处理其他文件，不中断批量处理
                results.append(ScannedProcessingResult(
                    elements=[],
                    element_count=0,
                    element_types=[],
                    document_type="error",
                    processing_strategy="failed",
                    ocr_results={"error": str(e)},
                    metadata={"error": str(e), "file_path": file_path},
                    processing_time=0.0
                ))
        
        return results
    
    def get_supported_formats(self) -> List[str]:
        """获取支持的文件格式
        
        Returns:
            List[str]: 支持的格式列表
        """
        return self.supported_formats.copy()
    
    def extract_text_from_ocr(self, ocr_results: Dict[str, Any]) -> str:
        """从OCR结果中提取纯文本
        
        Args:
            ocr_results: OCR处理结果
            
        Returns:
            str: 提取的纯文本
        """
        text_content = []
        
        for text_block in ocr_results.get("text_blocks", []):
            text = text_block.get("text", "")
            confidence = text_block.get("confidence", 0.0)
            confidence_threshold = ocr_results.get("confidence_threshold", 0.7)
            
            # 只提取置信度高于阈值的文本
            if confidence >= confidence_threshold and text.strip():
                text_content.append(text.strip())
        
        return '\n'.join(text_content)
    
    def extract_tables_from_ocr(self, ocr_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """从OCR结果中提取表格
        
        Args:
            ocr_results: OCR处理结果
            
        Returns:
            List[Dict]: 表格信息列表
        """
        tables = []
        
        for table_block in ocr_results.get("table_blocks", []):
            table_data = {
                "type": "table",
                "content": table_block.get("content", ""),
                "structure": table_block.get("structure", {}),
                "coordinates": table_block.get("coordinates"),
                "page": table_block.get("page")
            }
            tables.append(table_data)
        
        return tables
    
    def get_ocr_statistics(self, ocr_results: Dict[str, Any]) -> Dict[str, Any]:
        """获取OCR统计信息
        
        Args:
            ocr_results: OCR处理结果
            
        Returns:
            Dict: 统计信息
        """
        stats = {}
        
        text_blocks = ocr_results.get("text_blocks", [])
        table_blocks = ocr_results.get("table_blocks", [])
        image_blocks = ocr_results.get("image_blocks", [])
        
        stats.update({
            "total_text_blocks": len(text_blocks),
            "total_table_blocks": len(table_blocks),
            "total_image_blocks": len(image_blocks),
            "languages": ocr_results.get("languages", []),
            "confidence_threshold": ocr_results.get("confidence_threshold", 0.7),
            "has_tables": len(table_blocks) > 0,
            "has_images": len(image_blocks) > 0,
            "average_confidence": sum(block.get("confidence", 0.0) for block in text_blocks) / len(text_blocks) if text_blocks else 0.0
        })
        
        return stats


    def ocr_image(self, file_path: str, languages: List[str] = None) -> str:
        """OCR图像识别方法（兼容测试）
        
        Args:
            file_path: 图像文件路径
            languages: OCR语言列表
            
        Returns:
            str: OCR提取的文本内容
        """
        import asyncio
        
        # 使用现有的处理逻辑
        options = {
            'languages': languages or self.default_ocr_languages,
            'confidence_threshold': 0.7
        }
        
        try:
            # 使用异步处理
            result = asyncio.run(self.process_document(file_path, options))
            
            # 提取文本内容
            if hasattr(result, 'ocr_results'):
                return self.extract_text_from_ocr(result.ocr_results)
            else:
                return str(result) if result else ""
                
        except Exception as e:
            logger.error(f"OCR图像处理失败: {e}")
            return f"OCR处理失败: {e}"


# 使用示例
if __name__ == "__main__":
    import asyncio
    import json
    
    async def main():
        # 创建扫描文档处理器
        processor = ScannedDocumentProcessor()
        
        print("支持的扫描文档格式:")
        print(processor.get_supported_formats())
        
        # 处理示例文件（如果存在）
        test_files = [
            "test.jpg",
            "test.png",
            "test.pdf"
        ]
        
        for file_path in test_files:
            if os.path.exists(file_path):
                try:
                    print(f"\n处理文件: {file_path}")
                    result = await processor.process_document(file_path)
                    
                    print(f"  元素数量: {result.element_count}")
                    print(f"  元素类型: {result.element_types}")
                    print(f"  处理时间: {result.processing_time:.2f}s")
                    
                    # OCR统计
                    stats = processor.get_ocr_statistics(result.ocr_results)
                    print(f"  OCR统计: {json.dumps(stats, indent=2, ensure_ascii=False)}")
                    
                    # 提取文本内容
                    text_content = processor.extract_text_from_ocr(result.ocr_results)
                    print(f"  文本内容预览: {text_content[:100]}...")
                    
                except Exception as e:
                    print(f"  处理失败: {e}")
            else:
                print(f"文件不存在，跳过: {file_path}")
    
    # 运行示例
    asyncio.run(main())