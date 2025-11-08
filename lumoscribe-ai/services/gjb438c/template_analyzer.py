"""
增强版GJB438C模板分析器
结合Unstructured和LlamaIndex进行深度模板分析
"""

import os
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass
from pydantic import BaseModel, Field
from unstructured.partition.auto import partition
from unstructured.chunking.title import chunk_by_title

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class TemplateField:
    """模板字段定义"""
    name: str
    field_type: str  # text, table, list, date, etc.
    is_required: bool
    placeholder: str
    description: str
    section: str
    confidence: float = 0.0  # 字段识别置信度

@dataclass
class TemplateStructure:
    """模板结构定义"""
    template_name: str
    template_path: str
    sections: List[str]
    fields: List[TemplateField]
    metadata: Dict[str, Any]

# LlamaIndex结构化提取模型
class GJB438CTemplateAnalysis(BaseModel):
    """GJB438C模板分析结果的结构化模型"""
    template_name: str = Field(description="模板名称")
    template_number: str = Field(description="模板编号，如01、02等")
    document_type: str = Field(description="文档类型，如软件需求规格说明、软件设计说明等")
    main_sections: List[str] = Field(description="主要章节列表")
    required_fields: List[str] = Field(description="必填字段列表")
    optional_fields: List[str] = Field(description="可选字段列表")
    field_types: Dict[str, str] = Field(description="字段类型映射，如{'产品名称': 'text', '日期': 'date'}")
    complexity_level: str = Field(description="模板复杂度：simple/medium/complex")
    estimated_fill_time: int = Field(description="预估填写时间（分钟）")
    dependencies: List[str] = Field(description="依赖的其他模板或文档")
    
class EnhancedTemplateStructure:
    """增强版模板结构，包含LLM分析结果"""
    def __init__(self, basic_structure: TemplateStructure, llm_analysis: GJB438CTemplateAnalysis):
        self.basic_structure = basic_structure
        self.llm_analysis = llm_analysis
        self.merged_fields = self._merge_field_analysis()
    
    def _merge_field_analysis(self) -> List[TemplateField]:
        """融合基础分析和LLM分析的字段结果"""
        merged_fields = []
        
        # 处理必填字段
        for field_name in self.llm_analysis.required_fields:
            field_type = self.llm_analysis.field_types.get(field_name, "text")
            merged_fields.append(TemplateField(
                name=field_name,
                field_type=field_type,
                is_required=True,
                placeholder=field_name,
                description=f"必填字段：{field_name}",
                section="LLM识别",
                confidence=0.9
            ))
        
        # 处理可选字段
        for field_name in self.llm_analysis.optional_fields:
            field_type = self.llm_analysis.field_types.get(field_name, "text")
            merged_fields.append(TemplateField(
                name=field_name,
                field_type=field_type,
                is_required=False,
                placeholder=field_name,
                description=f"可选字段：{field_name}",
                section="LLM识别",
                confidence=0.8
            ))
        
        # 保留基础分析中的高置信度字段
        for basic_field in self.basic_structure.fields:
            if not any(mf.name == basic_field.name for mf in merged_fields):
                merged_fields.append(basic_field)
        
        return merged_fields

class EnhancedGJB438CTemplateAnalyzer:
    """增强版GJB438C模板分析器 - 结合Unstructured和LlamaIndex"""
    
    def __init__(self, templates_dir: str = "references/business/GJB438C", use_llm_analysis: bool = True):
        # 确保使用正确的路径
        if not Path(templates_dir).exists():
            # 尝试从项目根目录查找
            root_path = Path(__file__).parent.parent.parent.parent
            templates_dir = root_path / "references" / "business" / "GJB438C"
        
        self.templates_dir = Path(templates_dir)
        self.templates = {}
        self.enhanced_templates = {}
        self.logger = logger
        self.use_llm_analysis = use_llm_analysis
        
        # 初始化LLM分析器（如果启用）
        if self.use_llm_analysis:
            self.llm_extractor = self._init_llm_extractor()
        else:
            self.llm_extractor = None
    
    def _init_llm_extractor(self):
        """初始化LLM结构化提取器"""
        try:
            # 这里我们先返回None，等用户配置GLM-4/Kimi后再实现
            # 避免在没有配置API密钥时出错
            self.logger.info("LLM分析器将在配置GLM-4/Kimi API后启用")
            return None
        except Exception as e:
            self.logger.warning(f"LLM分析器初始化失败，将使用基础分析: {e}")
            return None
        
    def analyze_all_templates(self) -> Dict[str, Union[TemplateStructure, EnhancedTemplateStructure]]:
        """分析所有GJB438C模板（增强版）"""
        self.logger.info("开始增强版GJB438C模板分析...")
        
        # 获取所有模板文件
        template_files = list(self.templates_dir.glob("*.docx"))
        self.logger.info(f"发现 {len(template_files)} 个模板文件")
        
        for template_file in template_files:
            if template_file.name.startswith("[") and template_file.name.endswith("_转自DOC.docx"):
                try:
                    # 基础分析
                    basic_structure = self.analyze_template_basic(template_file)
                    self.templates[basic_structure.template_name] = basic_structure
                    
                    # 增强分析（如果启用LLM）
                    if self.use_llm_analysis and self.llm_extractor:
                        enhanced_structure = self.analyze_template_enhanced(template_file, basic_structure)
                        self.enhanced_templates[basic_structure.template_name] = enhanced_structure
                        self.logger.info(f"成功完成增强分析: {basic_structure.template_name}")
                    else:
                        self.logger.info(f"成功完成基础分析: {basic_structure.template_name}")
                        
                except Exception as e:
                    self.logger.error(f"分析模板失败 {template_file.name}: {e}")
        
        self.logger.info(f"模板分析完成，共分析 {len(self.templates)} 个模板")
        if self.enhanced_templates:
            self.logger.info(f"其中 {len(self.enhanced_templates)} 个模板完成了增强分析")
        
        return self.enhanced_templates if self.enhanced_templates else self.templates
    
    def analyze_template_basic(self, template_path: Path) -> TemplateStructure:
        """基础模板分析（使用Unstructured）"""
        self.logger.info(f"基础分析模板: {template_path.name}")
        
        # 使用Unstructured解析文档
        elements = partition(filename=str(template_path))
        
        # 提取模板名称
        template_name = self._extract_template_name(template_path.name)
        
        # 分析文档结构
        sections = self._extract_sections(elements)
        
        # 提取字段信息
        fields = self._extract_fields(elements, sections)
        
        # 提取元数据
        metadata = self._extract_metadata(elements)
        
        return TemplateStructure(
            template_name=template_name,
            template_path=str(template_path),
            sections=sections,
            fields=fields,
            metadata=metadata
        )
    
    def analyze_template_enhanced(self, template_path: Path, basic_structure: TemplateStructure) -> EnhancedTemplateStructure:
        """增强模板分析（结合LLM）"""
        self.logger.info(f"增强分析模板: {template_path.name}")
        
        try:
            # 提取文档内容用于LLM分析
            elements = partition(filename=str(template_path))
            template_content = self._prepare_content_for_llm(elements)
            
            # 使用LLM进行结构化分析
            if self.llm_extractor:
                llm_analysis = self._analyze_with_llm(template_content, basic_structure)
            else:
                # 如果LLM不可用，创建默认分析结果
                llm_analysis = self._create_default_llm_analysis(basic_structure)
            
            # 创建增强结构
            enhanced_structure = EnhancedTemplateStructure(basic_structure, llm_analysis)
            
            return enhanced_structure
            
        except Exception as e:
            self.logger.warning(f"增强分析失败，返回基础分析结果: {e}")
            # 创建默认的增强结构
            default_analysis = self._create_default_llm_analysis(basic_structure)
            return EnhancedTemplateStructure(basic_structure, default_analysis)
    
    def _prepare_content_for_llm(self, elements) -> str:
        """为LLM分析准备内容"""
        # 提取前1000个字符作为样本，避免内容过长
        content_parts = []
        char_count = 0
        
        for element in elements:
            if hasattr(element, 'text') and element.text.strip():
                content_parts.append(element.text.strip())
                char_count += len(element.text)
                if char_count > 1000:  # 限制内容长度
                    break
        
        return "\n".join(content_parts)
    
    def _analyze_with_llm(self, content: str, basic_structure: TemplateStructure) -> GJB438CTemplateAnalysis:
        """使用LLM进行分析（待实现GLM-4/Kimi集成）"""
        # TODO: 实现GLM-4/Kimi分析
        # 这里先返回基于基础分析的默认结果
        return self._create_default_llm_analysis(basic_structure)
    
    def _create_default_llm_analysis(self, basic_structure: TemplateStructure) -> GJB438CTemplateAnalysis:
        """创建默认的LLM分析结果"""
        # 从模板名称提取信息
        template_name = basic_structure.template_name
        parts = template_name.split("_")
        template_number = parts[0] if parts else "00"
        document_type = parts[1] if len(parts) > 1 else "未知文档类型"
        
        # 分析字段类型
        field_types = {}
        required_fields = []
        optional_fields = []
        
        for field in basic_structure.fields:
            field_types[field.placeholder] = field.field_type
            if field.is_required:
                required_fields.append(field.placeholder)
            else:
                optional_fields.append(field.placeholder)
        
        # 估算复杂度
        complexity = "simple"
        if len(basic_structure.sections) > 20:
            complexity = "complex"
        elif len(basic_structure.sections) > 10:
            complexity = "medium"
        
        return GJB438CTemplateAnalysis(
            template_name=template_name,
            template_number=template_number,
            document_type=document_type,
            main_sections=basic_structure.sections[:10],  # 取前10个主要章节
            required_fields=required_fields,
            optional_fields=optional_fields,
            field_types=field_types,
            complexity_level=complexity,
            estimated_fill_time=len(required_fields) * 2 + len(optional_fields),  # 简单估算
            dependencies=[]  # 暂时为空，后续可以通过LLM分析
        )
    
    def _extract_template_name(self, filename: str) -> str:
        """从文件名提取模板名称"""
        # 移除文件扩展名和后缀
        name = filename.replace("_转自DOC.docx", "").replace(".docx", "")
        
        # 提取编号和名称
        if name.startswith("[") and "]" in name:
            parts = name.split("]", 1)
            if len(parts) == 2:
                number = parts[0][1:]  # 移除左括号
                title = parts[1]
                return f"{number}_{title}"
        
        return name
    
    def _extract_sections(self, elements) -> List[str]:
        """提取文档章节结构"""
        sections = []
        
        for element in elements:
            # 查找标题元素
            if hasattr(element, 'category') and element.category == 'Title':
                section_text = element.text.strip()
                if section_text and len(section_text) > 0:
                    sections.append(section_text)
        
        return sections
    
    def _extract_fields(self, elements, sections: List[str]) -> List[TemplateField]:
        """提取模板字段"""
        fields = []
        current_section = "未分类"
        
        for element in elements:
            # 更新当前章节
            if hasattr(element, 'category') and element.category == 'Title':
                current_section = element.text.strip()
            
            # 查找字段占位符
            if hasattr(element, 'text'):
                text = element.text.strip()
                
                # 识别常见的字段模式
                field_patterns = [
                    ("XXXX", "text", "通用文本字段"),
                    ("XX", "text", "简短文本字段"),
                    ("产品型号", "text", "产品型号"),
                    ("产品名称", "text", "产品名称"),
                    ("公司", "text", "公司名称"),
                    ("日期", "date", "日期字段"),
                    ("版本号", "text", "版本号"),
                    ("密级", "select", "密级选择"),
                    ("阶段", "select", "阶段选择"),
                    ("版次", "text", "版次信息"),
                ]
                
                for pattern, field_type, description in field_patterns:
                    if pattern in text:
                        field = TemplateField(
                            name=f"{current_section}_{pattern}",
                            field_type=field_type,
                            is_required=True,
                            placeholder=pattern,
                            description=description,
                            section=current_section
                        )
                        fields.append(field)
        
        return fields
    
    def _extract_metadata(self, elements) -> Dict[str, Any]:
        """提取模板元数据"""
        metadata = {
            "total_elements": len(elements),
            "element_types": {},
            "has_tables": False,
            "has_images": False,
            "estimated_pages": 0
        }
        
        # 统计元素类型
        for element in elements:
            if hasattr(element, 'category'):
                category = element.category
                metadata["element_types"][category] = metadata["element_types"].get(category, 0) + 1
                
                if category == 'Table':
                    metadata["has_tables"] = True
                elif category == 'Image':
                    metadata["has_images"] = True
        
        # 估算页数（基于文本长度）
        total_text_length = sum(len(element.text) for element in elements if hasattr(element, 'text'))
        metadata["estimated_pages"] = max(1, total_text_length // 2000)  # 假设每页2000字符
        
        return metadata
    
    def get_template_summary(self) -> Dict[str, Any]:
        """获取模板分析摘要"""
        if not self.templates:
            return {
                "error": "尚未分析任何模板",
                "total_templates": 0,
                "templates": {},
                "common_sections": {},
                "common_fields": {}
            }
        
        summary = {
            "total_templates": len(self.templates),
            "templates": {},
            "common_sections": {},
            "common_fields": {}
        }
        
        # 统计每个模板的基本信息
        for name, template in self.templates.items():
            summary["templates"][name] = {
                "sections_count": len(template.sections),
                "fields_count": len(template.fields),
                "estimated_pages": template.metadata.get("estimated_pages", 0),
                "has_tables": template.metadata.get("has_tables", False)
            }
        
        # 统计常见章节
        all_sections = []
        for template in self.templates.values():
            all_sections.extend(template.sections)
        
        for section in set(all_sections):
            summary["common_sections"][section] = all_sections.count(section)
        
        # 统计常见字段
        all_fields = []
        for template in self.templates.values():
            all_fields.extend([field.placeholder for field in template.fields])
        
        for field in set(all_fields):
            summary["common_fields"][field] = all_fields.count(field)
        
        return summary

def main():
    """主函数 - 用于测试增强版模板分析器"""
    # 创建增强版分析器（暂时不启用LLM，等配置API后再启用）
    analyzer = EnhancedGJB438CTemplateAnalyzer(use_llm_analysis=False)
    
    # 打印模板目录信息
    print(f"模板目录: {analyzer.templates_dir}")
    print(f"目录是否存在: {analyzer.templates_dir.exists()}")
    
    if analyzer.templates_dir.exists():
        docx_files = list(analyzer.templates_dir.glob("*.docx"))
        print(f"发现的.docx文件数量: {len(docx_files)}")
        for file in docx_files[:5]:  # 只显示前5个
            print(f"  - {file.name}")
        if len(docx_files) > 5:
            print(f"  ... 还有 {len(docx_files) - 5} 个文件")
    
    # 分析所有模板
    templates = analyzer.analyze_all_templates()
    
    # 打印摘要
    summary = analyzer.get_template_summary()
    
    print("\n=== GJB438C模板分析结果 ===")
    
    if "error" in summary:
        print(f"错误: {summary['error']}")
        return
    
    print(f"总模板数: {summary['total_templates']}")
    
    if summary['total_templates'] > 0:
        print("\n=== 模板详情 ===")
        for name, info in summary["templates"].items():
            print(f"- {name}: {info['sections_count']}个章节, {info['fields_count']}个字段, 约{info['estimated_pages']}页")
        
        print("\n=== 常见章节 ===")
        for section, count in sorted(summary["common_sections"].items(), key=lambda x: x[1], reverse=True)[:10]:
            print(f"- {section}: 出现{count}次")
        
        print("\n=== 常见字段 ===")
        for field, count in sorted(summary["common_fields"].items(), key=lambda x: x[1], reverse=True)[:10]:
            print(f"- {field}: 出现{count}次")

if __name__ == "__main__":
    main()