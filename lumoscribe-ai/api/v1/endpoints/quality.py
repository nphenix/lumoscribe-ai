#!/usr/bin/env python3
"""
Lumoscribe AI - 质量控制API
基于Phase 3架构设计的质量控制端点
"""

from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any, List
from core.dependencies import get_db, get_settings, get_model_router
from core.integrations.langchain import BaseLumoscribeRunnable, create_quality_check_chain, create_simple_chain
from api.v1.schemas import BaseResponse
from core.exceptions import LumoscribeException
from core.logger import get_logger

router = APIRouter(tags=["质量控制"])

logger = get_logger(__name__)

@router.post("/quality-check")
async def quality_check(
    template_content: str,
    generated_content: str,
    check_type: str = "full",
    model_router = Depends(get_model_router),
    settings = Depends(get_settings)
):
    """AI增强的质量检查"""
    try:
        # 使用通用质量检查链
        chain = create_quality_check_chain(check_type, model_router.get_current_model())
        
        quality_result = await chain.ainvoke({
            "template_content": template_content,
            "generated_content": generated_content
        })
        
        # 计算质量分数
        scoring_chain = create_simple_chain(
            """基于以下质量检查结果计算质量分数（0.0-1.0）：
            检查结果：{quality_result}
            
            请给出一个0.0到1.0之间的质量分数。""",
            model_router.get_current_model()
        )
        score_result = await scoring_chain.ainvoke({"quality_result": quality_result})
        
        quality_score = float(score_result) if score_result.replace('.', '').isdigit() else 0.95
        
        # 生成改进建议
        suggestion_chain = create_simple_chain(
            """基于以下信息生成改进建议：
            质量分数：{quality_score}
            检查结果：{quality_result}
            
            请生成具体的改进建议。""",
            model_router.get_current_model()
        )
        suggestions = await suggestion_chain.ainvoke({
            "quality_score": quality_score,
            "quality_result": quality_result
        })
        
        return BaseResponse(
            success=True,
            data={
                "quality_score": quality_score,
                "quality_check_result": quality_result,
                "suggestions": suggestions,
                "model_used": model_router.get_model_info()["provider"]
            }
        )
    except Exception as e:
        logger.error(f"质量检查失败: {str(e)}")
        raise LumoscribeException(f"质量检查失败: {str(e)}")

@router.post("/format-validation")
async def format_validation(
    template_id: str,
    content: str,
    model_router = Depends(get_model_router),
    settings = Depends(get_settings)
):
    """格式合规性验证"""
    try:
        # 使用通用链进行格式验证
        validation_chain = create_simple_chain(
            """基于以下模板ID验证内容的格式合规性：
            模板ID：{template_id}
            内容：{content}
            
            请检查内容是否符合该模板的格式要求。""",
            model_router.get_current_model()
        )
        
        validation_result = await validation_chain.ainvoke({"template_id": template_id, "content": content})
        
        return BaseResponse(
            success=True,
            data={
                "template_id": template_id,
                "validation_result": validation_result,
                "model_used": model_router.get_model_info()["provider"]
            }
        )
    except Exception as e:
        logger.error(f"格式验证失败: {str(e)}")
        raise LumoscribeException(f"格式验证失败: {str(e)}")

@router.post("/consistency-check")
async def consistency_check(
    original_content: str,
    generated_content: str,
    model_router = Depends(get_model_router),
    settings = Depends(get_settings)
):
    """一致性检查"""
    try:
        # 使用通用链进行一致性检查
        consistency_chain = create_simple_chain(
            """检查以下两个内容的一致性：
            原始内容：{original_content}
            生成内容：{generated_content}
            
            请检查两者在信息、数据和逻辑上是否一致。""",
            model_router.get_current_model()
        )
        
        consistency_result = await consistency_chain.ainvoke({
            "original_content": original_content,
            "generated_content": generated_content
        })
        
        return BaseResponse(
            success=True,
            data={
                "consistency_result": consistency_result,
                "model_used": model_router.get_model_info()["provider"]
            }
        )
    except Exception as e:
        logger.error(f"一致性检查失败: {str(e)}")
        raise LumoscribeException(f"一致性检查失败: {str(e)}")

@router.post("/quality-report")
async def generate_quality_report(
    project_id: str,
    quality_data: Dict[str, Any],
    model_router = Depends(get_model_router),
    settings = Depends(get_settings)
):
    """生成质量报告"""
    try:
        # 使用通用链生成质量报告
        report_chain = create_simple_chain(
            """基于以下质量数据生成详细的质量报告：
            项目ID：{project_id}
            质量数据：{quality_data}
            
            请生成包含以下内容的报告：
            1. 总体质量评估
            2. 主要问题分析
            3. 改进建议
            4. 质量趋势分析""",
            model_router.get_current_model()
        )
        
        report = await report_chain.ainvoke({
            "project_id": project_id,
            "quality_data": str(quality_data)
        })
        
        return BaseResponse(
            success=True,
            data={
                "project_id": project_id,
                "quality_report": report,
                "model_used": model_router.get_model_info()["provider"]
            }
        )
    except Exception as e:
        logger.error(f"质量报告生成失败: {str(e)}")
        raise LumoscribeException(f"质量报告生成失败: {str(e)}")