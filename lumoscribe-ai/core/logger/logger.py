#!/usr/bin/env python3
"""
Lumoscribe AI - 日志系统
基于Phase 1架构设计的日志配置和管理
"""

import logging
import sys
from logging.handlers import RotatingFileHandler
from core.config import settings

def setup_logger():
    """设置日志配置"""
    # 创建日志格式
    formatter = logging.Formatter(
        fmt=settings.LOG_FORMAT,
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 配置根日志器
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, settings.LOG_LEVEL.upper()))
    
    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # 文件处理器
    if settings.LOG_FILE_PATH:
        # 确保日志目录存在
        import os
        log_dir = os.path.dirname(settings.LOG_FILE_PATH)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir, exist_ok=True)
            
        file_handler = RotatingFileHandler(
            settings.LOG_FILE_PATH,
            maxBytes=settings.LOG_MAX_SIZE,
            backupCount=settings.LOG_BACKUP_COUNT
        )
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

def get_logger(name: str) -> logging.Logger:
    """获取命名日志器"""
    return logging.getLogger(name)

# 创建默认日志器实例
logger = logging.getLogger(__name__)