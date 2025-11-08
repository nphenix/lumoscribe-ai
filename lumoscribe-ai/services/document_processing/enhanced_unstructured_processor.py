"""
增强的Unstructured处理器
基于Unstructured 0.18原生能力，提供更高级的文档处理功能
结合Unstructured原生API和我们的增强功能
"""

import os
import logging
from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass

# Unstructured原生导入
try:
    from unstructured.partition.auto import partition
    from unstructured.partition.pdf import partition_pdf
    from unstructured.partition.docx import partition_docx
    from unstructured.partition.xlsx import partition_xlsx
    from unstructured.partition.csv import partition_csv
    from unstructured.partition.pptx import partition_pptx
    from unstructured.partition.image import partition_image
    from unstructured.partition.html import partition_html
    from unstructured.partition.email import partition_email
    from unstructured.partition.msg import partition_msg
    
    # Unstructured清洗功能
    from unstructured.cleaners.core import (
        clean_bullets,
        clean_ordered_bullets,
        clean_ligatures,
        clean_non_ascii_chars,
        clean_extra_whitespace,
        group_broken_paragraphs,
        clean_prefix,
        clean_suffix,
        clean_postfix,
        clean_header_footer,
        clean_email,
        clean_phone_numbers,
        clean_urls,
        clean_currency_symbols,
        clean_punctuation,
        clean_quotes,
        clean_dashes,
        clean_unicode_quotes,
        clean_ascii_quotes,
        clean_extra_newlines,
        clean_trailing_whitespace,
        clean_leading_whitespace,
        clean_copyright_symbols,
        clean_trademark_symbols,
        clean_degree_symbols,
        clean_registered_symbols
    )
    from unstructured.cleaners.text import (
        normalize_whitespace,
        remove_empty_lines,
        fix_encoding_issues,
        standardize_quotes,
        normalize_hyphens,
        remove_control_characters,
        clean_text_blocks
    )
    
    # Unstructured分块功能
    from unstructured.chunking.title import chunk_by_title
    from unstructured.chunking.basic import chunk_elements
    
    # Unstructured序列化功能
    from unstructured.staging.base import (
        elements_to_json,
        elements_to_dicts,
        elements_to_md,
        elements_from_json,
        convert_to_dataframe,
        convert_to_csv
    )
    
    # Unstructured嵌入功能
    from unstructured.embed.huggingface import (
        HuggingFaceEmbeddingConfig,
        HuggingFaceEmbeddingEncoder
    )
    from unstructured.embed.openai import (
        OpenAIEmbeddingConfig,
        OpenAIEmbeddingEncoder
    )
    
    UNSTRUCTURED_NATIVE_AVAILABLE = True
except ImportError as e:
    UNSTRUCTURED_NATIVE_AVAILABLE = False
    logging.warning(f"Unstructured原生功能不可用: {e}")

# 导入我们的增强功能
from .text_cleaner import TextCleaner, TextCleaningConfig, TextCleaningPresets
from .metadata_processor import MetadataProcessor, DocumentMetadata, DocumentStructure
from .structure_analyzer import DocumentStructureAnalyzer, StructureQuery

# 配置日志
logger = logging.getLogger(__name__)


@dataclass
class EnhancedProcessingConfig:
    """增强处理配置"""
    # 使用Unstructured原生功能
    use_native_cleaning: bool = True
    use_native_chunking: bool = True
    use_native_serialization: bool = True
    use_native_embedding: bool = False  # 默认不使用，需要API密钥
    
    # 增强功能配置
    use_enhanced_cleaning: bool = True
    use_enhanced_metadata: bool = True
    use_enhanced_structure_analysis: bool = True
    
    # 文档处理选项
    strategy: str = "hi_res"  # fast, hi_res, auto
    infer_table_structure: bool = True
    extract_image_block_types: List[str] = None
    extract_image_block_output_dir: Optional[str] = None
    languages: List[str] = None
    detect_language_per_element: bool = True
    hi_res_model_name: str = "yolox"
    starting_page_number: int = 1
    
    # 清洗配置
    cleaning_config: Optional[TextCleaningConfig] = None
    
    def __post_init__(self):
        if self.extract_image_block_types is None:
            self.extract_image_block_types = ["Image", "Table"]
        if self.languages is None:
            self.languages = ["eng", "zh"]
        if self.cleaning_config is None:
            self.cleaning_config = TextCleaningPresets.get_chinese_config()


class EnhancedUnstructuredProcessor:
    """增强的Unstructured处理器"""
    
    def __init__(self, config: EnhancedProcessingConfig = None):
        """初始化处理器"""
        self.config = config or EnhancedProcessingConfig()
        self.logger = logging.getLogger(__name__)
        
        # 初始化组件
        if self.config.use_enhanced_cleaning:
            self.text_cleaner = TextCleaner(self.config.cleaning_config)
        
        if self.config.use_enhanced_metadata:
            self.metadata_processor = MetadataProcessor()
        
        if self.config.use_enhanced_structure_analysis:
            self.structure_analyzer = DocumentStructureAnalyzer()
        
        # 检查Unstructured原生功能可用性
        if not UNSTRUCTURED_NATIVE_AVAILABLE:
            self.logger.warning("Unstructured原生功能不可用，将使用降级模式")
    
    def partition_document(self, file_path: str, **kwargs) -> List[Any]:
        """使用Unstructured原生功能分区文档
        
        Args:
            file_path: 文档路径
            **kwargs: 分区选项
            
        Returns:
            List[Any]: 文档元素列表
        """
        if not UNSTRUCTURED_NATIVE_AVAILABLE:
            raise ImportError("Unstructured原生功能不可用")
        
        # 合并配置
        partition_options = {
            "strategy": self.config.strategy,
            "infer_table_structure": self.config.infer_table_structure,
            "extract_image_block_types": self.config.extract_image_block_types,
            "extract_image_block_output_dir": self.config.extract_image_block_output_dir,
            "languages": self.config.languages,
            "detect_language_per_element": self.config.detect_language_per_element,
            "hi_res_model_name": self.config.hi_res_model_name,
            "starting_page_number": self.config.starting_page_number
        }
        
        # 合并用户选项
        partition_options.update(kwargs)
        
        # 根据文件类型选择分区函数
        file_ext = os.path.splitext(file_path)[1].lower()
        
        try:
            if file_ext == '.pdf':
                elements = partition_pdf(filename=file_path, **partition_options)
            elif file_ext in ['.docx', '.doc']:
                elements = partition_docx(filename=file_path, **partition_options)
            elif file_ext in ['.xlsx', '.xls']:
                elements = partition_xlsx(filename=file_path, **partition_options)
            elif file_ext == '.csv':
                elements = partition_csv(filename=file_path, **partition_options)
            elif file_ext in ['.pptx', '.ppt']:
                elements = partition_pptx(filename=file_path, **partition_options)
            elif file_ext in ['.png', '.jpg', '.jpeg', '.tiff', '.bmp', '.heic']:
                elements = partition_image(filename=file_path, **partition_options)
            elif file_ext in ['.html', '.htm']:
                elements = partition_html(filename=file_path, **partition_options)
            elif file_ext in ['.eml']:
                elements = partition_email(filename=file_path, **partition_options)
            elif file_ext == '.msg':
                elements = partition_msg(filename=file_path, **partition_options)
            else:
                # 使用自动分区
                elements = partition(filename=file_path, **partition_options)
            
            self.logger.info(f"文档 {file_path} 分区完成，生成 {len(elements)} 个元素")
            return elements
            
        except Exception as e:
            self.logger.error(f"分区文档 {file_path} 失败: {e}")
            raise
    
    def clean_elements(self, elements: List[Any]) -> List[Any]:
        """清洗文档元素
        
        Args:
            elements: 文档元素列表
            
        Returns:
            List[Any]: 清洗后的文档元素列表
        """
        if not elements:
            return []
        
        # 使用Unstructured原生清洗功能
        if self.config.use_native_cleaning and UNSTRUCTURED_NATIVE_AVAILABLE:
            try:
                # 应用原生清洗器
                post_processors = []
                
                if self.config.cleaning_config.remove_extra_whitespace:
                    post_processors.append(clean_extra_whitespace)
                
                if self.config.cleaning_config.clean_bullets:
                    post_processors.append(clean_bullets)
                
                if self.config.cleaning_config.clean_ligatures:
                    post_processors.append(clean_ligatures)
                
                if self.config.cleaning_config.group_broken_paragraphs:
                    post_processors.append(group_broken_paragraphs)
                
                # 应用清洗器
                for element in elements:
                    if hasattr(element, 'text'):
                        for processor in post_processors:
                            element.text = processor(element.text)
                
                self.logger.info(f"使用Unstructured原生清洗功能处理了 {len(elements)} 个元素")
                
            except Exception as e:
                self.logger.error(f"Unstructured原生清洗失败: {e}")
        
        # 使用增强清洗功能
        if self.config.use_enhanced_cleaning and hasattr(self, 'text_cleaner'):
            elements = self.text_cleaner.clean_document_elements(elements)
            self.logger.info(f"使用增强清洗功能处理了 {len(elements)} 个元素")
        
        return elements
    
    def chunk_elements(self, elements: List[Any], **kwargs) -> List[Any]:
        """分块文档元素
        
        Args:
            elements: 文档元素列表
            **kwargs: 分块选项
            
        Returns:
            List[Any]: 分块后的文档元素列表
        """
        if not elements:
            return []
        
        # 使用Unstructured原生分块功能
        if self.config.use_native_chunking and UNSTRUCTURED_NATIVE_AVAILABLE:
            try:
                # 默认分块参数
                chunk_options = {
                    "max_characters": 1500,
                    "new_after_n_chars": 1000,
                    "combine_text_under_n_chars": 500,
                    "multipage_sections": True,
                    "overlap": 50,
                    "overlap_all": True,
                    "include_orig_elements": True
                }
                
                # 合并用户选项
                chunk_options.update(kwargs)
                
                # 使用标题分块
                chunks = chunk_by_title(elements, **chunk_options)
                
                self.logger.info(f"使用Unstructured原生分块功能处理了 {len(elements)} 个元素，生成 {len(chunks)} 个块")
                return chunks
                
            except Exception as e:
                self.logger.error(f"Unstructured原生分块失败: {e}")
        
        # 使用基础分块功能
        if UNSTRUCTURED_NATIVE_AVAILABLE:
            try:
                # 默认分块参数
                chunk_options = {
                    "max_characters": 1000,
                    "new_after_n_chars": 800,
                    "overlap": 50
                }
                
                # 合并用户选项
                chunk_options.update(kwargs)
                
                # 使用基础分块
                chunks = chunk_elements(elements, **chunk_options)
                
                self.logger.info(f"使用Unstructured基础分块功能处理了 {len(elements)} 个元素，生成 {len(chunks)} 个块")
                return chunks
                
            except Exception as e:
                self.logger.error(f"Unstructured基础分块失败: {e}")
        
        return elements  # 返回原始元素作为降级
    
    def extract_metadata(self, elements: List[Any], file_path: str = None) -> DocumentMetadata:
        """提取文档元数据
        
        Args:
            elements: 文档元素列表
            file_path: 文件路径
            
        Returns:
            DocumentMetadata: 文档元数据
        """
        if not elements:
            return DocumentMetadata()
        
        # 使用增强元数据处理功能
        if self.config.use_enhanced_metadata and hasattr(self, 'metadata_processor'):
            metadata = self.metadata_processor.process_elements(elements, file_path)
            self.logger.info(f"使用增强元数据处理功能提取了文档元数据")
            return metadata
        
        # 基础元数据提取
        metadata = DocumentMetadata()
        
        if file_path:
            metadata.filename = os.path.basename(file_path)
            metadata.file_path = file_path
            metadata.file_type = os.path.splitext(file_path)[1].lower().lstrip('.')
            
            if os.path.exists(file_path):
                stat = os.stat(file_path)
                metadata.file_size = stat.st_size
                metadata.created_date = stat.st_ctime
                metadata.modified_date = stat.st_mtime
        
        # 统计元素
        metadata.total_elements = len(elements)
        element_counts = {}
        total_characters = 0
        page_numbers = set()
        
        for element in elements:
            element_type = getattr(element, 'category', 'Unknown')
            element_counts[element_type] = element_counts.get(element_type, 0) + 1
            
            if hasattr(element, 'text'):
                total_characters += len(element.text)
            
            if hasattr(element, 'metadata') and hasattr(element.metadata, 'page_number'):
                page_numbers.add(element.metadata.page_number)
        
        metadata.element_counts = element_counts
        metadata.total_characters = total_characters
        metadata.total_pages = len(page_numbers)
        
        return metadata
    
    def analyze_structure(self, elements: List[Any], file_path: str = None) -> DocumentStructure:
        """分析文档结构
        
        Args:
            elements: 文档元素列表
            file_path: 文件路径
            
        Returns:
            DocumentStructure: 文档结构
        """
        if not elements:
            return DocumentStructure()
        
        # 使用增强结构分析功能
        if self.config.use_enhanced_structure_analysis and hasattr(self, 'structure_analyzer'):
            metadata = self.extract_metadata(elements, file_path)
            structure = metadata.structure
            self.logger.info(f"使用增强结构分析功能分析了文档结构")
            return structure
        
        # 基础结构分析
        structure = DocumentStructure()
        
        # 简单的标题识别
        title_elements = []
        for element in elements:
            element_type = getattr(element, 'category', 'Unknown')
            if element_type in ['Title', 'Header', 'Subheader', 'Sub-subheader', 'Heading-1', 'Heading-2', 'Heading-3', 'Heading-4', 'Heading-5', 'Heading-6']:
                title_elements.append(element)
        
        # 构建简单结构树
        if title_elements:
            # 按页码排序
            title_elements.sort(key=lambda x: getattr(x.metadata, 'page_number', 0) if hasattr(x, 'metadata') else 0)
            
            for element in title_elements:
                element_type = getattr(element, 'category', 'Unknown')
                level = 1  # 默认层级
                
                # 确定层级
                if element_type == 'Title' or element_type == 'Heading-1':
                    level = 1
                elif element_type == 'Header' or element_type == 'Heading-2':
                    level = 2
                elif element_type == 'Subheader' or element_type == 'Heading-3':
                    level = 3
                elif element_type == 'Sub-subheader' or element_type == 'Heading-4':
                    level = 4
                elif element_type == 'Heading-5':
                    level = 5
                elif element_type == 'Heading-6':
                    level = 6
                
                # 创建结构节点
                node = DocumentStructure(
                    title=getattr(element, 'text', ''),
                    level=level,
                    page_number=getattr(element.metadata, 'page_number', None) if hasattr(element, 'metadata') else None,
                    content=getattr(element, 'text', ''),
                    element_id=getattr(element.metadata, 'element_id', '') if hasattr(element, 'metadata') else '',
                    coordinates=getattr(element.metadata, 'coordinates', None) if hasattr(element, 'metadata') else None,
                    metadata=getattr(element.metadata, {}) if hasattr(element, 'metadata') else {}
                )
                
                structure.add_child(node)
        
        return structure
    
    def serialize_elements(self, elements: List[Any], format: str = "json", **kwargs) -> Union[str, Any]:
        """序列化文档元素
        
        Args:
            elements: 文档元素列表
            format: 序列化格式 (json, dicts, md, dataframe, csv)
            **kwargs: 序列化选项
            
        Returns:
            Union[str, Any]: 序列化结果
        """
        if not elements:
            return "" if format in ["json", "md", "csv"] else None
        
        # 使用Unstructured原生序列化功能
        if self.config.use_native_serialization and UNSTRUCTURED_NATIVE_AVAILABLE:
            try:
                if format == "json":
                    return elements_to_json(elements, **kwargs)
                elif format == "dicts":
                    return elements_to_dicts(elements)
                elif format == "md":
                    return elements_to_md(elements, **kwargs)
                elif format == "dataframe":
                    return convert_to_dataframe(elements)
                elif format == "csv":
                    return convert_to_csv(elements)
                else:
                    raise ValueError(f"不支持的序列化格式: {format}")
                    
            except Exception as e:
                self.logger.error(f"Unstructured原生序列化失败: {e}")
        
        # 降级序列化
        if format == "json":
            import json
            return json.dumps([{
                "type": getattr(el, 'category', 'Unknown'),
                "text": getattr(el, 'text', ''),
                "metadata": getattr(el, 'metadata', {})
            } for el in elements], indent=2, ensure_ascii=False)
        elif format == "dicts":
            return [{
                "type": getattr(el, 'category', 'Unknown'),
                "text": getattr(el, 'text', ''),
                "metadata": getattr(el, 'metadata', {})
            } for el in elements]
        else:
            raise ValueError(f"不支持的序列化格式: {format}")
    
    def embed_elements(self, elements: List[Any], provider: str = "huggingface", **kwargs) -> List[Any]:
        """嵌入文档元素
        
        Args:
            elements: 文档元素列表
            provider: 嵌入提供者 (huggingface, openai)
            **kwargs: 嵌入选项
            
        Returns:
            List[Any]: 嵌入后的文档元素列表
        """
        if not elements:
            return []
        
        # 使用Unstructured原生嵌入功能
        if self.config.use_native_embedding and UNSTRUCTURED_NATIVE_AVAILABLE:
            try:
                if provider == "huggingface":
                    # 默认HuggingFace配置
                    embedding_config = HuggingFaceEmbeddingConfig(
                        model_name="sentence-transformers/all-MiniLM-L6-v2",
                        model_kwargs={"device": "cpu"},
                        encode_kwargs={"normalize_embeddings": True}
                    )
                    
                    # 合并用户选项
                    for key, value in kwargs.items():
                        if hasattr(embedding_config, key):
                            setattr(embedding_config, key, value)
                    
                    # 创建编码器
                    encoder = HuggingFaceEmbeddingEncoder(config=embedding_config)
                    
                    # 嵌入元素
                    elements_with_embeddings = encoder.embed_documents(elements)
                    
                    self.logger.info(f"使用HuggingFace嵌入了 {len(elements)} 个元素")
                    return elements_with_embeddings
                    
                elif provider == "openai":
                    # 默认OpenAI配置
                    embedding_config = OpenAIEmbeddingConfig(
                        api_key=kwargs.get("api_key", ""),
                        model_name=kwargs.get("model_name", "text-embedding-ada-002")
                    )
                    
                    # 创建编码器
                    encoder = OpenAIEmbeddingEncoder(config=embedding_config)
                    
                    # 嵌入元素
                    elements_with_embeddings = encoder.embed_documents(elements)
                    
                    self.logger.info(f"使用OpenAI嵌入了 {len(elements)} 个元素")
                    return elements_with_embeddings
                    
                else:
                    raise ValueError(f"不支持的嵌入提供者: {provider}")
                    
            except Exception as e:
                self.logger.error(f"Unstructured原生嵌入失败: {e}")
        
        # 降级：返回原始元素
        self.logger.warning("嵌入功能不可用，返回原始元素")
        return elements
    
    def process_document(self, file_path: str, **kwargs) -> Dict[str, Any]:
        """处理文档（完整流程）
        
        Args:
            file_path: 文档路径
            **kwargs: 处理选项
            
        Returns:
            Dict[str, Any]: 处理结果
        """
        import time
        start_time = time.time()
        
        try:
            # 1. 分区文档
            elements = self.partition_document(file_path, **kwargs)
            
            # 2. 清洗元素
            cleaned_elements = self.clean_elements(elements)
            
            # 3. 提取元数据
            metadata = self.extract_metadata(cleaned_elements, file_path)
            
            # 4. 分析结构
            structure = self.analyze_structure(cleaned_elements, file_path)
            
            # 5. 分块元素
            chunks = self.chunk_elements(cleaned_elements)
            
            processing_time = time.time() - start_time
            
            result = {
                "success": True,
                "file_path": file_path,
                "element_count": len(cleaned_elements),
                "chunk_count": len(chunks),
                "processing_time": processing_time,
                "metadata": metadata.to_dict(),
                "structure": structure.to_dict(),
                "elements": cleaned_elements,
                "chunks": chunks
            }
            
            self.logger.info(f"文档 {file_path} 处理完成，耗时 {processing_time:.2f}s")
            return result
            
        except Exception as e:
            processing_time = time.time() - start_time
            self.logger.error(f"处理文档 {file_path} 失败: {e}")
            
            return {
                "success": False,
                "file_path": file_path,
                "error": str(e),
                "processing_time": processing_time
            }


# 使用示例
if __name__ == "__main__":
    # 创建增强处理器
    config = EnhancedProcessingConfig(
        use_native_cleaning=True,
        use_native_chunking=True,
        use_enhanced_metadata=True,
        use_enhanced_structure_analysis=True,
        strategy="hi_res",
        infer_table_structure=True
    )
    
    processor = EnhancedUnstructuredProcessor(config)
    
    # 处理示例文档
    test_file = "test_document.docx"
    
    if os.path.exists(test_file):
        print(f"处理文档: {test_file}")
        
        # 完整处理流程
        result = processor.process_document(test_file)
        
        if result["success"]:
            print(f"✓ 处理成功")
            print(f"✓ 元素数量: {result['element_count']}")
            print(f"✓ 分块数量: {result['chunk_count']}")
            print(f"✓ 处理时间: {result['processing_time']:.2f}s")
            
            # 显示元数据
            metadata = result["metadata"]
            print(f"✓ 文件类型: {metadata['file_type']}")
            print(f"✓ 总字符数: {metadata['total_characters']}")
            print(f"✓ 总页数: {metadata['total_pages']}")
            print(f"✓ 质量分数: {metadata['quality_score']:.2f}")
            
            # 显示结构信息
            structure = result["structure"]
            print(f"✓ 章节数量: {len(structure['children'])}")
            
            # 序列化为JSON
            json_output = processor.serialize_elements(result["elements"], "json")
            print(f"✓ JSON长度: {len(json_output)}")
            
        else:
            print(f"✗ 处理失败: {result['error']}")
    else:
        print(f"文件不存在: {test_file}")