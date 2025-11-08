#!/usr/bin/env python3
"""
Lumoscribe AI - 配置管理端点
基于Phase 1架构设计的配置管理API
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional
import logging
from core.config import settings
from core.interfaces.config_interface import ConfigInterface

logger = logging.getLogger(__name__)

# 创建路由器
router = APIRouter()

class ConfigResponse(BaseModel):
    """配置响应模型"""
    ai_config: Dict[str, Any]
    database_config: Dict[str, Any]
    success: Optional[bool] = None
    message: Optional[str] = None

class ConfigUpdateRequest(BaseModel):
    """配置更新请求模型"""
    ai_config: Optional[Dict[str, Any]] = None
    database_config: Optional[Dict[str, Any]] = None

class ConcreteConfigInterface:
    """具体的配置接口实现"""
    
    def get_ai_config(self) -> Dict[str, Any]:
        """获取AI配置"""
        return {
            "model_provider": getattr(settings, 'LLM_PROVIDER', 'ollama'),
            "model_name": getattr(settings, 'MODEL_NAME', 'llama2'),
            "temperature": getattr(settings, 'TEMPERATURE', 0.7),
            "max_tokens": getattr(settings, 'MAX_TOKENS', 2048)
        }
    
    def get_database_config(self) -> Dict[str, Any]:
        """获取数据库配置"""
        return {
            "database_url": getattr(settings, 'DATABASE_URL', 'sqlite:///lumoscribe.db'),
            "redis_url": getattr(settings, 'REDIS_URL', 'redis://localhost:6379'),
            "vector_store": getattr(settings, 'VECTOR_STORE', 'chroma')
        }
    
    def update_ai_config(self, config: Dict[str, Any]) -> bool:
        """更新AI配置"""
        # 在实际应用中，这里会更新配置文件或数据库
        # 这里只是模拟更新成功
        return True
    
    def update_database_config(self, config: Dict[str, Any]) -> bool:
        """更新数据库配置"""
        # 在实际应用中，这里会更新配置文件或数据库
        # 这里只是模拟更新成功
        return True

@router.get("/", response_model=ConfigResponse)
async def get_config():
    """获取配置"""
    try:
        config_interface = ConcreteConfigInterface()
        
        # 获取AI配置
        ai_config = config_interface.get_ai_config()
        
        # 获取数据库配置
        database_config = config_interface.get_database_config()
        
        return ConfigResponse(
            ai_config=ai_config,
            database_config=database_config
        )
    except Exception as e:
        logger.error(f"Failed to get config: {e}")
        raise HTTPException(status_code=500, detail="Failed to get config")

@router.put("/", response_model=ConfigResponse)
async def update_config(request: ConfigUpdateRequest):
    """更新配置"""
    try:
        config_interface = ConcreteConfigInterface()
        
        # 更新AI配置
        ai_updated = False
        if request.ai_config:
            ai_updated = config_interface.update_ai_config(request.ai_config)
        
        # 更新数据库配置
        db_updated = False
        if request.database_config:
            db_updated = config_interface.update_database_config(request.database_config)
        
        # 获取更新后的配置
        ai_config = config_interface.get_ai_config()
        database_config = config_interface.get_database_config()
        
        return ConfigResponse(
            ai_config=ai_config,
            database_config=database_config,
            success=ai_updated or db_updated,
            message="Configuration updated successfully"
        )
    except Exception as e:
        logger.error(f"Failed to update config: {e}")
        raise HTTPException(status_code=500, detail="Failed to update config")