#!/usr/bin/env python3
"""
Lumoscribe AI - 缓存模块
基于Phase 1架构设计的缓存系统
"""

from .manager import CacheManager, cache_manager

__all__ = ['CacheManager', 'cache_manager']