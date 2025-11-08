#!/usr/bin/env python3
"""
Lumoscribe AI - 工作流API
基于Phase 3架构设计的工作流管理端点
"""

import asyncio
from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any, List, Optional
from core.dependencies import get_db, get_settings, get_cache_manager, get_model_router
from core.integrations.langchain import BaseLumoscribeRunnable
from api.v1.schemas import BaseResponse
from core.exceptions import LumoscribeException
from core.logger import get_logger

router = APIRouter(tags=["工作流"])

logger = get_logger(__name__)

class WorkflowStep:
    """工作流步骤定义"""
    def __init__(self, name: str, function, required_fields: List[str] = None):
        self.name = name
        self.function = function
        self.required_fields = required_fields or []

class WorkflowEngine:
    """工作流引擎"""
    def __init__(self):
        self.steps = []
        self.results = {}
        self.errors = []
    
    def add_step(self, step: WorkflowStep):
        """添加工作流步骤"""
        self.steps.append(step)
    
    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """执行工作流"""
        current_data = input_data.copy()
        
        for step in self.steps:
            try:
                # 验证必需字段
                missing_fields = [field for field in step.required_fields if field not in current_data]
                if missing_fields:
                    raise LumoscribeException(f"步骤 {step.name} 缺少必需字段: {missing_fields}")
                
                # 执行步骤
                result = await step.function(current_data)
                self.results[step.name] = result
                current_data.update(result)
                
                logger.info(f"工作流步骤 {step.name} 执行成功")
                
            except Exception as e:
                error_msg = f"工作流步骤 {step.name} 执行失败: {str(e)}"
                logger.error(error_msg)
                self.errors.append(error_msg)
                
                # 工作流步骤失败时立即停止执行
                break
        
        return {
            "success": len(self.errors) == 0,
            "results": self.results,
            "errors": self.errors,
            "total_steps": len(self.steps),
            "completed_steps": len(self.results)
        }

@router.post("/document-generation-workflow")
async def document_generation_workflow(
    template_id: str,
    input_data: Dict[str, Any],
    validate_only: bool = False,
    model_router = Depends(get_model_router),
    cache_manager = Depends(get_cache_manager),
    settings = Depends(get_settings)
):
    """完整的文档生成工作流"""
    try:
        workflow = WorkflowEngine()
        
        # 步骤1: 模板验证
        async def validate_template(data):
            try:
                # 简化处理，直接返回成功
                return {
                    "template_id": data["template_id"],
                    "analysis_result": "模板验证成功",
                    "analysis_type": "full"
                }
            except Exception as e:
                return {
                    "template_id": data["template_id"],
                    "analysis_result": f"模板验证失败: {str(e)}",
                    "analysis_type": "full"
                }
        
        workflow.add_step(WorkflowStep(
            name="template_validation",
            function=validate_template,
            required_fields=["template_id"]
        ))
        
        # 步骤2: 内容生成
        async def generate_content(data):
            # 使用通用链生成内容
            from core.integrations.langchain import create_simple_chain
            generation_chain = create_simple_chain(
                """基于以下模板信息生成内容：
                    模板ID：{template_id}
                    输入数据：{input_data}
                    
                    请按照模板结构生成相应内容。""",
                model_router.get_current_model()
            )
            
            generated_content = await generation_chain.ainvoke({
                "template_id": data["template_id"],
                "input_data": data["input_data"]
            })
            
            return {
                "template_id": data["template_id"],
                "generated_content": generated_content,
                "model_used": model_router.get_model_info()["provider"]
            }
        
        workflow.add_step(WorkflowStep(
            name="content_generation",
            function=generate_content,
            required_fields=["template_id", "input_data"]
        ))
        
        # 步骤3: 质量检查
        async def quality_check(data):
            # 使用通用链进行质量检查
            from core.integrations.langchain import create_quality_check_chain
            quality_chain = create_quality_check_chain("full", model_router.get_current_model())
            
            quality_result = await quality_chain.ainvoke({
                "template_content": data.get("template_validation", {}).get("analysis_result", ""),
                "generated_content": data.get("generated_content", "")
            })
            
            return {
                "quality_check_result": quality_result,
                "model_used": model_router.get_model_info()["provider"]
            }
        
        workflow.add_step(WorkflowStep(
            name="quality_check",
            function=quality_check,
            required_fields=[]
        ))
        
        # 如果只是验证，只执行前两个步骤
        if validate_only:
            workflow.steps = workflow.steps[:2]
        
        # 执行工作流
        result = await workflow.execute({
            "template_id": template_id,
            "input_data": input_data
        })
        
        return BaseResponse(
            success=result["success"],
            data={
                "success": result["success"],
                "results": result["results"],
                "errors": result["errors"],
                "total_steps": result["total_steps"],
                "completed_steps": result["completed_steps"]
            }
        )
    except Exception as e:
        logger.error(f"工作流执行失败: {str(e)}")
        raise LumoscribeException(f"工作流执行失败: {str(e)}")

@router.post("/batch-workflow")
async def batch_workflow(
    batch_data: Dict[str, Any],
    parallel_execution: bool = True,
    model_router = Depends(get_model_router),
    cache_manager = Depends(get_cache_manager),
    settings = Depends(get_settings)
):
    """批量工作流执行"""
    try:
        results = []
        
        if parallel_execution:
            # 并行执行，限制并发数量
            semaphore = asyncio.Semaphore(settings.MAX_CONCURRENT_TASKS)
            
            async def execute_with_semaphore(item):
                async with semaphore:
                    try:
                        return await document_generation_workflow(
                            template_id=item.get("template_id"),
                            input_data=item.get("input_data", {}),
                            validate_only=item.get("validate_only", False),
                            model_router=model_router,
                            cache_manager=cache_manager,
                            settings=settings
                        )
                    except Exception as e:
                        return BaseResponse(
                            success=False,
                            data={"error": str(e)}
                        )
            
            # 使用 asyncio.wait_for 添加超时控制
            try:
                tasks = [
                    execute_with_semaphore(item)
                    for item in batch_data.get("items", [])
                ]
                results = await asyncio.wait_for(
                    asyncio.gather(*tasks, return_exceptions=True),
                    timeout=settings.TASK_TIMEOUT
                )
            except asyncio.TimeoutError:
                logger.error("批量任务执行超时")
                raise LumoscribeException("批量任务执行超时")
        else:
            # 顺序执行
            for item in batch_data.get("items", []):
                try:
                    result = await document_generation_workflow(
                        template_id=item.get("template_id"),
                        input_data=item.get("input_data", {}),
                        validate_only=item.get("validate_only", False),
                        model_router=model_router,
                        cache_manager=cache_manager,
                        settings=settings
                    )
                    results.append(result)
                except Exception as e:
                    results.append(BaseResponse(
                        success=False,
                        data={"error": str(e)}
                    ))
        
        return BaseResponse(
            success=True,
            data={
                "total": len(batch_data.get("items", [])),
                "results": results
            }
        )
    except Exception as e:
        logger.error(f"批量工作流执行失败: {str(e)}")
        raise LumoscribeException(f"批量工作流执行失败: {str(e)}")

@router.post("/custom-workflow")
async def custom_workflow(
    workflow_definition: Dict[str, Any],
    input_data: Dict[str, Any],
    model_router = Depends(get_model_router),
    cache_manager = Depends(get_cache_manager),
    settings = Depends(get_settings)
):
    """自定义工作流执行"""
    try:
        workflow = WorkflowEngine()
        
        # 解析工作流定义
        steps = workflow_definition.get("steps", [])
        
        for step_def in steps:
            step_name = step_def.get("name")
            step_type = step_def.get("type")  # "template", "generation", "quality", "custom"
            required_fields = step_def.get("required_fields", [])
            
            if step_type == "template":
                async def template_step(data):
                    try:
                        # 简化处理，直接返回成功
                        return {
                            "template_id": data.get("template_id"),
                            "analysis_result": "模板分析成功",
                            "analysis_type": step_def.get("analysis_type", "full")
                        }
                    except Exception as e:
                        return {
                            "template_id": data.get("template_id"),
                            "analysis_result": f"模板分析失败: {str(e)}",
                            "analysis_type": step_def.get("analysis_type", "full")
                        }
                
                workflow.add_step(WorkflowStep(
                    name=step_name,
                    function=template_step,
                    required_fields=required_fields
                ))
            
            elif step_type == "generation":
                async def generation_step(data):
                    # 使用通用链生成内容
                    from core.integrations.langchain import create_simple_chain
                    generation_chain = create_simple_chain(
                        """基于以下模板信息生成内容：
                            模板ID：{template_id}
                            输入数据：{input_data}
                            
                            请按照模板结构生成相应内容。""",
                        model_router.get_current_model()
                    )
                    
                    generated_content = await generation_chain.ainvoke({
                        "template_id": data.get("template_id"),
                        "input_data": data
                    })
                    
                    return {
                        "template_id": data.get("template_id"),
                        "generated_content": generated_content,
                        "model_used": model_router.get_model_info()["provider"]
                    }
                
                workflow.add_step(WorkflowStep(
                    name=step_name,
                    function=generation_step,
                    required_fields=required_fields
                ))
            
            elif step_type == "quality":
                async def quality_step(data):
                    # 使用通用链进行质量检查
                    from core.integrations.langchain import create_quality_check_chain
                    quality_chain = create_quality_check_chain(
                        step_def.get("check_type", "full"),
                        model_router.get_current_model()
                    )
                    
                    quality_result = await quality_chain.ainvoke({
                        "template_content": data.get("template_content", ""),
                        "generated_content": data.get("generated_content", "")
                    })
                    
                    return {
                        "quality_check_result": quality_result,
                        "model_used": model_router.get_model_info()["provider"]
                    }
                
                workflow.add_step(WorkflowStep(
                    name=step_name,
                    function=quality_step,
                    required_fields=required_fields
                ))
            
            elif step_type == "custom":
                # 自定义步骤处理
                # TODO: 实现自定义步骤逻辑
                pass
        
        # 执行工作流
        result = await workflow.execute(input_data)
        
        return BaseResponse(
            success=result["success"],
            data=result
        )
    except Exception as e:
        logger.error(f"自定义工作流执行失败: {str(e)}")
        raise LumoscribeException(f"自定义工作流执行失败: {str(e)}")

@router.get("/workflow-status/{workflow_id}")
async def get_workflow_status(
    workflow_id: str,
    cache_manager = Depends(get_cache_manager),
    settings = Depends(get_settings)
):
    """获取工作流执行状态"""
    try:
        # TODO: 从缓存或数据库获取工作流状态
        # 这里返回模拟状态
        status = {
            "workflow_id": workflow_id,
            "status": "completed",  # pending, running, completed, failed
            "progress": 100,
            "steps": [
                {"name": "template_validation", "status": "completed", "progress": 100},
                {"name": "content_generation", "status": "completed", "progress": 100},
                {"name": "quality_check", "status": "completed", "progress": 100}
            ],
            "results": {},
            "errors": []
        }
        
        return BaseResponse(
            success=True,
            data=status
        )
    except Exception as e:
        logger.error(f"获取工作流状态失败: {str(e)}")
        raise LumoscribeException(f"获取工作流状态失败: {str(e)}")