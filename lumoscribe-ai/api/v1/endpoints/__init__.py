#!/usr/bin/env python3
"""
Lumoscribe AI - API v1 端点模块
"""

# 导入所有端点路由器
from .templates import router as templates_router
from .generation import router as generation_router
from .quality import router as quality_router
from .workflow import router as workflow_router

# 导出所有路由器
__all__ = [
    "templates_router",
    "generation_router", 
    "quality_router",
    "workflow_router"
]