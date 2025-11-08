"""
GJB438C模板处理器
基于增强版模板分析器和多源内容引擎，实现智能模板填充
"""

import os
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass
from datetime import datetime
import json

from services.gjb438c.template_analyzer import EnhancedGJB438CTemplateAnalyzer, TemplateStructure, EnhancedTemplateStructure
from services.gjb438c.multi_source_content_engine import (
    MultiSourceContentEngine, 
    ContentRequest, 
    DataSourceType,
    ContentSource
)
from core.config.settings import Settings

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class TemplateFieldMapping:
    """模板字段映射定义"""
    field_name: str
    field_type: str
    content_sources: List[DataSourceType]
    content: str = ""
    confidence: float = 0.0
    processing_time: float = 0.0
    metadata: Dict[str, Any] = None

@dataclass
class ProcessingContext:
    """处理上下文"""
    project_name: str = "Lumoscribe AI"
    system_type: str = "AI文档处理平台"
    version: str = "1.0.0"
    company: str = "AI研发团队"
    date: str = ""
    stage: str = "开发阶段"
    classification: str = "内部"
    
    def __post_init__(self):
        if not self.date:
            self.date = datetime.now().strftime("%Y-%m-%d")

class GJB438CTemplateProcessor:
    """GJB438C模板处理器 - 智能模板填充"""
    
    def __init__(self):
        self.settings = Settings()
        self.logger = logger
        
        # 初始化组件
        self.template_analyzer = EnhancedGJB438CTemplateAnalyzer(use_llm_analysis=False)
        self.content_engine = MultiSourceContentEngine()
        
        # 初始化LLM模型
        self._init_llm_models()
        
        # 模板缓存
        self.template_cache = {}
        
        # 字段映射规则
        self.field_mapping_rules = self._init_field_mapping_rules()
        
    def _init_llm_models(self):
        """初始化LLM模型"""
        try:
            self.content_engine.init_llm_models()
            self.logger.info("LLM模型初始化完成")
        except Exception as e:
            self.logger.warning(f"LLM模型初始化失败: {e}")
    
    def _init_field_mapping_rules(self) -> Dict[str, Dict[str, Any]]:
        """初始化字段映射规则"""
        return {
            # 基础信息字段
            "产品名称": {
                "field_type": "text",
                "priority_sources": [DataSourceType.CODEBASE, DataSourceType.LLM_KNOWLEDGE],
                "default_value": "Lumoscribe AI"
            },
            "产品型号": {
                "field_type": "text", 
                "priority_sources": [DataSourceType.CODEBASE, DataSourceType.LLM_KNOWLEDGE],
                "default_value": "LA-V1.0"
            },
            "公司": {
                "field_type": "text",
                "priority_sources": [DataSourceType.LLM_KNOWLEDGE],
                "default_value": "AI研发团队"
            },
            "日期": {
                "field_type": "date",
                "priority_sources": [DataSourceType.LLM_KNOWLEDGE],
                "default_value": datetime.now().strftime("%Y-%m-%d")
            },
            "版本号": {
                "field_type": "text",
                "priority_sources": [DataSourceType.CODEBASE, DataSourceType.LLM_KNOWLEDGE],
                "default_value": "1.0.0"
            },
            "阶段": {
                "field_type": "select",
                "priority_sources": [DataSourceType.LLM_KNOWLEDGE],
                "default_value": "开发阶段"
            },
            "密级": {
                "field_type": "select",
                "priority_sources": [DataSourceType.LLM_KNOWLEDGE],
                "default_value": "内部"
            },
            
            # 技术架构字段
            "系统架构": {
                "field_type": "system_architecture",
                "priority_sources": [DataSourceType.CODEBASE, DataSourceType.KNOWLEDGE_BASE, DataSourceType.LLM_KNOWLEDGE]
            },
            "软件架构": {
                "field_type": "system_architecture", 
                "priority_sources": [DataSourceType.CODEBASE, DataSourceType.KNOWLEDGE_BASE, DataSourceType.LLM_KNOWLEDGE]
            },
            "接口设计": {
                "field_type": "api_interface",
                "priority_sources": [DataSourceType.CODEBASE, DataSourceType.LLM_KNOWLEDGE, DataSourceType.KNOWLEDGE_BASE]
            },
            "数据库设计": {
                "field_type": "database_design",
                "priority_sources": [DataSourceType.CODEBASE, DataSourceType.KNOWLEDGE_BASE, DataSourceType.LLM_KNOWLEDGE]
            },
            
            # 需求和设计字段
            "功能需求": {
                "field_type": "functional_requirements",
                "priority_sources": [DataSourceType.KNOWLEDGE_BASE, DataSourceType.LLM_KNOWLEDGE, DataSourceType.DEEP_RESEARCH]
            },
            "性能需求": {
                "field_type": "performance_requirements",
                "priority_sources": [DataSourceType.KNOWLEDGE_BASE, DataSourceType.LLM_KNOWLEDGE, DataSourceType.DEEP_RESEARCH]
            },
            "安全需求": {
                "field_type": "security_requirements",
                "priority_sources": [DataSourceType.KNOWLEDGE_BASE, DataSourceType.DEEP_RESEARCH, DataSourceType.LLM_KNOWLEDGE]
            },
            
            # 测试和质量字段
            "测试计划": {
                "field_type": "test_planning",
                "priority_sources": [DataSourceType.LLM_KNOWLEDGE, DataSourceType.KNOWLEDGE_BASE, DataSourceType.DEEP_RESEARCH]
            },
            "质量保证": {
                "field_type": "quality_assurance",
                "priority_sources": [DataSourceType.LLM_KNOWLEDGE, DataSourceType.KNOWLEDGE_BASE, DataSourceType.DEEP_RESEARCH]
            }
        }
    
    def load_template(self, template_name: str) -> Union[TemplateStructure, EnhancedTemplateStructure]:
        """加载模板"""
        if template_name in self.template_cache:
            return self.template_cache[template_name]
        
        # 分析所有模板
        templates = self.template_analyzer.analyze_all_templates()
        
        # 查找指定模板
        template = templates.get(template_name)
        if not template:
            raise ValueError(f"未找到模板: {template_name}")
        
        # 缓存模板
        self.template_cache[template_name] = template
        
        return template
    
    def process_template(self, template_name: str, context: ProcessingContext = None) -> Dict[str, Any]:
        """处理模板 - 智能填充所有字段"""
        if context is None:
            context = ProcessingContext()
        
        self.logger.info(f"开始处理模板: {template_name}")
        
        # 加载模板
        template = self.load_template(template_name)
        
        # 提取需要填充的字段
        fields_to_fill = self._extract_fields_to_fill(template)
        
        # 填充字段
        filled_fields = {}
        processing_stats = {
            "total_fields": len(fields_to_fill),
            "filled_fields": 0,
            "failed_fields": 0,
            "processing_time": 0.0
        }
        
        start_time = datetime.now()
        
        for field in fields_to_fill:
            try:
                field_mapping = self._fill_field(field, context)
                filled_fields[field] = field_mapping
                processing_stats["filled_fields"] += 1
                self.logger.info(f"成功填充字段: {field}")
            except Exception as e:
                self.logger.error(f"填充字段失败 {field}: {e}")
                processing_stats["failed_fields"] += 1
                # 使用默认值
                filled_fields[field] = self._get_default_field_mapping(field)
        
        processing_stats["processing_time"] = (datetime.now() - start_time).total_seconds()
        
        self.logger.info(f"模板处理完成: {template_name}, 统计: {processing_stats}")
        
        return {
            "template_name": template_name,
            "template_structure": template,
            "filled_fields": filled_fields,
            "processing_stats": processing_stats,
            "context": context
        }
    
    def _extract_fields_to_fill(self, template: Union[TemplateStructure, EnhancedTemplateStructure]) -> List[str]:
        """提取需要填充的字段"""
        fields = []
        
        if isinstance(template, EnhancedTemplateStructure):
            # 使用增强分析结果
            for field in template.merged_fields:
                if field.placeholder in ["XX", "XXXX", "产品名称", "产品型号", "公司", "日期", "版本号", "阶段", "密级"]:
                    fields.append(field.placeholder)
        else:
            # 使用基础分析结果
            for field in template.fields:
                if field.placeholder in ["XX", "XXXX", "产品名称", "产品型号", "公司", "日期", "版本号", "阶段", "密级"]:
                    fields.append(field.placeholder)
        
        # 添加常见的技术字段
        common_tech_fields = [
            "系统架构", "软件架构", "接口设计", "数据库设计",
            "功能需求", "性能需求", "安全需求", 
            "测试计划", "质量保证"
        ]
        
        for tech_field in common_tech_fields:
            if tech_field not in fields:
                fields.append(tech_field)
        
        return fields
    
    def _fill_field(self, field_name: str, context: ProcessingContext) -> TemplateFieldMapping:
        """填充单个字段"""
        # 获取字段映射规则
        field_rule = self.field_mapping_rules.get(field_name, {})
        field_type = field_rule.get("field_type", "text")
        priority_sources = field_rule.get("priority_sources", [DataSourceType.LLM_KNOWLEDGE])
        
        # 检查是否有默认值
        if "default_value" in field_rule:
            return TemplateFieldMapping(
                field_name=field_name,
                field_type=field_type,
                content_sources=[],
                content=field_rule["default_value"],
                confidence=1.0,
                metadata={"source": "default_value"}
            )
        
        # 构建内容请求
        content_request = ContentRequest(
            template_field=field_name,
            field_type=field_type,
            context={
                "project_name": context.project_name,
                "system_type": context.system_type,
                "version": context.version,
                "company": context.company,
                "stage": context.stage
            },
            priority_sources=priority_sources,
            max_length=500
        )
        
        # 收集内容
        start_time = datetime.now()
        content_sources = self.content_engine.collect_content(content_request)
        processing_time = (datetime.now() - start_time).total_seconds()
        
        # 融合内容
        if content_sources:
            fused_content = self.content_engine.fuse_content(content_sources, content_request)
            confidence = max([source.confidence for source in content_sources])
        else:
            fused_content = f"待填充: {field_name}"
            confidence = 0.0
        
        return TemplateFieldMapping(
            field_name=field_name,
            field_type=field_type,
            content_sources=[source.source_type for source in content_sources],
            content=fused_content,
            confidence=confidence,
            processing_time=processing_time,
            metadata={
                "sources_count": len(content_sources),
                "request": content_request.__dict__
            }
        )
    
    def _get_default_field_mapping(self, field_name: str) -> TemplateFieldMapping:
        """获取默认字段映射"""
        return TemplateFieldMapping(
            field_name=field_name,
            field_type="text",
            content_sources=[],
            content=f"待填充: {field_name}",
            confidence=0.0,
            metadata={"source": "default_fallback"}
        )
    
    def export_filled_template(self, processed_result: Dict[str, Any], output_format: str = "json") -> str:
        """导出填充后的模板"""
        if output_format == "json":
            return self._export_to_json(processed_result)
        elif output_format == "markdown":
            return self._export_to_markdown(processed_result)
        else:
            raise ValueError(f"不支持的导出格式: {output_format}")
    
    def _export_to_json(self, processed_result: Dict[str, Any]) -> str:
        """导出为JSON格式"""
        # 序列化处理
        export_data = {
            "template_name": processed_result["template_name"],
            "filled_fields": {},
            "processing_stats": processed_result["processing_stats"],
            "export_time": datetime.now().isoformat()
        }
        
        for field_name, field_mapping in processed_result["filled_fields"].items():
            export_data["filled_fields"][field_name] = {
                "content": field_mapping.content,
                "confidence": field_mapping.confidence,
                "sources": [source.value for source in field_mapping.content_sources],
                "processing_time": field_mapping.processing_time
            }
        
        return json.dumps(export_data, ensure_ascii=False, indent=2)
    
    def _export_to_markdown(self, processed_result: Dict[str, Any]) -> str:
        """导出为Markdown格式"""
        lines = [
            f"# {processed_result['template_name']} - 填充结果",
            "",
            f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"**处理统计**: 总字段 {processed_result['processing_stats']['total_fields']}, 成功 {processed_result['processing_stats']['filled_fields']}, 失败 {processed_result['processing_stats']['failed_fields']}",
            "",
            "## 字段填充结果",
            ""
        ]
        
        for field_name, field_mapping in processed_result["filled_fields"].items():
            lines.extend([
                f"### {field_name}",
                "",
                f"**置信度**: {field_mapping.confidence:.2f}",
                f"**数据源**: {', '.join([source.value for source in field_mapping.content_sources])}",
                f"**处理时间**: {field_mapping.processing_time:.2f}s",
                "",
                f"**内容**:",
                f"```",
                field_mapping.content,
                f"```",
                ""
            ])
        
        return "\n".join(lines)
    
    def get_available_templates(self) -> List[str]:
        """获取可用模板列表"""
        templates = self.template_analyzer.analyze_all_templates()
        return list(templates.keys())
    
    def get_template_info(self, template_name: str) -> Dict[str, Any]:
        """获取模板信息"""
        template = self.load_template(template_name)
        
        if isinstance(template, EnhancedTemplateStructure):
            return {
                "name": template_name,
                "sections_count": len(template.basic_structure.sections),
                "fields_count": len(template.merged_fields),
                "complexity": template.llm_analysis.complexity_level,
                "estimated_time": template.llm_analysis.estimated_fill_time,
                "document_type": template.llm_analysis.document_type
            }
        else:
            return {
                "name": template_name,
                "sections_count": len(template.sections),
                "fields_count": len(template.fields),
                "complexity": "unknown",
                "estimated_time": len(template.fields) * 2,
                "document_type": "unknown"
            }