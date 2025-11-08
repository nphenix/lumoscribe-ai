#!/usr/bin/env python3
"""
GJB438C模板解析器数据模型
定义GJB438C标准模板解析的结构化数据模型
"""

from typing import List, Dict, Optional, Any, Union, Literal
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, field_validator, HttpUrl
import re


class FieldType(str, Enum):
    """字段类型枚举"""
    STRING = "string"
    NUMBER = "number"
    DATE = "date"
    BOOLEAN = "boolean"
    SELECT = "select"
    MULTI_SELECT = "multi_select"
    TEXT_AREA = "text_area"
    FILE = "file"
    TABLE = "table"
    LIST = "list"
    CUSTOM = "custom"


class ConstraintType(str, Enum):
    """约束类型枚举"""
    REQUIRED = "required"
    OPTIONAL = "optional"
    READ_ONLY = "read_only"
    HIDDEN = "hidden"
    CALCULATED = "calculated"
    CONDITIONAL = "conditional"


class ValidationRule(str, Enum):
    """验证规则枚举"""
    NONE = "none"
    EMAIL = "email"
    PHONE = "phone"
    URL = "url"
    REGEX = "regex"
    MIN_LENGTH = "min_length"
    MAX_LENGTH = "max_length"
    MIN_VALUE = "min_value"
    MAX_VALUE = "max_value"
    PATTERN = "pattern"


class DocumentElementType(str, Enum):
    """文档元素类型枚举"""
    PARAGRAPH = "paragraph"
    HEADING = "heading"
    TABLE = "table"
    LIST = "list"
    IMAGE = "image"
    CHART = "chart"
    CODE_BLOCK = "code_block"
    FOOTNOTE = "footnote"
    REFERENCE = "reference"


class ProcessingStatus(str, Enum):
    """处理状态枚举"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CACHED = "cached"


class FieldConstraint(BaseModel):
    """字段约束模型"""
    constraint_type: ConstraintType = Field(..., description="约束类型")
    value: Optional[Union[str, int, float, bool, Dict[str, Any]]] = Field(None, description="约束值")
    description: Optional[str] = Field(None, description="约束描述")
    error_message: Optional[str] = Field(None, description="验证失败时的错误消息")
    
    model_config = {"use_enum_values": True}


class FieldValidation(BaseModel):
    """字段验证规则模型"""
    rule_type: ValidationRule = Field(..., description="验证规则类型")
    rule_value: Optional[Union[str, int, float, Dict[str, Any]]] = Field(None, description="验证规则值")
    rule_pattern: Optional[str] = Field(None, description="正则表达式模式")
    rule_description: Optional[str] = Field(None, description="验证规则描述")
    
    @field_validator('rule_pattern')
    @classmethod
    def validate_regex_pattern(cls, v, info):
        """验证正则表达式模式"""
        # 在Pydantic V2中，使用info.data而不是values
        if v and info.data.get('rule_type') == ValidationRule.REGEX:
            try:
                re.compile(v)
            except re.error as e:
                raise ValueError(f"无效的正则表达式: {e}")
        return v
    
    model_config = {"use_enum_values": True}


class TemplateField(BaseModel):
    """模板字段模型"""
    field_id: str = Field(..., description="字段唯一标识符")
    field_name: str = Field(..., description="字段名称")
    field_type: FieldType = Field(..., description="字段类型")
    display_name: Optional[str] = Field(None, description="字段显示名称")
    description: Optional[str] = Field(None, description="字段描述")
    default_value: Optional[Union[str, int, float, bool, List[str]]] = Field(None, description="默认值")
    placeholder: Optional[str] = Field(None, description="占位符文本")
    
    # 字段约束和验证
    constraints: List[FieldConstraint] = Field(default_factory=list, description="字段约束列表")
    validations: List[FieldValidation] = Field(default_factory=list, description="验证规则列表")
    
    # 字段选项（用于select、multi_select类型）
    options: Optional[List[Dict[str, Any]]] = Field(None, description="字段选项列表")
    
    # 字段位置和格式
    position: Optional[Dict[str, Any]] = Field(None, description="字段在文档中的位置信息")
    formatting: Optional[Dict[str, Any]] = Field(None, description="字段格式信息")
    
    # AI增强信息
    ai_suggestions: List[str] = Field(default_factory=list, description="AI生成的建议")
    ai_context: Optional[str] = Field(None, description="AI上下文信息")
    confidence_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="AI识别置信度")
    
    # 元数据
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="更新时间")
    
    model_config = {"use_enum_values": True}


class DocumentElement(BaseModel):
    """文档元素模型"""
    element_id: str = Field(..., description="元素唯一标识符")
    element_type: DocumentElementType = Field(..., description="元素类型")
    content: str = Field(..., description="元素内容")
    
    # 层次结构
    level: Optional[int] = Field(None, description="元素级别（如标题级别）")
    parent_id: Optional[str] = Field(None, description="父元素ID")
    children_ids: List[str] = Field(default_factory=list, description="子元素ID列表")
    order: Optional[int] = Field(None, description="元素在同级中的顺序")
    
    # 位置和格式
    position: Optional[Dict[str, Any]] = Field(None, description="元素在文档中的位置")
    formatting: Optional[Dict[str, Any]] = Field(None, description="元素格式信息")
    
    # 字段关联
    field_ids: List[str] = Field(default_factory=list, description="关联的字段ID列表")
    
    # 元数据
    metadata: Optional[Dict[str, Any]] = Field(None, description="元素元数据")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")
    
    model_config = {"use_enum_values": True}


class TableInfo(BaseModel):
    """表格信息模型"""
    table_id: str = Field(..., description="表格唯一标识符")
    title: Optional[str] = Field(None, description="表格标题")
    rows: int = Field(..., ge=0, description="表格行数")
    columns: int = Field(..., ge=0, description="表格列数")
    
    # 表格结构
    headers: List[str] = Field(default_factory=list, description="表头列表")
    data: List[List[Union[str, int, float, bool]]] = Field(default_factory=list, description="表格数据")
    
    # 表格字段
    field_mappings: Optional[Dict[str, str]] = Field(None, description="列到字段的映射")
    
    # 格式和位置
    position: Optional[Dict[str, Any]] = Field(None, description="表格在文档中的位置")
    formatting: Optional[Dict[str, Any]] = Field(None, description="表格格式信息")
    
    # 元数据
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")


class ProcessingMetrics(BaseModel):
    """处理指标模型"""
    processing_time: float = Field(..., description="处理时间（秒）")
    memory_usage: Optional[float] = Field(None, description="内存使用量（MB）")
    cpu_usage: Optional[float] = Field(None, description="CPU使用率（%）")
    
    # 解析指标
    elements_count: int = Field(default=0, ge=0, description="解析的元素数量")
    fields_count: int = Field(default=0, ge=0, description="识别的字段数量")
    tables_count: int = Field(default=0, ge=0, description="解析的表格数量")
    
    # 质量指标
    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0, description="整体置信度")
    completeness_score: float = Field(default=0.0, ge=0.0, le=1.0, description="完整性评分")
    accuracy_score: float = Field(default=0.0, ge=0.0, le=1.0, description="准确性评分")
    
    # 缓存指标
    cache_hit: bool = Field(default=False, description="是否命中缓存")
    cache_key: Optional[str] = Field(None, description="缓存键")
    
    # 错误信息
    errors: List[str] = Field(default_factory=list, description="处理过程中的错误")
    warnings: List[str] = Field(default_factory=list, description="处理过程中的警告")
    
    model_config = {"use_enum_values": True}


class TemplateMetadata(BaseModel):
    """模板元数据模型"""
    template_id: str = Field(..., description="模板唯一标识符")
    template_name: str = Field(..., description="模板名称")
    template_version: str = Field(default="1.0.0", description="模板版本")
    template_type: str = Field(..., description="模板类型")
    
    # GJB438C相关信息
    gjb438c_standard: Optional[str] = Field(None, description="GJB438C标准版本")
    document_category: Optional[str] = Field(None, description="文档类别")
    compliance_level: Optional[str] = Field(None, description="合规性级别")
    
    # 文件信息
    file_name: Optional[str] = Field(None, description="原始文件名")
    file_path: Optional[str] = Field(None, description="文件路径")
    file_size: Optional[int] = Field(None, ge=0, description="文件大小（字节）")
    file_format: str = Field(..., description="文件格式")
    
    # 处理信息
    processing_status: ProcessingStatus = Field(default=ProcessingStatus.PENDING, description="处理状态")
    processing_metrics: Optional[ProcessingMetrics] = Field(None, description="处理指标")
    
    # 创建和更新信息
    created_by: Optional[str] = Field(None, description="创建者")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")
    updated_by: Optional[str] = Field(None, description="更新者")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="更新时间")
    
    # 标签和分类
    tags: List[str] = Field(default_factory=list, description="标签列表")
    category: Optional[str] = Field(None, description="分类")
    
    model_config = {"use_enum_values": True}


class GJB438CTemplate(BaseModel):
    """GJB438C模板完整模型"""
    metadata: TemplateMetadata = Field(..., description="模板元数据")
    
    # 文档结构
    elements: List[DocumentElement] = Field(default_factory=list, description="文档元素列表")
    fields: List[TemplateField] = Field(default_factory=list, description="模板字段列表")
    tables: List[TableInfo] = Field(default_factory=list, description="表格信息列表")
    
    # 层次结构
    root_element_id: Optional[str] = Field(None, description="根元素ID")
    element_hierarchy: Optional[Dict[str, List[str]]] = Field(None, description="元素层次结构")
    
    # 原始内容
    raw_content: Optional[str] = Field(None, description="原始文档内容")
    processed_content: Optional[str] = Field(None, description="处理后的内容")
    
    # AI分析结果
    ai_analysis: Optional[Dict[str, Any]] = Field(None, description="AI分析结果")
    suggestions: List[str] = Field(default_factory=list, description="优化建议")
    
    # 验证结果
    validation_results: Optional[Dict[str, Any]] = Field(None, description="验证结果")
    compliance_check: Optional[Dict[str, Any]] = Field(None, description="合规性检查结果")
    
    model_config = {"use_enum_values": True}


class TemplateParseRequest(BaseModel):
    """模板解析请求模型"""
    template_content: Union[str, bytes] = Field(..., description="模板内容")
    template_id: Optional[str] = Field(None, description="模板ID")
    file_format: str = Field(..., description="文件格式")
    options: Optional[Dict[str, Any]] = Field(default_factory=dict, description="解析选项")
    
    # 解析配置
    use_ai_enhancement: bool = Field(default=True, description="是否使用AI增强")
    use_cache: bool = Field(default=True, description="是否使用缓存")
    validate_structure: bool = Field(default=True, description="是否验证结构")
    
    # 高级选项
    custom_field_patterns: Optional[List[str]] = Field(None, description="自定义字段识别模式")
    ignore_elements: Optional[List[str]] = Field(None, description="忽略的元素类型")
    priority_fields: Optional[List[str]] = Field(None, description="优先处理的字段")
    
    model_config = {"use_enum_values": True}


class TemplateParseResponse(BaseModel):
    """模板解析响应模型"""
    success: bool = Field(..., description="解析是否成功")
    template: Optional[GJB438CTemplate] = Field(None, description="解析的模板数据")
    
    # 响应信息
    message: str = Field(..., description="响应消息")
    request_id: Optional[str] = Field(None, description="请求ID")
    
    # 处理信息
    processing_time: float = Field(..., description="处理时间（秒）")
    cache_hit: bool = Field(default=False, description="是否命中缓存")
    
    # 错误信息
    error_code: Optional[str] = Field(None, description="错误代码")
    error_details: Optional[Dict[str, Any]] = Field(None, description="错误详情")
    warnings: List[str] = Field(default_factory=list, description="警告信息")
    
    # 元数据
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="响应时间")
    version: str = Field(default="1.0.0", description="API版本")
    
    model_config = {"use_enum_values": True}


class FieldExtractionRule(BaseModel):
    """字段提取规则模型"""
    rule_id: str = Field(..., description="规则唯一标识符")
    rule_name: str = Field(..., description="规则名称")
    pattern: str = Field(..., description="匹配模式（正则表达式）")
    field_type: FieldType = Field(..., description="提取的字段类型")
    
    # 规则配置
    priority: int = Field(default=5, ge=1, le=10, description="规则优先级")
    enabled: bool = Field(default=True, description="是否启用")
    
    # 提取配置
    capture_group: Optional[int] = Field(None, description="捕获组索引")
    default_value: Optional[str] = Field(None, description="默认值")
    description: Optional[str] = Field(None, description="规则描述")
    
    # 验证规则
    validations: List[FieldValidation] = Field(default_factory=list, description="验证规则列表")
    
    @field_validator('pattern')
    @classmethod
    def validate_pattern(cls, v):
        """验证正则表达式模式"""
        try:
            re.compile(v)
        except re.error as e:
            raise ValueError(f"无效的正则表达式: {e}")
        return v
    
    model_config = {"use_enum_values": True}


class TemplateParserConfig(BaseModel):
    """模板解析器配置模型"""
    
    # 解析策略
    strategy: str = Field(default="hi_res", description="解析策略")
    infer_table_structure: bool = Field(default=True, description="是否推断表格结构")
    chunk_by_title: bool = Field(default=True, description="是否按标题分块")
    
    # 字段识别
    field_patterns: List[FieldExtractionRule] = Field(default_factory=list, description="字段提取规则")
    default_field_type: FieldType = Field(default=FieldType.STRING, description="默认字段类型")
    
    # AI配置
    ai_models: Dict[str, str] = Field(default_factory=dict, description="AI模型配置")
    enable_ai_enhancement: bool = Field(default=True, description="是否启用AI增强")
    confidence_threshold: float = Field(default=0.7, ge=0.0, le=1.0, description="AI置信度阈值")
    
    # 缓存配置
    enable_cache: bool = Field(default=True, description="是否启用缓存")
    cache_ttl: int = Field(default=3600, ge=0, description="缓存TTL（秒）")
    
    # 性能配置
    max_file_size: int = Field(default=100 * 1024 * 1024, ge=0, description="最大文件大小（字节）")
    timeout: int = Field(default=300, ge=0, description="超时时间（秒）")
    max_concurrent_tasks: int = Field(default=5, ge=1, description="最大并发任务数")
    
    # 日志配置
    log_level: str = Field(default="INFO", description="日志级别")
    enable_metrics: bool = Field(default=True, description="是否启用指标收集")
    
    model_config = {"use_enum_values": True}