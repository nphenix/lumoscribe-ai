#!/usr/bin/env python3
"""
Lumoscribe AI - 模板管理API
基于Phase 2数据模型和Phase 3架构设计的模板管理端点
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from core.dependencies import get_db, get_settings, get_cache_manager, get_model_router
from core.models.template_models import TemplateLibrary, TemplateSet, TemplateMeta, Placeholder, RuleLibrary
from core.utils.pagination import PaginationParams, paginate_query
from core.error_handling import handle_errors, validate_required_fields, ErrorContext
from api.v1.schemas import (
    TemplateLibraryResponse, TemplateSetResponse, TemplateMetaResponse,
    PlaceholderResponse, RuleLibraryResponse, BaseResponse, TemplateListResponse,
    PaginatedTemplateLibraryResponse, PaginatedTemplateSetResponse,
    PaginatedTemplateMetaResponse, PaginatedPlaceholderResponse, PaginatedRuleLibraryResponse
)
from core.exceptions import LumoscribeException, NotFoundError, ValidationError
from core.logger import get_logger
from core.integrations.langchain import create_simple_chain

router = APIRouter(tags=["模板管理"])

logger = get_logger(__name__)

# TemplateLibrary API
@router.get("/libraries", response_model=PaginatedTemplateLibraryResponse)
async def list_libraries(
    page: int = Query(1, ge=1, description="页码，从1开始"),
    size: int = Query(10, ge=1, le=100, description="每页数量，最大100"),
    db: Session = Depends(get_db),
    settings = Depends(get_settings)
):
    """获取模板库列表 - 集成Phase 2 TemplateLibrary（支持分页）"""
    try:
        pagination_params = PaginationParams(page=page, size=size)
        query = db.query(TemplateLibrary)
        items, total = paginate_query(query, pagination_params)
        
        return PaginatedTemplateLibraryResponse.create(
            items=items,
            total=total,
            params=pagination_params
        )
    except Exception as e:
        logger.error(f"获取模板库列表失败: {str(e)}")
        raise LumoscribeException(f"获取模板库列表失败: {str(e)}")

@router.post("/libraries", response_model=TemplateLibraryResponse)
@handle_errors(default_error_code=400, default_message="创建模板库失败")
async def create_library(
    library_data: dict,
    db: Session = Depends(get_db),
    settings = Depends(get_settings)
):
    """创建模板库 - 集成Phase 2 TemplateLibrary"""
    # 验证必需字段
    validate_required_fields(library_data, ["library_name"])
    
    library = TemplateLibrary(**library_data)
    db.add(library)
    db.commit()
    db.refresh(library)
    
    logger.info(f"创建模板库成功: {library.library_name}")
    return library

# TemplateSet API
@router.get("/libraries/{library_id}/sets", response_model=PaginatedTemplateSetResponse)
async def list_template_sets(
    library_id: str,
    page: int = Query(1, ge=1, description="页码，从1开始"),
    size: int = Query(10, ge=1, le=100, description="每页数量，最大100"),
    db: Session = Depends(get_db),
    settings = Depends(get_settings)
):
    """获取模板集合列表 - 集成Phase 2 TemplateSet（支持分页）"""
    try:
        pagination_params = PaginationParams(page=page, size=size)
        query = db.query(TemplateSet).filter(TemplateSet.library_id == library_id)
        items, total = paginate_query(query, pagination_params)
        
        return PaginatedTemplateSetResponse.create(
            items=items,
            total=total,
            params=pagination_params
        )
    except Exception as e:
        logger.error(f"获取模板集合列表失败: {str(e)}")
        raise LumoscribeException(f"获取模板集合列表失败: {str(e)}")

@router.post("/sets", response_model=TemplateSetResponse)
@handle_errors(default_error_code=400, default_message="创建模板集合失败")
async def create_template_set(
    set_data: dict,
    db: Session = Depends(get_db),
    settings = Depends(get_settings)
):
    """创建模板集合 - 集成Phase 2 TemplateSet"""
    # 验证必需字段
    validate_required_fields(set_data, ["library_id", "set_name", "directory_path"])
    
    template_set = TemplateSet(**set_data)
    db.add(template_set)
    db.commit()
    db.refresh(template_set)
    
    logger.info(f"创建模板集合成功: {template_set.set_name}")
    return template_set

# TemplateMeta API
@router.get("/templates", response_model=PaginatedTemplateMetaResponse)
async def list_templates(
    page: int = Query(1, ge=1, description="页码，从1开始"),
    size: int = Query(10, ge=1, le=100, description="每页数量，最大100"),
    template_type: Optional[str] = Query(None, description="模板类型过滤"),
    set_id: Optional[str] = Query(None, description="模板集合ID过滤"),
    db: Session = Depends(get_db),
    settings = Depends(get_settings)
):
    """获取模板列表 - 集成Phase 2 TemplateMeta（支持分页）"""
    try:
        pagination_params = PaginationParams(page=page, size=size)
        query = db.query(TemplateMeta)
        
        if template_type:
            query = query.filter(TemplateMeta.template_type == template_type)
        if set_id:
            query = query.filter(TemplateMeta.template_set_id == set_id)
        
        items, total = paginate_query(query, pagination_params)
        
        return PaginatedTemplateMetaResponse.create(
            items=items,
            total=total,
            params=pagination_params
        )
    except Exception as e:
        logger.error(f"获取模板列表失败: {str(e)}")
        raise LumoscribeException(f"获取模板列表失败: {str(e)}")

@router.get("/templates/{template_id}", response_model=TemplateMetaResponse)
@handle_errors(default_error_code=500, default_message="获取模板详情失败")
async def get_template(
    template_id: str,
    db: Session = Depends(get_db),
    settings = Depends(get_settings)
):
    """获取模板详情 - 集成Phase 2 TemplateMeta"""
    template = db.query(TemplateMeta).filter(TemplateMeta.template_id == template_id).first()
    if not template:
        raise NotFoundError(
            message="模板不存在",
            resource_type="template",
            resource_id=template_id
        )
    return template

@router.post("/templates", response_model=TemplateMetaResponse)
@handle_errors(default_error_code=400, default_message="创建模板失败")
async def create_template(
    template_data: dict,
    db: Session = Depends(get_db),
    settings = Depends(get_settings)
):
    """创建模板 - 集成Phase 2 TemplateMeta"""
    # 验证必需字段
    validate_required_fields(template_data, ["set_id", "template_name", "template_type", "version"])
    
    template = TemplateMeta(**template_data)
    db.add(template)
    db.commit()
    db.refresh(template)
    
    logger.info(f"创建模板成功: {template.template_name}")
    return template

# Placeholder API
@router.get("/templates/{template_id}/placeholders", response_model=PaginatedPlaceholderResponse)
async def get_template_placeholders(
    template_id: str,
    page: int = Query(1, ge=1, description="页码，从1开始"),
    size: int = Query(10, ge=1, le=100, description="每页数量，最大100"),
    include_ai_suggestions: bool = Query(False, description="是否包含AI建议"),
    db: Session = Depends(get_db),
    settings = Depends(get_settings)
):
    """获取模板占位符 - 集成Phase 2 Placeholder模型（支持分页）"""
    try:
        pagination_params = PaginationParams(page=page, size=size)
        query = db.query(Placeholder).filter(Placeholder.template_id == template_id)
        items, total = paginate_query(query, pagination_params)
        
        # 如果需要AI建议，调用AI服务
        if include_ai_suggestions:
            from core.integrations.langchain import BaseLumoscribeRunnable
            # TODO: 集成AI建议生成
            
        placeholder_responses = [
            PlaceholderResponse(
                placeholder_id=p.placeholder_id,
                field_name=p.field_name,
                field_type=p.field_type,
                constraints=p.constraints,
                default_value=p.default_value,
                validation_rules=p.validation_rules,
                ai_suggestion_enabled=p.ai_suggestion_enabled,
                ai_context=p.ai_context,
                created_at=p.created_at,
                last_modified=p.last_modified
            )
            for p in items
        ]
        
        return PaginatedPlaceholderResponse.create(
            items=placeholder_responses,
            total=total,
            params=pagination_params
        )
    except Exception as e:
        logger.error(f"获取模板占位符失败: {str(e)}")
        raise LumoscribeException(f"获取模板占位符失败: {str(e)}")

@router.post("/templates/{template_id}/placeholders", response_model=PlaceholderResponse)
@handle_errors(default_error_code=400, default_message="创建占位符失败")
async def create_placeholder(
    template_id: str,
    placeholder_data: dict,
    db: Session = Depends(get_db),
    settings = Depends(get_settings)
):
    """创建占位符 - 集成Phase 2 Placeholder模型"""
    # 验证必需字段
    validate_required_fields(placeholder_data, ["field_name", "field_type"])
    
    placeholder = Placeholder(
        template_id=template_id,
        **placeholder_data
    )
    db.add(placeholder)
    db.commit()
    db.refresh(placeholder)
    
    logger.info(f"创建占位符成功: {placeholder.field_name}")
    return placeholder

# RuleLibrary API
@router.get("/templates/{template_id}/rules", response_model=PaginatedRuleLibraryResponse)
async def get_template_rules(
    template_id: str,
    page: int = Query(1, ge=1, description="页码，从1开始"),
    size: int = Query(10, ge=1, le=100, description="每页数量，最大100"),
    rule_type: Optional[str] = Query(None, description="规则类型过滤"),
    active_only: bool = Query(True, description="仅显示激活的规则"),
    db: Session = Depends(get_db),
    settings = Depends(get_settings)
):
    """获取模板规则 - 集成Phase 2 RuleLibrary模型（支持分页）"""
    try:
        pagination_params = PaginationParams(page=page, size=size)
        query = db.query(RuleLibrary).filter(RuleLibrary.template_id == template_id)
        
        if rule_type:
            query = query.filter(RuleLibrary.rule_type == rule_type)
        if active_only:
            query = query.filter(RuleLibrary.is_active == True)
        
        items, total = paginate_query(query, pagination_params)
        
        rule_responses = [
            RuleLibraryResponse(
                rule_id=r.rule_id,
                rule_type=r.rule_type,
                rule_expression=r.rule_expression,
                priority=r.priority,
                description=r.description,
                is_active=r.is_active,
                ai_generated=r.ai_generated
            )
            for r in items
        ]
        
        return PaginatedRuleLibraryResponse.create(
            items=rule_responses,
            total=total,
            params=pagination_params
        )
    except Exception as e:
        logger.error(f"获取模板规则失败: {str(e)}")
        raise LumoscribeException(f"获取模板规则失败: {str(e)}")

@router.post("/templates/{template_id}/rules", response_model=RuleLibraryResponse)
async def create_rule(
    template_id: str,
    rule_data: dict,
    db: Session = Depends(get_db),
    settings = Depends(get_settings)
):
    """创建规则 - 集成Phase 2 RuleLibrary模型"""
    try:
        # 简单验证必需字段
        required_fields = ["rule_type", "rule_expression", "priority", "description"]
        missing_fields = [field for field in required_fields if field not in rule_data]
        if missing_fields:
            raise LumoscribeException(f"缺少必需字段: {missing_fields}", code=400)
        
        rule = RuleLibrary(
            template_id=template_id,
            **rule_data
        )
        db.add(rule)
        db.commit()
        db.refresh(rule)
        
        logger.info(f"创建规则成功: {rule.rule_type}")
        return rule
    except Exception as e:
        logger.error(f"创建规则失败: {str(e)}")
        raise LumoscribeException(f"创建规则失败: {str(e)}")

# 模板分析API（集成Phase 3 AI能力）
@router.post("/templates/{template_id}/analyze")
async def analyze_template(
    template_id: str,
    analysis_type: str = "full",
    db: Session = Depends(get_db),
    model_router = Depends(get_model_router),
    settings = Depends(get_settings)
):
    """AI分析模板 - 集成Phase 3 AI分析能力"""
    try:
        template = db.query(TemplateMeta).filter(TemplateMeta.template_id == template_id).first()
        if not template:
            raise LumoscribeException("模板不存在", code=404)
        
        # 使用通用链进行模板分析
        if analysis_type == "structure":
            prompt_template = """分析以下模板的结构：
                模板名称：{template_name}
                模板类型：{template_type}
                模板结构：{template_structure}
               
                请分析模板的主要章节结构和组织方式。"""
        elif analysis_type == "placeholders":
            prompt_template = """分析以下模板的占位符：
                模板名称：{template_name}
                模板结构：{template_structure}
               
                请识别所有可能的占位符字段并分类。"""
        else:
            prompt_template = """全面分析以下模板：
                模板名称：{template_name}
                模板类型：{template_type}
                模板结构：{template_structure}
               
                请分析模板的结构、占位符、适用场景和改进建议。"""
        
        analysis_chain = create_simple_chain(prompt_template, model_router.get_current_model())
        
        analysis_result = await analysis_chain.ainvoke({
            "template_name": template.template_name,
            "template_type": template.template_type,
            "template_structure": str(template.template_structure)
        })
        
        return BaseResponse(
            success=True,
            data={
                "template_id": template_id,
                "analysis_type": analysis_type,
                "analysis_result": analysis_result,
                "model_used": model_router.get_model_info()["provider"]
            }
        )
    except Exception as e:
        logger.error(f"模板分析失败: {str(e)}")
        raise LumoscribeException(f"模板分析失败: {str(e)}")

# 注意：模型路由功能已移至 api/v1/endpoints/generation.py 中，避免重复定义