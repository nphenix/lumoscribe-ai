"""
文档结构分析服务
实现通过元数据获得原文档结构的能力
支持"第几章第几节有什么内容"的查询
"""

import logging
from typing import List, Dict, Any, Optional, Tuple, Union
from dataclasses import dataclass
from pathlib import Path

# 导入元数据处理模块
from .metadata_processor import MetadataProcessor, DocumentStructure, DocumentMetadata

# 配置日志
logger = logging.getLogger(__name__)


@dataclass
class StructureQuery:
    """结构查询"""
    query_type: str  # "chapter", "section", "content", "search"
    chapter_number: Optional[int] = None
    section_number: Optional[int] = None
    keyword: Optional[str] = None
    max_level: Optional[int] = None
    include_content: bool = True
    include_children: bool = False


@dataclass
class StructureQueryResult:
    """结构查询结果"""
    success: bool
    query_type: str
    results: List[Dict[str, Any]]
    total_count: int
    processing_time: float = 0.0
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "success": self.success,
            "query_type": self.query_type,
            "results": self.results,
            "total_count": self.total_count,
            "processing_time": self.processing_time,
            "error_message": self.error_message,
            "metadata": self.metadata or {}
        }


class DocumentStructureAnalyzer:
    """文档结构分析器"""
    
    def __init__(self):
        """初始化文档结构分析器"""
        self.logger = logging.getLogger(__name__)
        self.metadata_processor = MetadataProcessor()
        
        # 缓存已处理的文档
        self.document_cache = {}
    
    def analyze_document(self, file_path: str, elements: List[Any] = None) -> DocumentMetadata:
        """分析文档结构
        
        Args:
            file_path: 文档路径
            elements: 文档元素列表（如果为None，则从文件解析）
            
        Returns:
            DocumentMetadata: 文档元数据和结构信息
        """
        try:
            # 如果元素为空，尝试从文件解析
            if elements is None:
                from unstructured.partition.auto import partition
                elements = partition(filename=file_path)
            
            # 处理元数据
            metadata = self.metadata_processor.process_elements(elements, file_path)
            
            # 缓存结果
            self.document_cache[file_path] = metadata
            
            self.logger.info(f"文档 {file_path} 结构分析完成")
            return metadata
            
        except Exception as e:
            self.logger.error(f"分析文档结构失败: {e}")
            raise
    
    def query_structure(self, file_path: str, query: StructureQuery) -> StructureQueryResult:
        """查询文档结构
        
        Args:
            file_path: 文档路径
            query: 结构查询
            
        Returns:
            StructureQueryResult: 查询结果
        """
        import time
        start_time = time.time()
        
        try:
            # 获取文档结构
            if file_path not in self.document_cache:
                self.analyze_document(file_path)
            
            metadata = self.document_cache[file_path]
            structure = metadata.structure
            
            # 根据查询类型处理
            if query.query_type == "chapter":
                results = self._query_chapter(structure, query)
            elif query.query_type == "section":
                results = self._query_section(structure, query)
            elif query.query_type == "content":
                results = self._query_content(structure, query)
            elif query.query_type == "search":
                results = self._query_search(structure, query)
            elif query.query_type == "table_of_contents":
                results = self._query_table_of_contents(structure, query)
            else:
                raise ValueError(f"不支持的查询类型: {query.query_type}")
            
            processing_time = time.time() - start_time
            
            return StructureQueryResult(
                success=True,
                query_type=query.query_type,
                results=results,
                total_count=len(results),
                processing_time=processing_time,
                metadata={
                    "file_path": file_path,
                    "document_title": structure.title,
                    "total_chapters": len(self.metadata_processor.get_structure_by_level(structure, 1)),
                    "total_sections": len(self.metadata_processor.get_structure_by_level(structure, 2))
                }
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            self.logger.error(f"查询文档结构失败: {e}")
            
            return StructureQueryResult(
                success=False,
                query_type=query.query_type,
                results=[],
                total_count=0,
                processing_time=processing_time,
                error_message=str(e)
            )
    
    def _query_chapter(self, structure: DocumentStructure, query: StructureQuery) -> List[Dict[str, Any]]:
        """查询章节内容"""
        if query.chapter_number is None:
            raise ValueError("查询章节时必须指定章节号")
        
        # 获取指定章节
        chapter = self.metadata_processor.get_chapter_content(structure, query.chapter_number)
        
        if not chapter:
            return []
        
        result = {
            "chapter_number": query.chapter_number,
            "title": chapter.title,
            "page_number": chapter.page_number,
            "content": chapter.content if query.include_content else "",
            "level": chapter.level,
            "element_id": chapter.element_id,
            "coordinates": chapter.coordinates,
            "metadata": chapter.metadata
        }
        
        # 如果需要包含子节点
        if query.include_children and chapter.children:
            result["sections"] = []
            for section in chapter.children:
                section_data = {
                    "section_number": self._extract_section_number(section.title),
                    "title": section.title,
                    "page_number": section.page_number,
                    "content": section.content if query.include_content else "",
                    "level": section.level,
                    "element_id": section.element_id
                }
                result["sections"].append(section_data)
        
        return [result]
    
    def _query_section(self, structure: DocumentStructure, query: StructureQuery) -> List[Dict[str, Any]]:
        """查询小节内容"""
        if query.chapter_number is None or query.section_number is None:
            raise ValueError("查询小节时必须指定章节号和小节号")
        
        # 获取指定章节
        chapter = self.metadata_processor.get_chapter_content(structure, query.chapter_number)
        
        if not chapter:
            return []
        
        # 获取指定小节
        section = self.metadata_processor.get_section_content(structure, query.chapter_number, query.section_number)
        
        if not section:
            return []
        
        result = {
            "chapter_number": query.chapter_number,
            "section_number": query.section_number,
            "title": section.title,
            "page_number": section.page_number,
            "content": section.content if query.include_content else "",
            "level": section.level,
            "element_id": section.element_id,
            "coordinates": section.coordinates,
            "metadata": section.metadata
        }
        
        # 如果需要包含子节点
        if query.include_children and section.children:
            result["subsections"] = []
            for subsection in section.children:
                subsection_data = {
                    "subsection_number": self._extract_subsection_number(subsection.title),
                    "title": subsection.title,
                    "page_number": subsection.page_number,
                    "content": subsection.content if query.include_content else "",
                    "level": subsection.level,
                    "element_id": subsection.element_id
                }
                result["subsections"].append(subsection_data)
        
        return [result]
    
    def _query_content(self, structure: DocumentStructure, query: StructureQuery) -> List[Dict[str, Any]]:
        """查询内容"""
        results = []
        
        def traverse(node: DocumentStructure, path: str = ""):
            if query.max_level is None or node.level <= query.max_level:
                result = {
                    "title": node.title,
                    "level": node.level,
                    "page_number": node.page_number,
                    "content": node.content if query.include_content else "",
                    "path": f"{path}.{node.level}" if path else f"{node.level}",
                    "full_title": node.get_full_title(),
                    "element_id": node.element_id,
                    "coordinates": node.coordinates,
                    "metadata": node.metadata
                }
                results.append(result)
            
            for child in node.children:
                traverse(child, f"{path}.{node.level}" if path else f"{node.level}")
        
        traverse(structure)
        return results
    
    def _query_search(self, structure: DocumentStructure, query: StructureQuery) -> List[Dict[str, Any]]:
        """搜索内容"""
        if query.keyword is None:
            raise ValueError("搜索时必须指定关键词")
        
        # 搜索匹配的节点
        matched_nodes = self.metadata_processor.search_content_by_keyword(structure, query.keyword)
        
        results = []
        for node in matched_nodes:
            result = {
                "title": node.title,
                "level": node.level,
                "page_number": node.page_number,
                "content": node.content if query.include_content else "",
                "path": node.get_path(),
                "full_title": node.get_full_title(),
                "element_id": node.element_id,
                "coordinates": node.coordinates,
                "metadata": node.metadata,
                "match_info": {
                    "keyword": query.keyword,
                    "title_match": query.keyword.lower() in node.title.lower(),
                    "content_match": query.keyword.lower() in node.content.lower()
                }
            }
            results.append(result)
        
        return results
    
    def _query_table_of_contents(self, structure: DocumentStructure, query: StructureQuery) -> List[Dict[str, Any]]:
        """查询目录"""
        max_level = query.max_level or 3
        toc = self.metadata_processor.get_table_of_contents(structure, max_level)
        
        results = []
        for item in toc:
            result = {
                "title": item["title"],
                "level": item["level"],
                "page_number": item["page_number"],
                "path": item["path"],
                "full_title": item["full_title"],
                "depth": item["depth"]
            }
            results.append(result)
        
        return results
    
    def _extract_section_number(self, title: str) -> int:
        """从标题中提取小节号"""
        import re
        
        # 检查各种模式
        patterns = [
            r'(\d+)\.\d+',  # 1.1
            r'(\d+)、',      # 1、
            r'(\d+)\.',       # 1.
            r'[（(](\d+)[)）]',  # (1)
            r'[【\[](\d+)[\】\]]'  # 【1】
        ]
        
        for pattern in patterns:
            match = re.search(pattern, title)
            if match:
                return int(match.group(1))
        
        return 0
    
    def _extract_subsection_number(self, title: str) -> int:
        """从标题中提取子小节号"""
        import re
        
        # 检查各种模式
        patterns = [
            r'(\d+)\.\d+\.\d+',  # 1.1.1
            r'(\d+)\.\d+',      # 1.1
            r'(\d+)\.',         # 1.
        ]
        
        for pattern in patterns:
            match = re.search(pattern, title)
            if match:
                return int(match.group(1))
        
        return 0
    
    def get_chapter_summary(self, file_path: str, chapter_number: int) -> Dict[str, Any]:
        """获取章节摘要
        
        Args:
            file_path: 文档路径
            chapter_number: 章节号
            
        Returns:
            Dict[str, Any]: 章节摘要
        """
        query = StructureQuery(
            query_type="chapter",
            chapter_number=chapter_number,
            include_content=True,
            include_children=True
        )
        
        result = self.query_structure(file_path, query)
        
        if not result.success or not result.results:
            return {"error": "章节不存在", "chapter_number": chapter_number}
        
        chapter_data = result.results[0]
        
        # 生成摘要
        summary = {
            "chapter_number": chapter_number,
            "title": chapter_data["title"],
            "page_number": chapter_data["page_number"],
            "content_length": len(chapter_data["content"]),
            "section_count": len(chapter_data.get("sections", [])),
            "sections": chapter_data.get("sections", []),
            "content_preview": chapter_data["content"][:200] + "..." if len(chapter_data["content"]) > 200 else chapter_data["content"]
        }
        
        return summary
    
    def get_section_summary(self, file_path: str, chapter_number: int, section_number: int) -> Dict[str, Any]:
        """获取小节摘要
        
        Args:
            file_path: 文档路径
            chapter_number: 章节号
            section_number: 小节号
            
        Returns:
            Dict[str, Any]: 小节摘要
        """
        query = StructureQuery(
            query_type="section",
            chapter_number=chapter_number,
            section_number=section_number,
            include_content=True,
            include_children=True
        )
        
        result = self.query_structure(file_path, query)
        
        if not result.success or not result.results:
            return {"error": "小节不存在", "chapter_number": chapter_number, "section_number": section_number}
        
        section_data = result.results[0]
        
        # 生成摘要
        summary = {
            "chapter_number": chapter_number,
            "section_number": section_number,
            "title": section_data["title"],
            "page_number": section_data["page_number"],
            "content_length": len(section_data["content"]),
            "subsection_count": len(section_data.get("subsections", [])),
            "subsections": section_data.get("subsections", []),
            "content_preview": section_data["content"][:200] + "..." if len(section_data["content"]) > 200 else section_data["content"]
        }
        
        return summary
    
    def export_structure_to_markdown(self, file_path: str, max_level: int = 3) -> str:
        """导出文档结构为Markdown格式
        
        Args:
            file_path: 文档路径
            max_level: 最大层级
            
        Returns:
            str: Markdown格式的文档结构
        """
        if file_path not in self.document_cache:
            self.analyze_document(file_path)
        
        metadata = self.document_cache[file_path]
        structure = metadata.structure
        
        return self.metadata_processor.export_structure_to_markdown(structure, max_level)
    
    def get_document_statistics(self, file_path: str) -> Dict[str, Any]:
        """获取文档统计信息
        
        Args:
            file_path: 文档路径
            
        Returns:
            Dict[str, Any]: 文档统计信息
        """
        if file_path not in self.document_cache:
            self.analyze_document(file_path)
        
        metadata = self.document_cache[file_path]
        
        return {
            "filename": metadata.filename,
            "file_type": metadata.file_type,
            "file_size": metadata.file_size,
            "total_elements": metadata.total_elements,
            "total_pages": metadata.total_pages,
            "total_characters": metadata.total_characters,
            "total_words": metadata.total_words,
            "element_counts": metadata.element_counts,
            "tables_count": metadata.tables_count,
            "images_count": metadata.images_count,
            "links_count": metadata.links_count,
            "formulas_count": metadata.formulas_count,
            "primary_language": metadata.primary_language,
            "detected_languages": metadata.detected_languages,
            "quality_score": metadata.quality_score,
            "completeness_score": metadata.completeness_score,
            "chapter_count": len(self.metadata_processor.get_structure_by_level(metadata.structure, 1)),
            "section_count": len(self.metadata_processor.get_structure_by_level(metadata.structure, 2))
        }


# 使用示例
if __name__ == "__main__":
    # 创建文档结构分析器
    analyzer = DocumentStructureAnalyzer()
    
    # 模拟文档路径
    test_file = "test_document.docx"
    
    print("文档结构分析示例")
    print("=" * 50)
    
    # 查询第一章内容
    print("\n1. 查询第一章内容:")
    chapter_query = StructureQuery(
        query_type="chapter",
        chapter_number=1,
        include_content=True,
        include_children=True
    )
    
    chapter_result = analyzer.query_structure(test_file, chapter_query)
    if chapter_result.success:
        print(f"  找到 {chapter_result.total_count} 个结果")
        for result in chapter_result.results:
            print(f"  标题: {result['title']}")
            print(f"  页码: {result['page_number']}")
            print(f"  内容长度: {len(result['content'])}")
            if 'sections' in result:
                print(f"  小节数量: {len(result['sections'])}")
    else:
        print(f"  查询失败: {chapter_result.error_message}")
    
    # 查询第一章第一节内容
    print("\n2. 查询第一章第一节内容:")
    section_query = StructureQuery(
        query_type="section",
        chapter_number=1,
        section_number=1,
        include_content=True
    )
    
    section_result = analyzer.query_structure(test_file, section_query)
    if section_result.success:
        print(f"  找到 {section_result.total_count} 个结果")
        for result in section_result.results:
            print(f"  标题: {result['title']}")
            print(f"  页码: {result['page_number']}")
            print(f"  内容长度: {len(result['content'])}")
    else:
        print(f"  查询失败: {section_result.error_message}")
    
    # 搜索关键词
    print("\n3. 搜索关键词 '技术':")
    search_query = StructureQuery(
        query_type="search",
        keyword="技术",
        include_content=True
    )
    
    search_result = analyzer.query_structure(test_file, search_query)
    if search_result.success:
        print(f"  找到 {search_result.total_count} 个匹配结果")
        for result in search_result.results:
            print(f"  标题: {result['title']}")
            print(f"  匹配信息: {result['match_info']}")
    else:
        print(f"  搜索失败: {search_result.error_message}")
    
    # 获取目录
    print("\n4. 获取文档目录:")
    toc_query = StructureQuery(
        query_type="table_of_contents",
        max_level=3
    )
    
    toc_result = analyzer.query_structure(test_file, toc_query)
    if toc_result.success:
        print(f"  目录包含 {toc_result.total_count} 个条目")
        for result in toc_result.results:
            indent = "  " * result['depth']
            print(f"  {indent}- {result['title']} (第{result['page_number']}页)")
    else:
        print(f"  获取目录失败: {toc_result.error_message}")
    
    # 获取章节摘要
    print("\n5. 获取第一章摘要:")
    chapter_summary = analyzer.get_chapter_summary(test_file, 1)
    if "error" not in chapter_summary:
        print(f"  标题: {chapter_summary['title']}")
        print(f"  页码: {chapter_summary['page_number']}")
        print(f"  内容长度: {chapter_summary['content_length']}")
        print(f"  小节数量: {chapter_summary['section_count']}")
        print(f"  内容预览: {chapter_summary['content_preview']}")
    else:
        print(f"  获取摘要失败: {chapter_summary['error']}")