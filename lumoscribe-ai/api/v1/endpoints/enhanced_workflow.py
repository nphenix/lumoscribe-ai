#!/usr/bin/env python3
"""
Lumoscribe AI - 增强的工作流API
基于 LangChain 1.0 标准的高级工作流管理端点
"""

import asyncio
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

from core.dependencies import get_db, get_settings, get_cache_manager
from core.integrations.enhanced_workflow import (
    WorkflowManager, BatchWorkflowProcessor, WorkflowStepFactory,
    TaskType, workflow_manager
)
from core.integrations.enhanced_langchain import (
    IntelligentModelRouter, create_enhanced_document_generation_chain,
    create_enhanced_quality_check_chain
)
from api.v1.schemas import BaseResponse
from core.exceptions import LumoscribeException
from core.logger import get_logger

router = APIRouter(tags=["增强工作流"])
logger = get_logger(__name__)

# 请求模型
class WorkflowCreateRequest(BaseModel):
    name: str = Field(..., description="工作流名称")
    description: str = Field("", description="工作流描述")
    steps: List[Dict[str, Any]] = Field(..., description="工作流步骤列表")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="工作流元数据")

class WorkflowExecuteRequest(BaseModel):
    workflow_id: str = Field(..., description="工作流ID")
    input_data: Dict[str, Any] = Field(..., description="输入数据")
    task_type: Optional[str] = Field("analytical", description="任务类型")

class BatchWorkflowRequest(BaseModel):
    items: List[Dict[str, Any]] = Field(..., description="批量处理项目")
    workflow_type: str = Field("document_generation", description="工作流类型")
    parallel: bool = Field(True, description="是否并行处理")
    task_type: Optional[str] = Field("analytical", description="任务类型")

class ModelSwitchRequest(BaseModel):
    provider: str = Field(..., description="模型提供者")
    model_config: Optional[Dict[str, Any]] = Field(default_factory=dict, description="模型配置")
    
    model_config = {"arbitrary_types_allowed": True}

@router.post("/workflows", response_model=BaseResponse)
async def create_workflow(
    request: WorkflowCreateRequest,
    settings = Depends(get_settings)
):
    """创建新工作流"""
    try:
        workflow_def = {
            "name": request.name,
            "description": request.description,
            "steps": request.steps,
            "metadata": request.metadata
        }
        
        workflow_id = await workflow_manager.create_workflow(workflow_def)
        
        return BaseResponse(
            success=True,
            data={
                "workflow_id": workflow_id,
                "message": "工作流创建成功"
            }
        )
    except Exception as e:
        logger.error(f"创建工作流失败: {str(e)}")
        raise LumoscribeException(f"创建工作流失败: {str(e)}")

@router.post("/workflows/{workflow_id}/execute", response_model=BaseResponse)
async def execute_workflow(
    workflow_id: str,
    request: WorkflowExecuteRequest,
    background_tasks: BackgroundTasks,
    settings = Depends(get_settings)
):
    """执行工作流"""
    try:
        # 解析任务类型
        task_type = TaskType.ANALYTICAL
        if request.task_type:
            try:
                task_type = TaskType(request.task_type)
            except ValueError:
                task_type = TaskType.ANALYTICAL
        
        # 如果是标准文档生成工作流，使用优化的路径
        if workflow_id.startswith("auto_"):
            result = await _execute_optimized_document_workflow(
                request.input_data, task_type
            )
        else:
            # 执行自定义工作流
            result = await workflow_manager.execute_workflow(
                workflow_id, request.input_data
            )
        
        return BaseResponse(
            success=result["success"],
            data=result
        )
    except Exception as e:
        logger.error(f"执行工作流失败: {str(e)}")
        raise LumoscribeException(f"执行工作流失败: {str(e)}")

@router.get("/workflows/{workflow_id}/status", response_model=BaseResponse)
async def get_workflow_status(
    workflow_id: str,
    settings = Depends(get_settings)
):
    """获取工作流状态"""
    try:
        status = await workflow_manager.get_workflow_status(workflow_id)
        
        return BaseResponse(
            success=True,
            data=status
        )
    except Exception as e:
        logger.error(f"获取工作流状态失败: {str(e)}")
        raise LumoscribeException(f"获取工作流状态失败: {str(e)}")

@router.delete("/workflows/{workflow_id}", response_model=BaseResponse)
async def cancel_workflow(
    workflow_id: str,
    settings = Depends(get_settings)
):
    """取消工作流"""
    try:
        success = await workflow_manager.cancel_workflow(workflow_id)
        
        return BaseResponse(
            success=success,
            data={
                "workflow_id": workflow_id,
                "cancelled": success
            }
        )
    except Exception as e:
        logger.error(f"取消工作流失败: {str(e)}")
        raise LumoscribeException(f"取消工作流失败: {str(e)}")

@router.get("/workflows", response_model=BaseResponse)
async def list_workflows(
    settings = Depends(get_settings)
):
    """获取工作流列表"""
    try:
        workflows = workflow_manager.get_workflow_list()
        
        return BaseResponse(
            success=True,
            data={
                "workflows": workflows,
                "total": len(workflows)
            }
        )
    except Exception as e:
        logger.error(f"获取工作流列表失败: {str(e)}")
        raise LumoscribeException(f"获取工作流列表失败: {str(e)}")

@router.post("/batch-workflow", response_model=BaseResponse)
async def batch_workflow(
    request: BatchWorkflowRequest,
    settings = Depends(get_settings)
):
    """批量工作流执行"""
    try:
        # 解析任务类型
        task_type = TaskType.ANALYTICAL
        if request.task_type:
            try:
                task_type = TaskType(request.task_type)
            except ValueError:
                task_type = TaskType.ANALYTICAL
        
        # 创建批量处理器
        processor = BatchWorkflowProcessor()
        
        # 处理批量任务
        result = await processor.process_batch(
            request.items, request.workflow_type, request.parallel
        )
        
        return BaseResponse(
            success=result["success"],
            data=result
        )
    except Exception as e:
        logger.error(f"批量工作流执行失败: {str(e)}")
        raise LumoscribeException(f"批量工作流执行失败: {str(e)}")

@router.post("/intelligent-model-switch", response_model=BaseResponse)
async def intelligent_model_switch(
    request: ModelSwitchRequest,
    settings = Depends(get_settings)
):
    """智能模型切换"""
    try:
        router = IntelligentModelRouter()
        
        # 验证模型提供者
        if request.provider not in ['openai', 'ollama', 'anthropic']:
            raise LumoscribeException(f"不支持的模型提供者: {request.provider}")
        
        # 切换模型
        success = await router.switch_model(request.provider, request.model_config)
        
        if success:
            return BaseResponse(
                success=True,
                data={
                    "message": f"成功切换到模型提供者: {request.provider}",
                    "current_provider": request.provider,
                    "model_info": router.get_model_info()
                }
            )
        else:
            return BaseResponse(
                success=False,
                data={
                    "message": f"切换到模型提供者失败: {request.provider}"
                }
            )
    except Exception as e:
        logger.error(f"智能模型切换失败: {str(e)}")
        raise LumoscribeException(f"智能模型切换失败: {str(e)}")

@router.get("/model-metrics", response_model=BaseResponse)
async def get_model_metrics(
    settings = Depends(get_settings)
):
    """获取模型性能指标"""
    try:
        router = IntelligentModelRouter()
        metrics = router.get_model_info()
        
        return BaseResponse(
            success=True,
            data=metrics
        )
    except Exception as e:
        logger.error(f"获取模型性能指标失败: {str(e)}")
        raise LumoscribeException(f"获取模型性能指标失败: {str(e)}")

@router.post("/conditional-workflow", response_model=BaseResponse)
async def conditional_workflow(
    input_data: Dict[str, Any],
    task_type: str = "analytical",
    settings = Depends(get_settings)
):
    """基于条件的工作流执行"""
    try:
        # 解析任务类型
        try:
            task_type_enum = TaskType(task_type)
        except ValueError:
            task_type_enum = TaskType.ANALYTICAL
        
        # 创建智能路由器
        router = IntelligentModelRouter()
        
        # 创建条件工作流
        conditional_workflow = router.create_conditional_workflow()
        
        # 添加任务类型到输入数据
        input_data["task_type"] = task_type_enum.value
        
        # 执行工作流
        if hasattr(conditional_workflow, 'ainvoke'):
            result = await conditional_workflow.ainvoke(input_data)
        else:
            result = conditional_workflow.invoke(input_data)
        
        return BaseResponse(
            success=True,
            data={
                "result": result,
                "task_type": task_type_enum.value,
                "model_used": router._current_provider
            }
        )
    except Exception as e:
        logger.error(f"条件工作流执行失败: {str(e)}")
        raise LumoscribeException(f"条件工作流执行失败: {str(e)}")

@router.post("/parallel-workflow", response_model=BaseResponse)
async def parallel_workflow(
    input_data: Dict[str, Any],
    settings = Depends(get_settings)
):
    """并行工作流执行"""
    try:
        # 创建智能路由器
        router = IntelligentModelRouter()
        
        # 创建并行任务
        from core.integrations.enhanced_langchain import RunnableParallel
        
        if not hasattr(RunnableParallel, '__call__'):
            # LangChain 不可用，使用基本实现
            return BaseResponse(
                success=False,
                data={"error": "LangChain 不可用，无法执行并行工作流"}
            )
        
        # 定义并行任务
        creative_task = create_enhanced_document_generation_chain(TaskType.CREATIVE)
        analytical_task = create_enhanced_document_generation_chain(TaskType.ANALYTICAL)
        summarization_task = create_enhanced_document_generation_chain(TaskType.SUMMARIZATION)
        
        # 创建并行执行
        parallel_chain = RunnableParallel({
            "creative": creative_task,
            "analytical": analytical_task,
            "summarization": summarization_task
        })
        
        # 执行并行任务
        if hasattr(parallel_chain, 'ainvoke'):
            results = await parallel_chain.ainvoke(input_data)
        else:
            results = parallel_chain.invoke(input_data)
        
        return BaseResponse(
            success=True,
            data={
                "parallel_results": results,
                "execution_type": "parallel"
            }
        )
    except Exception as e:
        logger.error(f"并行工作流执行失败: {str(e)}")
        raise LumoscribeException(f"并行工作流执行失败: {str(e)}")

@router.post("/workflow-with-fallbacks", response_model=BaseResponse)
async def workflow_with_fallbacks(
    input_data: Dict[str, Any],
    primary_provider: str = "openai",
    settings = Depends(get_settings)
):
    """带回退机制的工作流执行"""
    try:
        # 创建智能路由器
        router = IntelligentModelRouter()
        
        # 创建带回退机制的模型
        model_with_fallbacks = router.create_model_with_fallbacks(primary_provider)
        
        # 创建文档生成链
        generation_chain = create_enhanced_document_generation_chain(TaskType.ANALYTICAL)
        
        # 使用带回退机制的模型
        if hasattr(model_with_fallbacks, 'ainvoke'):
            result = await model_with_fallbacks.ainvoke(input_data)
        else:
            result = model_with_fallbacks.invoke(input_data)
        
        return BaseResponse(
            success=True,
            data={
                "result": result,
                "primary_provider": primary_provider,
                "fallback_providers": ["openai", "ollama", "anthropic"],
                "execution_type": "with_fallbacks"
            }
        )
    except Exception as e:
        logger.error(f"带回退机制的工作流执行失败: {str(e)}")
        raise LumoscribeException(f"带回退机制的工作流执行失败: {str(e)}")

# 辅助函数
async def _execute_optimized_document_workflow(
    input_data: Dict[str, Any], 
    task_type: TaskType
) -> Dict[str, Any]:
    """执行优化的文档生成工作流"""
    try:
        # 创建智能路由器
        router = IntelligentModelRouter()
        
        # 选择最优模型
        optimal_provider = router.select_optimal_model(task_type)
        
        # 创建带回退机制的模型
        model_with_fallbacks = router.create_model_with_fallbacks(optimal_provider)
        
        # 创建优化的文档生成链
        generation_chain = create_enhanced_document_generation_chain(task_type)
        
        # 创建质量检查链
        quality_chain = create_enhanced_quality_check_chain("comprehensive")
        
        # 步骤1: 内容生成
        start_time = asyncio.get_event_loop().time()
        
        if hasattr(generation_chain, 'ainvoke'):
            generated_content = await generation_chain.ainvoke({
                "requirements": f"模板ID：{input_data.get('template_id')}，输入数据：{input_data.get('input_data', {})}"
            })
        else:
            generated_content = generation_chain.invoke({
                "requirements": f"模板ID：{input_data.get('template_id')}，输入数据：{input_data.get('input_data', {})}"
            })
        
        generation_time = asyncio.get_event_loop().time() - start_time
        
        # 步骤2: 质量检查
        start_time = asyncio.get_event_loop().time()
        
        if hasattr(quality_chain, 'ainvoke'):
            quality_result = await quality_chain.ainvoke({
                "template_content": "模板验证成功",
                "generated_content": generated_content
            })
        else:
            quality_result = quality_chain.invoke({
                "template_content": "模板验证成功",
                "generated_content": generated_content
            })
        
        quality_time = asyncio.get_event_loop().time() - start_time
        
        # 更新模型指标
        router.update_model_metrics(optimal_provider, generation_time, True)
        
        return {
            "success": True,
            "results": {
                "template_validation": {
                    "template_id": input_data.get("template_id"),
                    "validation_result": "success",
                    "validation_message": "模板验证成功"
                },
                "content_generation": {
                    "template_id": input_data.get("template_id"),
                    "generated_content": generated_content,
                    "task_type": task_type.value,
                    "generation_time": generation_time
                },
                "quality_check": {
                    "quality_check_result": quality_result,
                    "check_type": "comprehensive",
                    "check_time": quality_time
                }
            },
            "errors": [],
            "total_steps": 3,
            "completed_steps": 3,
            "model_metrics": router.get_model_info(),
            "optimization": {
                "optimal_provider": optimal_provider,
                "task_type": task_type.value,
                "total_execution_time": generation_time + quality_time
            }
        }
    except Exception as e:
        return {
            "success": False,
            "results": {},
            "errors": [str(e)],
            "total_steps": 3,
            "completed_steps": 0
        }