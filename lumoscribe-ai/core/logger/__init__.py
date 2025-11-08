#!/usr/bin/env python3
"""
Lumoscribe AI - 日志模块
基于Phase 1架构设计的日志管理系统
"""

from .logger import get_logger, setup_logger
logger = get_logger(__name__)

__all__ = ['logger', 'setup_logger']