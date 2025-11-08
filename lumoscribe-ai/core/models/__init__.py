# Lumoscribe AI - 核心模型模块
# Phase 2 数据模型定义

# 导入GJB438C模板解析器模型
from .gjb438c_models import (
    # 枚举类型
    FieldType,
    ConstraintType,
    ValidationRule,
    DocumentElementType,
    ProcessingStatus,
    
    # 基础模型
    FieldConstraint,
    FieldValidation,
    TemplateField,
    DocumentElement,
    TableInfo,
    ProcessingMetrics,
    TemplateMetadata,
    
    # 主要模型
    GJB438CTemplate,
    TemplateParseRequest,
    TemplateParseResponse,
    FieldExtractionRule,
    TemplateParserConfig,
)

__all__ = [
    # 枚举类型
    'FieldType',
    'ConstraintType',
    'ValidationRule',
    'DocumentElementType',
    'ProcessingStatus',
    
    # 基础模型
    'FieldConstraint',
    'FieldValidation',
    'TemplateField',
    'DocumentElement',
    'TableInfo',
    'ProcessingMetrics',
    'TemplateMetadata',
    
    # 主要模型
    'GJB438CTemplate',
    'TemplateParseRequest',
    'TemplateParseResponse',
    'FieldExtractionRule',
    'TemplateParserConfig',
]