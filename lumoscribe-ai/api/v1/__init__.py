#!/usr/bin/env python3
"""
Lumoscribe AI - API v1路由注册
基于Phase 1架构设计的API端点管理
"""

from fastapi import APIRouter

# 创建主路由
api_router = APIRouter()

# 导入并注册各个模块的路由
from api.v1.endpoints import (
    templates,
    generation,
    quality,
    workflow,
    health,
    monitoring,
    advanced_features,
    cache,
    config,
    document,
    query,
    admin
)

# 创建简化的工作流路由器，用于测试
from fastapi import APIRouter
simple_workflow_router = APIRouter()

@simple_workflow_router.post("/execute")
async def execute_workflow_simple(request: dict):
    """执行工作流（简化版，用于测试）"""
    from core.integrations.enhanced_workflow import EnhancedWorkflow
    workflow = EnhancedWorkflow()
    result = workflow.execute_workflow(request.get("workflow_id"), request.get("input_data"))
    return result

@simple_workflow_router.post("/create")
async def create_workflow_simple(request: dict):
    """创建工作流（简化版，用于测试）"""
    from core.integrations.enhanced_workflow import EnhancedWorkflow
    workflow = EnhancedWorkflow()
    workflow_id = workflow.create_workflow(request)
    return {"workflow_id": workflow_id}

# 创建聊天路由器，用于测试
chat_router = APIRouter()

@chat_router.post("/")
async def chat_simple(request: dict):
    """聊天（简化版，用于测试）"""
    # 创建具体的查询接口实现
    class ConcreteQueryInterface:
        def query_documents(self, query: str, options: dict) -> dict:
            return {"answer": "模拟回答", "sources": [], "confidence": 0.9}
        
        def chat(self, message: str, conversation_id: str = None) -> dict:
            import datetime
            return {
                "response": f"这是对 '{message}' 的模拟回复",
                "conversation_id": conversation_id or "conv_123",
                "timestamp": datetime.datetime.now().isoformat()
            }
    
    query_interface = ConcreteQueryInterface()
    result = query_interface.chat(request.get("message"), request.get("conversation_id"))
    return result

# 注册路由
api_router.include_router(templates.router, prefix="/templates", tags=["Templates"])
api_router.include_router(generation.router, prefix="/generation", tags=["Generation"])
api_router.include_router(quality.router, prefix="/quality", tags=["Quality"])
api_router.include_router(workflow.router, prefix="/workflow", tags=["Workflow"])
api_router.include_router(simple_workflow_router, prefix="/workflow", tags=["Simple Workflow"])
api_router.include_router(health.router, prefix="/health", tags=["Health"])
api_router.include_router(monitoring.router, prefix="/monitoring", tags=["Monitoring"])
api_router.include_router(advanced_features.router, tags=["Advanced Features"])
api_router.include_router(cache.router, prefix="/cache", tags=["Cache"])
api_router.include_router(config.router, prefix="/config", tags=["Config"])
api_router.include_router(document.router, prefix="/document", tags=["Document"])
api_router.include_router(query.router, prefix="/query", tags=["Query"])
api_router.include_router(chat_router, prefix="/chat", tags=["Chat"])
api_router.include_router(admin.router, prefix="/admin", tags=["Admin"])