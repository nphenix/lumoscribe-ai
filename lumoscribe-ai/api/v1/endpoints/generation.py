#!/usr/bin/env python3
"""
Lumoscribe AI - 内容生成API
基于Phase 3架构设计的内容生成端点
"""

from fastapi import APIRouter, Depends, HTTPException, status
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
from core.dependencies import get_db, get_settings, get_model_router
from core.integrations.langchain import create_document_generation_chain, create_simple_chain
from core.exceptions import LumoscribeException
from core.logger import get_logger

router = APIRouter(tags=["内容生成"])

logger = get_logger(__name__)

class GenerateRequest(BaseModel):
    """内容生成请求模型"""
    template_id: str = Field(..., description="模板ID")
    input_data: Dict[str, Any] = Field(..., description="输入数据")
    model_preference: Optional[str] = Field(None, description="模型偏好")

class BatchGenerateRequest(BaseModel):
    """批量生成请求模型"""
    items: list = Field(..., min_items=1, max_items=50, description="批量生成项目")
    model_preference: Optional[str] = Field(None, description="模型偏好")

class BatchGenerateItem(BaseModel):
    """批量生成项目模型"""
    template_id: str = Field(..., description="模板ID")
    input_data: Dict[str, Any] = Field(..., description="输入数据")

@router.post("/generate")
async def generate_content(
    request: GenerateRequest,
    model_router = Depends(get_model_router),
    settings = Depends(get_settings)
):
    """使用动态模型路由的内容生成"""
    try:
        # 验证模板ID格式
        if not request.template_id or len(request.template_id.strip()) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="模板ID不能为空"
            )
        
        # 切换到指定模型（如果提供）
        if request.model_preference:
            success = await model_router.switch_model(request.model_preference)
            if not success:
                logger.warning(f"模型切换失败，使用默认模型: {request.model_preference}")
        
        # 获取当前模型
        model = model_router.get_current_model()
        
        # 使用通用链生成内容
        generation_chain = create_simple_chain(
            """基于以下模板信息生成内容：
            模板ID：{template_id}
            输入数据：{input_data}
            
            请按照模板结构生成相应内容。""",
            model
        )
        
        # 使用LCEL链生成内容
        generated_content = await generation_chain.ainvoke({
            "template_id": request.template_id,
            "input_data": request.input_data
        })
        
        return BaseResponse(
            success=True,
            data={
                "template_id": request.template_id,
                "generated_content": generated_content,
                "model_used": model_router.get_model_info()["provider"],
                "confidence_score": 0.95
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"内容生成失败: {str(e)}")
        raise LumoscribeException(f"内容生成失败: {str(e)}")

@router.get("/models")
async def get_available_models(
    model_router = Depends(get_model_router),
    settings = Depends(get_settings)
):
    """获取可用模型列表"""
    try:
        model_info = model_router.get_model_info()
        return BaseResponse(
            success=True,
            data=model_info
        )
    except Exception as e:
        logger.error(f"获取模型信息失败: {str(e)}")
        raise LumoscribeException(f"获取模型信息失败: {str(e)}")

@router.post("/batch-generate")
async def batch_generate(
    request: BatchGenerateRequest,
    model_router = Depends(get_model_router),
    settings = Depends(get_settings)
):
    """批量内容生成"""
    try:
        results = []
        
        # 切换到指定模型（如果提供)
        if request.model_preference:
            success = await model_router.switch_model(request.model_preference)
            if not success:
                logger.warning(f"模型切换失败，使用默认模型: {request.model_preference}")
        
        for item in request.items:
            try:
                # 验证每个项目的模板ID
                if not item.template_id or len(item.template_id.strip()) == 0:
                    raise ValueError("模板ID不能为空")
                
                # 使用通用链生成内容
                generation_chain = create_simple_chain(
                    """基于以下模板信息生成内容：
                    模板ID：{template_id}
                    输入数据：{input_data}
                    
                    请按照模板结构生成相应内容。""",
                    model_router.get_current_model()
                )
                
                generated_content = await generation_chain.ainvoke({
                    "template_id": item.template_id,
                    "input_data": item.input_data
                })
                
                results.append({
                    "template_id": item.template_id,
                    "generated_content": generated_content,
                    "status": "success"
                })
                
            except Exception as e:
                results.append({
                    "template_id": item.template_id,
                    "error": str(e),
                    "status": "failed"
                })
        
        return BaseResponse(
            success=True,
            data={
                "total": len(request.items),
                "success_count": len([r for r in results if r["status"] == "success"]),
                "failed_count": len([r for r in results if r["status"] == "failed"]),
                "results": results
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"批量生成失败: {str(e)}")
        raise LumoscribeException(f"批量生成失败: {str(e)}")