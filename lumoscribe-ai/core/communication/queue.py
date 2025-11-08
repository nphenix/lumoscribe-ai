"""
消息队列 - 提供异步消息处理功能
"""

import json
import asyncio
from typing import Any, Dict, Optional, Callable, List
from datetime import datetime
import logging

try:
    import redis.asyncio as redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False


class MessageQueue:
    """消息队列 - 基于Redis的异步消息处理系统"""
    
    def __init__(self, redis_url: str):
        self.redis_url = redis_url
        self.logger = logging.getLogger(__name__)
        self._redis_client = None
        self._consumers = {}
        self._running = False
        
    async def _get_redis_client(self):
        """获取Redis客户端"""
        if self._redis_client is None:
            if not REDIS_AVAILABLE:
                raise ImportError("redis package is required for MessageQueue")
            self._redis_client = await redis.from_url(self.redis_url)
        return self._redis_client
    
    async def publish(self, queue_name: str, message: Dict[str, Any], priority: int = 0):
        """发布消息到队列"""
        try:
            client = await self._get_redis_client()
            
            # 创建消息对象
            message_data = {
                "id": f"{queue_name}_{datetime.utcnow().timestamp()}",
                "queue": queue_name,
                "message": message,
                "priority": priority,
                "timestamp": datetime.utcnow().isoformat(),
                "attempts": 0
            }
            
            # 根据优先级选择队列
            if priority > 0:
                queue_key = f"queue:{queue_name}:high"
            else:
                queue_key = f"queue:{queue_name}:normal"
            
            # 将消息添加到队列头部（高优先级在前）
            await client.lpush(queue_key, json.dumps(message_data))
            
            self.logger.debug(f"发布消息到队列 {queue_name}, 优先级: {priority}")
        except Exception as e:
            self.logger.error(f"发布消息失败: {e}")
            raise
    
    async def consume(self, queue_name: str, callback: Callable, batch_size: int = 1, timeout: int = 1000):
        """消费队列消息"""
        try:
            if queue_name not in self._consumers:
                self._consumers[queue_name] = {
                    "callback": callback,
                    "batch_size": batch_size,
                    "timeout": timeout
                }
                
                # 启动消费者任务
                if not self._running:
                    self._running = True
                    asyncio.create_task(self._start_consuming())
            
            self.logger.info(f"注册消费者: {queue_name}, 批处理大小: {batch_size}")
        except Exception as e:
            self.logger.error(f"注册消费者失败: {e}")
            raise
    
    async def _start_consuming(self):
        """开始消费消息"""
        while self._running:
            try:
                for queue_name, consumer_info in self._consumers.items():
                    await self._process_queue(queue_name, consumer_info)
                
                # 短暂休眠避免CPU占用过高
                await asyncio.sleep(0.1)
            except Exception as e:
                self.logger.error(f"消费消息失败: {e}")
                await asyncio.sleep(1)
    
    async def _process_queue(self, queue_name: str, consumer_info: Dict[str, Any]):
        """处理单个队列"""
        try:
            client = await self._get_redis_client()
            callback = consumer_info["callback"]
            batch_size = consumer_info["batch_size"]
            timeout = consumer_info["timeout"]
            
            # 优先处理高优先级队列
            high_queue = f"queue:{queue_name}:high"
            normal_queue = f"queue:{queue_name}:normal"
            
            messages = []
            
            # 先从高优先级队列获取消息
            for _ in range(batch_size):
                message_data = await client.brpop(high_queue, timeout=timeout//1000)
                if message_data:
                    messages.append(json.loads(message_data[1]))
                else:
                    break
            
            # 如果高优先级队列没有消息，从普通队列获取
            if len(messages) < batch_size:
                remaining = batch_size - len(messages)
                for _ in range(remaining):
                    message_data = await client.brpop(normal_queue, timeout=timeout//1000)
                    if message_data:
                        messages.append(json.loads(message_data[1]))
                    else:
                        break
            
            # 处理消息
            for message in messages:
                try:
                    await callback(message)
                    self.logger.debug(f"消息处理成功: {message['id']}")
                except Exception as e:
                    self.logger.error(f"消息处理失败: {message['id']}, 错误: {e}")
                    # 可以在这里实现重试逻辑
                    
        except Exception as e:
            self.logger.error(f"处理队列 {queue_name} 失败: {e}")
    
    async def get_queue_size(self, queue_name: str) -> Dict[str, int]:
        """获取队列大小"""
        try:
            client = await self._get_redis_client()
            high_queue = f"queue:{queue_name}:high"
            normal_queue = f"queue:{queue_name}:normal"
            
            high_size = await client.llen(high_queue)
            normal_size = await client.llen(normal_queue)
            
            return {
                "high_priority": high_size,
                "normal_priority": normal_size,
                "total": high_size + normal_size
            }
        except Exception as e:
            self.logger.error(f"获取队列大小失败: {e}")
            return {"high_priority": 0, "normal_priority": 0, "total": 0}
    
    async def clear_queue(self, queue_name: str):
        """清空队列"""
        try:
            client = await self._get_redis_client()
            high_queue = f"queue:{queue_name}:high"
            normal_queue = f"queue:{queue_name}:normal"
            
            await client.delete(high_queue)
            await client.delete(normal_queue)
            
            self.logger.info(f"清空队列: {queue_name}")
        except Exception as e:
            self.logger.error(f"清空队列失败: {e}")
    
    async def ping(self) -> bool:
        """检查连接状态"""
        try:
            client = await self._get_redis_client()
            await client.ping()
            return True
        except Exception as e:
            self.logger.error(f"MessageQueue ping失败: {e}")
            return False
    
    async def close(self):
        """关闭连接"""
        try:
            self._running = False
            if self._redis_client:
                await self._redis_client.close()
        except Exception as e:
            self.logger.error(f"关闭MessageQueue连接失败: {e}")