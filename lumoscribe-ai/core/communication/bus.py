"""
服务总线 - 提供事件发布订阅功能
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


class ServiceBus:
    """服务总线 - 基于Redis的事件发布订阅系统"""
    
    def __init__(self, redis_url: str):
        self.redis_url = redis_url
        self.logger = logging.getLogger(__name__)
        self._redis_client = None
        self._pubsub = None
        self._subscribers = {}
        self._running = False
        
    async def _get_redis_client(self):
        """获取Redis客户端"""
        if self._redis_client is None:
            if not REDIS_AVAILABLE:
                raise ImportError("redis package is required for ServiceBus")
            self._redis_client = await redis.from_url(self.redis_url)
        return self._redis_client
    
    async def publish(self, channel: str, message: Dict[str, Any]):
        """发布消息到频道"""
        try:
            client = await self._get_redis_client()
            message_data = {
                "channel": channel,
                "message": message,
                "timestamp": datetime.utcnow().isoformat()
            }
            await client.publish(channel, json.dumps(message_data))
            self.logger.debug(f"发布消息到频道 {channel}: {message}")
        except Exception as e:
            self.logger.error(f"发布消息失败: {e}")
            raise
    
    async def subscribe(self, channel: str, callback: Callable):
        """订阅频道"""
        try:
            if channel not in self._subscribers:
                self._subscribers[channel] = []
            
            self._subscribers[channel].append(callback)
            self.logger.info(f"订阅频道: {channel}")
            
            # 如果还没有开始监听，启动监听
            if not self._running:
                await self._start_listening()
        except Exception as e:
            self.logger.error(f"订阅频道失败: {e}")
            raise
    
    async def unsubscribe(self, channel: str, callback: Callable):
        """取消订阅频道"""
        try:
            if channel in self._subscribers:
                if callback in self._subscribers[channel]:
                    self._subscribers[channel].remove(callback)
                    self.logger.info(f"取消订阅频道: {channel}")
        except Exception as e:
            self.logger.error(f"取消订阅频道失败: {e}")
    
    async def _start_listening(self):
        """开始监听消息"""
        if self._running:
            return
            
        self._running = True
        client = await self._get_redis_client()
        self._pubsub = client.pubsub()
        
        # 订阅所有频道
        for channel in self._subscribers.keys():
            await self._pubsub.subscribe(channel)
        
        # 启动监听任务
        asyncio.create_task(self._listen_messages())
    
    async def _listen_messages(self):
        """监听消息"""
        try:
            async for message in self._pubsub.listen():
                if message['type'] == 'message':
                    channel = message['channel'].decode('utf-8')
                    data = json.loads(message['data'].decode('utf-8'))
                    
                    # 调用所有订阅者
                    if channel in self._subscribers:
                        for callback in self._subscribers[channel]:
                            try:
                                await callback(channel, data['message'])
                            except Exception as e:
                                self.logger.error(f"回调执行失败: {e}")
        except Exception as e:
            self.logger.error(f"监听消息失败: {e}")
        finally:
            self._running = False
    
    async def ping(self) -> bool:
        """检查连接状态"""
        try:
            client = await self._get_redis_client()
            await client.ping()
            return True
        except Exception as e:
            self.logger.error(f"ServiceBus ping失败: {e}")
            return False
    
    async def close(self):
        """关闭连接"""
        try:
            if self._pubsub:
                await self._pubsub.close()
            if self._redis_client:
                await self._redis_client.close()
            self._running = False
        except Exception as e:
            self.logger.error(f"关闭ServiceBus连接失败: {e}")