#!/usr/bin/env python3
"""
Lumoscribe AI - 数据库配置
基于Phase 1架构设计的数据库配置管理
"""

import os
from typing import Optional
try:
    from pydantic import Field, validator
    from pydantic_settings import BaseSettings
except ImportError:
    # 兼容旧版本
    from pydantic import Field, validator
    from pydantic import BaseSettings

class DatabaseConfig(BaseSettings):
    """数据库配置类"""
    
    # 基础配置
    url: str = Field("sqlite:///./lumoscribe.db", env="DATABASE_URL", description="数据库连接URL")
    pool_size: int = Field(10, env="DB_POOL_SIZE", description="连接池大小")
    max_overflow: int = Field(20, env="DB_MAX_OVERFLOW", description="连接池最大溢出")
    pool_recycle: int = Field(3600, env="DB_POOL_RECYCLE", description="连接池回收时间(秒)")
    pool_pre_ping: bool = Field(True, env="DB_POOL_PRE_PING", description="连接池预检查")
    echo: bool = Field(False, env="DB_ECHO", description="是否输出SQL语句")
    
    # SQLite特定配置
    sqlite_synchronous: str = Field("OFF", env="SQLITE_SYNCHRONOUS", description="SQLite同步模式")
    sqlite_journal_mode: str = Field("WAL", env="SQLITE_JOURNAL_MODE", description="SQLite日志模式")
    
    # PostgreSQL特定配置
    postgres_pool_class: str = Field("QueuePool", env="POSTGRES_POOL_CLASS", description="PostgreSQL连接池类型")
    postgres_max_overflow: int = Field(30, env="POSTGRES_MAX_OVERFLOW", description="PostgreSQL最大溢出")
    
    @validator('url')
    def validate_database_url(cls, v):
        if not v:
            raise ValueError('DATABASE_URL不能为空')
        return v
    
    class Config:
        env_prefix = "DB"
        case_sensitive = False

class DatabaseVSSConfig(BaseSettings):
    """SQLite VSS配置"""
    
    enabled: bool = Field(True, env="SQLITE_VSS_ENABLED", description="是否启用VSS")
    dimensions: int = Field(1536, env="VSS_DIMENSIONS", description="向量维度")
    
    class Config:
        env_prefix = "VSS"
        case_sensitive = False

class DatabaseNeo4jConfig(BaseSettings):
    """Neo4j配置"""
    
    uri: str = Field("bolt://localhost:7687", env="NEO4J_URI", description="Neo4j连接URI")
    username: str = Field("neo4j", env="NEO4J_USERNAME", description="Neo4j用户名")
    password: str = Field("password", env="NEO4J_PASSWORD", description="Neo4j密码")
    database: str = Field("neo4j", env="NEO4J_DATABASE", description="Neo4j数据库名")
    max_connection_lifetime: int = Field(3600, env="NEO4J_MAX_LIFETIME", description="连接最大生命周期(秒)")
    connection_timeout: int = Field(30, env="NEO4J_TIMEOUT", description="连接超时时间(秒)")
    
    class Config:
        env_prefix = "NEO4J"
        case_sensitive = False