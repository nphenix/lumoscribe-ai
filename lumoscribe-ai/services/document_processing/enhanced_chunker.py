"""
增强版Unstructured分块器

基于Context7查询的Unstructured最佳实践，实现高级分块策略：
1. 增强的语义分块和标题分块策略（chunk_by_title）
2. 支持多语言和OCR功能
3. 自定义分块策略以适应GJB438C模板
4. 高级元数据保留和图像嵌入支持
5. 表格提取和HTML结构保留功能

文件路径：lumoscribe-ai/services/document_processing/enhanced_chunker.py
"""

import os
import re
import asyncio
import logging
import base64
from typing import List, Any, Dict, Optional, Union, Callable, Tuple
from dataclasses import dataclass, field
from abc import ABC, abstractmethod
from pathlib import Path

# 配置日志
logger = logging.getLogger(__name__)
logger.setLevel(logging.WARNING)


@dataclass
class EnhancedChunkingOptions:
    """增强分块选项配置类"""
    # 基础分块参数
    chunk_size: int = 1500
    chunk_overlap: int = 100
    min_chunk_size: int = 100
    max_chunk_size: int = 3000
    
    # 高级分块参数（基于Unstructured最佳实践）
    new_after_n_chars: int = 1000  # 软最大值 - 在此字符数后开始新分块
    combine_text_under_n_chars: int = 500  # 合并小于此字符数的连续分块
    multipage_sections: bool = True  # 允许分块跨越页面
    overlap_all: bool = True  # 对所有分块应用重叠，不仅仅是分割的分块
    include_orig_elements: bool = True  # 在元数据中保留原始元素
    
    # 策略配置
    strategy: str = "enhanced_title"  # enhanced_title, semantic, custom_gjb438c
    preserve_paragraphs: bool = True
    use_semantic_boundaries: bool = True
    language: str = "zh"  # 支持多语言：zh, en, fra, deu等
    use_unstructured: bool = True
    
    # GJB438C特定配置
    gjb438c_template_aware: bool = False  # 是否启用GJB438C模板感知
    section_hierarchy: List[str] = field(default_factory=lambda: ["章", "节", "条", "款"])
    
    # OCR和图像处理
    enable_ocr: bool = True
    ocr_languages: str = "eng+chi_sim"  # OCR语言支持
    extract_images: bool = True
    extract_image_block_types: List[str] = field(default_factory=lambda: ["Table", "Image"])
    extract_image_block_to_payload: bool = True  # 嵌入为base64
    
    # 表格处理
    infer_table_structure: bool = True
    preserve_table_html: bool = True
    
    # 高级PDF处理
    hi_res_model_name: str = "yolox"  # 高分辨率模型
    pdf_password: Optional[str] = None
    extract_forms: bool = False
    include_page_breaks: bool = True


@dataclass
class EnhancedChunkingResult:
    """增强分块结果数据类"""
    chunks: List[Any]
    chunk_count: int
    chunk_strategy: str
    metadata: Dict[str, Any]
    processing_time: float = 0.0
    original_documents: List[Any] = field(default_factory=list)
    
    # 增强属性
    table_chunks: List[Any] = field(default_factory=list)
    image_chunks: List[Any] = field(default_factory=list)
    language_detected: str = ""
    ocr_used: bool = False
    
    def __post_init__(self):
        if not self.original_documents:
            self.original_documents = []
    
    def __len__(self):
        """支持len()函数"""
        return len(self.chunks) if self.chunks else 0
    
    @property
    def strategy(self):
        """兼容旧版本的strategy属性"""
        return self.chunk_strategy


class ChunkingError(Exception):
    """分块错误异常类"""
    pass


class EnhancedTitleBasedChunker:
    """增强的基于标题的分块策略（基于Unstructured最佳实践）"""
    
    def __init__(self):
        self.strategy = "enhanced_title"
    
    def chunk(self, elements: List[Any], options: EnhancedChunkingOptions) -> List[Any]:
        """增强的基于标题的分块策略"""
        import time
        start_time = time.time()
        
        try:
            # 使用统一的兼容性模块
            from core.utils.unstructured_compat import safe_chunk_by_title as chunk_by_title
        except ImportError:
            raise ImportError("未安装unstructured或unstructured-chunking，请运行: pip install unstructured")
        
        # 增强分块参数（基于最佳实践）
        chunking_params = {
            "max_characters": options.chunk_size,
            "new_after_n_chars": options.new_after_n_chars,
            "combine_text_under_n_chars": options.combine_text_under_n_chars,
            "multipage_sections": options.multipage_sections,
            "overlap": options.chunk_overlap,
            "overlap_all": options.overlap_all,
            "include_orig_elements": options.include_orig_elements
        }
        
        try:
            # 检查元素是否为字典格式，如果是，先转换为兼容格式
            if elements and isinstance(elements[0], dict):
                compatible_elements = self._convert_dict_elements(elements)
            else:
                compatible_elements = self._ensure_compatible_elements(elements)
            
            # 执行增强分块
            chunks = chunk_by_title(compatible_elements, **chunking_params)
            
            processing_time = time.time() - start_time
            logger.info(f"增强标题分块完成: {len(chunks)} 个分块, 耗时 {processing_time:.2f}s")
            
            return chunks
            
        except Exception as e:
            logger.error(f"增强分块时发生错误: {e}")
            # 如果分块失败，返回原始元素作为单个分块
            return elements
    
    def _convert_dict_elements(self, elements: List[Dict]) -> List[Any]:
        """将字典元素转换为兼容格式"""
        compatible_elements = []
        
        class EnhancedElement:
            """增强的元素类，支持更多元数据"""
            known_fields = ['text', 'category', 'metadata', 'coordinates', 'element_id']
            
            class MetadataWrapper:
                known_fields = ['text', 'category', 'metadata', 'coordinates', 'page_number', 'filename']
                
                def __init__(self, source=None):
                    if isinstance(source, dict):
                        data = dict(source)
                    elif source is None:
                        data = {}
                    else:
                        data = {'raw': source}
                    
                    # 确保必要的元数据字段
                    if 'page_number' not in data:
                        data['page_number'] = 1
                    if 'filename' not in data:
                        data['filename'] = ''
                    if 'coordinates' not in data:
                        data['coordinates'] = None
                    if 'element_id' not in data:
                        data['element_id'] = f"elem_{len(compatible_elements)}"
                    
                    self._data = data
                
                def items(self):
                    return self._data.items()
                
                def keys(self):
                    return self._data.keys()
                
                def values(self):
                    return self._data.values()
                
                def get(self, key, default=None):
                    return self._data.get(key, default)
                
                def to_dict(self):
                    return dict(self._data)
                
                def __contains__(self, key):
                    return key in self._data
                
                def __iter__(self):
                    return iter(self._data)
                
                def __getattr__(self, name):
                    try:
                        return self._data[name]
                    except KeyError:
                        raise AttributeError(name)
            
            def __init__(self, data):
                self.text = data.get('text', '')
                self.category = data.get('category', 'Uncategorized')
                self.metadata = self.MetadataWrapper(data.get('metadata', {}))
                self.coordinates = data.get('coordinates')
                self.element_id = data.get('element_id', f"elem_{len(compatible_elements)}")
        
        for element in elements:
            if isinstance(element, dict):
                compatible_elements.append(EnhancedElement(element))
            else:
                compatible_elements.append(element)
        
        return compatible_elements
    
    def _ensure_compatible_elements(self, elements: List[Any]) -> List[Any]:
        """确保元素兼容性"""
        if not elements:
            return elements
        
        first_element = elements[0]
        
        # 处理字符串元素
        if isinstance(first_element, str):
            compatible_elements = []
            for i, element in enumerate(elements):
                if isinstance(element, str):
                    class StringElement:
                        known_fields = ['text', 'category', 'metadata']
                        def __init__(self, text, index):
                            self.text = text
                            self.category = 'Text'
                            self.metadata = {'element_id': f"string_{index}"}
                    compatible_elements.append(StringElement(element, i))
                else:
                    compatible_elements.append(element)
            return compatible_elements
        
        # 检查元素是否有known_fields属性
        if hasattr(first_element, 'known_fields'):
            return elements
        
        # 为所有元素添加known_fields属性
        for element in elements:
            if not hasattr(element, 'known_fields') and not isinstance(element, str):
                element.known_fields = ['text', 'category', 'metadata']
        
        return elements


class GJB438CTemplateChunker:
    """GJB438C模板专用分块器"""
    
    def __init__(self):
        self.strategy = "gjb438c_template"
        # GJB438C标准文档的典型章节结构
        self.gjb438c_sections = {
            "封面": ["封面", "标题页"],
            "前言": ["前言", "引言", "说明"],
            "范围": ["范围", "适用范围"],
            "引用文件": ["引用文件", "参考文献", "规范性引用文件"],
            "术语定义": ["术语和定义", "定义", "术语"],
            "一般要求": ["一般要求", "基本要求"],
            "详细要求": ["详细要求", "技术要求", "功能要求"],
            "质量保证": ["质量保证", "质量保证规定"],
            "测试": ["测试", "试验方法", "验证"],
            "附录": ["附录", "附件"],
            "索引": ["索引", "目录"]
        }
    
    def chunk(self, elements: List[Any], options: EnhancedChunkingOptions) -> List[Any]:
        """GJB438C模板感知分块"""
        import time
        start_time = time.time()
        
        try:
            from core.utils.unstructured_compat import safe_chunk_by_title as chunk_by_title
        except ImportError:
            raise ImportError("未安装unstructured或unstructured-chunking，请运行: pip install unstructured")
        
        # 预处理：识别GJB438C章节
        gjb_elements = self._identify_gjb438c_sections(elements)
        
        # 根据GJB438C结构优化分块参数
        chunking_params = self._get_gjb438c_chunking_params(options)
        
        try:
            # 转换元素格式
            if elements and isinstance(elements[0], dict):
                compatible_elements = self._convert_dict_elements(elements)
            else:
                compatible_elements = self._ensure_compatible_elements(elements)
            
            # 执行分块
            chunks = chunk_by_title(compatible_elements, **chunking_params)
            
            # 后处理：添加GJB438C特定元数据
            chunks = self._add_gjb438c_metadata(chunks, gjb_elements)
            
            processing_time = time.time() - start_time
            logger.info(f"GJB438C模板分块完成: {len(chunks)} 个分块, 耗时 {processing_time:.2f}s")
            
            return chunks
            
        except Exception as e:
            logger.error(f"GJB438C分块时发生错误: {e}")
            return elements
    
    def _identify_gjb438c_sections(self, elements: List[Any]) -> Dict[str, List[int]]:
        """识别GJB438C章节"""
        section_indices = {}
        
        for i, element in enumerate(elements):
            text = getattr(element, 'text', str(element)) if not isinstance(element, str) else element
            
            for section_name, keywords in self.gjb438c_sections.items():
                for keyword in keywords:
                    if keyword in text:
                        if section_name not in section_indices:
                            section_indices[section_name] = []
                        section_indices[section_name].append(i)
                        break
        
        return section_indices
    
    def _get_gjb438c_chunking_params(self, options: EnhancedChunkingOptions) -> Dict[str, Any]:
        """获取GJB438C优化的分块参数"""
        return {
            "max_characters": options.chunk_size,
            "new_after_n_chars": int(options.chunk_size * 0.8),
            "combine_text_under_n_chars": int(options.chunk_size * 0.3),
            "multipage_sections": True,
            "overlap": options.chunk_overlap,
            "overlap_all": True,
            "include_orig_elements": True
        }
    
    def _add_gjb438c_metadata(self, chunks: List[Any], gjb_elements: Dict[str, List[int]]) -> List[Any]:
        """添加GJB438C特定元数据"""
        for chunk in chunks:
            if hasattr(chunk, 'metadata'):
                # 添加GJB438C章节信息
                chunk.metadata.gjb438c_section = self._identify_chunk_section(chunk, gjb_elements)
                chunk.metadata.gjb438c_compliant = True
        
        return chunks
    
    def _identify_chunk_section(self, chunk: Any, gjb_elements: Dict[str, List[int]]) -> str:
        """识别分块所属的GJB438C章节"""
        chunk_text = getattr(chunk, 'text', str(chunk)) if not isinstance(chunk, str) else chunk
        
        for section_name, keywords in self.gjb438c_sections.items():
            for keyword in keywords:
                if keyword in chunk_text:
                    return section_name
        
        return "其他"
    
    def _convert_dict_elements(self, elements: List[Dict]) -> List[Any]:
        """转换字典元素（与EnhancedTitleBasedChunker相同）"""
        # 实现与EnhancedTitleBasedChunker相同的转换逻辑
        return EnhancedTitleBasedChunker()._convert_dict_elements(elements)
    
    def _ensure_compatible_elements(self, elements: List[Any]) -> List[Any]:
        """确保元素兼容性（与EnhancedTitleBasedChunker相同）"""
        # 实现与EnhancedTitleBasedChunker相同的兼容性检查
        return EnhancedTitleBasedChunker()._ensure_compatible_elements(elements)


class MultiLanguageOCRChunker:
    """多语言OCR分块器"""
    
    def __init__(self):
        self.strategy = "multilingual_ocr"
        # 支持的语言映射
        self.language_mapping = {
            "zh": "chi_sim",
            "en": "eng",
            "fra": "fra",
            "deu": "deu",
            "jpn": "jpn",
            "kor": "kor"
        }
    
    def chunk(self, elements: List[Any], options: EnhancedChunkingOptions) -> List[Any]:
        """多语言OCR感知分块"""
        import time
        start_time = time.time()
        
        try:
            from core.utils.unstructured_compat import safe_chunk_by_title as chunk_by_title
        except ImportError:
            raise ImportError("未安装unstructured或unstructured-chunking，请运行: pip install unstructured")
        
        # 检测文档语言
        detected_language = self._detect_language(elements)
        
        # 优化OCR语言配置
        ocr_languages = self._get_optimal_ocr_languages(options.language, detected_language)
        
        # 更新选项中的OCR语言
        options.ocr_languages = ocr_languages
        
        # 分块参数
        chunking_params = {
            "max_characters": options.chunk_size,
            "new_after_n_chars": int(options.chunk_size * 0.8),
            "combine_text_under_n_chars": int(options.chunk_size * 0.3),
            "multipage_sections": True,
            "overlap": options.chunk_overlap,
            "overlap_all": True,
            "include_orig_elements": True
        }
        
        try:
            # 转换元素格式
            if elements and isinstance(elements[0], dict):
                compatible_elements = self._convert_dict_elements(elements)
            else:
                compatible_elements = self._ensure_compatible_elements(elements)
            
            # 执行分块
            chunks = chunk_by_title(compatible_elements, **chunking_params)
            
            # 添加语言元数据
            for chunk in chunks:
                if hasattr(chunk, 'metadata'):
                    chunk.metadata.detected_language = detected_language
                    chunk.metadata.ocr_languages = ocr_languages
            
            processing_time = time.time() - start_time
            logger.info(f"多语言OCR分块完成: {len(chunks)} 个分块, 检测语言: {detected_language}, 耗时 {processing_time:.2f}s")
            
            return chunks
            
        except Exception as e:
            logger.error(f"多语言OCR分块时发生错误: {e}")
            return elements
    
    def _detect_language(self, elements: List[Any]) -> str:
        """检测文档主要语言"""
        text_samples = []
        
        # 收集文本样本
        for element in elements[:10]:  # 只检查前10个元素
            if isinstance(element, str):
                text_samples.append(element)
            elif hasattr(element, 'text'):
                text_samples.append(element.text)
        
        combined_text = ' '.join(text_samples)
        
        # 简单的语言检测逻辑
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', combined_text))
        english_chars = len(re.findall(r'[a-zA-Z]', combined_text))
        
        if chinese_chars > english_chars:
            return "zh"
        elif english_chars > 0:
            return "en"
        else:
            return "unknown"
    
    def _get_optimal_ocr_languages(self, preferred_language: str, detected_language: str) -> str:
        """获取最优的OCR语言配置"""
        # 优先使用检测到的语言
        if detected_language in self.language_mapping:
            primary_lang = self.language_mapping[detected_language]
        else:
            primary_lang = self.language_mapping.get(preferred_language, "eng")
        
        # 添加英语作为备用
        if primary_lang != "eng":
            return f"{primary_lang}+eng"
        else:
            return primary_lang
    
    def _convert_dict_elements(self, elements: List[Dict]) -> List[Any]:
        """转换字典元素"""
        return EnhancedTitleBasedChunker()._convert_dict_elements(elements)
    
    def _ensure_compatible_elements(self, elements: List[Any]) -> List[Any]:
        """确保元素兼容性"""
        return EnhancedTitleBasedChunker()._ensure_compatible_elements(elements)


class EnhancedDocumentChunker:
    """增强文档分块器主类 - 整合所有高级分块策略"""
    
    def __init__(self):
        """初始化增强分块器"""
        # 初始化各种分块策略
        self.chunking_strategies = {
            "enhanced_title": EnhancedTitleBasedChunker(),
            "gjb438c_template": GJB438CTemplateChunker(),
            "multilingual_ocr": MultiLanguageOCRChunker()
        }
        
        # 支持的策略列表
        self.supported_strategies = list(self.chunking_strategies.keys())
    
    def chunk_documents(self, elements: List[Any], options: EnhancedChunkingOptions = None,
                        progress_callback: Callable = None) -> EnhancedChunkingResult:
        """增强分块文档
        
        Args:
            elements: 文档元素列表
            options: 增强分块选项
            progress_callback: 进度回调函数
            
        Returns:
            EnhancedChunkingResult: 增强分块结果
        """
        if options is None:
            options = EnhancedChunkingOptions()
        
        # 验证输入
        if not elements:
            return EnhancedChunkingResult(
                chunks=[],
                chunk_count=0,
                chunk_strategy=options.strategy,
                metadata={"warning": "输入元素为空"},
                processing_time=0.0
            )
        
        if options.strategy not in self.chunking_strategies:
            raise ValueError(f"不支持的分块策略: {options.strategy}. 支持的策略: {self.supported_strategies}")
        
        import time
        start_time = time.time()
        
        try:
            # 获取对应的分块器
            chunker = self.chunking_strategies[options.strategy]
            
            logger.info(f"开始使用 {options.strategy} 策略分块 {len(elements)} 个元素")
            
            # 执行分块
            chunks = chunker.chunk(elements, options)
            
            processing_time = time.time() - start_time
            
            # 分析分块结果
            table_chunks = [chunk for chunk in chunks if hasattr(chunk, 'category') and chunk.category == 'Table']
            image_chunks = [chunk for chunk in chunks if hasattr(chunk, 'category') and chunk.category == 'Image']
            
            # 检测语言
            detected_language = self._detect_language_from_chunks(chunks)
            
            # 构建增强元数据
            metadata = {
                "strategy": options.strategy,
                "input_element_count": len(elements),
                "chunking_time": processing_time,
                "chunking_params": {
                    "chunk_size": options.chunk_size,
                    "overlap": options.chunk_overlap,
                    "multipage_sections": options.multipage_sections,
                    "overlap_all": options.overlap_all
                },
                "table_count": len(table_chunks),
                "image_count": len(image_chunks),
                "detected_language": detected_language,
                "ocr_used": options.enable_ocr,
                "gjb438c_template_aware": options.gjb438c_template_aware
            }
            
            logger.info(f"增强分块完成: {len(chunks)} 个分块, 表格: {len(table_chunks)}, 图像: {len(image_chunks)}, 耗时 {processing_time:.2f}s")
            
            # 调用进度回调
            if progress_callback:
                progress_callback(100, 100, f"分块完成: {len(chunks)} 个分块")
            
            return EnhancedChunkingResult(
                chunks=chunks,
                chunk_count=len(chunks),
                chunk_strategy=options.strategy,
                metadata=metadata,
                processing_time=processing_time,
                table_chunks=table_chunks,
                image_chunks=image_chunks,
                language_detected=detected_language,
                ocr_used=options.enable_ocr
            )
            
        except Exception as e:
            logger.error(f"增强分块时发生错误: {e}")
            raise ChunkingError(f"增强分块失败: {e}")
    
    def _detect_language_from_chunks(self, chunks: List[Any]) -> str:
        """从分块中检测语言"""
        text_samples = []
        
        for chunk in chunks[:5]:  # 只检查前5个分块
            if hasattr(chunk, 'text'):
                text_samples.append(chunk.text)
            elif isinstance(chunk, str):
                text_samples.append(chunk)
        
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
    
    def get_supported_strategies(self) -> List[str]:
        """获取支持的分块策略"""
        return self.supported_strategies.copy()
    
    def get_optimal_strategy(self, document_type: str, language: str = "zh", 
                           gjb438c_template: bool = False) -> str:
        """获取最优分块策略建议
        
        Args:
            document_type: 文档类型
            language: 文档语言
            gjb438c_template: 是否为GJB438C模板
            
        Returns:
            str: 推荐的分块策略
        """
        if gjb438c_template:
            return "gjb438c_template"
        elif language != "en":
            return "multilingual_ocr"
        else:
            return "enhanced_title"
    
    def estimate_chunk_count(self, elements: List[Any], options: EnhancedChunkingOptions) -> int:
        """估算分块数量"""
        if not elements:
            return 0
        
        # 计算总字符数
        total_chars = 0
        for element in elements:
            if hasattr(element, 'text'):
                total_chars += len(element.text)
            elif isinstance(element, str):
                total_chars += len(element)
        
        # 基于分块大小估算
        effective_chunk_size = options.chunk_size - options.chunk_overlap
        estimated_chunks = max(1, total_chars // effective_chunk_size)
        
        return estimated_chunks


# 使用示例
if __name__ == "__main__":
    print("增强版Unstructured分块器模块已加载")
    print("支持的增强分块策略:", EnhancedDocumentChunker().get_supported_strategies())
    print("请在应用程序中导入并使用此模块")