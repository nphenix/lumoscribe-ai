"""
Unstructured元数据处理器
实现文档元数据的提取、处理和结构分析
支持通过元数据获得原文档结构（第几章第几节有什么内容）
"""

import re
import logging
from typing import List, Dict, Any, Optional, Union, Tuple
from dataclasses import dataclass, field
from collections import defaultdict
from pathlib import Path

# 配置日志
logger = logging.getLogger(__name__)


@dataclass
class DocumentStructure:
    """文档结构信息"""
    title: str = ""
    level: int = 0  # 层级：1=章，2=节，3=小节，4=段落
    page_number: Optional[int] = None
    content: str = ""
    children: List['DocumentStructure'] = field(default_factory=list)
    parent: Optional['DocumentStructure'] = None
    element_id: str = ""
    coordinates: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def add_child(self, child: 'DocumentStructure'):
        """添加子结构"""
        child.parent = self
        self.children.append(child)
    
    def get_path(self) -> str:
        """获取结构路径"""
        if self.parent:
            return f"{self.parent.get_path()}.{self.level}"
        return f"{self.level}"
    
    def get_full_title(self) -> str:
        """获取完整标题路径"""
        if self.parent:
            return f"{self.parent.get_full_title()} > {self.title}"
        return self.title
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "title": self.title,
            "level": self.level,
            "page_number": self.page_number,
            "content": self.content,
            "element_id": self.element_id,
            "coordinates": self.coordinates,
            "metadata": self.metadata,
            "path": self.get_path(),
            "full_title": self.get_full_title(),
            "children": [child.to_dict() for child in self.children]
        }


@dataclass
class DocumentMetadata:
    """文档元数据"""
    filename: str = ""
    file_path: str = ""
    file_type: str = ""
    file_size: int = 0
    created_date: Optional[float] = None
    modified_date: Optional[float] = None
    
    # 文档统计信息
    total_elements: int = 0
    total_pages: int = 0
    total_characters: int = 0
    total_words: int = 0
    
    # 元素类型统计
    element_counts: Dict[str, int] = field(default_factory=dict)
    
    # 结构信息
    structure: DocumentStructure = field(default_factory=lambda: DocumentStructure())
    
    # 特殊内容统计
    tables_count: int = 0
    images_count: int = 0
    links_count: int = 0
    formulas_count: int = 0
    
    # 语言信息
    primary_language: str = ""
    detected_languages: List[str] = field(default_factory=list)
    
    # 质量指标
    quality_score: float = 0.0
    completeness_score: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "filename": self.filename,
            "file_path": self.file_path,
            "file_type": self.file_type,
            "file_size": self.file_size,
            "created_date": self.created_date,
            "modified_date": self.modified_date,
            "total_elements": self.total_elements,
            "total_pages": self.total_pages,
            "total_characters": self.total_characters,
            "total_words": self.total_words,
            "element_counts": self.element_counts,
            "structure": self.structure.to_dict(),
            "tables_count": self.tables_count,
            "images_count": self.images_count,
            "links_count": self.links_count,
            "formulas_count": self.formulas_count,
            "primary_language": self.primary_language,
            "detected_languages": self.detected_languages,
            "quality_score": self.quality_score,
            "completeness_score": self.completeness_score
        }


class MetadataProcessor:
    """Unstructured元数据处理器"""
    
    def __init__(self):
        """初始化元数据处理器"""
        self.logger = logging.getLogger(__name__)
        
        # 编译正则表达式模式
        self._compile_patterns()
        
        # 标题级别映射
        self.title_level_mapping = {
            'Title': 1,
            'Header': 2,
            'Subheader': 3,
            'Sub-subheader': 4,
            'Heading-1': 1,
            'Heading-2': 2,
            'Heading-3': 3,
            'Heading-4': 4,
            'Heading-5': 5,
            'Heading-6': 6
        }
        
        # 中文标题模式
        self.chinese_title_patterns = [
            r'^第[一二三四五六七八九十\d]+[章节条款]',
            r'^[一二三四五六七八九十\d]+[、]',
            r'^[一二三四五六七八九十\d]+[\.]',
            r'^\d+[、]',
            r'^\d+\.',
            r'^\d+\.[一二三四五六七八九十\d]+',
            r'^[一二三四五六七八九十\d]+、\d+',
            r'^[（(]\d+[)）]',
            r'^[【\[]\d+[\】\]]'
        ]
    
    def _compile_patterns(self):
        """编译正则表达式模式"""
        # 中文标题模式
        self.chinese_title_regex = re.compile(
            r'^第[一二三四五六七八九十\d]+[章节条款]|[一二三四五六七八九十\d]+[、.]|\d+[、.]|\d+\.[一二三四五六七八九十\d]+|[（(]\d+[)）]|[【\[]\d+[\】\]]'
        )
        
        # 英文标题模式
        self.english_title_regex = re.compile(
            r'^(Chapter|Section|Part)\s+\d+|^\d+\.\s+|^[A-Z][A-Z\d]*\.\s+|^[IVX]+\.\s+'
        )
        
        # 语言检测模式
        self.chinese_pattern = re.compile(r'[\u4e00-\u9fff]')
        self.english_pattern = re.compile(r'[a-zA-Z]')
        self.number_pattern = re.compile(r'\d+')
        
        # 链接模式
        self.url_pattern = re.compile(
            r'https?://[^\s<>"{}|\\^`\[\]]+|www\.[^\s<>"{}|\\^`\[\]]+|[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        )
        
        # 表格模式
        self.table_pattern = re.compile(r'\|.*\||\s+\|\s+|^\s*[-+\s|]+\s*$')
        
        # 公式模式
        self.formula_pattern = re.compile(r'\$.*\$|\\\(.*\\\)|\\\[.*\\\]|∑|∫|√|α|β|γ|δ|ε|ζ|η|θ|ι|κ|λ|μ|ν|ξ|ο|π|ρ|σ|τ|υ|φ|χ|ψ|ω')
    
    def process_elements(self, elements: List[Any], file_path: str = None) -> DocumentMetadata:
        """处理文档元素并提取元数据
        
        Args:
            elements: 文档元素列表
            file_path: 文件路径
            
        Returns:
            DocumentMetadata: 文档元数据
        """
        if not elements:
            return DocumentMetadata()
        
        # 创建基础元数据
        metadata = self._create_base_metadata(file_path)
        
        # 处理元素
        metadata.total_elements = len(elements)
        
        # 统计元素类型
        element_counts = defaultdict(int)
        total_characters = 0
        total_words = 0
        page_numbers = set()
        
        # 特殊内容统计
        tables_count = 0
        images_count = 0
        links_count = 0
        formulas_count = 0
        
        # 语言检测
        chinese_chars = 0
        english_chars = 0
        
        # 结构分析
        structure_elements = []
        
        for element in elements:
            try:
                # 获取元素信息
                element_type = getattr(element, 'category', 'Unknown')
                element_text = getattr(element, 'text', '')
                element_metadata = getattr(element, 'metadata', {})
                
                # 统计元素类型
                element_counts[element_type] += 1
                
                # 统计字符和单词
                total_characters += len(element_text)
                words = len(element_text.split()) if element_text else 0
                total_words += words
                
                # 统计页码
                # 处理不同类型的元数据对象
                if hasattr(element_metadata, 'get'):
                    # 字典或类似字典的对象
                    page_number = element_metadata.get('page_number', 1)
                elif hasattr(element_metadata, 'page_number'):
                    # 对象有page_number属性
                    page_number = getattr(element_metadata, 'page_number', 1)
                else:
                    # 默认值
                    page_number = 1
                
                if page_number:
                    page_numbers.add(page_number)
                
                # 统计特殊内容
                if element_type == 'Table':
                    tables_count += 1
                elif element_type == 'Image':
                    images_count += 1
                
                # 检测链接
                if self.url_pattern.search(element_text):
                    links_count += len(self.url_pattern.findall(element_text))
                
                # 检测公式
                if self.formula_pattern.search(element_text):
                    formulas_count += 1
                
                # 语言检测
                chinese_chars += len(self.chinese_pattern.findall(element_text))
                english_chars += len(self.english_pattern.findall(element_text))
                
                # 结构分析
                if element_type in ['Title', 'Header', 'Subheader', 'Sub-subheader', 'Heading-1', 'Heading-2', 'Heading-3', 'Heading-4', 'Heading-5', 'Heading-6']:
                    structure_elements.append(element)
                
            except Exception as e:
                self.logger.error(f"处理元素时出错: {e}")
                continue
        
        # 更新元数据
        metadata.element_counts = dict(element_counts)
        metadata.total_characters = total_characters
        metadata.total_words = total_words
        metadata.total_pages = len(page_numbers)
        metadata.tables_count = tables_count
        metadata.images_count = images_count
        metadata.links_count = links_count
        metadata.formulas_count = formulas_count
        
        # 语言分析
        if chinese_chars > english_chars:
            metadata.primary_language = "zh"
        elif english_chars > chinese_chars:
            metadata.primary_language = "en"
        else:
            metadata.primary_language = "mixed"
        
        metadata.detected_languages = []
        if chinese_chars > 0:
            metadata.detected_languages.append("zh")
        if english_chars > 0:
            metadata.detected_languages.append("en")
        
        # 构建文档结构
        metadata.structure = self._build_document_structure(structure_elements)
        
        # 计算质量分数
        metadata.quality_score = self._calculate_quality_score(metadata)
        metadata.completeness_score = self._calculate_completeness_score(metadata)
        
        return metadata
    
    def _create_base_metadata(self, file_path: str = None) -> DocumentMetadata:
        """创建基础元数据"""
        metadata = DocumentMetadata()
        
        if file_path:
            path = Path(file_path)
            metadata.filename = path.name
            metadata.file_path = str(path.absolute())
            metadata.file_type = path.suffix.lower().lstrip('.')
            
            if path.exists():
                stat = path.stat()
                metadata.file_size = stat.st_size
                metadata.created_date = stat.st_ctime
                metadata.modified_date = stat.st_mtime
        
        return metadata
    
    def _build_document_structure(self, structure_elements: List[Any]) -> DocumentStructure:
        """构建文档结构
        
        Args:
            structure_elements: 结构元素列表
            
        Returns:
            DocumentStructure: 文档结构树
        """
        if not structure_elements:
            return DocumentStructure()
        
        # 创建结构节点
        nodes = []
        for element in structure_elements:
            try:
                element_type = getattr(element, 'category', 'Unknown')
                element_text = getattr(element, 'text', '')
                element_metadata = getattr(element, 'metadata', {})
                
                # 确定层级
                level = self.title_level_mapping.get(element_type, 1)
                
                # 检测中文标题层级
                chinese_level = self._detect_chinese_title_level(element_text)
                if chinese_level > 0:
                    level = chinese_level
                
                # 创建结构节点
                # 处理不同类型的元数据对象
                if hasattr(element_metadata, 'get'):
                    # 字典或类似字典的对象
                    page_number = element_metadata.get('page_number')
                    element_id = element_metadata.get('element_id', '')
                    coordinates = element_metadata.get('coordinates')
                elif hasattr(element_metadata, 'page_number'):
                    # 对象有page_number属性
                    page_number = getattr(element_metadata, 'page_number', None)
                    element_id = getattr(element_metadata, 'element_id', '')
                    coordinates = getattr(element_metadata, 'coordinates', None)
                else:
                    # 默认值
                    page_number = None
                    element_id = ''
                    coordinates = None
                
                node = DocumentStructure(
                    title=element_text.strip(),
                    level=level,
                    page_number=page_number,
                    content=element_text,
                    element_id=element_id,
                    coordinates=coordinates,
                    metadata=element_metadata
                )
                
                nodes.append(node)
                
            except Exception as e:
                self.logger.error(f"构建结构节点时出错: {e}")
                continue
        
        # 构建结构树
        return self._build_structure_tree(nodes)
    
    def _detect_chinese_title_level(self, text: str) -> int:
        """检测中文标题层级
        
        Args:
            text: 标题文本
            
        Returns:
            int: 标题层级（0表示不是标题）
        """
        text = text.strip()
        
        # 检查各种中文标题模式
        patterns = [
            (r'^第[一二三四五六七八九十\d]+章', 1),  # 第X章
            (r'^第[一二三四五六七八九十\d]+节', 2),  # 第X节
            (r'^第[一二三四五六七八九十\d]+条', 3),  # 第X条
            (r'^第[一二三四五六七八九十\d]+款', 4),  # 第X款
            (r'^[一二三四五六七八九十\d]+、', 1),  # X、
            (r'^\d+、', 1),  # 1、
            (r'^\d+\.', 2),  # 1.
            (r'^\d+\.\d+', 3),  # 1.1
            (r'^[（(]\d+[)）]', 2),  # (1)
            (r'^[【\[]\d+[\】\]]', 1),  # 【1】
        ]
        
        for pattern, level in patterns:
            if re.match(pattern, text):
                return level
        
        return 0
    
    def _build_structure_tree(self, nodes: List[DocumentStructure]) -> DocumentStructure:
        """构建结构树
        
        Args:
            nodes: 结构节点列表
            
        Returns:
            DocumentStructure: 根节点
        """
        if not nodes:
            return DocumentStructure()
        
        # 按页码和位置排序
        nodes.sort(key=lambda x: (x.page_number or 0, x.level))
        
        # 创建虚拟根节点
        root = DocumentStructure(title="根节点", level=0)
        
        # 当前路径
        current_path = [root]
        
        for node in nodes:
            # 找到合适的父节点
            while len(current_path) > 1 and current_path[-1].level >= node.level:
                current_path.pop()
            
            # 添加到父节点
            parent = current_path[-1]
            parent.add_child(node)
            current_path.append(node)
        
        return root
    
    def _calculate_quality_score(self, metadata: DocumentMetadata) -> float:
        """计算文档质量分数
        
        Args:
            metadata: 文档元数据
            
        Returns:
            float: 质量分数（0-100）
        """
        score = 0.0
        
        # 基础分数
        score += 20.0
        
        # 结构完整性（30分）
        if metadata.structure.children:
            score += 15.0
            if len(metadata.structure.children) > 1:
                score += 10.0
            if any(child.children for child in metadata.structure.children):
                score += 5.0
        
        # 内容丰富度（25分）
        if metadata.total_characters > 1000:
            score += 10.0
        if metadata.total_words > 100:
            score += 10.0
        if metadata.total_pages > 1:
            score += 5.0
        
        # 元素多样性（15分）
        element_types = len(metadata.element_counts)
        if element_types > 3:
            score += 10.0
        elif element_types > 1:
            score += 5.0
        
        # 特殊内容（10分）
        if metadata.tables_count > 0:
            score += 3.0
        if metadata.images_count > 0:
            score += 3.0
        if metadata.links_count > 0:
            score += 2.0
        if metadata.formulas_count > 0:
            score += 2.0
        
        return min(score, 100.0)
    
    def _calculate_completeness_score(self, metadata: DocumentMetadata) -> float:
        """计算文档完整性分数
        
        Args:
            metadata: 文档元数据
            
        Returns:
            float: 完整性分数（0-100）
        """
        score = 0.0
        
        # 基础完整性（30分）
        if metadata.filename:
            score += 10.0
        if metadata.file_type:
            score += 10.0
        if metadata.file_size > 0:
            score += 10.0
        
        # 元数据完整性（25分）
        if metadata.total_elements > 0:
            score += 10.0
        if metadata.total_pages > 0:
            score += 10.0
        if metadata.element_counts:
            score += 5.0
        
        # 结构完整性（25分）
        if metadata.structure.children:
            score += 15.0
            if all(child.page_number for child in metadata.structure.children):
                score += 10.0
        
        # 内容完整性（20分）
        if metadata.total_characters > 0:
            score += 10.0
        if metadata.total_words > 0:
            score += 10.0
        
        return min(score, 100.0)
    
    def get_structure_by_level(self, structure: DocumentStructure, level: int) -> List[DocumentStructure]:
        """获取指定层级的结构
        
        Args:
            structure: 文档结构
            level: 层级
            
        Returns:
            List[DocumentStructure]: 指定层级的结构列表
        """
        result = []
        
        def traverse(node: DocumentStructure):
            if node.level == level:
                result.append(node)
            for child in node.children:
                traverse(child)
        
        traverse(structure)
        return result
    
    def get_chapter_content(self, structure: DocumentStructure, chapter_number: int) -> Optional[DocumentStructure]:
        """获取指定章节的内容
        
        Args:
            structure: 文档结构
            chapter_number: 章节号
            
        Returns:
            Optional[DocumentStructure]: 章节内容
        """
        chapters = self.get_structure_by_level(structure, 1)
        
        for chapter in chapters:
            # 检查章节号
            chapter_title = chapter.title
            if self._extract_chapter_number(chapter_title) == chapter_number:
                return chapter
        
        return None
    
    def _extract_chapter_number(self, title: str) -> int:
        """从标题中提取章节号
        
        Args:
            title: 标题文本
            
        Returns:
            int: 章节号（0表示无法提取）
        """
        # 中文数字映射
        chinese_numbers = {
            '一': 1, '二': 2, '三': 3, '四': 4, '五': 5,
            '六': 6, '七': 7, '八': 8, '九': 9, '十': 10
        }
        
        # 检查各种模式
        patterns = [
            r'第([一二三四五六七八九十\d]+)章',
            r'([一二三四五六七八九十\d]+)、',
            r'(\d+)、',
            r'(\d+)\.',
            r'[（(](\d+)[)）]',
            r'[【\[](\d+)[\】\]]'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, title)
            if match:
                number_str = match.group(1)
                if number_str.isdigit():
                    return int(number_str)
                elif number_str in chinese_numbers:
                    return chinese_numbers[number_str]
        
        return 0
    
    def get_section_content(self, structure: DocumentStructure, chapter_number: int, section_number: int) -> Optional[DocumentStructure]:
        """获取指定章节的小节内容
        
        Args:
            structure: 文档结构
            chapter_number: 章节号
            section_number: 小节号
            
        Returns:
            Optional[DocumentStructure]: 小节内容
        """
        chapter = self.get_chapter_content(structure, chapter_number)
        if not chapter:
            return None
        
        sections = self.get_structure_by_level(chapter, 2)
        
        for section in sections:
            section_title = section.title
            if self._extract_section_number(section_title) == section_number:
                return section
        
        return None
    
    def _extract_section_number(self, title: str) -> int:
        """从标题中提取小节号
        
        Args:
            title: 标题文本
            
        Returns:
            int: 小节号（0表示无法提取）
        """
        # 检查各种模式
        patterns = [
            r'第[一二三四五六七八九十\d]+节',
            r'(\d+)\.\d+',
            r'(\d+)、',
            r'[（(](\d+)[)）]',
            r'[【\[](\d+)[\】\]]'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, title)
            if match:
                number_str = match.group(1)
                if number_str.isdigit():
                    return int(number_str)
        
        return 0
    
    def search_content_by_keyword(self, structure: DocumentStructure, keyword: str) -> List[DocumentStructure]:
        """根据关键词搜索内容
        
        Args:
            structure: 文档结构
            keyword: 关键词
            
        Returns:
            List[DocumentStructure]: 匹配的结构列表
        """
        result = []
        
        def traverse(node: DocumentStructure):
            if keyword.lower() in node.title.lower() or keyword.lower() in node.content.lower():
                result.append(node)
            for child in node.children:
                traverse(child)
        
        traverse(structure)
        return result
    
    def get_table_of_contents(self, structure: DocumentStructure, max_level: int = 3) -> List[Dict[str, Any]]:
        """生成目录
        
        Args:
            structure: 文档结构
            max_level: 最大层级
            
        Returns:
            List[Dict[str, Any]]: 目录列表
        """
        toc = []
        
        def traverse(node: DocumentStructure, depth: int = 0):
            if node.level > 0 and node.level <= max_level:
                toc.append({
                    "title": node.title,
                    "level": node.level,
                    "page_number": node.page_number,
                    "path": node.get_path(),
                    "full_title": node.get_full_title(),
                    "depth": depth
                })
            
            for child in node.children:
                traverse(child, depth + 1)
        
        traverse(structure)
        return toc
    
    def export_structure_to_markdown(self, structure: DocumentStructure, max_level: int = 3) -> str:
        """将文档结构导出为Markdown格式
        
        Args:
            structure: 文档结构
            max_level: 最大层级
            
        Returns:
            str: Markdown格式的结构
        """
        lines = []
        
        def traverse(node: DocumentStructure, depth: int = 0):
            if node.level > 0 and node.level <= max_level:
                indent = "  " * (node.level - 1)
                page_info = f" (第{node.page_number}页)" if node.page_number else ""
                lines.append(f"{indent}- {node.title}{page_info}")
            
            for child in node.children:
                traverse(child, depth + 1)
        
        traverse(structure)
        return "\n".join(lines)


# 使用示例
if __name__ == "__main__":
    # 创建元数据处理器
    processor = MetadataProcessor()
    
    # 模拟文档元素
    mock_elements = [
        type('MockElement', (), {
            'category': 'Title',
            'text': '第一章 引言',
            'metadata': {'page_number': 1, 'element_id': 'title_1'}
        })(),
        type('MockElement', (), {
            'category': 'Header',
            'text': '1.1 研究背景',
            'metadata': {'page_number': 2, 'element_id': 'header_1'}
        })(),
        type('MockElement', (), {
            'category': 'Subheader',
            'text': '1.1.1 技术发展',
            'metadata': {'page_number': 3, 'element_id': 'subheader_1'}
        })(),
        type('MockElement', (), {
            'category': 'Text',
            'text': '这是文档的主要内容...',
            'metadata': {'page_number': 4, 'element_id': 'text_1'}
        })(),
        type('MockElement', (), {
            'category': 'Title',
            'text': '第二章 方法',
            'metadata': {'page_number': 5, 'element_id': 'title_2'}
        })()
    ]
    
    # 处理元数据
    metadata = processor.process_elements(mock_elements, "test_document.docx")
    
    print("文档元数据:")
    print(f"  文件名: {metadata.filename}")
    print(f"  总元素数: {metadata.total_elements}")
    print(f"  总页数: {metadata.total_pages}")
    print(f"  总字符数: {metadata.total_characters}")
    print(f"  总单词数: {metadata.total_words}")
    print(f"  主要语言: {metadata.primary_language}")
    print(f"  质量分数: {metadata.quality_score:.2f}")
    print(f"  完整性分数: {metadata.completeness_score:.2f}")
    
    print("\n文档结构:")
    print(f"  根节点: {metadata.structure.title}")
    print(f"  子节点数: {len(metadata.structure.children)}")
    
    # 获取第一章内容
    chapter_1 = processor.get_chapter_content(metadata.structure, 1)
    if chapter_1:
        print(f"\n第一章内容: {chapter_1.title}")
        print(f"  页码: {chapter_1.page_number}")
        print(f"  子节点数: {len(chapter_1.children)}")
    
    # 获取目录
    toc = processor.get_table_of_contents(metadata.structure)
    print(f"\n目录:")
    for item in toc:
        indent = "  " * item['depth']
        print(f"{indent}- {item['title']} (第{item['page_number']}页)")
    
    # 导出Markdown
    markdown_structure = processor.export_structure_to_markdown(metadata.structure)
    print(f"\nMarkdown结构:\n{markdown_structure}")