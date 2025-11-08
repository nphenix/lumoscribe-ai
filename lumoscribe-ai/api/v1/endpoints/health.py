#!/usr/bin/env python3
"""
Lumoscribe AI - 健康检查端点
基于Phase 1架构设计的健康检查API
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any
import logging
from core.config import settings
from core.database.connection import test_connection
from core.integrations.langchain import get_model_info

logger = logging.getLogger(__name__)

# 创建路由器
router = APIRouter()

class HealthResponse(BaseModel):
    """健康检查响应模型"""
    status: str
    version: str
    database: str
    redis: str
    langchain: Dict[str, Any]
    timestamp: str

class HealthCheckResponse(BaseModel):
    """健康检查详细响应模型"""
    overall: HealthResponse
    components: Dict[str, Any]

@router.get("/", response_model=Dict[str, str])
async def health_root():
    """健康检查根端点"""
    return {"message": "Lumoscribe AI API", "version": settings.API_VERSION}

@router.get("/status", response_model=HealthResponse)
async def health_status():
    """简化的健康检查端点"""
    try:
        # 测试数据库连接
        db_connected = test_connection()
        
        # 测试Redis连接（如果配置了的话）
        redis_connected = True
        if settings.REDIS_URL:
            try:
                import redis.asyncio as redis
                redis_client = redis.from_url(settings.REDIS_URL)
                await redis_client.ping()
            except Exception:
                redis_connected = False
        
        # 获取LangChain配置信息
        langchain_info = get_model_info()
        
        return HealthResponse(
            status="healthy" if db_connected and redis_connected else "degraded",
            version=settings.API_VERSION,
            database="connected" if db_connected else "disconnected",
            redis="connected" if redis_connected else "disconnected",
            langchain=langchain_info,
            timestamp=__import__('datetime').datetime.utcnow().isoformat()
        )
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Service unavailable")

@router.get("/detailed", response_model=HealthCheckResponse)
async def health_detailed():
    """详细的健康检查端点"""
    try:
        # 测试数据库连接
        db_connected = test_connection()
        db_status = "connected" if db_connected else "disconnected"
        
        # 测试Redis连接
        redis_connected = True
        redis_error = None
        if settings.REDIS_URL:
            try:
                import redis.asyncio as redis
                redis_client = redis.from_url(settings.REDIS_URL)
                await redis_client.ping()
                redis_status = "connected"
            except Exception as e:
                redis_connected = False
                redis_error = str(e)
                redis_status = "disconnected"
        else:
            redis_status = "not_configured"
        
        # 获取LangChain配置信息
        langchain_info = get_model_info()
        
        # 系统信息
        system_info = {
            "environment": settings.ENVIRONMENT,
            "debug": settings.DEBUG,
            "llm_provider": settings.LLM_PROVIDER,
            "metrics_enabled": settings.METRICS_ENABLED
        }
        
        overall_status = "healthy" if db_connected and redis_connected else "degraded"
        
        return HealthCheckResponse(
            overall=HealthResponse(
                status=overall_status,
                version=settings.API_VERSION,
                database=db_status,
                redis=redis_status,
                langchain=langchain_info,
                timestamp=__import__('datetime').datetime.utcnow().isoformat()
            ),
            components={
                "database": {
                    "status": db_status,
                    "type": "sqlite" if settings.DATABASE_URL.startswith("sqlite") else "postgresql",
                    "connected": db_connected
                },
                "redis": {
                    "status": redis_status,
                    "connected": redis_connected,
                    "error": redis_error
                },
                "langchain": langchain_info,
                "system": system_info
            }
        )
    except Exception as e:
        logger.error(f"Detailed health check failed: {e}")
        raise HTTPException(status_code=503, detail="Service unavailable")

@router.get("/ready")
async def health_ready():
    """就绪检查端点（用于Kubernetes）"""
    try:
        # 只有当所有关键组件都正常时才返回就绪
        db_connected = test_connection()
        redis_connected = True
        
        if settings.REDIS_URL:
            try:
                import redis.asyncio as redis
                redis_client = redis.from_url(settings.REDIS_URL)
                await redis_client.ping()
            except Exception:
                redis_connected = False
        
        if db_connected and redis_connected:
            return {"status": "ready", "timestamp": __import__('datetime').datetime.utcnow().isoformat()}
        else:
            raise HTTPException(status_code=503, detail="Service not ready")
    except Exception as e:
        logger.error(f"Ready check failed: {e}")
        raise HTTPException(status_code=503, detail="Service not ready")

@router.get("/metrics")
async def health_metrics():
    """健康指标端点"""
    try:
        return {
            "timestamp": __import__('datetime').datetime.utcnow().isoformat(),
            "metrics": {
                "database_connection_pool_size": 10,  # 示例指标
                "redis_connection_pool_size": 5,      # 示例指标
                "langchain_model_cache_size": 2,      # 示例指标
                "active_sessions": 0                  # 示例指标
            }
        }
    except Exception as e:
        logger.error(f"Metrics endpoint failed: {e}")
        raise HTTPException(status_code=500, detail="Metrics unavailable")