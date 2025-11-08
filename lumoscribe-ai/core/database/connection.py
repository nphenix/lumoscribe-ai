#!/usr/bin/env python3
"""
Lumoscribe AI - 数据库连接管理
基于Phase 1架构设计的数据库连接和会话管理
"""

from sqlalchemy import create_engine, MetaData
from sqlalchemy.orm import sessionmaker, Session
from core.config import settings
import logging

# 配置日志
logger = logging.getLogger(__name__)

# 创建元数据
metadata = MetaData()

# Base将从models模块导入，避免重复定义

# 数据库引擎配置
def create_engine_from_settings():
    """根据配置创建数据库引擎"""
    engine_config = {
        "pool_size": 10,
        "max_overflow": 20,
        "pool_pre_ping": True,
        "pool_recycle": 3600,
        "echo": settings.DEBUG,
    }
    
    if settings.DATABASE_URL.startswith("sqlite"):
        # SQLite配置
        engine_config.update({
            "connect_args": {"check_same_thread": False},
        })
    elif settings.DATABASE_URL.startswith("postgresql"):
        # PostgreSQL配置
        engine_config.update({
            "poolclass": "sqlalchemy.pool.QueuePool",
        })
    
    return create_engine(settings.DATABASE_URL, **engine_config)

# 创建引擎
engine = create_engine_from_settings()

# 创建会话工厂
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    class_=Session
)

# 注意：get_db 函数已移至 core/dependencies.py 中，避免重复定义

def init_database():
    """初始化数据库"""
    try:
        # 导入Base以创建所有表
        from core.models.template_models import Base
        Base.metadata.create_all(bind=engine)
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise

def test_connection():
    """测试数据库连接"""
    try:
        # 简单测试连接，不执行SQL查询
        with engine.connect() as conn:
            logger.info("Database connection test passed")
        return True
    except Exception as e:
        logger.error(f"Database connection test failed: {e}")
        return False