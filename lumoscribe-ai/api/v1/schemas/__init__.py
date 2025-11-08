#!/usr/bin/env python3
"""
Lumoscribe AI - API响应模型
基于Phase 3架构设计的统一响应格式
"""

from pydantic import BaseModel
from typing import List, Optional, Dict, Any, Generic, TypeVar
from datetime import datetime
from core.utils.pagination import PaginatedResponse

T = TypeVar('T')

class BaseResponse(BaseModel):
    """基础响应模型"""
    success: bool
    data: Any = None
    error: Optional[Dict[str, Any]] = None
    request_id: Optional[str] = None
    timestamp: str = datetime.utcnow().isoformat()

class ErrorResponse(BaseModel):
    """错误响应模型"""
    code: int
    message: str
    timestamp: str = datetime.utcnow().isoformat()

class TemplateLibraryResponse(BaseModel):
    """TemplateLibrary响应模型"""
    library_id: str
    library_name: str
    description: Optional[str] = None
    created_at: datetime
    ai_enabled: bool = False

class TemplateSetResponse(BaseModel):
    """TemplateSet响应模型"""
    set_id: str
    library_id: str
    set_name: str
    directory_path: str
    description: Optional[str] = None
    created_at: datetime
    ai_assist_enabled: bool = False

class TemplateMetaResponse(BaseModel):
    """TemplateMeta响应模型"""
    template_id: str
    set_id: str
    template_name: str
    template_type: str
    version: str
    description: Optional[str] = None
    template_structure: Dict[str, Any]
    ai_prompt_templates: Optional[Dict[str, Any]] = None
    ai_suggestions: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    ai_last_trained: Optional[datetime] = None

class PlaceholderResponse(BaseModel):
    """Placeholder响应模型"""
    placeholder_id: str
    template_id: str
    field_name: str
    field_type: str
    constraints: Dict[str, Any]
    default_value: Optional[str] = None
    validation_rules: Optional[Dict[str, Any]] = None
    ai_suggestion_enabled: bool = False
    ai_context: Optional[Dict[str, Any]] = None
    created_at: datetime
    last_modified: Optional[datetime] = None

class RuleLibraryResponse(BaseModel):
    """RuleLibrary响应模型"""
    rule_id: str
    template_id: str
    rule_type: str
    rule_expression: str
    priority: int
    description: str
    is_active: bool = True
    created_at: datetime
    updated_at: Optional[datetime] = None
    ai_generated: bool = False

class AIRecommendationResponse(BaseModel):
    """AIRecommendation响应模型"""
    recommendation_id: str
    template_id: str
    placeholder_id: Optional[str] = None
    recommendation_text: str
    confidence_score: float
    model_source: str
    generated_at: datetime
    is_applied: bool = False
    applied_at: Optional[datetime] = None
    feedback_score: Optional[int] = None
    context_data: Optional[Dict[str, Any]] = None

class TemplateListResponse(BaseResponse):
    """模板列表响应"""
    data: List[TemplateMetaResponse]
    total: int

class TemplateAnalysisResponse(BaseResponse):
    """模板分析响应"""
    data: Dict[str, Any]
    analysis_result: Dict[str, Any]
    quality_score: float

# 分页响应模型
class PaginatedTemplateLibraryResponse(PaginatedResponse[TemplateLibraryResponse]):
    """分页模板库响应"""
    pass

class PaginatedTemplateSetResponse(PaginatedResponse[TemplateSetResponse]):
    """分页模板集合响应"""
    pass

class PaginatedTemplateMetaResponse(PaginatedResponse[TemplateMetaResponse]):
    """分页模板元数据响应"""
    pass

class PaginatedPlaceholderResponse(PaginatedResponse[PlaceholderResponse]):
    """分页占位符响应"""
    pass

class PaginatedRuleLibraryResponse(PaginatedResponse[RuleLibraryResponse]):
    """分页规则库响应"""
    pass