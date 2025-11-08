#!/usr/bin/env python3
"""
GJB438C模板解析器 - 核心组件
基于Unstructured高精度解析 + LangChain 1.0代理的智能模板解析系统
"""

import os
import re
import json
import asyncio
import hashlib
import logging
from typing import Dict, List, Optional, Any, Union, Tuple
from datetime import datetime
from pathlib import Path
import uuid

# 核心基础设施
from core.base_service import BaseService
from core.config import settings
from core.models.gjb438c_models import (
    GJB438CTemplate, TemplateParseRequest, TemplateParseResponse,
    TemplateMetadata, TemplateField, DocumentElement, TableInfo,
    ProcessingMetrics, ProcessingStatus, FieldType, ConstraintType,
    ValidationRule, DocumentElementType, FieldExtractionRule,
    TemplateParserConfig, FieldConstraint, FieldValidation
)

# Unstructured文档处理
try:
    from unstructured.partition.auto import partition
    from unstructured.chunking.title import chunk_by_title
    from unstructured.staging.base import dict_to_elements
    UNSTRUCTURED_AVAILABLE = True
except ImportError:
    UNSTRUCTURED_AVAILABLE = False
    logging.warning("Unstructured库未安装，将使用备用解析方法")

# LangChain 1.0集成
from core.integrations.langchain import (
    DynamicModelRouter, create_simple_chain, create_chat_model,
    LANGCHAIN_AVAILABLE, LANGCHAIN_CORE_AVAILABLE
)

# GJB438C LangChain代理
from .gjb438c_langchain_agent import GJB438CLangChainAgent

# 错误处理和性能监控
from .gjb438c_error_handler import (
    GJB438CErrorHandler, get_error_handler, handle_template_error,
    start_monitoring, end_monitoring, log_event
)

# 异常处理
from core.exceptions.base import LumoscribeException

# GPU加速支持
from core.config.gpu_config import get_gpu_config, enable_gpu_if_available, get_gpu_optimized_params


class GJB438CTemplateParser(BaseService):
    """
    GJB438C模板解析器核心类
    
    功能特性：
    1. Unstructured高精度文档解析
    2. 语义分块处理保持文档结构
    3. 智能字段识别和约束提取
    4. LangChain 1.0代理增强分析
    5. 多模型协作（GLM-4 + KAT）
    6. 性能优化和缓存机制
    """
    
    def __init__(self, config: Optional[TemplateParserConfig] = None):
        """初始化GJB438C模板解析器"""
        super().__init__()
        
        # 解析器配置
        self.config = config or TemplateParserConfig()
        
        # 模型路由器
        self.model_router = DynamicModelRouter()
        
        # 字段识别规则
        self._init_field_extraction_rules()
        
        # 缓存管理
        self._cache = {}
        
        # 性能监控
        self._metrics_collector = {}
        
        # GPU加速配置
        self.gpu_config = get_gpu_config()
        self.gpu_enabled = enable_gpu_if_available()
        self.gpu_params = get_gpu_optimized_params()
        
        if self.gpu_enabled:
            self.logger.info(f"GPU加速已启用: {self.gpu_params}")
        else:
            self.logger.info("使用CPU处理模式")
        
        # LangChain代理系统
        self.langchain_agent = None
        if self.config.enable_ai_enhancement and LANGCHAIN_AVAILABLE:
            try:
                self.langchain_agent = GJB438CLangChainAgent()
                self.logger.info("LangChain代理系统初始化成功")
            except Exception as e:
                self.logger.warning(f"LangChain代理系统初始化失败: {e}")
        
        # 错误处理器
        self.error_handler = get_error_handler()
        
        self.logger.info(f"GJB438C模板解析器初始化完成，配置: {self.config.model_dump()}")
    
    def _init_field_extraction_rules(self):
        """初始化字段提取规则"""
        self.field_rules = [
            # 常见占位符模式
            FieldExtractionRule(
                rule_id="placeholder_brackets",
                rule_name="花括号占位符",
                pattern=r'\{([^}]+)\}',
                field_type=FieldType.STRING,
                priority=1,
                description="识别{字段名}格式的占位符"
            ),
            FieldExtractionRule(
                rule_id="placeholder_double_brackets",
                rule_name="双花括号占位符",
                pattern=r'\{\{([^}]+)\}\}',
                field_type=FieldType.STRING,
                priority=1,
                description="识别{{字段名}}格式的占位符"
            ),
            FieldExtractionRule(
                rule_id="placeholder_dollar",
                rule_name="美元符号占位符",
                pattern=r'\$([A-Za-z_][A-Za-z0-9_]*)\$',
                field_type=FieldType.STRING,
                priority=2,
                description="识别$字段名$格式的占位符"
            ),
            # 中文字段模式
            FieldExtractionRule(
                rule_id="chinese_field",
                rule_name="中文字段",
                pattern=r'[XX]+|【([^】]+)】|「([^」]+)」|《([^》]+)》|<([^>]+)>',
                field_type=FieldType.STRING,
                priority=3,
                description="识别中文字段占位符"
            ),
            # 尖括号字段模式
            FieldExtractionRule(
                rule_id="angle_brackets",
                rule_name="尖括号字段",
                pattern=r'<([^>]+)>',
                field_type=FieldType.STRING,
                priority=2,
                description="识别<字段名>格式的占位符"
            ),
            # 表单字段模式
            FieldExtractionRule(
                rule_id="form_field",
                rule_name="表单字段",
                pattern=r'____+|\[.*?\]|\(\s*\)',
                field_type=FieldType.STRING,
                priority=4,
                description="识别表单填空字段"
            ),
            # 日期字段模式
            FieldExtractionRule(
                rule_id="date_field",
                rule_name="日期字段",
                pattern=r'\d{4}年\d{1,2}月\d{1,2}日|\d{4}-\d{1,2}-\d{1,2}',
                field_type=FieldType.DATE,
                priority=5,
                description="识别日期格式字段"
            ),
            # 数字字段模式 - 更精确的匹配，避免匹配版本号和年份
            FieldExtractionRule(
                rule_id="number_field",
                rule_name="数字字段",
                pattern=r'\b[1-9]\d{0,2}\b|\b[一二三四五六七八九十百千万]+\b(?![年])',
                field_type=FieldType.NUMBER,
                priority=6,
                description="识别有意义的数字格式字段（1-999，排除年份）"
            )
        ]
        
        # 添加自定义规则
        self.field_rules.extend(self.config.field_patterns)
        
        # 按优先级排序
        self.field_rules.sort(key=lambda x: x.priority)
    
    async def parse_template(self, request: TemplateParseRequest) -> TemplateParseResponse:
        """
        解析GJB438C模板
        
        Args:
            request: 模板解析请求
            
        Returns:
            TemplateParseResponse: 解析响应
        """
        start_time = datetime.utcnow()
        request_id = str(uuid.uuid4())
        
        # 开始性能监控
        monitor_id = start_monitoring("template_parsing", request_id)
        
        try:
            log_event("info", "template_parsing_start", f"开始解析模板，请求ID: {request_id}", {
                "template_id": request.template_id,
                "file_format": request.file_format,
                "use_ai_enhancement": request.use_ai_enhancement,
                "use_cache": request.use_cache
            })
            
            # 生成模板ID
            template_id = request.template_id or self._generate_template_id(request.template_content)
            
            # 检查缓存
            if request.use_cache:
                cache_monitor_id = start_monitoring("cache_check", f"{request_id}_cache")
                try:
                    cached_result = await self._get_cached_result(template_id, request)
                    if cached_result:
                        self.logger.info(f"使用缓存结果，模板ID: {template_id}")
                        end_monitoring(cache_monitor_id, True)
                        end_monitoring(monitor_id, True)
                        return cached_result
                finally:
                    end_monitoring(cache_monitor_id, True)
            
            # 解析文档内容
            parse_monitor_id = start_monitoring("document_parsing", f"{request_id}_parse")
            try:
                raw_elements = await self._parse_document_content(request)
                end_monitoring(parse_monitor_id, True)
            except Exception as e:
                error_info = await handle_template_error(e, {
                    "operation": "document_parsing",
                    "template_id": template_id,
                    "file_format": request.file_format
                }, f"{request_id}_parse")
                end_monitoring(parse_monitor_id, False, error_info)
                raise
            
            # 语义分块处理
            chunk_monitor_id = start_monitoring("document_chunking", f"{request_id}_chunk")
            try:
                chunks = await self._chunk_document_content(raw_elements, request)
                end_monitoring(chunk_monitor_id, True)
            except Exception as e:
                error_info = await handle_template_error(e, {
                    "operation": "document_chunking",
                    "elements_count": len(raw_elements)
                }, f"{request_id}_chunk")
                end_monitoring(chunk_monitor_id, False, error_info)
                raise
            
            # 字段识别
            field_monitor_id = start_monitoring("field_extraction", f"{request_id}_fields")
            try:
                fields = await self._extract_fields(chunks, request)
                end_monitoring(field_monitor_id, True)
            except Exception as e:
                error_info = await handle_template_error(e, {
                    "operation": "field_extraction",
                    "chunks_count": len(chunks)
                }, f"{request_id}_fields")
                end_monitoring(field_monitor_id, False, error_info)
                raise
            
            # 表格解析
            table_monitor_id = start_monitoring("table_extraction", f"{request_id}_tables")
            try:
                tables = await self._extract_tables(raw_elements, request)
                end_monitoring(table_monitor_id, True)
            except Exception as e:
                error_info = await handle_template_error(e, {
                    "operation": "table_extraction",
                    "elements_count": len(raw_elements)
                }, f"{request_id}_tables")
                end_monitoring(table_monitor_id, False, error_info)
                raise
            
            # 文档结构分析
            structure_monitor_id = start_monitoring("structure_analysis", f"{request_id}_structure")
            try:
                elements = await self._analyze_document_structure(raw_elements, request)
                end_monitoring(structure_monitor_id, True)
            except Exception as e:
                error_info = await handle_template_error(e, {
                    "operation": "structure_analysis",
                    "elements_count": len(raw_elements)
                }, f"{request_id}_structure")
                end_monitoring(structure_monitor_id, False, error_info)
                raise
            
            # AI增强分析
            ai_analysis = None
            if request.use_ai_enhancement:
                ai_monitor_id = start_monitoring("ai_enhancement", f"{request_id}_ai")
                try:
                    ai_analysis = await self._ai_enhance_analysis(chunks, fields, request)
                    end_monitoring(ai_monitor_id, True)
                except Exception as e:
                    error_info = await handle_template_error(e, {
                        "operation": "ai_enhancement",
                        "chunks_count": len(chunks),
                        "fields_count": len(fields)
                    }, f"{request_id}_ai")
                    end_monitoring(ai_monitor_id, False, error_info)
                    # AI增强失败不应该阻止整个流程
                    ai_analysis = {"error": str(e)}
            
            # 构建模板元数据
            metadata = self._build_template_metadata(template_id, request, start_time)
            
            # 构建处理指标
            metrics = self._build_processing_metrics(start_time, len(elements), len(fields), len(tables))
            
            # 创建模板对象 - 修复processing_metrics位置
            template = GJB438CTemplate(
                metadata=metadata,
                elements=elements,
                fields=fields,
                tables=tables,
                raw_content=request.template_content if isinstance(request.template_content, str) else None,
                ai_analysis=ai_analysis
            )
            
            # 将processing_metrics添加到metadata中
            template.metadata.processing_metrics = metrics
            
            # 构建响应
            response = TemplateParseResponse(
                success=True,
                template=template,
                message="模板解析成功",
                request_id=request_id,
                processing_time=metrics.processing_time,
                cache_hit=False
            )
            
            # 缓存结果
            if request.use_cache:
                cache_save_monitor_id = start_monitoring("cache_save", f"{request_id}_cache_save")
                try:
                    await self._cache_result(template_id, request, response)
                    end_monitoring(cache_save_monitor_id, True)
                except Exception as e:
                    error_info = await handle_template_error(e, {
                        "operation": "cache_save",
                        "template_id": template_id
                    }, f"{request_id}_cache_save")
                    end_monitoring(cache_save_monitor_id, False, error_info)
                    # 缓存失败不应该阻止整个流程
            
            log_event("info", "template_parsing_success", f"模板解析完成，请求ID: {request_id}，处理时间: {metrics.processing_time:.2f}秒", {
                "elements_count": len(elements),
                "fields_count": len(fields),
                "tables_count": len(tables),
                "processing_time": metrics.processing_time
            })
            
            end_monitoring(monitor_id, True)
            return response
            
        except Exception as e:
            error_msg = f"模板解析失败: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            # 处理错误
            error_info = await handle_template_error(e, {
                "operation": "template_parsing",
                "request_id": request_id,
                "template_id": request.template_id,
                "file_format": request.file_format,
                "processing_time": processing_time
            }, request_id)
            
            end_monitoring(monitor_id, False, error_info)
            
            return TemplateParseResponse(
                success=False,
                template=None,
                message=error_msg,
                request_id=request_id,
                processing_time=processing_time,
                error_code="PARSE_FAILED",
                error_details={"error": str(e), "type": type(e).__name__}
            )
    
    async def _parse_document_content(self, request: TemplateParseRequest) -> List[Dict[str, Any]]:
        """使用Unstructured解析文档内容"""
        try:
            if not UNSTRUCTURED_AVAILABLE:
                # 备用解析方法
                return await self._fallback_parse(request)
            
            # 准备解析参数
            parse_kwargs = {
                "strategy": self.config.strategy,
                "infer_table_structure": self.config.infer_table_structure,
                "languages": ["zh", "en"]  # 支持中英文
            }
            
            # 根据文件格式调整参数（基于Unstructured最佳实践）
            if request.file_format.lower() == 'docx':
                parse_kwargs.update({
                    "include_page_breaks": True,
                    "infer_table_structure": True,
                    "keep_embedded_fonts": False,
                    "include_metadata": True
                })
                self.logger.info(f"DOCX解析参数: {parse_kwargs}")
            elif request.file_format.lower() == 'pdf':
                parse_kwargs["extract_images_in_pdf"] = False
            
            # 解析文档
            if isinstance(request.template_content, bytes):
                # 保存临时文件
                temp_file = self._save_temp_file(request.template_content, request.file_format)
                try:
                    elements = partition(filename=temp_file, **parse_kwargs)
                finally:
                    # 清理临时文件
                    if os.path.exists(temp_file):
                        os.remove(temp_file)
            else:
                # 创建临时文件以避免"Exactly one of file, filename and url must be specified"错误
                import tempfile
                
                with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as temp_file:
                    temp_file.write(request.template_content)
                    temp_file_path = temp_file.name
                
                try:
                    elements = partition(filename=temp_file_path, **parse_kwargs)
                finally:
                    # 清理临时文件
                    if os.path.exists(temp_file_path):
                        os.unlink(temp_file_path)
            
            # 转换为字典格式
            element_dicts = []
            for element in elements:
                element_dict = element.to_dict()
                element_dict["element_id"] = str(uuid.uuid4())
                element_dicts.append(element_dict)
            
            self.logger.info(f"Unstructured解析完成，共识别{len(element_dicts)}个元素")
            return element_dicts
            
        except Exception as e:
            self.logger.error(f"Unstructured解析失败，使用备用方法: {e}")
            return await self._fallback_parse(request)
    
    async def _fallback_parse(self, request: TemplateParseRequest) -> List[Dict[str, Any]]:
        """备用解析方法"""
        content = request.template_content
        if isinstance(content, bytes):
            try:
                content = content.decode('utf-8')
            except UnicodeDecodeError:
                content = content.decode('gbk', errors='ignore')
        
        # 简单的行分割解析
        lines = content.split('\n')
        elements = []
        
        for i, line in enumerate(lines):
            if line.strip():
                elements.append({
                    "element_id": str(uuid.uuid4()),
                    "type": "NarrativeText",
                    "text": line.strip(),
                    "metadata": {"line_number": i + 1}
                })
        
        return elements
    
    async def _chunk_document_content(self, elements: List[Dict[str, Any]], request: TemplateParseRequest) -> List[Dict[str, Any]]:
        """语义分块处理"""
        try:
            if not UNSTRUCTURED_AVAILABLE or not self.config.chunk_by_title:
                return elements
            
            # 转换为unstructured元素对象
            unstructured_elements = dict_to_elements(elements)
            
            # 按标题分块
            chunks = chunk_by_title(
                unstructured_elements,
                max_characters=getattr(self.config, 'max_chunk_length', 2000) or 2000,
                combine_text_under_n_chars=getattr(self.config, 'min_chunk_length', 500) or 500
            )
            
            # 转换回字典格式
            chunk_dicts = []
            for chunk in chunks:
                chunk_dict = chunk.to_dict()
                chunk_dict["element_id"] = str(uuid.uuid4())
                chunk_dicts.append(chunk_dict)
            
            self.logger.info(f"语义分块完成，原始{len(elements)}个元素，分块后{len(chunk_dicts)}个块")
            return chunk_dicts
            
        except Exception as e:
            self.logger.error(f"语义分块失败，使用原始元素: {e}")
            return elements
    
    async def _extract_fields(self, chunks: List[Dict[str, Any]], request: TemplateParseRequest) -> List[TemplateField]:
        """字段识别和提取"""
        fields = []
        field_names = set()  # 避免重复字段
        
        try:
            for chunk in chunks:
                text = chunk.get("text", "")
                if not text:
                    continue
                
                # 应用字段提取规则
                for rule in self.field_rules:
                    if not rule.enabled:
                        continue
                    
                    matches = re.finditer(rule.pattern, text)
                    for match in matches:
                        field_name = match.group(1) if match.groups() else match.group(0)
                        if not field_name:
                            continue
                        
                        # 清理字段名
                        field_name = self._clean_field_name(field_name)
                        
                        if not field_name or field_name in field_names:
                            continue
                        
                        field_names.add(field_name)
                        
                        # 创建字段对象 - 修复枚举类型问题
                        field_type = rule.field_type
                        # 确保字段类型是枚举对象
                        if isinstance(field_type, str):
                            try:
                                field_type = FieldType(field_type)
                            except ValueError:
                                self.logger.warning(f"无效的字段类型 '{field_type}'，使用默认类型 STRING")
                                field_type = FieldType.STRING
                        
                        # 调试：记录字段类型
                        self.logger.debug(f"创建字段 {field_name}, 规则类型: {type(rule.field_type)}, 值: {rule.field_type}, 转换后: {field_type}")
                        
                        field = TemplateField(
                            field_id=f"field_{len(fields) + 1}",
                            field_name=field_name,
                            field_type=field_type,
                            display_name=field_name,
                            description=f"从文本中自动识别的字段: {field_name}",
                            position={
                                "chunk_id": chunk.get("element_id"),
                                "start": match.start(),
                                "end": match.end(),
                                "rule_id": rule.rule_id
                            },
                            confidence_score=0.8 if rule.priority <= 3 else 0.6
                        )
                        
                        # 调试：验证字段对象
                        self.logger.debug(f"字段对象创建完成 {field_name}, 字段类型: {type(field.field_type)}, 值: {field.field_type}")
                        
                        # 添加约束
                        if rule.rule_id in ["placeholder_brackets", "placeholder_double_brackets"]:
                            field.constraints.append(FieldConstraint(
                                constraint_type=ConstraintType.REQUIRED,
                                description="占位符字段通常为必填项"
                            ))
                        
                        fields.append(field)
            
            # AI增强字段识别
            if request.use_ai_enhancement and fields:
                enhanced_fields = await self._ai_enhance_fields(fields, chunks, request)
                # 合并AI增强结果
                fields = self._merge_field_enhancements(fields, enhanced_fields)
            
            self.logger.info(f"字段识别完成，共识别{len(fields)}个字段")
            return fields
            
        except Exception as e:
            self.logger.error(f"字段识别失败: {e}")
            return []
    
    async def _extract_tables(self, elements: List[Dict[str, Any]], request: TemplateParseRequest) -> List[TableInfo]:
        """表格提取"""
        tables = []
        
        try:
            for element in elements:
                if element.get("type") == "Table":
                    table_data = element.get("metadata", {}).get("text_as_html", "")
                    
                    # 简单的HTML表格解析
                    table_info = self._parse_html_table(table_data, element.get("element_id"))
                    if table_info:
                        tables.append(table_info)
            
            self.logger.info(f"表格提取完成，共识别{len(tables)}个表格")
            return tables
            
        except Exception as e:
            self.logger.error(f"表格提取失败: {e}")
            return []
    
    async def _analyze_document_structure(self, elements: List[Dict[str, Any]], request: TemplateParseRequest) -> List[DocumentElement]:
        """文档结构分析"""
        document_elements = []
        
        try:
            for i, element in enumerate(elements):
                element_type = self._map_element_type(element.get("type", "Unknown"))
                
                doc_element = DocumentElement(
                    element_id=element.get("element_id"),
                    element_type=element_type,
                    content=element.get("text", ""),
                    order=i,
                    position={
                        "index": i,
                        "type": element.get("type"),
                        "metadata": element.get("metadata", {})
                    },
                    metadata=element.get("metadata", {})
                )
                
                # 设置层次结构
                if element_type == DocumentElementType.HEADING:
                    level = element.get("metadata", {}).get("category_depth", 1)
                    doc_element.level = level
                
                document_elements.append(doc_element)
            
            self.logger.info(f"文档结构分析完成，共分析{len(document_elements)}个元素")
            return document_elements
            
        except Exception as e:
            self.logger.error(f"文档结构分析失败: {e}")
            return []
    
    async def _ai_enhance_analysis(self, chunks: List[Dict[str, Any]], fields: List[TemplateField], request: TemplateParseRequest) -> Dict[str, Any]:
        """AI增强分析"""
        try:
            # 优先使用LangChain代理系统
            if self.langchain_agent:
                template_content = "\n".join([chunk.get("text", "") for chunk in chunks])
                
                # 使用多代理协作分析
                agent_result = await self.langchain_agent.analyze_template_with_agents(
                    template_content, fields, []
                )
                
                if "error" not in agent_result:
                    self.logger.info("LangChain代理分析完成")
                    return agent_result
                else:
                    self.logger.warning(f"LangChain代理分析失败，使用备用方法: {agent_result.get('error')}")
            
            # 备用方法：使用简单链
            if not LANGCHAIN_AVAILABLE:
                return {"error": "LangChain不可用"}
            
            # 创建分析链
            analysis_chain = create_simple_chain(
                """分析以下GJB438C模板内容，提供结构化分析：
                
                模板内容片段：
                {template_content}
                
                已识别字段：
                {field_info}
                
                请提供：
                1. 模板类型和用途分析
                2. GJB438C合规性评估
                3. 字段完整性检查
                4. 优化建议
                
                返回JSON格式的分析结果。""",
                self.model_router.get_current_model()
            )
            
            # 准备输入数据
            template_text = "\n".join([chunk.get("text", "")[:500] for chunk in chunks[:5]])  # 限制长度
            field_info = "\n".join([f"- {field.field_name} ({field.field_type.value})" for field in fields[:10]])
            
            # 执行AI分析
            result = await analysis_chain.ainvoke({
                "template_content": template_text,
                "field_info": field_info
            })
            
            # 解析AI结果
            try:
                analysis_data = json.loads(result)
            except json.JSONDecodeError:
                analysis_data = {"raw_analysis": result}
            
            return analysis_data
            
        except Exception as e:
            self.logger.error(f"AI增强分析失败: {e}")
            return {"error": str(e)}
    
    async def _ai_enhance_fields(self, fields: List[TemplateField], chunks: List[Dict[str, Any]], request: TemplateParseRequest) -> List[Dict[str, Any]]:
        """AI增强字段识别"""
        try:
            # 优先使用LangChain代理系统
            if self.langchain_agent:
                context = "\n".join([chunk.get("text", "") for chunk in chunks])
                
                # 使用代理增强字段
                enhanced_fields = await self.langchain_agent.enhance_fields_with_agent(
                    fields, context
                )
                
                if enhanced_fields:
                    self.logger.info("LangChain代理字段增强完成")
                    # 转换为字典格式以保持兼容性
                    return [
                        {
                            "field_name": field.field_name,
                            "field_type": field.field_type.value,
                            "description": field.description,
                            "default_value": field.default_value,
                            "validations": [
                                {
                                    "rule_type": validation.rule_type.value,
                                    "rule_value": validation.rule_value,
                                    "rule_description": validation.rule_description
                                }
                                for validation in field.validations
                            ]
                        }
                        for field in enhanced_fields
                    ]
                else:
                    self.logger.warning("LangChain代理字段增强失败，使用备用方法")
            
            # 备用方法：使用简单链
            if not LANGCHAIN_AVAILABLE:
                return []
            
            # 创建字段分析链
            field_chain = create_simple_chain(
                """分析以下字段，提供增强信息：
                
                字段列表：
                {field_list}
                
                上下文内容：
                {context}
                
                为每个字段提供：
                1. 更准确的字段类型
                2. 验证规则建议
                3. 默认值建议
                4. 字段描述
                
                返回JSON格式的字段增强信息。""",
                self.model_router.get_current_model()
            )
            
            # 准备输入数据
            field_list = "\n".join([f"- {field.field_name} ({field.field_type.value})" for field in fields])
            context = "\n".join([chunk.get("text", "")[:300] for chunk in chunks[:3]])
            
            # 执行AI分析
            result = await field_chain.ainvoke({
                "field_list": field_list,
                "context": context
            })
            
            # 解析AI结果
            try:
                enhancements = json.loads(result)
                return enhancements.get("fields", [])
            except json.JSONDecodeError:
                return []
            
        except Exception as e:
            self.logger.error(f"AI字段增强失败: {e}")
            return []
    
    def _merge_field_enhancements(self, original_fields: List[TemplateField], enhancements: List[Dict[str, Any]]) -> List[TemplateField]:
        """合并字段增强信息"""
        enhanced_fields = []
        
        for field in original_fields:
            # 查找对应的增强信息
            enhancement = next((e for e in enhancements if e.get("field_name") == field.field_name), None)
            
            if enhancement:
                # 应用增强信息
                if "field_type" in enhancement:
                    try:
                        field.field_type = FieldType(enhancement["field_type"])
                    except ValueError:
                        pass
                
                if "description" in enhancement:
                    field.description = enhancement["description"]
                
                if "default_value" in enhancement:
                    field.default_value = enhancement["default_value"]
                
                if "validations" in enhancement:
                    for val in enhancement["validations"]:
                        try:
                            validation = FieldValidation(
                                rule_type=ValidationRule(val.get("rule_type", "none")),
                                rule_value=val.get("rule_value"),
                                rule_description=val.get("rule_description")
                            )
                            field.validations.append(validation)
                        except ValueError:
                            pass
                
                field.confidence_score = min(field.confidence_score + 0.2, 1.0)
                field.ai_suggestions.append("AI增强字段类型和验证规则")
            
            enhanced_fields.append(field)
        
        return enhanced_fields
    
    def _clean_field_name(self, field_name: str) -> str:
        """清理字段名"""
        if not field_name:
            return ""
        
        # 移除常见的占位符标记
        field_name = re.sub(r'^[XX]+$', '', field_name)
        
        # 移除特殊字符，但保留下划线
        field_name = re.sub(r'[^\w\u4e00-\u9fff_]', '', field_name)
        
        # 清理空白字符
        field_name = field_name.strip()
        
        return field_name
    
    def _map_element_type(self, unstructured_type: str) -> DocumentElementType:
        """映射Unstructured元素类型到文档元素类型"""
        type_mapping = {
            "Title": DocumentElementType.HEADING,
            "Header": DocumentElementType.HEADING,
            "NarrativeText": DocumentElementType.PARAGRAPH,
            "ListItem": DocumentElementType.LIST,
            "Table": DocumentElementType.TABLE,
            "Image": DocumentElementType.IMAGE,
            "Formula": DocumentElementType.CODE_BLOCK
        }
        
        # 处理大小写问题，保持原始类型名称
        if not unstructured_type:
            return DocumentElementType.PARAGRAPH
        
        return type_mapping.get(unstructured_type, DocumentElementType.PARAGRAPH)
    
    def _parse_html_table(self, html_table: str, table_id: str) -> Optional[TableInfo]:
        """解析HTML表格"""
        try:
            # 简单的HTML表格解析
            rows = re.findall(r'<tr[^>]*>(.*?)</tr>', html_table, re.DOTALL)
            
            if not rows:
                return None
            
            table_data = []
            headers = []
            
            for i, row_html in enumerate(rows):
                cells = re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', row_html, re.DOTALL)
                cells = [re.sub(r'<[^>]+>', '', cell).strip() for cell in cells]
                
                if i == 0 and all(re.match(r'<th', cell) for cell in re.findall(r'<t[dh]', row_html)):
                    headers = cells
                else:
                    table_data.append(cells)
            
            return TableInfo(
                table_id=table_id,
                rows=len(table_data),
                columns=len(headers) if headers else (len(table_data[0]) if table_data else 0),
                headers=headers,
                data=table_data
            )
            
        except Exception as e:
            self.logger.error(f"HTML表格解析失败: {e}")
            return None
    
    def _build_template_metadata(self, template_id: str, request: TemplateParseRequest, start_time: datetime) -> TemplateMetadata:
        """构建模板元数据"""
        return TemplateMetadata(
            template_id=template_id,
            template_name=request.options.get("template_name", f"模板_{template_id[:8]}"),
            template_version=request.options.get("template_version", "1.0.0"),
            template_type=request.options.get("template_type", "unknown"),
            gjb438c_standard=request.options.get("gjb438c_standard", "GJB438C-2022"),
            file_format=request.file_format,
            processing_status=ProcessingStatus.PROCESSING
        )
    
    def _build_processing_metrics(self, start_time: datetime, elements_count: int, fields_count: int, tables_count: int) -> ProcessingMetrics:
        """构建处理指标"""
        processing_time = (datetime.utcnow() - start_time).total_seconds()
        
        return ProcessingMetrics(
            processing_time=processing_time,
            elements_count=elements_count,
            fields_count=fields_count,
            tables_count=tables_count,
            confidence_score=0.8,  # 默认置信度
            completeness_score=min(1.0, fields_count / 10),  # 假设10个字段为完整
            accuracy_score=0.85  # 默认准确性
        )
    
    def _generate_template_id(self, content: Union[str, bytes]) -> str:
        """生成模板ID"""
        if isinstance(content, bytes):
            content_hash = hashlib.md5(content).hexdigest()
        else:
            content_hash = hashlib.md5(content.encode('utf-8')).hexdigest()
        
        return f"template_{content_hash[:16]}"
    
    def _save_temp_file(self, content: bytes, file_format: str) -> str:
        """保存临时文件"""
        temp_dir = Path(settings.UPLOAD_PATH) / "temp"
        temp_dir.mkdir(parents=True, exist_ok=True)
        
        file_extension = f".{file_format}"
        temp_file = temp_dir / f"temp_{uuid.uuid4()}{file_extension}"
        
        with open(temp_file, 'wb') as f:
            f.write(content)
        
        return str(temp_file)
    
    async def _get_cached_result(self, template_id: str, request: TemplateParseRequest) -> Optional[TemplateParseResponse]:
        """获取缓存结果"""
        try:
            cache_key = f"gjb438c_parse:{template_id}:{hash(str(request.options))}"
            
            if cache_key in self._cache:
                cached_data = self._cache[cache_key]
                
                # 检查缓存是否过期
                if datetime.utcnow().timestamp() - cached_data["timestamp"] < self.config.cache_ttl:
                    response = cached_data["response"]
                    response.cache_hit = True
                    return response
                else:
                    # 删除过期缓存
                    del self._cache[cache_key]
            
            return None
            
        except Exception as e:
            self.logger.error(f"获取缓存失败: {e}")
            return None
    
    async def _cache_result(self, template_id: str, request: TemplateParseRequest, response: TemplateParseResponse):
        """缓存结果"""
        try:
            cache_key = f"gjb438c_parse:{template_id}:{hash(str(request.options))}"
            
            self._cache[cache_key] = {
                "response": response,
                "timestamp": datetime.utcnow().timestamp()
            }
            
            # 限制缓存大小
            if len(self._cache) > 100:
                # 删除最旧的缓存项
                oldest_key = min(self._cache.keys(), key=lambda k: self._cache[k]["timestamp"])
                del self._cache[oldest_key]
                
        except Exception as e:
            self.logger.error(f"缓存结果失败: {e}")
    
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """实现BaseService的抽象方法"""
        # 转换输入数据为请求对象
        request = TemplateParseRequest(**input_data)
        
        # 解析模板
        response = await self.parse_template(request)
        
        # 返回标准响应格式
        return response.model_dump()
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        base_health = await super().health_check()
        
        # 添加GJB438C解析器特定的健康检查
        gjb438c_health = {
            "unstructured_available": UNSTRUCTURED_AVAILABLE,
            "langchain_available": LANGCHAIN_AVAILABLE,
            "field_rules_count": len(self.field_rules),
            "cache_size": len(self._cache),
            "config": self.config.model_dump()
        }
        
        # 添加LangChain代理状态
        if self.langchain_agent:
            agent_status = self.langchain_agent.get_agent_status()
            gjb438c_health["langchain_agent"] = agent_status
        else:
            gjb438c_health["langchain_agent"] = {"status": "not_initialized"}
        
        # 添加错误处理器状态
        error_handler_status = self.error_handler.get_health_status()
        gjb438c_health["error_handler"] = error_handler_status
        
        # 添加错误和性能统计
        error_stats = self.error_handler.get_error_statistics(hours=1)
        performance_stats = self.error_handler.get_performance_statistics(hours=1)
        gjb438c_health["recent_errors"] = error_stats
        gjb438c_health["recent_performance"] = performance_stats
        
        base_health.update(gjb438c_health)
        return base_health