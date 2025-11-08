"""
核心通信模块 - 提供服务间通信、事件发布订阅、消息队列等基础通信能力
"""

from .bus import ServiceBus
from .queue import MessageQueue
from .lock import DistributedLock

__all__ = [
    'ServiceBus',
    'MessageQueue', 
    'DistributedLock'
]