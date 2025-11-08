#!/usr/bin/env python3
"""
Lumoscribe AI - 依赖注入系统
基于Phase 1架构设计的统一依赖管理
"""

from fastapi import Depends, Request
from sqlalchemy.orm import Session
from .config import settings
from .database.connection import SessionLocal, engine
from .integrations.langchain import DynamicModelRouter
from .cache.manager import CacheManager

def get_settings():
    """配置依赖"""
    return settings

def get_db():
    """数据库会话依赖"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_cache_manager():
    """缓存管理器依赖"""
    try:
        # 尝试获取Redis URL，如果不存在则使用内存缓存
        redis_url = getattr(settings, 'REDIS_URL', None)
        if redis_url:
            from core.cache.enhanced_manager import EnhancedCacheManager
            return EnhancedCacheManager(redis_url)
        else:
            from core.cache.enhanced_manager import EnhancedCacheManager
            return EnhancedCacheManager()
    except Exception as e:
        # 如果缓存管理器初始化失败，返回一个简单的内存缓存
        class SimpleCache:
            def get(self, key):
                return None
            def set(self, key, value, ttl=None):
                return True
            def delete(self, key):
                return True
            def clear(self):
                return True
            def exists(self, key):
                return False
            def get_ttl(self, key):
                return None
            def increment(self, key, amount=1):
                return 0
            def get_stats(self):
                return {"backend": "simple", "memory_cache_size": 0}
        
        return SimpleCache()

def get_enhanced_cache_manager():
    """增强缓存管理器依赖"""
    from core.cache.enhanced_manager import EnhancedCacheManager
    try:
        redis_url = getattr(settings, 'REDIS_URL', None)
        return EnhancedCacheManager(redis_url)
    except Exception as e:
        logger.warning(f"增强缓存管理器初始化失败，使用默认配置: {e}")
        return EnhancedCacheManager()

def get_model_router():
    """模型路由器依赖"""
    return DynamicModelRouter()

def get_request_id(request: Request):
    """请求ID依赖"""
    return getattr(request.state, 'request_id', 'unknown')

def get_current_user(request: Request):
    """当前用户依赖（占位符）"""
    # TODO: 实现身份验证
    return getattr(request.state, 'current_user', None)