"""
分布式锁 - 提供分布式环境下的锁机制
"""

import uuid
import asyncio
from typing import Optional
import logging

try:
    import redis.asyncio as redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False


class DistributedLock:
    """分布式锁 - 基于Redis的分布式锁实现"""
    
    def __init__(self, redis_url: str):
        self.redis_url = redis_url
        self.logger = logging.getLogger(__name__)
        self._redis_client = None
        self._locks = {}  # 存储当前持有的锁
        
    async def _get_redis_client(self):
        """获取Redis客户端"""
        if self._redis_client is None:
            if not REDIS_AVAILABLE:
                raise ImportError("redis package is required for DistributedLock")
            self._redis_client = await redis.from_url(self.redis_url)
        return self._redis_client
    
    async def acquire(self, lock_key: str, timeout: int = 30, retry_delay: float = 0.1) -> Optional[str]:
        """获取分布式锁"""
        try:
            client = await self._get_redis_client()
            lock_id = str(uuid.uuid4())
            
            # 计算锁的过期时间
            expire_time = timeout
            
            start_time = asyncio.get_event_loop().time()
            
            while True:
                # 尝试获取锁
                result = await client.set(
                    f"lock:{lock_key}",
                    lock_id,
                    nx=True,  # 只在键不存在时设置
                    ex=expire_time  # 设置过期时间
                )
                
                if result:
                    # 成功获取锁
                    self._locks[lock_key] = lock_id
                    self.logger.debug(f"获取分布式锁成功: {lock_key}, 锁ID: {lock_id}")
                    return lock_id
                
                # 检查是否超时
                current_time = asyncio.get_event_loop().time()
                if current_time - start_time > timeout:
                    self.logger.warning(f"获取分布式锁超时: {lock_key}")
                    return None
                
                # 等待后重试
                await asyncio.sleep(retry_delay)
                
        except Exception as e:
            self.logger.error(f"获取分布式锁失败: {e}")
            return None
    
    async def release(self, lock_key: str, lock_id: str) -> bool:
        """释放分布式锁"""
        try:
            client = await self._get_redis_client()
            
            # 使用Lua脚本确保原子性操作
            lua_script = """
            if redis.call("get", KEYS[1]) == ARGV[1] then
                return redis.call("del", KEYS[1])
            else
                return 0
            end
            """
            
            result = await client.eval(
                lua_script,
                1,  # 键的数量
                f"lock:{lock_key}",  # 键
                lock_id  # 参数
            )
            
            if result:
                # 成功释放锁
                if lock_key in self._locks:
                    del self._locks[lock_key]
                self.logger.debug(f"释放分布式锁成功: {lock_key}, 锁ID: {lock_id}")
                return True
            else:
                # 锁不存在或不属于当前进程
                self.logger.warning(f"释放分布式锁失败: {lock_key}, 锁ID: {lock_id}")
                return False
                
        except Exception as e:
            self.logger.error(f"释放分布式锁失败: {e}")
            return False
    
    async def is_locked(self, lock_key: str) -> bool:
        """检查锁是否存在"""
        try:
            client = await self._get_redis_client()
            result = await client.exists(f"lock:{lock_key}")
            return bool(result)
        except Exception as e:
            self.logger.error(f"检查锁状态失败: {e}")
            return False
    
    async def get_lock_info(self, lock_key: str) -> Optional[dict]:
        """获取锁信息"""
        try:
            client = await self._get_redis_client()
            lock_id = await client.get(f"lock:{lock_key}")
            
            if lock_id:
                ttl = await client.ttl(f"lock:{lock_key}")
                return {
                    "lock_key": lock_key,
                    "lock_id": lock_id.decode('utf-8') if isinstance(lock_id, bytes) else lock_id,
                    "ttl": ttl,
                    "is_owner": lock_key in self._locks and self._locks[lock_key] == lock_id
                }
            else:
                return None
                
        except Exception as e:
            self.logger.error(f"获取锁信息失败: {e}")
            return None
    
    async def force_release(self, lock_key: str) -> bool:
        """强制释放锁（谨慎使用）"""
        try:
            client = await self._get_redis_client()
            result = await client.delete(f"lock:{lock_key}")
            
            if result:
                if lock_key in self._locks:
                    del self._locks[lock_key]
                self.logger.warning(f"强制释放分布式锁: {lock_key}")
                return True
            else:
                return False
                
        except Exception as e:
            self.logger.error(f"强制释放锁失败: {e}")
            return False
    
    async def extend_lock(self, lock_key: str, lock_id: str, extend_time: int = 30) -> bool:
        """延长锁的过期时间"""
        try:
            client = await self._get_redis_client()
            
            # 使用Lua脚本确保原子性操作
            lua_script = """
            if redis.call("get", KEYS[1]) == ARGV[1] then
                return redis.call("expire", KEYS[1], ARGV[2])
            else
                return 0
            end
            """
            
            result = await client.eval(
                lua_script,
                1,  # 键的数量
                f"lock:{lock_key}",  # 键
                lock_id,  # 参数1：锁ID
                extend_time  # 参数2：延长的时间
            )
            
            if result:
                self.logger.debug(f"延长锁过期时间成功: {lock_key}, 延长: {extend_time}秒")
                return True
            else:
                self.logger.warning(f"延长锁过期时间失败: {lock_key}")
                return False
                
        except Exception as e:
            self.logger.error(f"延长锁过期时间失败: {e}")
            return False
    
    async def ping(self) -> bool:
        """检查连接状态"""
        try:
            client = await self._get_redis_client()
            await client.ping()
            return True
        except Exception as e:
            self.logger.error(f"DistributedLock ping失败: {e}")
            return False
    
    async def close(self):
        """关闭连接并清理所有锁"""
        try:
            # 释放所有持有的锁
            for lock_key, lock_id in list(self._locks.items()):
                await self.release(lock_key, lock_id)
            
            if self._redis_client:
                await self._redis_client.close()
                
        except Exception as e:
            self.logger.error(f"关闭DistributedLock连接失败: {e}")
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()