"""
文档类型检测器

基于Unstructured的能力，自动检测文档格式和类型
将文档分为结构化文档和扫描文档两大类
根据文档类型推荐最优处理策略
提取文档的基本元数据信息

文件路径：lumoscribe-ai/core/document_processing/document_type_detector.py
"""

import os
from typing import Dict, Any
from dataclasses import dataclass


@dataclass
class DocumentTypeInfo:
    """文档类型信息数据类"""
    file_path: str
    file_extension: str
    document_type: str  # "structured" 或 "scanned"
    recommended_strategy: str  # "fast", "hi_res", "auto"
    processing_hints: Dict[str, Any]


class DocumentTypeDetector:
    """文档类型检测器实现类"""
    
    def __init__(self):
        """初始化文档类型检测器"""
        # 结构化文档格式：可以直接解析的格式
        self.structured_formats = ['docx', 'xlsx', 'pptx', 'csv', 'xml', 'json']
        
        # 纯文本格式：可以直接读取的格式
        self.text_formats = ['txt', 'md', 'html']
        
        # 扫描文档格式：需要OCR处理的格式
        self.scanned_formats = ['pdf', 'jpg', 'jpeg', 'png', 'tiff', 'bmp', 'gif']
        
        # 支持的文档格式
        self.supported_formats = self.structured_formats + self.text_formats + self.scanned_formats
    
    def detect_document_type(self, file_path: str) -> DocumentTypeInfo:
        """检测文档类型和处理策略
        
        Args:
            file_path: 文档文件路径
            
        Returns:
            DocumentTypeInfo: 包含检测结果的文档类型信息
            
        Raises:
            ValueError: 当文件路径无效或文件不存在时
            ImportError: 当Unstructured库未安装时
        """
        if not file_path:
            raise ValueError("文件路径不能为空")
        
        if not os.path.exists(file_path):
            raise ValueError(f"文件不存在: {file_path}")
        
        # 获取文件扩展名
        file_ext = os.path.splitext(file_path)[1].lower().lstrip('.')
        
        # 基于文件扩展名的快速检测（优先使用）
        if file_ext in self.supported_formats:
            doc_type, strategy = self._detect_by_extension(file_ext)
        else:
            # 使用Unstructured自动检测
            doc_type, strategy = self._auto_detect_with_unstructured(file_path, file_ext)
        
        return DocumentTypeInfo(
            file_path=file_path,
            file_extension=file_ext,
            document_type=doc_type,
            recommended_strategy=strategy,
            processing_hints=self.get_processing_hints(doc_type, file_ext)
        )
    
    def _detect_by_extension(self, file_ext: str) -> tuple[str, str]:
        """基于文件扩展名快速检测文档类型
        
        Args:
            file_ext: 文件扩展名（不包含点号）
            
        Returns:
            tuple: (文档类型, 推荐策略)
        """
        if file_ext in self.structured_formats:
            return "structured", "fast"
        elif file_ext in self.text_formats:
            return "txt", "fast"
        elif file_ext in self.scanned_formats:
            return "scanned", "hi_res"
        else:
            # 未知格式，使用自动检测
            return "scanned", "auto"
    
    def _auto_detect_with_unstructured(self, file_path: str, file_ext: str) -> tuple[str, str]:
        """使用Unstructured库自动检测文档类型
        
        Args:
            file_path: 文件路径
            file_ext: 文件扩展名
            
        Returns:
            tuple: (文档类型, 推荐策略)
        """
        try:
            # 延迟导入Unstructured，避免启动时的依赖问题
            from unstructured.partition.auto import partition
            
            # 使用Unstructured进行快速检测
            elements = partition(filename=file_path, strategy="auto", include_metadata=False)
            
            # 如果能提取到元素，说明是结构化文档
            if elements and len(elements) > 0:
                return "structured", "auto"
            else:
                return "scanned", "hi_res"
                
        except ImportError:
            # Unstructured未安装，基于扩展名猜测
            if file_ext in ['pdf', 'jpg', 'jpeg', 'png', 'tiff', 'bmp', 'gif']:
                return "scanned", "hi_res"
            else:
                return "structured", "fast"
        except Exception:
            # 检测失败，保守估计为扫描文档
            return "scanned", "hi_res"
    
    def get_processing_hints(self, doc_type: str, file_ext: str) -> Dict[str, Any]:
        """获取处理提示
        
        Args:
            doc_type: 文档类型 ("structured" 或 "scanned")
            file_ext: 文件扩展名
            
        Returns:
            Dict: 处理提示配置
        """
        hints = {}
        
        if doc_type == "structured":
            # 结构化文档处理提示
            hints.update({
                "use_ocr": False,
                "infer_table_structure": True,
                "extract_images": False,
                "preserve_formatting": True,
                "extract_metadata": True
            })
        elif doc_type == "txt":
            # 纯文本文档处理提示
            hints.update({
                "use_ocr": False,
                "extract_text_only": True,
                "preserve_formatting": False,
                "extract_metadata": False
            })
        else:  # scanned
            # 扫描文档处理提示
            hints.update({
                "use_ocr": True,
                "ocr_languages": ["chi_sim", "eng"],  # 中文简体、英文
                "infer_table_structure": True,
                "extract_images": True,
                "image_enhancement": True,
                "confidence_threshold": 0.7
            })
        
        # 格式特定提示
        if file_ext == 'xlsx':
            hints.update({
                "include_sheet_names": True,
                "extract_formulas": False,
                "preserve_cell_formatting": True
            })
        elif file_ext == 'pptx':
            hints.update({
                "extract_slide_notes": True,
                "extract_slide_titles": True,
                "preserve_slide_order": True
            })
        elif file_ext in ['jpg', 'png', 'jpeg', 'tiff', 'bmp']:
            hints.update({
                "image_enhancement": True,
                "deskew": True,
                "denoise": True
            })
        elif file_ext == 'pdf':
            hints.update({
                "extract_page_numbers": True,
                "detect_headers_footers": True,
                "extract_bookmarks": False
            })
        elif file_ext == 'csv':
            hints.update({
                "detect_delimiter": True,
                "extract_header": True,
                "validate_encoding": True
            })
        
        return hints
    
    def is_supported_format(self, file_path: str) -> bool:
        """检查文件格式是否支持
        
        Args:
            file_path: 文件路径
            
        Returns:
            bool: 是否支持该格式
        """
        file_ext = os.path.splitext(file_path)[1].lower().lstrip('.')
        return file_ext in self.supported_formats
    
    def get_supported_formats(self) -> Dict[str, list]:
        """获取支持的文件格式列表
        
        Returns:
            Dict: 包含结构化、文本和扫描格式的字典
        """
        return {
            "structured": self.structured_formats.copy(),
            "text": self.text_formats.copy(),
            "scanned": self.scanned_formats.copy(),
            "all": self.supported_formats.copy()
        }
    
    def validate_file(self, file_path: str) -> Dict[str, Any]:
        """验证文件并返回详细信息
        
        Args:
            file_path: 文件路径
            
        Returns:
            Dict: 文件验证结果
        """
        if not os.path.exists(file_path):
            return {
                "valid": False,
                "error": f"文件不存在: {file_path}",
                "file_size": 0,
                "file_extension": ""
            }
        
        try:
            file_size = os.path.getsize(file_path)
            file_ext = os.path.splitext(file_path)[1].lower().lstrip('.')
            
            if file_size == 0:
                return {
                    "valid": False,
                    "error": "文件为空",
                    "file_size": 0,
                    "file_extension": file_ext
                }
            
            if file_size > 100 * 1024 * 1024:  # 100MB
                return {
                    "valid": False,
                    "error": "文件过大（超过100MB）",
                    "file_size": file_size,
                    "file_extension": file_ext
                }
            
            is_supported = self.is_supported_format(file_path)
            
            return {
                "valid": is_supported,
                "error": None if is_supported else f"不支持的文件格式: {file_ext}",
                "file_size": file_size,
                "file_extension": file_ext,
                "size_mb": round(file_size / (1024 * 1024), 2)
            }
            
        except Exception as e:
            return {
                "valid": False,
                "error": f"文件验证失败: {str(e)}",
                "file_size": 0,
                "file_extension": ""
            }


    def detect_type(self, content: bytes, filename: str = None) -> str:
        """检测文档类型
        
        Args:
            content: 文件内容
            filename: 文件名
            
        Returns:
            str: 文档类型
        """
        try:
            # 如果提供了文件名，使用文件名检测
            if filename:
                file_ext = os.path.splitext(filename)[1].lower().lstrip('.')
                if file_ext in self.supported_formats:
                    if file_ext in self.structured_formats:
                        return "structured"
                    else:
                        return "scanned"
            
            # 如果没有提供文件名或文件名不支持，尝试基于内容检测
            # 检查是否是ZIP压缩文件（DOCX、XLSX等Office文件的特征）
            if content and len(content) > 4:
                # DOCX、XLSX等Office文件实际上是ZIP压缩文件
                # ZIP文件的魔数是 PK\x03\x04
                if content.startswith(b'PK\x03\x04'):
                    return "structured"
            
            # 默认返回"scanned"
            return "scanned"
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"文档类型检测失败: {e}")
            return "unknown"
    
    def get_recommended_strategy(self, document_type: str) -> str:
        """获取推荐策略
        
        Args:
            document_type: 文档类型
            
        Returns:
            str: 推荐策略
        """
        if document_type == "structured":
            return "fast"
        elif document_type == "scanned":
            return "hi_res"
        else:
            return "auto"
    
    def get_processing_hints_for_type(self, document_type: str) -> Dict[str, Any]:
        """获取处理提示
        
        Args:
            document_type: 文档类型
            
        Returns:
            Dict: 处理提示
        """
        if document_type == "structured":
            return {
                "use_ocr": False,
                "extract_tables": True,
                "preserve_formatting": True
            }
        elif document_type == "scanned":
            return {
                "use_ocr": True,
                "extract_images": True,
                "enhance_images": True
            }
        else:
            return {
                "use_ocr": True,
                "extract_images": True,
                "enhance_images": True,
                "auto_detect": True
            }


# 使用示例
if __name__ == "__main__":
    import json
    
    # 创建文档类型检测器
    detector = DocumentTypeDetector()
    
    # 获取支持的格式
    print("支持的文件格式:")
    formats = detector.get_supported_formats()
    print(json.dumps(formats, indent=2, ensure_ascii=False))
    
    # 检测示例文件
    test_files = [
        "test.docx",
        "test.pdf",
        "test.jpg",
        "test.xlsx"
    ]
    
    print("\n文件类型检测示例:")
    for file_path in test_files:
        try:
            result = detector.detect_document_type(file_path)
            print(f"\n文件: {file_path}")
            print(f"  类型: {result.document_type}")
            print(f"  策略: {result.recommended_strategy}")
            print(f"  提示: {result.processing_hints}")
        except ValueError as e:
            print(f"\n文件: {file_path}")
            print(f"  错误: {e}")