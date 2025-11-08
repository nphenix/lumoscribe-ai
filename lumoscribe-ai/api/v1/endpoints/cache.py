#!/usr/bin/env python3
"""
Lumoscribe AI - 缓存管理端点
基于Phase 1架构设计的缓存管理API
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional
import logging
from core.cache.enhanced_manager import enhanced_cache_manager

logger = logging.getLogger(__name__)

# 创建路由器
router = APIRouter()

class CacheSetRequest(BaseModel):
    """缓存设置请求模型"""
    key: str
    value: Any
    ttl: Optional[int] = None

class CacheSetResponse(BaseModel):
    """缓存设置响应模型"""
    success: bool
    message: str

class CacheGetResponse(BaseModel):
    """缓存获取响应模型"""
    key: str
    value: Any
    found: bool

class CacheClearResponse(BaseModel):
    """缓存清除响应模型"""
    success: bool
    message: str
    cleared_keys: int

@router.post("/set", response_model=CacheSetResponse)
async def set_cache(request: CacheSetRequest):
    """设置缓存"""
    try:
        await enhanced_cache_manager.set(
            request.key,
            request.value,
            ttl=request.ttl
        )
        return CacheSetResponse(
            success=True,
            message=f"Cache key '{request.key}' set successfully"
        )
    except Exception as e:
        logger.error(f"Failed to set cache: {e}")
        raise HTTPException(status_code=500, detail="Failed to set cache")

@router.get("/get/{key}", response_model=CacheGetResponse)
async def get_cache(key: str):
    """获取缓存"""
    try:
        value = await enhanced_cache_manager.get(key)
        return CacheGetResponse(
            key=key,
            value=value,
            found=value is not None
        )
    except Exception as e:
        logger.error(f"Failed to get cache: {e}")
        raise HTTPException(status_code=500, detail="Failed to get cache")

@router.delete("/clear", response_model=CacheClearResponse)
async def clear_cache():
    """清除所有缓存"""
    try:
        cleared_count = await enhanced_cache_manager.clear_all()
        return CacheClearResponse(
            success=True,
            message="Cache cleared successfully",
            cleared_keys=cleared_count
        )
    except Exception as e:
        logger.error(f"Failed to clear cache: {e}")
        raise HTTPException(status_code=500, detail="Failed to clear cache")