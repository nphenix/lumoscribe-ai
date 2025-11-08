"""
增强版结构化文档处理器

基于Context7查询的Unstructured最佳实践，实现高级文档处理功能：
1. 表格提取和HTML结构保留功能
2. 增强元数据保留和图像嵌入支持
3. 优化PDF和DOCX处理的高级选项
4. 添加多语言支持和OCR功能
5. 高级PDF处理（密码保护、表单提取等）

文件路径：lumoscribe-ai/services/document_processing/enhanced_structured_processor.py
"""

import os
import asyncio
import logging
import base64
import json
from typing import Dict, Any, List, Optional, Union, Tuple
from dataclasses import dataclass, field
from abc import ABC, abstractmethod
from pathlib import Path
import io
from PIL import Image

# 导入文本清洗和元数据处理模块
from .text_cleaner import TextCleaner, TextCleaningConfig, TextCleaningPresets
from .metadata_processor import MetadataProcessor, DocumentMetadata

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class EnhancedProcessingOptions:
    """增强处理选项配置类"""
    # 基础选项
    include_metadata: bool = True
    strategy: str = "hi_res"  # fast, hi_res, auto
    
    # 表格处理选项
    infer_table_structure: bool = True
    preserve_table_html: bool = True
    extract_table_images: bool = True
    
    # 图像处理选项
    extract_images: bool = True
    extract_image_block_types: List[str] = field(default_factory=lambda: ["Table", "Image", "Figure"])
    extract_image_block_to_payload: bool = True  # 嵌入为base64
    extract_image_block_output_dir: Optional[str] = None
    
    # OCR和多语言选项
    enable_ocr: bool = True
    ocr_languages: str = "eng+chi_sim"  # 支持多语言：eng+chi_sim+fra+deu
    detect_language_per_element: bool = True
    
    # PDF高级选项
    hi_res_model_name: str = "yolox"  # yolox, detectron2_onnx
    pdf_password: Optional[str] = None
    extract_forms: bool = False
    form_extraction_skip_tables: bool = True
    include_page_breaks: bool = True
    starting_page_number: int = 1
    
    # PDFMiner文本提取参数调优
    pdfminer_line_margin: float = 0.5
    pdfminer_char_margin: float = 2.0
    pdfminer_word_margin: float = 0.185
    pdfminer_line_overlap: float = 0.5
    
    # 文档类型特定选项
    include_page_headers: bool = False
    include_page_footers: bool = False
    include_slide_notes: bool = True
    
    # 输出选项
    xml_keep_tags: bool = False
    skip_headers_and_footers: bool = True
    
    # GJB438C特定选项
    gjb438c_template_aware: bool = False
    extract_gjb438c_metadata: bool = True


@dataclass
class EnhancedProcessingResult:
    """增强处理结果数据类"""
    elements: List[Any]
    element_count: int
    element_types: List[str]
    document_type: str
    processing_strategy: str
    metadata: Dict[str, Any]
    processing_time: float = 0.0
    
    # 增强属性
    tables: List[Dict[str, Any]] = field(default_factory=list)
    images: List[Dict[str, Any]] = field(default_factory=list)
    extracted_text: str = ""
    language_detected: str = ""
    ocr_used: bool = False
    gjb438c_metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if not self.elements:
            self.elements = []
        if not self.element_types:
            self.element_types = []
        if not self.metadata:
            self.metadata = {}


class EnhancedBaseDocumentProcessor(ABC):
    """增强文档处理器基类"""
    
    def __init__(self, document_type: str):
        self.document_type = document_type
        self.supported_extensions = []
        # 初始化文本清洗器和元数据处理器
        self.text_cleaner = TextCleaner(TextCleaningPresets.get_chinese_config())
        self.metadata_processor = MetadataProcessor()
    
    @abstractmethod
    async def process(self, file_path: str, options: EnhancedProcessingOptions) -> EnhancedProcessingResult:
        """处理文档的抽象方法"""
        pass
    
    def validate_file(self, file_path: str) -> bool:
        """验证文件是否有效"""
        if not file_path:
            return False
        
        file_ext = os.path.splitext(file_path)[1].lower().lstrip('.')
        return file_ext in self.supported_extensions
    
    def _extract_tables_from_elements(self, elements: List[Any]) -> List[Dict[str, Any]]:
        """从元素中提取表格信息"""
        tables = []
        
        for element in elements:
            if hasattr(element, 'category') and element.category == 'Table':
                table_data = {
                    "type": "table",
                    "content": getattr(element, 'text', ''),
                    "html_content": getattr(element.metadata, 'text_as_html', '') if hasattr(element, 'metadata') else '',
                    "metadata": getattr(element, 'metadata', {}),
                    "coordinates": getattr(element, 'coordinates', None),
                    "page_number": getattr(element.metadata, 'page_number', None) if hasattr(element, 'metadata') else None
                }
                tables.append(table_data)
        
        return tables
    
    def _extract_images_from_elements(self, elements: List[Any]) -> List[Dict[str, Any]]:
        """从元素中提取图像信息"""
        images = []
        
        for element in elements:
            if hasattr(element, 'category') and element.category in ['Image', 'Figure']:
                image_data = {
                    "type": "image",
                    "content": getattr(element, 'text', ''),
                    "metadata": getattr(element, 'metadata', {}),
                    "coordinates": getattr(element, 'coordinates', None),
                    "page_number": getattr(element.metadata, 'page_number', None) if hasattr(element, 'metadata') else None
                }
                
                # 检查是否有base64图像数据
                if hasattr(element, 'metadata') and hasattr(element.metadata, 'image_base64'):
                    image_data["base64_data"] = element.metadata.image_base64
                    image_data["mime_type"] = getattr(element.metadata, 'image_mime_type', 'image/png')
                
                images.append(image_data)
        
        return images
    
    def _detect_language_from_elements(self, elements: List[Any]) -> str:
        """从元素中检测语言"""
        text_samples = []
        
        for element in elements[:10]:  # 只检查前10个元素
            if hasattr(element, 'text'):
                text_samples.append(element.text)
        
        combined_text = ' '.join(text_samples)
        
        # 简单的语言检测
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', combined_text))
        english_chars = len(re.findall(r'[a-zA-Z]', combined_text))
        
        if chinese_chars > english_chars:
            return "zh"
        elif english_chars > 0:
            return "en"
        else:
            return "unknown"
    
    def _extract_gjb438c_metadata(self, elements: List[Any]) -> Dict[str, Any]:
        """提取GJB438C特定元数据"""
        gjb438c_metadata = {
            "template_detected": False,
            "sections": {},
            "compliance_score": 0.0
        }
        
        # GJB438C标准章节关键词
        gjb438c_sections = {
            "封面": ["封面", "标题页", "文档编号"],
            "前言": ["前言", "引言", "编制说明"],
            "范围": ["范围", "适用范围", "1 范围"],
            "引用文件": ["引用文件", "参考文献", "2 规范性引用文件"],
            "术语定义": ["术语和定义", "定义", "3 术语和定义"],
            "一般要求": ["一般要求", "基本要求", "4 一般要求"],
            "详细要求": ["详细要求", "技术要求", "5 详细要求"],
            "质量保证": ["质量保证", "质量保证规定", "6 质保证"],
            "测试": ["测试", "试验方法", "7 测试"],
            "附录": ["附录", "附件", "附录A"],
            "索引": ["索引", "目录"]
        }
        
        # 检测章节
        for section_name, keywords in gjb438c_sections.items():
            for element in elements:
                if hasattr(element, 'text'):
                    text = element.text
                    for keyword in keywords:
                        if keyword in text:
                            if section_name not in gjb438c_metadata["sections"]:
                                gjb438c_metadata["sections"][section_name] = []
                            gjb438c_metadata["sections"][section_name].append({
                                "text": text,
                                "element_type": getattr(element, 'category', 'Unknown'),
                                "page_number": getattr(element.metadata, 'page_number', None) if hasattr(element, 'metadata') else None
                            })
                            break
        
        # 计算符合性分数
        detected_sections = len(gjb438c_metadata["sections"])
        total_sections = len(gjb438c_sections)
        gjb438c_metadata["compliance_score"] = detected_sections / total_sections
        gjb438c_metadata["template_detected"] = gjb438c_metadata["compliance_score"] > 0.5
        
        return gjb438c_metadata


class EnhancedPDFProcessor(EnhancedBaseDocumentProcessor):
    """增强PDF处理器"""
    
    def __init__(self):
        super().__init__("pdf")
        self.supported_extensions = ['pdf']
    
    async def process(self, file_path: str, options: EnhancedProcessingOptions) -> EnhancedProcessingResult:
        """处理PDF文档"""
        import time
        start_time = time.time()
        
        try:
            from core.utils.unstructured_compat import safe_partition_pdf as partition_pdf
        except ImportError:
            raise ImportError("未安装unstructured-pdf，请运行: pip install unstructured-pdf")
        
        # 构建处理参数
        processing_params = self._build_pdf_processing_params(options)
        
        # 处理文档
        elements = partition_pdf(filename=file_path, **processing_params)
        
        # 文本清洗
        if elements:
            elements = self.text_cleaner.clean_document_elements(elements)
        
        # 提取表格和图像
        tables = self._extract_tables_from_elements(elements)
        images = self._extract_images_from_elements(elements)
        
        # 提取纯文本
        extracted_text = self._extract_text_content(elements)
        
        # 检测语言
        detected_language = self._detect_language_from_elements(elements)
        
        # 提取GJB438C元数据
        gjb438c_metadata = {}
        if options.gjb438c_template_aware:
            gjb438c_metadata = self._extract_gjb438c_metadata(elements)
        
        # 提取详细元数据
        document_metadata = self.metadata_processor.process_elements(elements, file_path)
        
        # 构建处理结果元数据
        metadata = {
            "file_path": file_path,
            "document_type": self.document_type,
            "processing_options": processing_params,
            "table_count": len(tables),
            "image_count": len(images),
            "document_metadata": document_metadata.to_dict(),
            "structure_info": {
                "has_structure": len(document_metadata.structure.children) > 0,
                "chapter_count": len(self.metadata_processor.get_structure_by_level(document_metadata.structure, 1)),
                "section_count": len(self.metadata_processor.get_structure_by_level(document_metadata.structure, 2)),
                "quality_score": document_metadata.quality_score,
                "completeness_score": document_metadata.completeness_score
            },
            "ocr_used": options.enable_ocr,
            "ocr_languages": options.ocr_languages,
            "hi_res_model": options.hi_res_model_name,
            "pdf_password_used": options.pdf_password is not None,
            "forms_extracted": options.extract_forms
        }
        
        processing_time = time.time() - start_time
        
        return EnhancedProcessingResult(
            elements=elements,
            element_count=len(elements),
            element_types=list(set(getattr(el, 'category', 'Unknown') for el in elements)),
            document_type=self.document_type,
            processing_strategy="enhanced_pdf",
            metadata=metadata,
            processing_time=processing_time,
            tables=tables,
            images=images,
            extracted_text=extracted_text,
            language_detected=detected_language,
            ocr_used=options.enable_ocr,
            gjb438c_metadata=gjb438c_metadata
        )
    
    def _build_pdf_processing_params(self, options: EnhancedProcessingOptions) -> Dict[str, Any]:
        """构建PDF处理参数"""
        params = {
            "strategy": options.strategy,
            "include_metadata": options.include_metadata,
            "infer_table_structure": options.infer_table_structure,
            "extract_images_in_pdf": options.extract_images,
            "extract_image_block_types": options.extract_image_block_types,
            "extract_image_block_to_payload": options.extract_image_block_to_payload,
            "include_page_breaks": options.include_page_breaks,
            "starting_page_number": options.starting_page_number
        }
        
        # 添加OCR相关参数
        if options.enable_ocr:
            params["ocr_languages"] = options.ocr_languages
            params["detect_language_per_element"] = options.detect_language_per_element
        
        # 添加高分辨率模型参数
        if options.strategy == "hi_res":
            params["hi_res_model_name"] = options.hi_res_model_name
        
        # 添加密码保护
        if options.pdf_password:
            params["password"] = options.pdf_password
        
        # 添加表单提取
        if options.extract_forms:
            params["extract_forms"] = options.extract_forms
            params["form_extraction_skip_tables"] = options.form_extraction_skip_tables
        
        # 添加PDFMiner参数调优
        if options.strategy == "fast":
            params.update({
                "pdfminer_line_margin": options.pdfminer_line_margin,
                "pdfminer_char_margin": options.pdfminer_char_margin,
                "pdfminer_word_margin": options.pdfminer_word_margin,
                "pdfminer_line_overlap": options.pdfminer_line_overlap
            })
        
        # 添加图像输出目录
        if options.extract_image_block_output_dir:
            params["extract_image_block_output_dir"] = options.extract_image_block_output_dir
        
        return params
    
    def _extract_text_content(self, elements: List[Any]) -> str:
        """提取纯文本内容"""
        text_content = []
        
        for element in elements:
            if hasattr(element, 'text') and element.text.strip():
                text_content.append(element.text.strip())
        
        return '\n'.join(text_content)


class EnhancedWordProcessor(EnhancedBaseDocumentProcessor):
    """增强Word文档处理器"""
    
    def __init__(self):
        super().__init__("word")
        self.supported_extensions = ['docx', 'doc']
    
    async def process(self, file_path: str, options: EnhancedProcessingOptions) -> EnhancedProcessingResult:
        """处理Word文档"""
        import time
        start_time = time.time()
        
        try:
            from core.utils.unstructured_compat import safe_partition_docx as partition_docx
        except ImportError:
            raise ImportError("未安装unstructured-docx，请运行: pip install unstructured-docx")
        
        # 构建处理参数
        processing_params = self._build_word_processing_params(options)
        
        # 处理文档
        elements = partition_docx(filename=file_path, **processing_params)
        
        # 文本清洗
        if elements:
            elements = self.text_cleaner.clean_document_elements(elements)
        
        # 提取表格和图像
        tables = self._extract_tables_from_elements(elements)
        images = self._extract_images_from_elements(elements)
        
        # 提取纯文本
        extracted_text = self._extract_text_content(elements)
        
        # 检测语言
        detected_language = self._detect_language_from_elements(elements)
        
        # 提取GJB438C元数据
        gjb438c_metadata = {}
        if options.gjb438c_template_aware:
            gjb438c_metadata = self._extract_gjb438c_metadata(elements)
        
        # 提取详细元数据
        document_metadata = self.metadata_processor.process_elements(elements, file_path)
        
        # 构建处理结果元数据
        metadata = {
            "file_path": file_path,
            "document_type": self.document_type,
            "processing_options": processing_params,
            "table_count": len(tables),
            "image_count": len(images),
            "document_metadata": document_metadata.to_dict(),
            "structure_info": {
                "has_structure": len(document_metadata.structure.children) > 0,
                "chapter_count": len(self.metadata_processor.get_structure_by_level(document_metadata.structure, 1)),
                "section_count": len(self.metadata_processor.get_structure_by_level(document_metadata.structure, 2)),
                "quality_score": document_metadata.quality_score,
                "completeness_score": document_metadata.completeness_score
            }
        }
        
        processing_time = time.time() - start_time
        
        return EnhancedProcessingResult(
            elements=elements,
            element_count=len(elements),
            element_types=list(set(getattr(el, 'category', 'Unknown') for el in elements)),
            document_type=self.document_type,
            processing_strategy="enhanced_word",
            metadata=metadata,
            processing_time=processing_time,
            tables=tables,
            images=images,
            extracted_text=extracted_text,
            language_detected=detected_language,
            ocr_used=False,  # Word文档通常不需要OCR
            gjb438c_metadata=gjb438c_metadata
        )
    
    def _build_word_processing_params(self, options: EnhancedProcessingOptions) -> Dict[str, Any]:
        """构建Word处理参数"""
        params = {
            "include_metadata": options.include_metadata,
            "infer_table_structure": options.infer_table_structure,
            "include_page_breaks": options.include_page_breaks
        }
        
        # 添加图像提取参数
        if options.extract_images:
            params["extract_image_block_types"] = options.extract_image_block_types
            params["extract_image_block_to_payload"] = options.extract_image_block_to_payload
        
        return params
    
    def _extract_text_content(self, elements: List[Any]) -> str:
        """提取纯文本内容"""
        text_content = []
        
        for element in elements:
            if hasattr(element, 'text') and element.text.strip():
                text_content.append(element.text.strip())
        
        return '\n'.join(text_content)


class EnhancedExcelProcessor(EnhancedBaseDocumentProcessor):
    """增强Excel文档处理器"""
    
    def __init__(self):
        super().__init__("excel")
        self.supported_extensions = ['xlsx', 'xls', 'csv']
        # 使用保守的文本清洗配置，避免破坏表格结构
        self.text_cleaner = TextCleaner(TextCleaningPresets.get_conservative_config())
    
    async def process(self, file_path: str, options: EnhancedProcessingOptions) -> EnhancedProcessingResult:
        """处理Excel文档"""
        import time
        start_time = time.time()
        
        try:
            from core.utils.unstructured_compat import safe_partition_csv as partition_csv
            from core.utils.unstructured_compat import safe_partition_xlsx as partition_xlsx
            
            if file_path.endswith('.csv'):
                partition_func = partition_csv
            else:
                partition_func = partition_xlsx
        except ImportError:
            raise ImportError("未安装unstructured-xlsx或unstructured-csv，请运行: pip install unstructured-xlsx unstructured-csv")
        
        # 构建处理参数
        processing_params = self._build_excel_processing_params(options)
        
        # 处理文档
        elements = partition_func(filename=file_path, **processing_params)
        
        # 文本清洗（保守配置）
        if elements:
            elements = self.text_cleaner.clean_document_elements(elements)
        
        # 提取表格（Excel文档主要是表格）
        tables = self._extract_tables_from_elements(elements)
        
        # 提取纯文本
        extracted_text = self._extract_text_content(elements)
        
        # 检测语言
        detected_language = self._detect_language_from_elements(elements)
        
        # 提取详细元数据
        document_metadata = self.metadata_processor.process_elements(elements, file_path)
        
        # 构建处理结果元数据
        metadata = {
            "file_path": file_path,
            "document_type": self.document_type,
            "processing_options": processing_params,
            "table_count": len(tables),
            "document_metadata": document_metadata.to_dict(),
            "structure_info": {
                "has_structure": len(document_metadata.structure.children) > 0,
                "chapter_count": len(self.metadata_processor.get_structure_by_level(document_metadata.structure, 1)),
                "section_count": len(self.metadata_processor.get_structure_by_level(document_metadata.structure, 2)),
                "quality_score": document_metadata.quality_score,
                "completeness_score": document_metadata.completeness_score
            },
            "sheet_count": len(set(getattr(el.metadata, 'page_number', 1) for el in elements if hasattr(el, 'metadata')))
        }
        
        processing_time = time.time() - start_time
        
        return EnhancedProcessingResult(
            elements=elements,
            element_count=len(elements),
            element_types=list(set(getattr(el, 'category', 'Unknown') for el in elements)),
            document_type=self.document_type,
            processing_strategy="enhanced_excel",
            metadata=metadata,
            processing_time=processing_time,
            tables=tables,
            images=[],  # Excel文档通常不包含图像
            extracted_text=extracted_text,
            language_detected=detected_language,
            ocr_used=False,
            gjb438c_metadata={}
        )
    
    def _build_excel_processing_params(self, options: EnhancedProcessingOptions) -> Dict[str, Any]:
        """构建Excel处理参数"""
        params = {
            "include_metadata": options.include_metadata,
            "include_header": True,
            "infer_table_structure": options.infer_table_structure,
            "preserve_table_html": options.preserve_table_html
        }
        
        return params
    
    def _extract_text_content(self, elements: List[Any]) -> str:
        """提取纯文本内容"""
        text_content = []
        
        for element in elements:
            if hasattr(element, 'text') and element.text.strip():
                text_content.append(element.text.strip())
        
        return '\n'.join(text_content)


class EnhancedStructuredDocumentProcessor:
    """增强结构化文档处理器主类"""
    
    def __init__(self):
        """初始化增强结构化文档处理器"""
        self.processors = {
            'pdf': EnhancedPDFProcessor(),
            'docx': EnhancedWordProcessor(),
            'doc': EnhancedWordProcessor(),
            'xlsx': EnhancedExcelProcessor(),
            'xls': EnhancedExcelProcessor(),
            'csv': EnhancedExcelProcessor()
        }
        
        # 支持的格式列表
        self.supported_formats = list(self.processors.keys())
    
    async def process_document(self, file_path: str, options: EnhancedProcessingOptions = None) -> EnhancedProcessingResult:
        """处理结构化文档
        
        Args:
            file_path: 文档文件路径
            options: 增强处理选项
            
        Returns:
            EnhancedProcessingResult: 增强处理结果
        """
        if not file_path:
            raise ValueError("文件路径不能为空")
        
        if not os.path.exists(file_path):
            raise ValueError(f"文件不存在: {file_path}")
        
        # 获取文件扩展名
        file_ext = os.path.splitext(file_path)[1].lower().lstrip('.')
        
        if file_ext not in self.processors:
            raise ValueError(f"不支持的格式: {file_ext}. 支持的格式: {self.supported_formats}")
        
        # 获取对应的处理器
        processor = self.processors[file_ext]
        
        # 验证文件
        if not processor.validate_file(file_path):
            raise ValueError(f"文件验证失败: {file_path}")
        
        # 使用默认选项
        options = options or EnhancedProcessingOptions()
        
        logger.info(f"开始处理 {file_ext} 文档: {file_path}")
        
        try:
            # 执行处理
            result = await processor.process(file_path, options)
            
            logger.info(f"成功处理 {file_ext} 文档: {file_path} "
                       f"({result.element_count} 个元素, 表格: {len(result.tables)}, "
                       f"图像: {len(result.images)}, 耗时 {result.processing_time:.2f}s)")
            
            return result
            
        except ImportError as e:
            logger.error(f"缺少依赖库: {e}")
            raise
        
        except Exception as e:
            logger.error(f"处理文档时发生错误: {e}")
            raise RuntimeError(f"处理文档失败: {e}")
    
    async def batch_process_documents(self, file_paths: List[str], 
                                   options: EnhancedProcessingOptions = None) -> List[EnhancedProcessingResult]:
        """批量处理文档
        
        Args:
            file_paths: 文件路径列表
            options: 增强处理选项
            
        Returns:
            List[EnhancedProcessingResult]: 处理结果列表
        """
        results = []
        
        for file_path in file_paths:
            try:
                result = await self.process_document(file_path, options)
                results.append(result)
            except Exception as e:
                logger.error(f"处理文件 {file_path} 时发生错误: {e}")
                # 继续处理其他文件，不中断批量处理
                results.append(EnhancedProcessingResult(
                    elements=[],
                    element_count=0,
                    element_types=[],
                    document_type="error",
                    processing_strategy="failed",
                    metadata={"error": str(e), "file_path": file_path},
                    processing_time=0.0
                ))
        
        return results
    
    def get_supported_formats(self) -> List[str]:
        """获取支持的文件格式"""
        return self.supported_formats.copy()
    
    def extract_tables_to_csv(self, result: EnhancedProcessingResult, output_dir: str) -> List[str]:
        """将提取的表格保存为CSV文件
        
        Args:
            result: 处理结果
            output_dir: 输出目录
            
        Returns:
            List[str]: 保存的CSV文件路径列表
        """
        import csv
        import pandas as pd
        
        os.makedirs(output_dir, exist_ok=True)
        csv_files = []
        
        for i, table in enumerate(result.tables):
            if table.get("html_content"):
                try:
                    # 使用pandas解析HTML表格
                    dfs = pd.read_html(table["html_content"])
                    if dfs:
                        df = dfs[0]
                        csv_path = os.path.join(output_dir, f"table_{i+1}.csv")
                        df.to_csv(csv_path, index=False, encoding='utf-8')
                        csv_files.append(csv_path)
                except Exception as e:
                    logger.warning(f"无法解析表格 {i+1} 的HTML内容: {e}")
            else:
                # 直接保存文本内容
                csv_path = os.path.join(output_dir, f"table_{i+1}.csv")
                with open(csv_path, 'w', encoding='utf-8') as f:
                    f.write(table.get("content", ""))
                csv_files.append(csv_path)
        
        return csv_files
    
    def save_images_to_files(self, result: EnhancedProcessingResult, output_dir: str) -> List[str]:
        """将提取的图像保存为文件
        
        Args:
            result: 处理结果
            output_dir: 输出目录
            
        Returns:
            List[str]: 保存的图像文件路径列表
        """
        os.makedirs(output_dir, exist_ok=True)
        image_files = []
        
        for i, image in enumerate(result.images):
            if image.get("base64_data"):
                try:
                    # 解码base64数据
                    image_data = base64.b64decode(image["base64_data"])
                    mime_type = image.get("mime_type", "image/png")
                    
                    # 确定文件扩展名
                    if "jpeg" in mime_type or "jpg" in mime_type:
                        ext = ".jpg"
                    elif "png" in mime_type:
                        ext = ".png"
                    else:
                        ext = ".png"
                    
                    # 保存图像文件
                    image_path = os.path.join(output_dir, f"image_{i+1}{ext}")
                    with open(image_path, 'wb') as f:
                        f.write(image_data)
                    
                    image_files.append(image_path)
                except Exception as e:
                    logger.warning(f"无法保存图像 {i+1}: {e}")
        
        return image_files


# 使用示例
if __name__ == "__main__":
    import asyncio
    import json
    
    async def main():
        # 创建增强结构化文档处理器
        processor = EnhancedStructuredDocumentProcessor()
        
        print("支持的结构化文档格式:")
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
                    
                    # 创建增强处理选项
                    options = EnhancedProcessingOptions(
                        strategy="hi_res",
                        enable_ocr=True,
                        ocr_languages="eng+chi_sim",
                        infer_table_structure=True,
                        extract_images=True,
                        gjb438c_template_aware=True
                    )
                    
                    result = await processor.process_document(file_path, options)
                    
                    print(f"  元素数量: {result.element_count}")
                    print(f"  元素类型: {result.element_types}")
                    print(f"  表格数量: {len(result.tables)}")
                    print(f"  图像数量: {len(result.images)}")
                    print(f"  检测语言: {result.language_detected}")
                    print(f"  OCR使用: {result.ocr_used}")
                    print(f"  处理时间: {result.processing_time:.2f}s")
                    
                    # 提取文本内容预览
                    print(f"  文本内容预览: {result.extracted_text[:200]}...")
                    
                    # GJB438C元数据
                    if result.gjb438c_metadata:
                        print(f"  GJB438C符合性: {result.gjb438c_metadata.get('template_detected', False)}")
                        print(f"  GJB438C章节: {list(result.gjb438c_metadata.get('sections', {}).keys())}")
                    
                except Exception as e:
                    print(f"  处理失败: {e}")
            else:
                print(f"文件不存在，跳过: {file_path}")
    
    # 运行示例
    asyncio.run(main())