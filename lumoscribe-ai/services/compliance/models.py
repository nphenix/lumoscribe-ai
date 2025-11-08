#!/usr/bin/env python3
"""
GJB438C合规检查模块数据模型
定义合规检查系统的核心数据结构
"""

from typing import List, Dict, Optional, Any, Union, Literal, Tuple
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, field_validator, HttpUrl
import uuid
import re

# 导入现有模型
from core.models.gjb438c_models import (
    TemplateField, DocumentElement, TableInfo, GJB438CTemplate,
    FieldType, ValidationRule, ConstraintType
)


class ComplianceLevel(str, Enum):
    """合规级别枚举"""
    CRITICAL = "critical"    # 严重违规
    MAJOR = "major"         # 重要违规
    MINOR = "minor"         # 轻微违规
    INFO = "info"           # 信息提示
    COMPLIANT = "compliant" # 完全合规


class ComplianceCategory(str, Enum):
    """合规类别枚举"""
    DOCUMENT_STRUCTURE = "document_structure"      # 文档结构
    FIELD_VALIDATION = "field_validation"         # 字段验证
    CONTENT_FORMAT = "content_format"             # 内容格式
    STANDARD_REQUIREMENTS = "standard_requirements" # 标准要求
    TECHNICAL_SPECIFICATIONS = "technical_specifications" # 技术规格
    APPROVAL_WORKFLOW = "approval_workflow"       # 审批流程
    VERSION_CONTROL = "version_control"           # 版本控制
    REFERENCE_STANDARDS = "reference_standards"   # 引用标准
    STANDARD_COMPLIANCE = "standard_compliance"   # 标准合规


class ViolationType(str, Enum):
    """违规类型枚举"""
    MISSING_REQUIRED_FIELD = "missing_required_field"        # 缺少必填字段
    INVALID_FIELD_FORMAT = "invalid_field_format"            # 字段格式无效
    INCORRECT_FIELD_VALUE = "incorrect_field_value"          # 字段值不正确
    MISSING_DOCUMENT_SECTION = "missing_document_section"    # 缺少文档章节
    INVALID_DOCUMENT_STRUCTURE = "invalid_document_structure" # 文档结构无效
    STANDARD_VIOLATION = "standard_violation"                # 标准违规
    FORMAT_VIOLATION = "format_violation"                    # 格式违规
    REFERENCE_VIOLATION = "reference_violation"              # 引用违规


class FixStrategy(str, Enum):
    """修复策略枚举"""
    AUTO_FIX = "auto_fix"              # 自动修复
    SUGGEST_FIX = "suggest_fix"        # 建议修复
    MANUAL_REVIEW = "manual_review"    # 人工审核
    TEMPLATE_UPDATE = "template_update" # 模板更新
    STANDARD_UPDATE = "standard_update" # 标准更新


class KnowledgeNodeType(str, Enum):
    """知识图谱节点类型枚举"""
    STANDARD = "standard"           # 标准
    REQUIREMENT = "requirement"     # 要求
    FIELD = "field"                # 字段
    DOCUMENT = "document"          # 文档
    SECTION = "section"            # 章节
    VALIDATION_RULE = "validation_rule" # 验证规则
    COMPLIANCE_CHECK = "compliance_check" # 合规检查
    REFERENCE = "reference"        # 引用


class KnowledgeRelationType(str, Enum):
    """知识图谱关系类型枚举"""
    REQUIRES = "requires"          # 要求
    VALIDATES = "validates"        # 验证
    REFERENCES = "references"      # 引用
    DEPENDS_ON = "depends_on"      # 依赖
    CONTRADICTS = "contradicts"    # 矛盾
    IMPLEMENTS = "implements"      # 实现
    EXCLUDES = "excludes"          # 排除


class ComplianceViolation(BaseModel):
    """合规违规模型"""
    violation_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="违规唯一标识符")
    category: ComplianceCategory = Field(..., description="违规类别")
    level: ComplianceLevel = Field(..., description="违规级别")
    violation_type: ViolationType = Field(..., description="违规类型")
    
    # 违规描述
    title: str = Field(..., description="违规标题")
    description: str = Field(..., description="违规描述")
    details: Optional[Dict[str, Any]] = Field(None, description="违规详情")
    
    # 位置信息
    element_id: Optional[str] = Field(None, description="相关元素ID")
    field_id: Optional[str] = Field(None, description="相关字段ID")
    section_name: Optional[str] = Field(None, description="相关章节名称")
    line_number: Optional[int] = Field(None, description="行号")
    position: Optional[Dict[str, Any]] = Field(None, description="位置信息")
    
    # 标准引用
    standard_reference: Optional[str] = Field(None, description="标准引用")
    requirement_id: Optional[str] = Field(None, description="要求ID")
    rule_id: Optional[str] = Field(None, description="规则ID")
    
    # 修复建议
    suggested_fix: Optional[str] = Field(None, description="建议修复方案")
    fix_strategy: FixStrategy = Field(default=FixStrategy.SUGGEST_FIX, description="修复策略")
    auto_fixable: bool = Field(default=False, description="是否可自动修复")
    
    # 元数据
    confidence_score: float = Field(default=1.0, ge=0.0, le=1.0, description="置信度")
    severity_score: float = Field(default=1.0, ge=0.0, le=10.0, description="严重程度评分")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")
    
    model_config = {"use_enum_values": True}


class ComplianceScore(BaseModel):
    """合规评分模型"""
    overall_score: float = Field(..., ge=0.0, le=100.0, description="总体合规评分")
    
    # 分类评分
    category_scores: Dict[ComplianceCategory, float] = Field(default_factory=dict, description="分类合规评分")
    
    # 违规统计
    total_violations: int = Field(default=0, ge=0, description="总违规数")
    critical_violations: int = Field(default=0, ge=0, description="严重违规数")
    major_violations: int = Field(default=0, ge=0, description="重要违规数")
    minor_violations: int = Field(default=0, ge=0, description="轻微违规数")
    
    # 合规级别
    compliance_level: ComplianceLevel = Field(..., description="合规级别")
    
    # 趋势分析
    previous_score: Optional[float] = Field(None, ge=0.0, le=100.0, description="上次评分")
    score_change: Optional[float] = Field(None, description="评分变化")
    
    # 评估信息
    evaluated_at: datetime = Field(default_factory=datetime.utcnow, description="评估时间")
    evaluator: Optional[str] = Field(None, description="评估者")
    
    model_config = {"use_enum_values": True}


class ComplianceRule(BaseModel):
    """合规规则模型"""
    rule_id: str = Field(..., description="规则唯一标识符")
    rule_name: str = Field(..., description="规则名称")
    rule_category: ComplianceCategory = Field(..., description="规则类别")
    compliance_level: ComplianceLevel = Field(..., description="合规级别")
    
    # 规则描述
    title: str = Field(..., description="规则标题")
    description: str = Field(..., description="规则描述")
    rationale: Optional[str] = Field(None, description="规则理由")
    
    # 规则条件
    conditions: Dict[str, Any] = Field(..., description="规则条件")
    validation_logic: Optional[str] = Field(None, description="验证逻辑")
    
    # 标准引用
    standard_reference: Optional[str] = Field(None, description="标准引用")
    requirement_ids: List[str] = Field(default_factory=list, description="要求ID列表")
    
    # 规则配置
    enabled: bool = Field(default=True, description="是否启用")
    priority: int = Field(default=5, ge=1, le=10, description="优先级")
    auto_fixable: bool = Field(default=False, description="是否可自动修复")
    
    # 版本信息
    version: str = Field(default="1.0.0", description="规则版本")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="更新时间")
    
    model_config = {"use_enum_values": True}


class KnowledgeNode(BaseModel):
    """知识图谱节点模型"""
    node_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="节点唯一标识符")
    node_type: KnowledgeNodeType = Field(..., description="节点类型")
    name: str = Field(..., description="节点名称")
    description: Optional[str] = Field(None, description="节点描述")
    
    # 节点内容
    content: Optional[str] = Field(None, description="节点内容")
    properties: Dict[str, Any] = Field(default_factory=dict, description="节点属性")
    
    # 关联信息
    related_template_ids: List[str] = Field(default_factory=list, description="关联模板ID列表")
    related_field_ids: List[str] = Field(default_factory=list, description="关联字段ID列表")
    
    # 元数据
    confidence_score: float = Field(default=1.0, ge=0.0, le=1.0, description="置信度")
    source: Optional[str] = Field(None, description="数据源")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="更新时间")
    
    model_config = {"use_enum_values": True}


class KnowledgeRelation(BaseModel):
    """知识图谱关系模型"""
    relation_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="关系唯一标识符")
    relation_type: KnowledgeRelationType = Field(..., description="关系类型")
    
    # 关系节点
    source_node_id: str = Field(..., description="源节点ID")
    target_node_id: str = Field(..., description="目标节点ID")
    
    # 关系属性
    properties: Dict[str, Any] = Field(default_factory=dict, description="关系属性")
    weight: float = Field(default=1.0, ge=0.0, le=10.0, description="关系权重")
    confidence_score: float = Field(default=1.0, ge=0.0, le=1.0, description="置信度")
    
    # 元数据
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="更新时间")
    
    model_config = {"use_enum_values": True}


class FixSuggestion(BaseModel):
    """修复建议模型"""
    suggestion_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="建议唯一标识符")
    violation_id: str = Field(..., description="相关违规ID")
    
    # 建议内容
    title: str = Field(..., description="建议标题")
    description: str = Field(..., description="建议描述")
    detailed_steps: List[str] = Field(default_factory=list, description="详细步骤")
    
    # 修复策略
    strategy: FixStrategy = Field(..., description="修复策略")
    auto_fixable: bool = Field(default=False, description="是否可自动修复")
    
    # 修复内容
    fix_content: Optional[str] = Field(None, description="修复内容")
    fix_parameters: Dict[str, Any] = Field(default_factory=dict, description="修复参数")
    
    # 预期效果
    expected_outcome: Optional[str] = Field(None, description="预期效果")
    impact_assessment: Optional[str] = Field(None, description="影响评估")
    
    # 优先级和置信度
    priority: int = Field(default=5, ge=1, le=10, description="优先级")
    confidence_score: float = Field(default=0.8, ge=0.0, le=1.0, description="置信度")
    
    # 元数据
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")
    
    model_config = {"use_enum_values": True}


class ComplianceAnalysisResult(BaseModel):
    """合规分析结果模型"""
    analysis_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="分析唯一标识符")
    template_id: str = Field(..., description="模板ID")
    template_name: Optional[str] = Field(None, description="模板名称")
    
    # 分析结果
    violations: List[ComplianceViolation] = Field(default_factory=list, description="违规列表")
    compliance_score: ComplianceScore = Field(..., description="合规评分")
    
    # 分析统计
    total_checks: int = Field(default=0, ge=0, description="总检查数")
    passed_checks: int = Field(default=0, ge=0, description="通过检查数")
    failed_checks: int = Field(default=0, ge=0, description="失败检查数")
    
    # 分析信息
    analysis_time: float = Field(..., description="分析时间（秒）")
    analyzer_version: str = Field(default="3.0.0", description="分析器版本")
    analyzed_at: datetime = Field(default_factory=datetime.utcnow, description="分析时间")
    
    # 向后兼容字段
    analysis_summary: Optional[str] = Field(None, description="分析摘要（向后兼容）")
    recommendations: Optional[List[str]] = Field(default_factory=list, description="建议列表（向后兼容）")
    auto_fixable_violations: int = Field(default=0, ge=0, description="可自动修复的违规数（向后兼容）")
    
    model_config = {"use_enum_values": True}


# 请求和响应模型

class ComplianceCheckRequest(BaseModel):
    """合规检查请求模型"""
    template: GJB438CTemplate = Field(..., description="待检查模板")
    
    # 检查配置
    check_categories: List[ComplianceCategory] = Field(default_factory=list, description="检查类别")
    compliance_level_threshold: ComplianceLevel = Field(default=ComplianceLevel.MINOR, description="合规级别阈值")
    enable_ai_analysis: bool = Field(default=True, description="是否启用AI分析")
    enable_knowledge_graph: bool = Field(default=True, description="是否启用知识图谱")
    
    # 高级选项
    custom_rules: Optional[List[ComplianceRule]] = Field(None, description="自定义规则")
    ignore_rules: Optional[List[str]] = Field(None, description="忽略的规则ID")
    priority_fields: Optional[List[str]] = Field(None, description="优先检查字段")
    
    # 输出配置
    include_suggestions: bool = Field(default=True, description="是否包含修复建议")
    include_detailed_analysis: bool = Field(default=False, description="是否包含详细分析")
    
    model_config = {"use_enum_values": True}


class ComplianceCheckResponse(BaseModel):
    """合规检查响应模型"""
    success: bool = Field(..., description="检查是否成功")
    analysis_result: Optional[ComplianceAnalysisResult] = Field(None, description="分析结果")
    
    # 响应信息
    message: str = Field(..., description="响应消息")
    request_id: Optional[str] = Field(None, description="请求ID")
    
    # 处理信息
    processing_time: float = Field(..., description="处理时间（秒）")
    
    # 错误信息
    error_code: Optional[str] = Field(None, description="错误代码")
    error_details: Optional[Dict[str, Any]] = Field(None, description="错误详情")
    warnings: List[str] = Field(default_factory=list, description="警告信息")
    
    # 兼容性字段 - 用于向后兼容
    template_id: Optional[str] = Field(None, description="模板ID（向后兼容）")
    violations: List[ComplianceViolation] = Field(default_factory=list, description="违规列表（向后兼容）")
    
    # 元数据
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="响应时间")
    version: str = Field(default="3.0.0", description="API版本")
    
    model_config = {"use_enum_values": True}


class KnowledgeGraphQuery(BaseModel):
    """知识图谱查询模型"""
    query_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="查询唯一标识符")
    
    # 查询内容
    query_type: Literal["node", "relation", "path", "similarity"] = Field(..., description="查询类型")
    query_parameters: Dict[str, Any] = Field(..., description="查询参数")
    
    # 查询配置
    max_results: int = Field(default=50, ge=1, le=1000, description="最大结果数")
    include_relations: bool = Field(default=True, description="是否包含关系")
    confidence_threshold: float = Field(default=0.5, ge=0.0, le=1.0, description="置信度阈值")
    
    # 元数据
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")
    
    model_config = {"use_enum_values": True}


class FixSuggestionRequest(BaseModel):
    """修复建议请求模型"""
    violation_id: str = Field(..., description="违规ID")
    template_context: Optional[GJB438CTemplate] = Field(None, description="模板上下文")
    template: Optional[GJB438CTemplate] = Field(None, description="模板信息")
    analysis_result: Optional[ComplianceAnalysisResult] = Field(None, description="分析结果")
    
    # 建议配置
    strategy_preference: Optional[FixStrategy] = Field(None, description="策略偏好")
    include_auto_fix: bool = Field(default=True, description="是否包含自动修复")
    detail_level: Literal["basic", "detailed", "comprehensive"] = Field(default="detailed", description="详细级别")
    
    # 上下文信息
    user_preferences: Dict[str, Any] = Field(default_factory=dict, description="用户偏好")
    organizational_rules: Optional[List[str]] = Field(None, description="组织规则")
    
    model_config = {"use_enum_values": True}


class FixSuggestionResponse(BaseModel):
    """修复建议响应模型"""
    success: bool = Field(..., description="建议生成是否成功")
    suggestions: List[FixSuggestion] = Field(default_factory=list, description="修复建议列表")
    
    # 响应信息
    message: str = Field(..., description="响应消息")
    request_id: Optional[str] = Field(None, description="请求ID")
    
    # 处理信息
    processing_time: float = Field(..., description="处理时间（秒）")
    
    # 错误信息
    error_code: Optional[str] = Field(None, description="错误代码")
    error_details: Optional[Dict[str, Any]] = Field(None, description="错误详情")
    
    # 元数据
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="响应时间")
    version: str = Field(default="3.0.0", description="API版本")
    
    model_config = {"use_enum_values": True}


class BatchComplianceRequest(BaseModel):
    """批量合规检查请求模型"""
    templates: List[GJB438CTemplate] = Field(..., description="待检查模板列表")
    
    # 批量配置
    max_concurrent_checks: int = Field(default=3, ge=1, le=10, description="最大并发检查数")
    check_categories: List[ComplianceCategory] = Field(default_factory=list, description="检查类别")
    compliance_level_threshold: ComplianceLevel = Field(default=ComplianceLevel.MINOR, description="合规级别阈值")
    
    # 高级选项
    enable_ai_analysis: bool = Field(default=True, description="是否启用AI分析")
    enable_knowledge_graph: bool = Field(default=True, description="是否启用知识图谱")
    include_suggestions: bool = Field(default=True, description="是否包含修复建议")
    
    # 输出配置
    output_format: Literal["json", "markdown", "both"] = Field(default="both", description="输出格式")
    generate_summary_report: bool = Field(default=True, description="是否生成汇总报告")
    
    model_config = {"use_enum_values": True}


class BatchComplianceResponse(BaseModel):
    """批量合规检查响应模型"""
    success: bool = Field(..., description="批量检查是否成功")
    
    # 检查结果
    individual_results: List[ComplianceCheckResponse] = Field(default_factory=list, description="个别检查结果")
    summary_report: Optional[Dict[str, Any]] = Field(None, description="汇总报告")
    
    # 统计信息
    total_templates: int = Field(default=0, ge=0, description="总模板数")
    successful_checks: int = Field(default=0, ge=0, description="成功检查数")
    failed_checks: int = Field(default=0, ge=0, description="失败检查数")
    
    # 响应信息
    message: str = Field(..., description="响应消息")
    request_id: Optional[str] = Field(None, description="请求ID")
    
    # 处理信息
    total_processing_time: float = Field(..., description="总处理时间（秒）")
    average_processing_time: float = Field(..., description="平均处理时间（秒）")
    
    # 错误信息
    error_code: Optional[str] = Field(None, description="错误代码")
    error_details: Optional[Dict[str, Any]] = Field(None, description="错误详情")
    
    # 元数据
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="响应时间")
    version: str = Field(default="3.0.0", description="API版本")
    
    model_config = {"use_enum_values": True}


class ComplianceReport(BaseModel):
    """合规报告模型"""
    report_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="报告唯一标识符")
    template_id: str = Field(..., description="模板ID")
    template_name: str = Field(..., description="模板名称")
    
    # 报告内容
    executive_summary: str = Field(..., description="执行摘要")
    detailed_analysis: str = Field(..., description="详细分析")
    violation_details: str = Field(..., description="违规详情")
    recommendations: str = Field(..., description="改进建议")
    
    # 合规信息
    compliance_score: ComplianceScore = Field(..., description="合规评分")
    violations: List[ComplianceViolation] = Field(default_factory=list, description="违规列表")
    
    # 报告格式
    json_content: Optional[str] = Field(None, description="JSON格式内容")
    markdown_content: Optional[str] = Field(None, description="Markdown格式内容")
    
    # 元数据
    generated_at: datetime = Field(default_factory=datetime.utcnow, description="生成时间")
    generator_version: str = Field(default="3.0.0", description="生成器版本")
    
    model_config = {"use_enum_values": True}


class ComplianceReportRequest(BaseModel):
    """合规报告请求模型"""
    analysis_result: ComplianceAnalysisResult = Field(..., description="分析结果")
    template: Optional[GJB438CTemplate] = Field(None, description="模板信息")
    
    # 报告配置
    output_formats: List[Literal["json", "markdown"]] = Field(default=["json", "markdown"], description="输出格式")
    include_executive_summary: bool = Field(default=True, description="是否包含执行摘要")
    include_detailed_analysis: bool = Field(default=True, description="是否包含详细分析")
    include_recommendations: bool = Field(default=True, description="是否包含改进建议")
    
    # 自定义配置
    custom_template: Optional[str] = Field(None, description="自定义报告模板")
    organization_info: Optional[Dict[str, Any]] = Field(None, description="组织信息")
    
    model_config = {"use_enum_values": True}