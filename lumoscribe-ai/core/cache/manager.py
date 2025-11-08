#!/usr/bin/env python3
"""
Lumoscribe AI - 缓存管理器
基于Phase 1架构设计的统一缓存系统
"""

import json
import logging
import time
from typing import Any, Optional, Dict, Union
from threading import Lock
from core.config import settings
from core.exceptions import LumoscribeException

logger = logging.getLogger(__name__)

class CacheManagerError(LumoscribeException):
    """缓存管理器异常"""
    def __init__(self, message: str):
        super().__init__(message, 500)

class CacheManager:
    """缓存管理器 - 支持内存缓存和Redis缓存"""
    
    def __init__(self, redis_url: str = None):
        self.redis_url = redis_url or settings.REDIS_URL
        self._memory_cache: Dict[str, Dict[str, Any]] = {}
        self._lock = Lock()
        
        # 尝试初始化Redis连接
        self._redis_client = None
        try:
            if self.redis_url:
                import redis
                self._redis_client = redis.from_url(self.redis_url)
                logger.info("Redis缓存已初始化")
            else:
                logger.info("Redis URL未配置，使用内存缓存模式")
        except ImportError:
            logger.warning("Redis未安装，使用内存缓存")
        except Exception as e:
            logger.warning(f"Redis连接失败，使用内存缓存: {e}")
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存值"""
        try:
            # 优先使用Redis
            if self._redis_client:
                value = self._redis_client.get(key)
                if value:
                    return json.loads(value)
            
            # 回退到内存缓存
            with self._lock:
                if key in self._memory_cache:
                    cache_item = self._memory_cache[key]
                    if time.time() < cache_item['expires_at']:
                        return cache_item['value']
                    else:
                        # 过期，删除
                        del self._memory_cache[key]
            
            return None
        except Exception as e:
            logger.error(f"缓存获取失败: {e}")
            raise CacheManagerError(f"缓存获取失败: {e}")
    
    def set(self, key: str, value: Any, ttl: int = None) -> bool:
        """设置缓存值"""
        try:
            ttl = ttl or settings.DEFAULT_CACHE_TTL
            expires_at = time.time() + ttl
            
            # 尝试使用Redis
            if self._redis_client:
                self._redis_client.setex(
                    key, 
                    ttl, 
                    json.dumps(value, ensure_ascii=False)
                )
                return True
            
            # 回退到内存缓存
            with self._lock:
                self._memory_cache[key] = {
                    'value': value,
                    'expires_at': expires_at
                }
            
            return True
        except Exception as e:
            logger.error(f"缓存设置失败: {e}")
            raise CacheManagerError(f"缓存设置失败: {e}")
    
    def delete(self, key: str) -> bool:
        """删除缓存"""
        try:
            # 尝试使用Redis
            if self._redis_client:
                self._redis_client.delete(key)
            
            # 同时删除内存缓存
            with self._lock:
                if key in self._memory_cache:
                    del self._memory_cache[key]
            
            return True
        except Exception as e:
            logger.error(f"缓存删除失败: {e}")
            raise CacheManagerError(f"缓存删除失败: {e}")
    
    def clear(self) -> bool:
        """清空所有缓存"""
        try:
            # 尝试使用Redis
            if self._redis_client:
                self._redis_client.flushdb()
            
            # 清空内存缓存
            with self._lock:
                self._memory_cache.clear()
            
            return True
        except Exception as e:
            logger.error(f"缓存清空失败: {e}")
            raise CacheManagerError(f"缓存清空失败: {e}")
    
    def exists(self, key: str) -> bool:
        """检查缓存是否存在"""
        try:
            # 优先使用Redis
            if self._redis_client:
                return bool(self._redis_client.exists(key))
            
            # 回退到内存缓存
            with self._lock:
                if key in self._memory_cache:
                    cache_item = self._memory_cache[key]
                    return time.time() < cache_item['expires_at']
            
            return False
        except Exception as e:
            logger.error(f"缓存检查失败: {e}")
            raise CacheManagerError(f"缓存检查失败: {e}")
    
    def get_ttl(self, key: str) -> Optional[int]:
        """获取缓存剩余时间"""
        try:
            # 优先使用Redis
            if self._redis_client:
                return self._redis_client.ttl(key)
            
            # 回退到内存缓存
            with self._lock:
                if key in self._memory_cache:
                    cache_item = self._memory_cache[key]
                    remaining = cache_item['expires_at'] - time.time()
                    return max(0, int(remaining))
            
            return None
        except Exception as e:
            logger.error(f"获取TTL失败: {e}")
            raise CacheManagerError(f"获取TTL失败: {e}")
    
    def increment(self, key: str, amount: int = 1) -> Optional[int]:
        """递增计数器"""
        try:
            # 优先使用Redis
            if self._redis_client:
                return self._redis_client.incr(key, amount)
            
            # 回退到内存缓存
            with self._lock:
                current = self._memory_cache.get(key, {}).get('value', 0)
                new_value = current + amount
                self._memory_cache[key] = {
                    'value': new_value,
                    'expires_at': time.time() + settings.DEFAULT_CACHE_TTL
                }
                return new_value
        except Exception as e:
            logger.error(f"递增操作失败: {e}")
            raise CacheManagerError(f"递增操作失败: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        try:
            stats = {
                'backend': 'redis' if self._redis_client else 'memory',
                'memory_cache_size': len(self._memory_cache)
            }
            
            if self._redis_client:
                info = self._redis_client.info()
                stats.update({
                    'redis_connected_clients': info.get('connected_clients', 0),
                    'redis_used_memory': info.get('used_memory_human', '0B'),
                    'redis_keyspace_hits': info.get('keyspace_hits', 0),
                    'redis_keyspace_misses': info.get('keyspace_misses', 0)
                })
            
            return stats
        except Exception as e:
            logger.error(f"获取统计信息失败: {e}")
            raise CacheManagerError(f"获取统计信息失败: {e}")

# 全局缓存管理器实例
cache_manager = CacheManager()

# 异步版本的缓存方法
class AsyncCacheManager(CacheManager):
    """异步缓存管理器"""
    
    def __init__(self, redis_url: str = None):
        # 正确调用父类的 __init__ 方法
        CacheManager.__init__(self, redis_url)
    
    async def get(self, key: str) -> Optional[Any]:
        """异步获取缓存值"""
        try:
            # 优先使用Redis
            if self._redis_client:
                import asyncio
                loop = asyncio.get_event_loop()
                value = await loop.run_in_executor(None, self._redis_client.get, key)
                if value:
                    return json.loads(value)
            
            # 回退到内存缓存
            with self._lock:
                if key in self._memory_cache:
                    cache_item = self._memory_cache[key]
                    if time.time() < cache_item['expires_at']:
                        return cache_item['value']
                    else:
                        # 过期，删除
                        del self._memory_cache[key]
            
            return None
        except Exception as e:
            logger.error(f"缓存获取失败: {e}")
            raise CacheManagerError(f"缓存获取失败: {e}")
    
    async def set(self, key: str, value: Any, ttl: int = None) -> bool:
        """异步设置缓存值"""
        try:
            ttl = ttl or settings.DEFAULT_CACHE_TTL
            expires_at = time.time() + ttl
            
            # 尝试使用Redis
            if self._redis_client:
                import asyncio
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(
                    None,
                    self._redis_client.setex,
                    key,
                    ttl,
                    json.dumps(value, ensure_ascii=False)
                )
                return True
            
            # 回退到内存缓存
            with self._lock:
                self._memory_cache[key] = {
                    'value': value,
                    'expires_at': expires_at
                }
            
            return True
        except Exception as e:
            logger.error(f"缓存设置失败: {e}")
            raise CacheManagerError(f"缓存设置失败: {e}")
    
    async def delete(self, key: str) -> bool:
        """异步删除缓存"""
        try:
            # 尝试使用Redis
            if self._redis_client:
                import asyncio
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(None, self._redis_client.delete, key)
            
            # 同时删除内存缓存
            with self._lock:
                if key in self._memory_cache:
                    del self._memory_cache[key]
            
            return True
        except Exception as e:
            logger.error(f"缓存删除失败: {e}")
            raise CacheManagerError(f"缓存删除失败: {e}")
    
    async def clear(self) -> bool:
        """异步清空所有缓存"""
        try:
            # 尝试使用Redis
            if self._redis_client:
                import asyncio
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(None, self._redis_client.flushdb)
            
            # 清空内存缓存
            with self._lock:
                self._memory_cache.clear()
            
            return True
        except Exception as e:
            logger.error(f"缓存清空失败: {e}")
            raise CacheManagerError(f"缓存清空失败: {e}")
    
    async def exists(self, key: str) -> bool:
        """异步检查缓存是否存在"""
        try:
            # 优先使用Redis
            if self._redis_client:
                import asyncio
                loop = asyncio.get_event_loop()
                return bool(await loop.run_in_executor(None, self._redis_client.exists, key))
            
            # 回退到内存缓存
            with self._lock:
                if key in self._memory_cache:
                    cache_item = self._memory_cache[key]
                    return time.time() < cache_item['expires_at']
            
            return False
        except Exception as e:
            logger.error(f"缓存检查失败: {e}")
            raise CacheManagerError(f"缓存检查失败: {e}")
    
    async def get_ttl(self, key: str) -> Optional[int]:
        """异步获取缓存剩余时间"""
        try:
            # 优先使用Redis
            if self._redis_client:
                import asyncio
                loop = asyncio.get_event_loop()
                return await loop.run_in_executor(None, self._redis_client.ttl, key)
            
            # 回退到内存缓存
            with self._lock:
                if key in self._memory_cache:
                    cache_item = self._memory_cache[key]
                    remaining = cache_item['expires_at'] - time.time()
                    return max(0, int(remaining))
            
            return None
        except Exception as e:
            logger.error(f"获取TTL失败: {e}")
            raise CacheManagerError(f"获取TTL失败: {e}")
    
    async def increment(self, key: str, amount: int = 1) -> Optional[int]:
        """异步递增计数器"""
        try:
            # 优先使用Redis
            if self._redis_client:
                import asyncio
                loop = asyncio.get_event_loop()
                return await loop.run_in_executor(None, self._redis_client.incr, key, amount)
            
            # 回退到内存缓存
            with self._lock:
                current = self._memory_cache.get(key, {}).get('value', 0)
                new_value = current + amount
                self._memory_cache[key] = {
                    'value': new_value,
                    'expires_at': time.time() + settings.DEFAULT_CACHE_TTL
                }
                return new_value
        except Exception as e:
            logger.error(f"递增操作失败: {e}")
            raise CacheManagerError(f"递增操作失败: {e}")
    
    async def get_stats(self) -> Dict[str, Any]:
        """异步获取缓存统计信息"""
        try:
            stats = {
                'backend': 'redis' if self._redis_client else 'memory',
                'memory_cache_size': len(self._memory_cache)
            }
            
            if self._redis_client:
                import asyncio
                loop = asyncio.get_event_loop()
                info = await loop.run_in_executor(None, self._redis_client.info)
                stats.update({
                    'redis_connected_clients': info.get('connected_clients', 0),
                    'redis_used_memory': info.get('used_memory_human', '0B'),
                    'redis_keyspace_hits': info.get('keyspace_hits', 0),
                    'redis_keyspace_misses': info.get('keyspace_misses', 0)
                })
            
            return stats
        except Exception as e:
            logger.error(f"获取统计信息失败: {e}")
            raise CacheManagerError(f"获取统计信息失败: {e}")
    
    async def ping(self) -> bool:
        """异步检查缓存连接状态"""
        try:
            # 优先使用Redis
            if self._redis_client:
                import asyncio
                loop = asyncio.get_event_loop()
                return await loop.run_in_executor(None, self._redis_client.ping)
            
            # 内存缓存总是可用的
            return True
        except Exception as e:
            logger.error(f"缓存连接检查失败: {e}")
            return False

# 异步缓存管理器实例
async_cache_manager = AsyncCacheManager()