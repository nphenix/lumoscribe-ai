"""
服务通信管理器 - 集成Phase 1通信系统
提供服务间通信、事件发布订阅、消息队列等基础通信能力
"""

from typing import Any, Dict, Optional, Callable
import json
import asyncio
from datetime import datetime
import logging

# Phase 1基础设施集成
from core.logger import get_logger
from core.cache.manager import CacheManager
from core.exceptions import LumoscribeException

# Phase 1通信系统集成
from core.communication.bus import ServiceBus
from core.communication.queue import MessageQueue
from core.communication.lock import DistributedLock


class ServiceCommunication:
    """服务通信管理器 - 集成Phase 1通信系统"""
    
    def __init__(self, redis_url: str):
        # 直接复用Phase 1的服务总线
        self.service_bus = ServiceBus(redis_url)
        self.message_queue = MessageQueue(redis_url)
        self.distributed_lock = DistributedLock(redis_url)
        
        # 初始化日志
        self.logger = get_logger(self.__class__.__name__)
        self.logger.info("服务通信管理器初始化完成")
    
    # 事件发布订阅
    async def publish_template_event(self, event_type: str, template_id: str, data: Dict[str, Any]):
        """发布模板相关事件"""
        await self.service_bus.publish(f"template.{event_type}", {
            "template_id": template_id,
            "data": data,
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": event_type
        })
        self.logger.info(f"发布模板事件: {event_type}, 模板ID: {template_id}")
    
    async def publish_document_event(self, event_type: str, document_id: str, status: str, result: Dict[str, Any] = None):
        """发布文档相关事件"""
        await self.service_bus.publish(f"document.{event_type}", {
            "document_id": document_id,
            "status": status,
            "result": result,
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": event_type
        })
        self.logger.info(f"发布文档事件: {event_type}, 文档ID: {document_id}, 状态: {status}")
    
    async def publish_workflow_event(self, event_type: str, workflow_id: str, step: str, data: Dict[str, Any]):
        """发布工作流相关事件"""
        await self.service_bus.publish(f"workflow.{event_type}", {
            "workflow_id": workflow_id,
            "step": step,
            "data": data,
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": event_type
        })
        self.logger.info(f"发布工作流事件: {event_type}, 工作流ID: {workflow_id}, 步骤: {step}")
    
    # 消息队列操作
    async def send_message(self, queue_name: str, message: Dict[str, Any], priority: int = 0):
        """发送消息到队列"""
        await self.message_queue.publish(queue_name, message, priority=priority)
        self.logger.debug(f"发送消息到队列: {queue_name}, 优先级: {priority}")
    
    async def receive_messages(self, queue_name: str, callback: Callable, batch_size: int = 1, timeout: int = 1000):
        """从队列接收消息"""
        await self.message_queue.consume(queue_name, callback, batch_size=batch_size, timeout=timeout)
        self.logger.debug(f"开始消费队列: {queue_name}, 批处理大小: {batch_size}")
    
    # 分布式锁操作
    async def acquire_lock(self, lock_key: str, timeout: int = 30, retry_delay: float = 0.1) -> Optional[str]:
        """获取分布式锁"""
        lock_id = await self.distributed_lock.acquire(lock_key, timeout=timeout, retry_delay=retry_delay)
        if lock_id:
            self.logger.debug(f"获取分布式锁成功: {lock_key}")
        else:
            self.logger.warning(f"获取分布式锁失败: {lock_key}")
        return lock_id
    
    async def release_lock(self, lock_key: str, lock_id: str) -> bool:
        """释放分布式锁"""
        result = await self.distributed_lock.release(lock_key, lock_id)
        if result:
            self.logger.debug(f"释放分布式锁成功: {lock_key}")
        else:
            self.logger.warning(f"释放分布式锁失败: {lock_key}")
        return result
    
    # 服务发现和注册
    async def register_service(self, service_name: str, service_info: Dict[str, Any], ttl: int = 60):
        """注册服务"""
        service_key = f"service:{service_name}"
        await self.service_bus.publish("service.register", {
            "service_name": service_name,
            "service_info": service_info,
            "timestamp": datetime.utcnow().isoformat()
        })
        self.logger.info(f"服务注册: {service_name}")
    
    async def get_service_info(self, service_name: str) -> Optional[Dict[str, Any]]:
        """获取服务信息"""
        service_key = f"service:{service_name}"
        # 这里可以实现服务发现逻辑
        # 暂时返回None，后续可以集成服务注册中心
        return None
    
    # 健康检查
    async def health_check(self) -> Dict[str, Any]:
        """通信系统健康检查"""
        try:
            # 检查服务总线
            bus_healthy = await self.service_bus.ping()
            
            # 检查消息队列
            queue_healthy = await self.message_queue.ping()
            
            # 检查分布式锁
            lock_healthy = await self.distributed_lock.ping()
            
            return {
                "service": self.__class__.__name__,
                "status": "healthy",
                "bus_healthy": bus_healthy,
                "queue_healthy": queue_healthy,
                "lock_healthy": lock_healthy,
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        except Exception as e:
            self.logger.error(f"通信系统健康检查失败: {e}")
            return {
                "service": self.__class__.__name__,
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }


class EventSubscriber:
    """事件订阅者管理器"""
    
    def __init__(self, service_communication: ServiceCommunication):
        self.service_communication = service_communication
        self.subscriptions = {}
        self.logger = get_logger(self.__class__.__name__)
    
    async def subscribe(self, event_pattern: str, callback: Callable):
        """订阅事件"""
        if event_pattern not in self.subscriptions:
            self.subscriptions[event_pattern] = []
        
        self.subscriptions[event_pattern].append(callback)
        self.logger.info(f"订阅事件模式: {event_pattern}")
    
    async def unsubscribe(self, event_pattern: str, callback: Callable):
        """取消订阅事件"""
        if event_pattern in self.subscriptions:
            if callback in self.subscriptions[event_pattern]:
                self.subscriptions[event_pattern].remove(callback)
                self.logger.info(f"取消订阅事件模式: {event_pattern}")
    
    async def handle_event(self, event_type: str, event_data: Dict[str, Any]):
        """处理事件"""
        # 查找匹配的订阅模式
        for pattern, callbacks in self.subscriptions.items():
            if self._matches_pattern(event_type, pattern):
                for callback in callbacks:
                    try:
                        await callback(event_type, event_data)
                    except Exception as e:
                        self.logger.error(f"事件处理回调失败: {e}")
    
    def _matches_pattern(self, event_type: str, pattern: str) -> bool:
        """检查事件类型是否匹配模式"""
        import fnmatch
        return fnmatch.fnmatch(event_type, pattern)


class MessageProcessor:
    """消息处理器"""
    
    def __init__(self, service_communication: ServiceCommunication):
        self.service_communication = service_communication
        self.processors = {}
        self.logger = get_logger(self.__class__.__name__)
    
    def register_processor(self, queue_name: str, processor: Callable):
        """注册消息处理器"""
        self.processors[queue_name] = processor
        self.logger.info(f"注册消息处理器: {queue_name}")
    
    async def process_message(self, queue_name: str, message: Dict[str, Any]) -> bool:
        """处理消息"""
        if queue_name in self.processors:
            try:
                result = await self.processors[queue_name](message)
                self.logger.info(f"消息处理成功: {queue_name}")
                return True
            except Exception as e:
                self.logger.error(f"消息处理失败: {queue_name}, 错误: {e}")
                return False
        else:
            self.logger.warning(f"未找到消息处理器: {queue_name}")
            return False


# 通用事件回调函数
async def default_event_callback(event_type: str, event_data: Dict[str, Any]):
    """默认事件回调"""
    logger = get_logger("default_event_callback")
    logger.info(f"收到事件: {event_type}, 数据: {event_data}")


async def default_message_callback(message: Dict[str, Any]):
    """默认消息回调"""
    logger = get_logger("default_message_callback")
    logger.info(f"收到消息: {message}")
    return True