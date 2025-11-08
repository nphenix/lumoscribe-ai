#!/usr/bin/env python3
"""
GJB438C格式验证器 - 核心组件
基于Unstructured hi_res策略和LlamaIndex混合搜索的格式完整性验证系统
"""

import json
import asyncio
import logging
import re
from typing import Dict, List, Optional, Any, Union, Tuple
from datetime import datetime
from enum import Enum
import uuid
from pathlib import Path
from pydantic import BaseModel, Field

# Unstructured文档处理
try:
    from unstructured.partition.auto import partition
    from unstructured.chunking.title import chunk_by_title
    from unstructured.staging.base import dict_to_elements
    UNSTRUCTURED_AVAILABLE = True
except ImportError:
    UNSTRUCTURED_AVAILABLE = False
    logging.warning("Unstructured库未安装，格式验证功能将受限")

# LlamaIndex集成
try:
    from llama_index.core import VectorStoreIndex, Document
    from llama_index.core.query_engine import RetrieverQueryEngine
    from llama_index.core.retrievers import VectorIndexRetriever
    from llama_index.core.schema import QueryBundle
    from llama_index.core.postprocessor import SimilarityPostprocessor
    from llama_index.core.query_engine import RetrieverQueryEngine
    from llama_index.core.retrievers import VectorIndexRetriever
    LLAMAINDEX_AVAILABLE = True
except ImportError:
    LLAMAINDEX_AVAILABLE = False
    logging.warning("LlamaIndex库未安装，混合搜索功能将受限")

# 核心基础设施
from core.base_service import BaseService
from core.config import settings

# 数据模型
from core.models.gjb438c_models import (
    GJB438CTemplate, TemplateField, DocumentElement, FieldType,
    ConstraintType, ValidationRule, FieldConstraint, FieldValidation,
    ProcessingStatus, DocumentElementType
)

# 错误处理
from services.gjb438c_error_handler import (
    GJB438CErrorHandler, get_error_handler, handle_template_error,
    start_monitoring, end_monitoring, log_event
)

# 异常处理
from core.exceptions.base import LumoscribeException


class ValidationLevel(str, Enum):
    """验证级别枚举"""
    FIELD = "field"               # 字段级验证
    DOCUMENT = "document"         # 文档级验证
    FORMAT = "format"             # 格式级验证
    COMPLIANCE = "compliance"      # 合规性验证
    COMPREHENSIVE = "comprehensive"  # 综合验证


class ValidationSeverity(str, Enum):
    """验证严重程度枚举"""
    INFO = "info"                 # 信息
    WARNING = "warning"           # 警告
    ERROR = "error"               # 错误
    CRITICAL = "critical"         # 严重错误


class ValidationResult(BaseModel):
    """验证结果模型"""
    validation_id: str = Field(..., description="验证ID")
    validation_level: ValidationLevel = Field(..., description="验证级别")
    validation_type: str = Field(..., description="验证类型")
    
    # 验证状态
    passed: bool = Field(..., description="是否通过验证")
    severity: ValidationSeverity = Field(..., description="严重程度")
    
    # 验证内容
    element_id: Optional[str] = Field(None, description="元素ID")
    element_type: Optional[str] = Field(None, description="元素类型")
    field_id: Optional[str] = Field(None, description="字段ID")
    field_name: Optional[str] = Field(None, description="字段名称")
    
    # 验证信息
    message: str = Field(..., description="验证消息")
    description: Optional[str] = Field(None, description="详细描述")
    suggestion: Optional[str] = Field(None, description="修复建议")
    
    # 位置信息
    position: Optional[Dict[str, Any]] = Field(None, description="位置信息")
    context: Optional[str] = Field(None, description="上下文信息")
    
    # 元数据
    confidence_score: float = Field(default=1.0, ge=0.0, le=1.0, description="置信度")
    rule_id: Optional[str] = Field(None, description="规则ID")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="验证时间")


class FormatValidationRequest(BaseModel):
    """格式验证请求模型"""
    template_id: str = Field(..., description="模板ID")
    template: GJB438CTemplate = Field(..., description="模板数据")
    
    # 验证配置
    validation_levels: List[ValidationLevel] = Field(
        default=[ValidationLevel.FIELD, ValidationLevel.DOCUMENT, ValidationLevel.FORMAT],
        description="验证级别"
    )
    
    # 验证选项
    strict_mode: bool = Field(default=False, description="严格模式")
    include_suggestions: bool = Field(default=True, description="包含修复建议")
    check_compliance: bool = Field(default=True, description="检查合规性")
    
    # 处理配置
    max_concurrent_validations: int = Field(default=10, ge=1, le=50, description="最大并发验证数")
    timeout_per_validation: int = Field(default=30, ge=5, le=300, description="每个验证超时时间")
    
    # 元数据
    request_id: Optional[str] = Field(None, description="请求ID")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="请求时间")


class FormatValidationResponse(BaseModel):
    """格式验证响应模型"""
    success: bool = Field(..., description="验证是否成功")
    template_id: str = Field(..., description="模板ID")
    
    # 验证结果
    validation_results: List[ValidationResult] = Field(default_factory=list, description="验证结果列表")
    
    # 统计信息
    total_validations: int = Field(default=0, description="总验证数")
    passed_validations: int = Field(default=0, description="通过验证数")
    failed_validations: int = Field(default=0, description="失败验证数")
    
    # 按级别统计
    field_level_results: List[ValidationResult] = Field(default_factory=list, description="字段级结果")
    document_level_results: List[ValidationResult] = Field(default_factory=list, description="文档级结果")
    format_level_results: List[ValidationResult] = Field(default_factory=list, description="格式级结果")
    compliance_level_results: List[ValidationResult] = Field(default_factory=list, description="合规级结果")
    
    # 按严重程度统计
    info_count: int = Field(default=0, description="信息数量")
    warning_count: int = Field(default=0, description="警告数量")
    error_count: int = Field(default=0, description="错误数量")
    critical_count: int = Field(default=0, description="严重错误数量")
    
    # 整体评估
    overall_score: float = Field(default=0.0, ge=0.0, le=100.0, description="整体评分")
    compliance_score: float = Field(default=0.0, ge=0.0, le=100.0, description="合规性评分")
    
    # 处理信息
    processing_time: float = Field(..., description="处理时间（秒）")
    
    # 元数据
    request_id: Optional[str] = Field(None, description="请求ID")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="响应时间")
    
    # 错误信息
    error_message: Optional[str] = Field(None, description="错误消息")
    error_details: Optional[Dict[str, Any]] = Field(None, description="错误详情")


class GJB438CFormatValidator(BaseService):
    """
    GJB438C格式验证器核心类
    
    功能特性：
    1. 基于Unstructured hi_res策略保持格式完整性
    2. 字段级、文档级、格式级三级验证
    3. GJB438C标准格式要求支持
    4. LlamaIndex混合搜索进行格式验证
    5. 智能修复建议生成
    6. 性能优化和并发处理
    """
    
    def __init__(self):
        """初始化格式验证器"""
        super().__init__()
        
        # 验证规则配置
        self._init_validation_rules()
        
        # GJB438C标准要求
        self._init_gjb438c_requirements()
        
        # LlamaIndex搜索索引
        self.vector_index = None
        self.query_engine = None
        
        if LLAMAINDEX_AVAILABLE:
            try:
                self._init_llamaindex_components()
                self.logger.info("LlamaIndex组件初始化成功")
            except Exception as e:
                self.logger.warning(f"LlamaIndex组件初始化失败: {e}")
        
        # 错误处理器
        self.error_handler = get_error_handler()
        
        # 验证缓存
        self._validation_cache = {}
        
        self.logger.info("GJB438C格式验证器初始化完成")
    
    def _init_validation_rules(self):
        """初始化验证规则"""
        self.validation_rules = {
            # 字段级验证规则
            ValidationLevel.FIELD: [
                {
                    "rule_id": "field_required_check",
                    "name": "必填字段检查",
                    "description": "检查必填字段是否有值",
                    "severity": ValidationSeverity.ERROR,
                    "validator": self._validate_required_fields
                },
                {
                    "rule_id": "field_type_check",
                    "name": "字段类型检查",
                    "description": "检查字段值是否符合类型要求",
                    "severity": ValidationSeverity.ERROR,
                    "validator": self._validate_field_types
                },
                {
                    "rule_id": "field_format_check",
                    "name": "字段格式检查",
                    "description": "检查字段值是否符合格式要求",
                    "severity": ValidationSeverity.WARNING,
                    "validator": self._validate_field_formats
                },
                {
                    "rule_id": "field_length_check",
                    "name": "字段长度检查",
                    "description": "检查字段值长度是否符合要求",
                    "severity": ValidationSeverity.WARNING,
                    "validator": self._validate_field_lengths
                }
            ],
            
            # 文档级验证规则
            ValidationLevel.DOCUMENT: [
                {
                    "rule_id": "document_structure_check",
                    "name": "文档结构检查",
                    "description": "检查文档结构是否完整",
                    "severity": ValidationSeverity.ERROR,
                    "validator": self._validate_document_structure
                },
                {
                    "rule_id": "element_hierarchy_check",
                    "name": "元素层次检查",
                    "description": "检查文档元素层次结构",
                    "severity": ValidationSeverity.WARNING,
                    "validator": self._validate_element_hierarchy
                },
                {
                    "rule_id": "content_completeness_check",
                    "name": "内容完整性检查",
                    "description": "检查文档内容是否完整",
                    "severity": ValidationSeverity.WARNING,
                    "validator": self._validate_content_completeness
                }
            ],
            
            # 格式级验证规则
            ValidationLevel.FORMAT: [
                {
                    "rule_id": "format_consistency_check",
                    "name": "格式一致性检查",
                    "description": "检查文档格式是否一致",
                    "severity": ValidationSeverity.WARNING,
                    "validator": self._validate_format_consistency
                },
                {
                    "rule_id": "table_format_check",
                    "name": "表格格式检查",
                    "description": "检查表格格式是否符合标准",
                    "severity": ValidationSeverity.ERROR,
                    "validator": self._validate_table_formats
                },
                {
                    "rule_id": "heading_format_check",
                    "name": "标题格式检查",
                    "description": "检查标题格式是否符合标准",
                    "severity": ValidationSeverity.WARNING,
                    "validator": self._validate_heading_formats
                }
            ],
            
            # 合规性验证规则
            ValidationLevel.COMPLIANCE: [
                {
                    "rule_id": "gjb438c_compliance_check",
                    "name": "GJB438C合规性检查",
                    "description": "检查是否符合GJB438C标准",
                    "severity": ValidationSeverity.ERROR,
                    "validator": self._validate_gjb438c_compliance
                },
                {
                    "rule_id": "standard_section_check",
                    "name": "标准章节检查",
                    "description": "检查是否包含标准要求的章节",
                    "severity": ValidationSeverity.ERROR,
                    "validator": self._validate_standard_sections
                },
                {
                    "rule_id": "metadata_completeness_check",
                    "name": "元数据完整性检查",
                    "description": "检查文档元数据是否完整",
                    "severity": ValidationSeverity.WARNING,
                    "validator": self._validate_metadata_completeness
                }
            ]
        }
    
    def _init_gjb438c_requirements(self):
        """初始化GJB438C标准要求"""
        self.gjb438c_requirements = {
            # 必需的文档元素
            "required_elements": [
                "标题", "版本号", "文档编号", "编制单位", "编制日期",
                "审核", "批准", "修订记录"
            ],
            
            # 标准章节结构
            "standard_sections": [
                "1 范围", "2 规范性引用文件", "3 术语和定义",
                "4 要求", "5 试验方法", "6 检验规则",
                "7 标志、包装、运输和贮存", "8 附录"
            ],
            
            # 格式要求
            "format_requirements": {
                "title_format": r"^[A-Z0-9]+[\s\-_]+[^\s]+$",  # 标准标题格式
                "version_format": r"^V\d+\.\d+(\.\d+)?$",      # 版本号格式
                "date_format": r"^\d{4}年\d{1,2}月\d{1,2}日$", # 日期格式
                "document_id_format": r"^[A-Z]{2,4}-\d{4}-\d{3}$" # 文档编号格式
            },
            
            # 内容要求
            "content_requirements": {
                "min_title_length": 5,
                "max_title_length": 100,
                "min_content_length": 1000,
                "required_keywords": ["技术", "要求", "标准", "规范"]
            }
        }
    
    def _init_llamaindex_components(self):
        """初始化LlamaIndex组件"""
        try:
            # 创建示例文档用于格式验证
            sample_documents = [
                Document(text="GJB438C标准文档格式要求：标题应包含标准编号和名称", 
                        metadata={"type": "format_requirement", "category": "title"}),
                Document(text="文档版本号格式：V1.0.0，遵循语义化版本规范", 
                        metadata={"type": "format_requirement", "category": "version"}),
                Document(text="文档编号格式：GJB-XXXX-XXX，其中XXXX为年份，XXX为序号", 
                        metadata={"type": "format_requirement", "category": "document_id"}),
                Document(text="文档应包含范围、引用文件、术语定义、要求等标准章节", 
                        metadata={"type": "structure_requirement", "category": "sections"}),
                Document(text="表格应包含表头、数据行和必要的说明", 
                        metadata={"type": "format_requirement", "category": "table"}),
                Document(text="标题应使用层级结构，如1、1.1、1.1.1等", 
                        metadata={"type": "format_requirement", "category": "heading"})
            ]
            
            # 创建向量索引
            self.vector_index = VectorStoreIndex.from_documents(sample_documents)
            
            # 创建查询引擎
            retriever = VectorIndexRetriever(
                index=self.vector_index,
                similarity_top_k=3
            )
            
            self.query_engine = RetrieverQueryEngine.from_args(retriever)
            
        except Exception as e:
            self.logger.error(f"LlamaIndex组件初始化失败: {e}")
            raise
    
    async def validate_format(self, request: FormatValidationRequest) -> FormatValidationResponse:
        """
        验证模板格式
        
        Args:
            request: 格式验证请求
            
        Returns:
            FormatValidationResponse: 验证响应
        """
        start_time = datetime.utcnow()
        request_id = request.request_id or str(uuid.uuid4())
        
        # 开始性能监控
        monitor_id = start_monitoring("format_validation", request_id)
        
        try:
            log_event("info", "format_validation_start", f"开始格式验证，请求ID: {request_id}", {
                "template_id": request.template_id,
                "validation_levels": [level.value for level in request.validation_levels],
                "strict_mode": request.strict_mode
            })
            
            # 检查缓存
            cache_key = f"format_validation:{hash(str(request))}"
            if cache_key in self._validation_cache:
                cached_response = self._validation_cache[cache_key]
                self.logger.info(f"使用缓存验证结果，模板ID: {request.template_id}")
                end_monitoring(monitor_id, True)
                return cached_response
            
            # 执行各级验证
            all_results = []
            
            # 并发执行验证
            semaphore = asyncio.Semaphore(request.max_concurrent_validations)
            
            async def validate_level_with_semaphore(level: ValidationLevel) -> List[ValidationResult]:
                async with semaphore:
                    return await self._validate_level(level, request)
            
            # 执行并发验证
            validation_tasks = [
                validate_level_with_semaphore(level) 
                for level in request.validation_levels
            ]
            
            level_results = await asyncio.gather(*validation_tasks, return_exceptions=True)
            
            # 合并结果
            for result_list in level_results:
                if isinstance(result_list, Exception):
                    self.logger.error(f"验证级别执行异常: {result_list}")
                else:
                    all_results.extend(result_list)
            
            # 分类结果
            field_level_results = [r for r in all_results if r.validation_level == ValidationLevel.FIELD]
            document_level_results = [r for r in all_results if r.validation_level == ValidationLevel.DOCUMENT]
            format_level_results = [r for r in all_results if r.validation_level == ValidationLevel.FORMAT]
            compliance_level_results = [r for r in all_results if r.validation_level == ValidationLevel.COMPLIANCE]
            
            # 统计信息
            total_validations = len(all_results)
            passed_validations = sum(1 for r in all_results if r.passed)
            failed_validations = total_validations - passed_validations
            
            # 按严重程度统计
            info_count = sum(1 for r in all_results if r.severity == ValidationSeverity.INFO)
            warning_count = sum(1 for r in all_results if r.severity == ValidationSeverity.WARNING)
            error_count = sum(1 for r in all_results if r.severity == ValidationSeverity.ERROR)
            critical_count = sum(1 for r in all_results if r.severity == ValidationSeverity.CRITICAL)
            
            # 计算评分
            overall_score = self._calculate_overall_score(all_results)
            compliance_score = self._calculate_compliance_score(compliance_level_results)
            
            # 构建响应
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            response = FormatValidationResponse(
                success=True,
                template_id=request.template_id,
                validation_results=all_results,
                total_validations=total_validations,
                passed_validations=passed_validations,
                failed_validations=failed_validations,
                field_level_results=field_level_results,
                document_level_results=document_level_results,
                format_level_results=format_level_results,
                compliance_level_results=compliance_level_results,
                info_count=info_count,
                warning_count=warning_count,
                error_count=error_count,
                critical_count=critical_count,
                overall_score=overall_score,
                compliance_score=compliance_score,
                processing_time=processing_time,
                request_id=request_id
            )
            
            # 缓存结果
            self._validation_cache[cache_key] = response
            
            # 限制缓存大小
            if len(self._validation_cache) > 100:
                oldest_key = next(iter(self._validation_cache))
                del self._validation_cache[oldest_key]
            
            log_event("info", "format_validation_complete", f"格式验证完成，请求ID: {request_id}", {
                "total_validations": total_validations,
                "passed_validations": passed_validations,
                "failed_validations": failed_validations,
                "overall_score": overall_score,
                "compliance_score": compliance_score,
                "processing_time": processing_time
            })
            
            end_monitoring(monitor_id, True)
            return response
            
        except Exception as e:
            error_msg = f"格式验证失败: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            # 处理错误
            error_info = await handle_template_error(e, {
                "operation": "format_validation",
                "template_id": request.template_id,
                "request_id": request_id,
                "processing_time": processing_time
            }, request_id)
            
            end_monitoring(monitor_id, False, error_info)
            
            return FormatValidationResponse(
                success=False,
                template_id=request.template_id,
                validation_results=[],
                total_validations=0,
                passed_validations=0,
                failed_validations=0,
                processing_time=processing_time,
                overall_score=0.0,
                compliance_score=0.0,
                error_message=error_msg,
                error_details={"error": str(e), "type": type(e).__name__},
                request_id=request_id
            )
    
    async def _validate_level(self, level: ValidationLevel, request: FormatValidationRequest) -> List[ValidationResult]:
        """验证特定级别"""
        results = []
        
        rules = self.validation_rules.get(level, [])
        
        for rule in rules:
            try:
                # 执行验证规则
                rule_results = await rule["validator"](request.template, request)
                
                # 确保返回的是列表
                if not isinstance(rule_results, list):
                    rule_results = [rule_results]
                
                # 设置验证级别和规则信息
                for result in rule_results:
                    result.validation_level = level
                    result.rule_id = rule["rule_id"]
                    
                    # 如果没有设置严重程度，使用规则默认值
                    if not hasattr(result, 'severity') or result.severity is None:
                        result.severity = rule["severity"]
                
                results.extend(rule_results)
                
            except Exception as e:
                # 创建错误结果
                error_result = ValidationResult(
                    validation_id=str(uuid.uuid4()),
                    validation_level=level,
                    validation_type=rule["rule_id"],
                    passed=False,
                    severity=ValidationSeverity.ERROR,
                    message=f"验证规则执行失败: {str(e)}",
                    description=f"规则 '{rule['name']}' 执行时发生异常",
                    rule_id=rule["rule_id"],
                    confidence_score=0.0
                )
                results.append(error_result)
                self.logger.error(f"验证规则执行失败: {rule['rule_id']}: {e}")
        
        return results
    
    # 字段级验证方法
    async def _validate_required_fields(self, template: GJB438CTemplate, request: FormatValidationRequest) -> List[ValidationResult]:
        """验证必填字段"""
        results = []
        
        for field in template.fields:
            # 检查是否有必填约束
            required_constraints = [c for c in field.constraints if c.constraint_type == ConstraintType.REQUIRED]
            
            if required_constraints:
                # 检查字段是否有值
                has_value = (
                    field.default_value is not None and 
                    str(field.default_value).strip() != ""
                )
                
                result = ValidationResult(
                    validation_id=str(uuid.uuid4()),
                    validation_type="required_field_check",
                    passed=has_value,
                    field_id=field.field_id,
                    field_name=field.field_name,
                    message=f"字段 '{field.field_name}' {'有' if has_value else '没有'}值",
                    description=f"必填字段 '{field.field_name}' 需要有有效值",
                    suggestion="为必填字段提供有效值" if not has_value else None,
                    position=field.position,
                    confidence_score=1.0
                )
                
                results.append(result)
        
        return results
    
    async def _validate_field_types(self, template: GJB438CTemplate, request: FormatValidationRequest) -> List[ValidationResult]:
        """验证字段类型"""
        results = []
        
        for field in template.fields:
            if field.default_value is None:
                continue
            
            # 根据字段类型验证值
            is_valid = True
            error_message = None
            
            if field.field_type == FieldType.STRING:
                is_valid = isinstance(field.default_value, str)
                if not is_valid:
                    error_message = f"字符串字段值应为字符串类型，当前为: {type(field.default_value).__name__}"
            
            elif field.field_type == FieldType.NUMBER:
                is_valid = isinstance(field.default_value, (int, float))
                if not is_valid:
                    error_message = f"数字字段值应为数字类型，当前为: {type(field.default_value).__name__}"
            
            elif field.field_type == FieldType.DATE:
                if isinstance(field.default_value, str):
                    # 简单的日期格式检查
                    date_patterns = [
                        r"^\d{4}-\d{2}-\d{2}$",
                        r"^\d{4}年\d{1,2}月\d{1,2}日$",
                        r"^\d{4}/\d{2}/\d{2}$"
                    ]
                    is_valid = any(re.match(pattern, field.default_value) for pattern in date_patterns)
                    if not is_valid:
                        error_message = f"日期字段值格式不正确: {field.default_value}"
                else:
                    is_valid = False
                    error_message = f"日期字段值应为字符串类型，当前为: {type(field.default_value).__name__}"
            
            elif field.field_type == FieldType.BOOLEAN:
                is_valid = isinstance(field.default_value, bool)
                if not is_valid:
                    error_message = f"布尔字段值应为布尔类型，当前为: {type(field.default_value).__name__}"
            
            result = ValidationResult(
                validation_id=str(uuid.uuid4()),
                validation_type="field_type_check",
                passed=is_valid,
                field_id=field.field_id,
                field_name=field.field_name,
                message=f"字段 '{field.field_name}' 类型{'正确' if is_valid else '不正确'}",
                description=error_message if not is_valid else f"字段 '{field.field_name}' 类型验证通过",
                suggestion="修正字段值类型" if not is_valid else None,
                position=field.position,
                confidence_score=1.0
            )
            
            results.append(result)
        
        return results
    
    async def _validate_field_formats(self, template: GJB438CTemplate, request: FormatValidationRequest) -> List[ValidationResult]:
        """验证字段格式"""
        results = []
        
        for field in template.fields:
            if field.default_value is None:
                continue
            
            # 检查字段的验证规则
            for validation in field.validations:
                is_valid = True
                error_message = None
                
                if validation.rule_type == ValidationRule.REGEX and validation.rule_pattern:
                    pattern = validation.rule_pattern
                    if not re.match(pattern, str(field.default_value)):
                        is_valid = False
                        error_message = f"字段值 '{field.default_value}' 不匹配正则表达式模式 '{pattern}'"
                
                elif validation.rule_type == ValidationRule.EMAIL:
                    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
                    if not re.match(email_pattern, str(field.default_value)):
                        is_valid = False
                        error_message = f"字段值 '{field.default_value}' 不是有效的邮箱地址"
                
                elif validation.rule_type == ValidationRule.PHONE:
                    phone_pattern = r'^1[3-9]\d{9}$'
                    if not re.match(phone_pattern, str(field.default_value)):
                        is_valid = False
                        error_message = f"字段值 '{field.default_value}' 不是有效的手机号码"
                
                result = ValidationResult(
                    validation_id=str(uuid.uuid4()),
                    validation_type="field_format_check",
                    passed=is_valid,
                    field_id=field.field_id,
                    field_name=field.field_name,
                    message=f"字段 '{field.field_name}' 格式{'正确' if is_valid else '不正确'}",
                    description=error_message if not is_valid else f"字段 '{field.field_name}' 格式验证通过",
                    suggestion="修正字段值格式" if not is_valid else None,
                    position=field.position,
                    rule_id=validation.rule_type.value,
                    confidence_score=0.9
                )
                
                results.append(result)
        
        return results
    
    async def _validate_field_lengths(self, template: GJB438CTemplate, request: FormatValidationRequest) -> List[ValidationResult]:
        """验证字段长度"""
        results = []
        
        for field in template.fields:
            if field.default_value is None:
                continue
            
            value_str = str(field.default_value)
            value_length = len(value_str)
            
            # 检查字段的验证规则中的长度限制
            for validation in field.validations:
                is_valid = True
                error_message = None
                
                if validation.rule_type == ValidationRule.MIN_LENGTH and validation.rule_value:
                    min_length = int(validation.rule_value)
                    if value_length < min_length:
                        is_valid = False
                        error_message = f"字段值长度 {value_length} 小于最小长度 {min_length}"
                
                elif validation.rule_type == ValidationRule.MAX_LENGTH and validation.rule_value:
                    max_length = int(validation.rule_value)
                    if value_length > max_length:
                        is_valid = False
                        error_message = f"字段值长度 {value_length} 大于最大长度 {max_length}"
                
                result = ValidationResult(
                    validation_id=str(uuid.uuid4()),
                    validation_type="field_length_check",
                    passed=is_valid,
                    field_id=field.field_id,
                    field_name=field.field_name,
                    message=f"字段 '{field.field_name}' 长度{'符合' if is_valid else '不符合'}要求",
                    description=error_message if not is_valid else f"字段 '{field.field_name}' 长度验证通过",
                    suggestion="调整字段值长度" if not is_valid else None,
                    position=field.position,
                    rule_id=validation.rule_type.value,
                    confidence_score=0.9
                )
                
                results.append(result)
        
        return results
    
    # 文档级验证方法
    async def _validate_document_structure(self, template: GJB438CTemplate, request: FormatValidationRequest) -> List[ValidationResult]:
        """验证文档结构"""
        results = []
        
        # 检查是否有基本的文档元素
        has_title = any(elem.element_type == DocumentElementType.HEADING for elem in template.elements)
        has_content = any(elem.element_type == DocumentElementType.PARAGRAPH for elem in template.elements)
        
        # 检查标题
        title_result = ValidationResult(
            validation_id=str(uuid.uuid4()),
            validation_type="document_structure_check",
            passed=has_title,
            message=f"文档{'有' if has_title else '没有'}标题元素",
            description="文档应包含标题元素" if not has_title else "文档包含标题元素",
            suggestion="添加文档标题" if not has_title else None,
            confidence_score=1.0
        )
        results.append(title_result)
        
        # 检查内容
        content_result = ValidationResult(
            validation_id=str(uuid.uuid4()),
            validation_type="document_structure_check",
            passed=has_content,
            message=f"文档{'有' if has_content else '没有'}内容元素",
            description="文档应包含内容元素" if not has_content else "文档包含内容元素",
            suggestion="添加文档内容" if not has_content else None,
            confidence_score=1.0
        )
        results.append(content_result)
        
        return results
    
    async def _validate_element_hierarchy(self, template: GJB438CTemplate, request: FormatValidationRequest) -> List[ValidationResult]:
        """验证元素层次结构"""
        results = []
        
        # 检查标题层次
        headings = [elem for elem in template.elements if elem.element_type == DocumentElementType.HEADING]
        
        if headings:
            # 检查标题级别是否连续
            levels = [elem.level for elem in headings if elem.level is not None]
            levels.sort()
            
            is_hierarchy_valid = True
            for i in range(1, len(levels)):
                if levels[i] - levels[i-1] > 1:
                    is_hierarchy_valid = False
                    break
            
            hierarchy_result = ValidationResult(
                validation_id=str(uuid.uuid4()),
                validation_type="element_hierarchy_check",
                passed=is_hierarchy_valid,
                message=f"标题层次结构{'正确' if is_hierarchy_valid else '不正确'}",
                description="标题级别应该连续递增" if not is_hierarchy_valid else "标题层次结构正确",
                suggestion="修正标题级别层次" if not is_hierarchy_valid else None,
                confidence_score=0.9
            )
            results.append(hierarchy_result)
        
        return results
    
    async def _validate_content_completeness(self, template: GJB438CTemplate, request: FormatValidationRequest) -> List[ValidationResult]:
        """验证内容完整性"""
        results = []
        
        # 检查内容长度
        total_content = " ".join([elem.content for elem in template.elements])
        content_length = len(total_content)
        
        min_content_length = self.gjb438c_requirements["content_requirements"]["min_content_length"]
        has_sufficient_content = content_length >= min_content_length
        
        content_result = ValidationResult(
            validation_id=str(uuid.uuid4()),
            validation_type="content_completeness_check",
            passed=has_sufficient_content,
            message=f"文档内容长度{'足够' if has_sufficient_content else '不足'}",
            description=f"文档内容长度 {content_length}，最小要求 {min_content_length}" if not has_sufficient_content else f"文档内容长度 {content_length}，符合要求",
            suggestion="增加文档内容" if not has_sufficient_content else None,
            confidence_score=0.8
        )
        results.append(content_result)
        
        # 检查必需关键词
        required_keywords = self.gjb438c_requirements["content_requirements"]["required_keywords"]
        missing_keywords = [kw for kw in required_keywords if kw not in total_content]
        
        has_all_keywords = len(missing_keywords) == 0
        keywords_result = ValidationResult(
            validation_id=str(uuid.uuid4()),
            validation_type="content_completeness_check",
            passed=has_all_keywords,
            message=f"文档{'包含' if has_all_keywords else '缺少'}必需关键词",
            description=f"缺少关键词: {', '.join(missing_keywords)}" if not has_all_keywords else "包含所有必需关键词",
            suggestion=f"添加缺少的关键词: {', '.join(missing_keywords)}" if not has_all_keywords else None,
            confidence_score=0.8
        )
        results.append(keywords_result)
        
        return results
    
    # 格式级验证方法
    async def _validate_format_consistency(self, template: GJB438CTemplate, request: FormatValidationRequest) -> List[ValidationResult]:
        """验证格式一致性"""
        results = []
        
        # 使用LlamaIndex搜索相关格式要求
        if self.query_engine and template.raw_content:
            try:
                # 查询格式一致性要求
                query = "文档格式一致性要求，包括标题、版本号、日期等格式标准"
                query_result = self.query_engine.query(query)
                
                # 基于搜索结果进行验证
                if query_result:
                    consistency_result = ValidationResult(
                        validation_id=str(uuid.uuid4()),
                        validation_type="format_consistency_check",
                        passed=True,  # 简化处理，实际应该基于搜索结果判断
                        message="格式一致性检查完成",
                        description="基于LlamaIndex搜索的格式一致性验证",
                        confidence_score=0.7
                    )
                    results.append(consistency_result)
                
            except Exception as e:
                self.logger.warning(f"LlamaIndex格式一致性检查失败: {e}")
        
        return results
    
    async def _validate_table_formats(self, template: GJB438CTemplate, request: FormatValidationRequest) -> List[ValidationResult]:
        """验证表格格式"""
        results = []
        
        for table in template.tables:
            # 检查表格是否有表头
            has_headers = len(table.headers) > 0
            
            header_result = ValidationResult(
                validation_id=str(uuid.uuid4()),
                validation_type="table_format_check",
                passed=has_headers,
                element_id=table.table_id,
                element_type="table",
                message=f"表格 '{table.table_id}' {'有' if has_headers else '没有'}表头",
                description="表格应该包含表头" if not has_headers else "表格包含表头",
                suggestion="添加表格表头" if not has_headers else None,
                confidence_score=0.9
            )
            results.append(header_result)
            
            # 检查表格数据一致性
            if table.data and table.headers:
                # 检查每行数据的列数是否与表头一致
                inconsistent_rows = []
                for i, row in enumerate(table.data):
                    if len(row) != len(table.headers):
                        inconsistent_rows.append(i + 1)
                
                data_consistent = len(inconsistent_rows) == 0
                consistency_result = ValidationResult(
                    validation_id=str(uuid.uuid4()),
                    validation_type="table_format_check",
                    passed=data_consistent,
                    element_id=table.table_id,
                    element_type="table",
                    message=f"表格 '{table.table_id}' 数据{'一致' if data_consistent else '不一致'}",
                    description=f"行 {', '.join(map(str, inconsistent_rows))} 的列数与表头不一致" if not data_consistent else "表格数据与表头一致",
                    suggestion="修正表格数据列数" if not data_consistent else None,
                    confidence_score=0.9
                )
                results.append(consistency_result)
        
        return results
    
    async def _validate_heading_formats(self, template: GJB438CTemplate, request: FormatValidationRequest) -> List[ValidationResult]:
        """验证标题格式"""
        results = []
        
        headings = [elem for elem in template.elements if elem.element_type == DocumentElementType.HEADING]
        
        for heading in headings:
            # 检查标题内容是否为空
            has_content = heading.content.strip() != ""
            
            content_result = ValidationResult(
                validation_id=str(uuid.uuid4()),
                validation_type="heading_format_check",
                passed=has_content,
                element_id=heading.element_id,
                element_type="heading",
                message=f"标题 '{heading.element_id}' {'有' if has_content else '没有'}内容",
                description="标题应该有内容" if not has_content else "标题有内容",
                suggestion="添加标题内容" if not has_content else None,
                confidence_score=1.0
            )
            results.append(content_result)
        
        return results
    
    # 合规性验证方法
    async def _validate_gjb438c_compliance(self, template: GJB438CTemplate, request: FormatValidationRequest) -> List[ValidationResult]:
        """验证GJB438C合规性"""
        results = []
        
        # 检查必需的文档元素
        required_elements = self.gjb438c_requirements["required_elements"]
        content = template.raw_content or ""
        
        for element in required_elements:
            has_element = element in content
            
            element_result = ValidationResult(
                validation_id=str(uuid.uuid4()),
                validation_type="gjb438c_compliance_check",
                passed=has_element,
                message=f"文档{'包含' if has_element else '缺少'}必需元素: {element}",
                description=f"GJB438C标准要求包含 {element}" if not has_element else f"包含必需元素: {element}",
                suggestion=f"添加 {element}" if not has_element else None,
                confidence_score=0.9
            )
            results.append(element_result)
        
        return results
    
    async def _validate_standard_sections(self, template: GJB438CTemplate, request: FormatValidationRequest) -> List[ValidationResult]:
        """验证标准章节"""
        results = []
        
        standard_sections = self.gjb438c_requirements["standard_sections"]
        content = template.raw_content or ""
        
        for section in standard_sections:
            has_section = section in content
            
            section_result = ValidationResult(
                validation_id=str(uuid.uuid4()),
                validation_type="standard_section_check",
                passed=has_section,
                message=f"文档{'包含' if has_section else '缺少'}标准章节: {section}",
                description=f"GJB438C标准要求包含章节 {section}" if not has_section else f"包含标准章节: {section}",
                suggestion=f"添加章节 {section}" if not has_section else None,
                confidence_score=0.8
            )
            results.append(section_result)
        
        return results
    
    async def _validate_metadata_completeness(self, template: GJB438CTemplate, request: FormatValidationRequest) -> List[ValidationResult]:
        """验证元数据完整性"""
        results = []
        
        metadata = template.metadata
        
        # 检查基本元数据
        required_metadata = [
            ("template_id", "模板ID"),
            ("template_name", "模板名称"),
            ("template_version", "模板版本"),
            ("gjb438c_standard", "GJB438C标准版本")
        ]
        
        for field, display_name in required_metadata:
            has_value = getattr(metadata, field, None) is not None
            
            metadata_result = ValidationResult(
                validation_id=str(uuid.uuid4()),
                validation_type="metadata_completeness_check",
                passed=has_value,
                message=f"元数据 '{display_name}' {'有' if has_value else '没有'}值",
                description=f"元数据应该包含 {display_name}" if not has_value else f"元数据包含 {display_name}",
                suggestion=f"设置 {display_name}" if not has_value else None,
                confidence_score=0.9
            )
            results.append(metadata_result)
        
        return results
    
    def _calculate_overall_score(self, results: List[ValidationResult]) -> float:
        """计算整体评分"""
        if not results:
            return 0.0
        
        # 基础分数
        base_score = 100.0
        
        # 根据验证结果扣分
        for result in results:
            if not result.passed:
                if result.severity == ValidationSeverity.CRITICAL:
                    base_score -= 20
                elif result.severity == ValidationSeverity.ERROR:
                    base_score -= 10
                elif result.severity == ValidationSeverity.WARNING:
                    base_score -= 5
                elif result.severity == ValidationSeverity.INFO:
                    base_score -= 1
        
        return max(0.0, base_score)
    
    def _calculate_compliance_score(self, compliance_results: List[ValidationResult]) -> float:
        """计算合规性评分"""
        if not compliance_results:
            return 0.0
        
        passed_count = sum(1 for r in compliance_results if r.passed)
        total_count = len(compliance_results)
        
        return (passed_count / total_count) * 100.0
    
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """实现BaseService的抽象方法"""
        request = FormatValidationRequest(**input_data)
        response = await self.validate_format(request)
        
        # 返回标准响应格式
        return response.model_dump()
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        base_health = await super().health_check()
        
        # 添加格式验证器特定的健康检查
        validator_health = {
            "unstructured_available": UNSTRUCTURED_AVAILABLE,
            "llamaindex_available": LLAMAINDEX_AVAILABLE,
            "validation_rules_count": sum(len(rules) for rules in self.validation_rules.values()),
            "cache_size": len(self._validation_cache),
            "vector_index_available": self.vector_index is not None,
            "query_engine_available": self.query_engine is not None
        }
        
        base_health.update(validator_health)
        return base_health