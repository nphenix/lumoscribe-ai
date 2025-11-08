#!/usr/bin/env python3
"""
Lumoscribe AI - 增强缓存管理器
基于Phase 1架构设计的分层缓存系统
"""

import json
import logging
import time
import hashlib
import asyncio
from typing import Any, Optional, Dict, List, Union, Callable
from threading import Lock
from dataclasses import dataclass
from enum import Enum
from core.config import settings
from core.exceptions import CacheError

logger = logging.getLogger(__name__)

class CacheLevel(Enum):
    """缓存级别"""
    L1_MEMORY = "L1"  # 内存缓存 - 最快
    L2_REDIS = "L2"  # Redis缓存 - 中等速度
    L3_DATABASE = "L3"  # 数据库缓存 - 最慢但持久

@dataclass
class CacheItem:
    """缓存项"""
    value: Any
    expires_at: float
    level: CacheLevel
    access_count: int = 0
    last_accessed: float = 0.0
    size_bytes: int = 0

class CacheStats:
    """缓存统计"""
    def __init__(self):
        self.hits = 0
        self.misses = 0
        self.l1_hits = 0
        self.l2_hits = 0
        self.l3_hits = 0
        self.evictions = 0
        self.total_requests = 0
    
    @property
    def hit_rate(self) -> float:
        """命中率"""
        if self.total_requests == 0:
            return 0.0
        return self.hits / self.total_requests
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate": f"{self.hit_rate:.2%}",
            "l1_hits": self.l1_hits,
            "l2_hits": self.l2_hits,
            "l3_hits": self.l3_hits,
            "evictions": self.evictions,
            "total_requests": self.total_requests
        }

class EnhancedCacheManager:
    """增强缓存管理器 - 支持分层缓存和智能策略"""
    
    def __init__(self, redis_url: str = None):
        self.redis_url = redis_url or settings.REDIS_URL
        
        # L1缓存 - 内存缓存
        self._l1_cache: Dict[str, CacheItem] = {}
        self._l1_lock = Lock()
        self._l1_max_size = getattr(settings, 'L1_CACHE_MAX_SIZE', 1000)
        self._l1_max_bytes = getattr(settings, 'L1_CACHE_MAX_BYTES', 100 * 1024 * 1024)  # 100MB
        
        # L2缓存 - Redis缓存
        self._l2_client = None
        self._l2_available = False
        self._init_l2_cache()
        
        # 统计信息
        self._stats = CacheStats()
        
        # 缓存策略
        self._default_ttl = getattr(settings, 'DEFAULT_CACHE_TTL', 300)  # 5分钟
        self._l1_ttl = getattr(settings, 'L1_CACHE_TTL', 60)  # 1分钟
        self._l2_ttl = getattr(settings, 'L2_CACHE_TTL', 3600)  # 1小时
        
        # 预热策略
        self._preload_keys: List[str] = []
        self._preload_callbacks: Dict[str, Callable] = {}
    
    def _init_l2_cache(self):
        """初始化L2缓存"""
        try:
            if self.redis_url:
                import redis
                self._l2_client = redis.from_url(self.redis_url)
                self._l2_available = True
                logger.info("L2 Redis缓存已初始化")
            else:
                logger.warning("Redis URL未配置，仅使用L1内存缓存")
        except ImportError:
            logger.warning("Redis未安装，仅使用L1内存缓存")
        except Exception as e:
            logger.warning(f"Redis连接失败，仅使用L1内存缓存: {e}")
    
    def _get_key_hash(self, key: str) -> str:
        """获取键的哈希值"""
        return hashlib.md5(key.encode()).hexdigest()
    
    def _estimate_size(self, value: Any) -> int:
        """估算值的大小（字节）"""
        try:
            if isinstance(value, str):
                return len(value.encode('utf-8'))
            elif isinstance(value, (dict, list)):
                return len(json.dumps(value, ensure_ascii=False).encode('utf-8'))
            else:
                return len(str(value).encode('utf-8'))
        except Exception:
            return 1024  # 默认1KB
    
    def _is_expired(self, item: CacheItem) -> bool:
        """检查缓存项是否过期"""
        return time.time() > item.expires_at
    
    def _evict_l1_if_needed(self, required_bytes: int):
        """如果需要，从L1缓存中驱逐项"""
        current_bytes = sum(item.size_bytes for item in self._l1_cache.values())
        
        while (len(self._l1_cache) >= self._l1_max_size or 
               current_bytes + required_bytes > self._l1_max_bytes):
            
            # LRU驱逐策略 - 移除最少使用的项
            oldest_key = min(
                self._l1_cache.keys(),
                key=lambda k: self._l1_cache[k].last_accessed
            )
            
            evicted_item = self._l1_cache.pop(oldest_key)
            self._stats.evictions += 1
            current_bytes -= evicted_item.size_bytes
            
            logger.debug(f"L1缓存驱逐: {oldest_key}")
    
    def _update_access_stats(self, item: CacheItem):
        """更新访问统计"""
        now = time.time()
        item.access_count += 1
        item.last_accessed = now
    
    async def get(self, key: str, level: Optional[CacheLevel] = None) -> Optional[Any]:
        """获取缓存值（支持指定缓存级别）"""
        self._stats.total_requests += 1
        
        # 如果指定了级别，只从该级别获取
        if level == CacheLevel.L1_MEMORY:
            return await self._get_from_l1(key)
        elif level == CacheLevel.L2_REDIS:
            return await self._get_from_l2(key)
        
        # 默认策略：L1 -> L2 -> None
        value = await self._get_from_l1(key)
        if value is not None:
            self._stats.hits += 1
            self._stats.l1_hits += 1
            return value
        
        if self._l2_available:
            value = await self._get_from_l2(key)
            if value is not None:
                self._stats.hits += 1
                self._stats.l2_hits += 1
                
                # 将L2的值提升到L1
                await self._set_to_l1(key, value, self._l1_ttl)
                return value
        
        self._stats.misses += 1
        return None
    
    async def _get_from_l1(self, key: str) -> Optional[Any]:
        """从L1缓存获取值"""
        with self._l1_lock:
            if key in self._l1_cache:
                item = self._l1_cache[key]
                if not self._is_expired(item):
                    # 删除过期项
                    del self._l1_cache[key]
                    return None
                
                self._update_access_stats(item)
                return item.value
        return None
    
    async def _get_from_l2(self, key: str) -> Optional[Any]:
        """从L2缓存获取值"""
        if not self._l2_available:
            return None
        
        try:
            import asyncio
            loop = asyncio.get_event_loop()
            value = await loop.run_in_executor(None, self._l2_client.get, key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error(f"L2缓存获取失败: {e}")
            return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None, 
                level: Optional[CacheLevel] = None) -> bool:
        """设置缓存值（支持指定缓存级别）"""
        ttl = ttl or self._default_ttl
        size_bytes = self._estimate_size(value)
        
        if level == CacheLevel.L1_MEMORY:
            return await self._set_to_l1(key, value, ttl)
        elif level == CacheLevel.L2_REDIS and self._l2_available:
            return await self._set_to_l2(key, value, ttl)
        
        # 默认策略：同时设置到L1和L2
        l1_success = await self._set_to_l1(key, value, self._l1_ttl)
        l2_success = True
        if self._l2_available:
            l2_success = await self._set_to_l2(key, value, ttl)
        
        return l1_success and l2_success
    
    async def _set_to_l1(self, key: str, value: Any, ttl: int) -> bool:
        """设置值到L1缓存"""
        try:
            expires_at = time.time() + ttl
            size_bytes = self._estimate_size(value)
            
            # 检查是否需要驱逐
            self._evict_l1_if_needed(size_bytes)
            
            with self._l1_lock:
                self._l1_cache[key] = CacheItem(
                    value=value,
                    expires_at=expires_at,
                    level=CacheLevel.L1_MEMORY,
                    size_bytes=size_bytes
                )
            return True
        except Exception as e:
            logger.error(f"L1缓存设置失败: {e}")
            return False
    
    async def _set_to_l2(self, key: str, value: Any, ttl: int) -> bool:
        """设置值到L2缓存"""
        if not self._l2_available:
            return True
        
        try:
            import asyncio
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                self._l2_client.setex,
                key,
                ttl,
                json.dumps(value, ensure_ascii=False)
            )
            return True
        except Exception as e:
            logger.error(f"L2缓存设置失败: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """删除缓存值"""
        l1_success = True
        l2_success = True
        
        # 从L1删除
        with self._l1_lock:
            if key in self._l1_cache:
                del self._l1_cache[key]
        
        # 从L2删除
        if self._l2_available:
            try:
                import asyncio
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(None, self._l2_client.delete, key)
            except Exception as e:
                logger.error(f"L2缓存删除失败: {e}")
                l2_success = False
        
        return l1_success and l2_success
    
    async def clear(self, level: Optional[CacheLevel] = None) -> bool:
        """清空缓存（支持指定缓存级别）"""
        if level == CacheLevel.L1_MEMORY:
            return await self._clear_l1()
        elif level == CacheLevel.L2_REDIS:
            return await self._clear_l2()
        
        # 默认清空所有级别
        l1_success = await self._clear_l1()
        l2_success = True
        if self._l2_available:
            l2_success = await self._clear_l2()
        
        return l1_success and l2_success
    
    async def _clear_l1(self) -> bool:
        """清空L1缓存"""
        with self._l1_lock:
            self._l1_cache.clear()
        return True
    
    async def _clear_l2(self) -> bool:
        """清空L2缓存"""
        if not self._l2_available:
            return True
        
        try:
            import asyncio
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self._l2_client.flushdb)
            return True
        except Exception as e:
            logger.error(f"L2缓存清空失败: {e}")
            return False
    
    async def exists(self, key: str) -> bool:
        """检查缓存是否存在"""
        # 先检查L1
        with self._l1_lock:
            if key in self._l1_cache:
                item = self._l1_cache[key]
                if not self._is_expired(item):
                    return True
        
        # 再检查L2
        if self._l2_available:
            try:
                import asyncio
                loop = asyncio.get_event_loop()
                return bool(await loop.run_in_executor(None, self._l2_client.exists, key))
            except Exception as e:
                logger.error(f"L2缓存检查失败: {e}")
        
        return False
    
    def register_preload_callback(self, key_pattern: str, callback: Callable) -> None:
        """注册预加载回调"""
        key_hash = self._get_key_hash(key_pattern)
        self._preload_callbacks[key_hash] = callback
        if key_pattern not in self._preload_keys:
            self._preload_keys.append(key_pattern)
    
    async def preload_cache(self, keys: List[str]) -> None:
        """预加载缓存"""
        for key in keys:
            # 检查是否有预加载回调
            for pattern in self._preload_keys:
                if pattern in key:
                    key_hash = self._get_key_hash(pattern)
                    if key_hash in self._preload_callbacks:
                        try:
                            value = self._preload_callbacks[key_hash](key)
                            if value is not None:
                                await self.set(key, value)
                                logger.debug(f"预加载缓存: {key}")
                        except Exception as e:
                            logger.error(f"预加载缓存失败 {key}: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        stats_dict = self._stats.to_dict()
        stats_dict.update({
            "l1_cache_size": len(self._l1_cache),
            "l1_cache_bytes": sum(item.size_bytes for item in self._l1_cache.values()),
            "l1_max_size": self._l1_max_size,
            "l1_max_bytes": self._l1_max_bytes,
            "l2_available": self._l2_available
        })
        
        if self._l2_available:
            try:
                info = self._l2_client.info()
                stats_dict.update({
                    "l2_connected_clients": info.get('connected_clients', 0),
                    "l2_used_memory": info.get('used_memory_human', '0B'),
                    "l2_keyspace_hits": info.get('keyspace_hits', 0),
                    "l2_keyspace_misses": info.get('keyspace_misses', 0)
                })
            except Exception as e:
                logger.error(f"获取L2统计信息失败: {e}")
        
        return stats_dict
    
    async def clear_all(self) -> int:
        """清空所有缓存
        
        Returns:
            int: 清除的键数量
        """
        cleared_count = 0
        
        # 清空L1缓存
        with self._l1_lock:
            cleared_count += len(self._l1_cache)
            self._l1_cache.clear()
        
        # 清空L2缓存
        if self._l2_available:
            try:
                import asyncio
                loop = asyncio.get_event_loop()
                keys = await loop.run_in_executor(None, self._l2_client.keys, "*")
                if keys:
                    await loop.run_in_executor(None, self._l2_client.delete, *keys)
                    cleared_count += len(keys)
            except Exception as e:
                logger.error(f"清空L2缓存失败: {e}")
        
        logger.info(f"清空所有缓存，共清除 {cleared_count} 个键")
        return cleared_count

# 全局增强缓存管理器实例
enhanced_cache_manager = EnhancedCacheManager()