"""
性能优化器
提供缓存、线程池、监控等性能优化功能
"""

import time
import threading
import logging
import psutil
import os
from typing import Dict, Any, List, Callable, Optional, Union
from dataclasses import dataclass
from functools import wraps
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict, deque
import hashlib
import json

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class ResourceUsage:
    """资源使用情况"""
    cpu_percent: float
    memory_percent: float
    memory_mb: float
    disk_usage_percent: float
    timestamp: float


class PerformanceMonitor:
    """性能监控器"""
    
    def __init__(self, max_history: int = 1000):
        """初始化性能监控器
        
        Args:
            max_history: 最大历史记录数
        """
        self.max_history = max_history
        self.metrics_history = deque(maxlen=max_history)
        self.operation_stats = defaultdict(list)
        self.start_time = time.time()
        self._lock = threading.Lock()
    
    def record_metric(self, operation: str, value: float, unit: str = "ms", metadata: Dict[str, Any] = None):
        """记录性能指标
        
        Args:
            operation: 操作名称
            value: 指标值
            unit: 单位
            metadata: 元数据
        """
        with self._lock:
            metric = {
                'operation': operation,
                'value': value,
                'unit': unit,
                'timestamp': time.time(),
                'metadata': metadata or {}
            }
            
            self.metrics_history.append(metric)
            self.operation_stats[operation].append(metric)
    
    def get_current_resource_usage(self) -> ResourceUsage:
        """获取当前资源使用情况
        
        Returns:
            ResourceUsage: 资源使用情况
        """
        try:
            # CPU使用率
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # 内存使用情况
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            memory_mb = memory.used / (1024 * 1024)
            
            # 磁盘使用情况
            disk = psutil.disk_usage('/')
            disk_usage_percent = disk.used / disk.total * 100
            
            return ResourceUsage(
                cpu_percent=cpu_percent,
                memory_percent=memory_percent,
                memory_mb=memory_mb,
                disk_usage_percent=disk_usage_percent,
                timestamp=time.time()
            )
        except Exception as e:
            logger.error(f"获取资源使用情况失败: {e}")
            return ResourceUsage(0, 0, 0, 0, time.time())
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """获取性能统计信息
        
        Returns:
            Dict: 性能统计信息
        """
        with self._lock:
            total_metrics = len(self.metrics_history)
            
            # 操作统计
            operation_stats = {}
            for operation, metrics in self.operation_stats.items():
                if metrics:
                    values = [m['value'] for m in metrics]
                    operation_stats[operation] = {
                        'count': len(metrics),
                        'total': sum(values),
                        'average': sum(values) / len(values),
                        'min': min(values),
                        'max': max(values),
                        'latest': metrics[-1]['value']
                    }
            
            # 时间统计
            uptime = time.time() - self.start_time
            
            return {
                'total_metrics': total_metrics,
                'operation_stats': operation_stats,
                'uptime_seconds': uptime,
                'current_resource_usage': self.get_current_resource_usage().__dict__
            }
    
    def clear_metrics(self):
        """清空所有指标"""
        with self._lock:
            self.metrics_history.clear()
            self.operation_stats.clear()
            logger.info("性能指标已清空")


class SimpleCache:
    """简单缓存实现"""
    
    def __init__(self, max_size: int = 1000, default_ttl: int = 300):
        """初始化缓存
        
        Args:
            max_size: 最大缓存条目数
            default_ttl: 默认TTL（秒）
        """
        self.max_size = max_size
        self.default_ttl = default_ttl
        self.cache = {}
        self.access_times = {}
        self._lock = threading.RLock()
    
    def _generate_key(self, func_name: str, args: tuple, kwargs: dict) -> str:
        """生成缓存键
        
        Args:
            func_name: 函数名
            args: 位置参数
            kwargs: 关键字参数
            
        Returns:
            str: 缓存键
        """
        key_data = {
            'func': func_name,
            'args': args,
            'kwargs': kwargs
        }
        key_str = json.dumps(key_data, sort_keys=True, default=str)
        return hashlib.md5(key_str.encode()).hexdigest()
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存值
        
        Args:
            key: 缓存键
            
        Returns:
            Any: 缓存值，不存在或过期返回None
        """
        with self._lock:
            if key in self.cache:
                entry = self.cache[key]
                if time.time() - entry['timestamp'] < entry['ttl']:
                    self.access_times[key] = time.time()
                    return entry['value']
                else:
                    # 过期，删除
                    del self.cache[key]
                    if key in self.access_times:
                        del self.access_times[key]
            return None
    
    def set(self, key: str, value: Any, ttl: int = None) -> bool:
        """设置缓存值
        
        Args:
            key: 缓存键
            value: 缓存值
            ttl: 生存时间（秒）
            
        Returns:
            bool: 设置是否成功
        """
        with self._lock:
            # 检查缓存大小
            if len(self.cache) >= self.max_size and key not in self.cache:
                # 删除最久未访问的条目
                oldest_key = min(self.access_times.keys(), key=lambda k: self.access_times[k])
                del self.cache[oldest_key]
                del self.access_times[oldest_key]
            
            # 设置新值
            self.cache[key] = {
                'value': value,
                'timestamp': time.time(),
                'ttl': ttl or self.default_ttl
            }
            self.access_times[key] = time.time()
            
            return True
    
    def clear(self):
        """清空缓存"""
        with self._lock:
            self.cache.clear()
            self.access_times.clear()
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息
        
        Returns:
            Dict: 缓存统计信息
        """
        with self._lock:
            total_entries = len(self.cache)
            expired_entries = sum(
                1 for entry in self.cache.values()
                if time.time() - entry['timestamp'] >= entry['ttl']
            )
            
            # 计算缓存大小（估算）
            cache_size_mb = sum(
                len(str(entry['value'])) for entry in self.cache.values()
            ) / (1024 * 1024)
            
            return {
                'entry_count': total_entries,
                'expired_entries': expired_entries,
                'hit_rate': getattr(self, '_hit_count', 0) / max(getattr(self, '_total_count', 1), 1),
                'cache_size_mb': cache_size_mb
            }


class PerformanceOptimizer:
    """性能优化器"""
    
    def __init__(self, max_workers: int = 4, cache_size: int = 1000):
        """初始化性能优化器
        
        Args:
            max_workers: 最大工作线程数
            cache_size: 缓存大小
        """
        self.max_workers = max_workers
        self.thread_pool = None
        self.monitor = PerformanceMonitor()
        self.cache = SimpleCache(max_size=cache_size)
        self._started = False
        self._lock = threading.Lock()
        
        logger.info(f"性能优化器初始化完成，最大工作线程: {max_workers}, 缓存大小: {cache_size}")
    
    def start_optimization(self):
        """启动性能优化"""
        with self._lock:
            if self._started:
                return
            
            self.thread_pool = ThreadPoolExecutor(max_workers=self.max_workers)
            self._started = True
            
            logger.info("性能优化器已启动")
    
    def stop_optimization(self):
        """停止性能优化"""
        with self._lock:
            if not self._started:
                return
            
            if self.thread_pool:
                self.thread_pool.shutdown(wait=True)
                self.thread_pool = None
            
            self._started = False
            
            logger.info("性能优化器已停止")
    
    def is_started(self) -> bool:
        """检查是否已启动
        
        Returns:
            bool: 是否已启动
        """
        return self._started
    
    def cache_decorator(self, ttl: int = None, key_func: Callable = None):
        """缓存装饰器
        
        Args:
            ttl: 缓存TTL（秒）
            key_func: 自定义键生成函数
            
        Returns:
            Callable: 装饰器函数
        """
        def decorator(func):
            @wraps(func)
            def wrapper(*args, **kwargs):
                # 生成缓存键
                if key_func:
                    cache_key = key_func(*args, **kwargs)
                else:
                    cache_key = self.cache._generate_key(func.__name__, args, kwargs)
                
                # 尝试从缓存获取
                cached_value = self.cache.get(cache_key)
                if cached_value is not None:
                    return cached_value
                
                # 执行函数并缓存结果
                result = func(*args, **kwargs)
                self.cache.set(cache_key, result, ttl)
                
                return result
            
            return wrapper
        return decorator
    
    def submit_task(self, func: Callable, *args, **kwargs):
        """提交任务到线程池
        
        Args:
            func: 要执行的函数
            *args: 位置参数
            **kwargs: 关键字参数
            
        Returns:
            Future: 任务Future对象
        """
        if not self._started or not self.thread_pool:
            raise RuntimeError("性能优化器未启动")
        
        return self.thread_pool.submit(func, *args, **kwargs)
    
    def get_optimization_stats(self) -> Dict[str, Any]:
        """获取优化统计信息
        
        Returns:
            Dict: 优化统计信息
        """
        return {
            'started': self._started,
            'max_workers': self.max_workers,
            'active_threads': threading.active_count(),
            'monitor_stats': self.monitor.get_performance_stats(),
            'cache_stats': self.cache.get_cache_stats(),
            'thread_pool_stats': {
                'max_workers': self.max_workers,
                'active': self.thread_pool._threads.__len__() if self.thread_pool else 0
            }
        }
    
    def clear_cache(self):
        """清空缓存"""
        self.cache.clear()
        logger.info("缓存已清空")
    
    def clear_metrics(self):
        """清空性能指标"""
        self.monitor.clear_metrics()
        logger.info("性能指标已清空")
    
    def reset(self):
        """重置优化器"""
        self.clear_cache()
        self.clear_metrics()
        logger.info("性能优化器已重置")


# 全局性能优化器实例
_performance_optimizer = None


def get_performance_optimizer() -> PerformanceOptimizer:
    """获取全局性能优化器实例
    
    Returns:
        PerformanceOptimizer: 性能优化器实例
    """
    global _performance_optimizer
    if _performance_optimizer is None:
        _performance_optimizer = PerformanceOptimizer()
    return _performance_optimizer


# 使用示例
if __name__ == "__main__":
    # 创建性能优化器
    optimizer = PerformanceOptimizer(max_workers=2, cache_size=100)
    optimizer.start_optimization()
    
    # 测试缓存装饰器
    @optimizer.cache_decorator(ttl=60)
    def expensive_function(x):
        time.sleep(0.1)  # 模拟耗时操作
        return x * 2
    
    # 第一次调用（执行函数）
    start_time = time.time()
    result1 = expensive_function(5)
    first_time = time.time() - start_time
    
    # 第二次调用（从缓存获取）
    start_time = time.time()
    result2 = expensive_function(5)
    second_time = time.time() - start_time
    
    print(f"第一次调用: {result1}, 耗时: {first_time:.3f}s")
    print(f"第二次调用: {result2}, 耗时: {second_time:.3f}s")
    
    # 记录性能指标
    optimizer.monitor.record_metric("test_operation", 123.45, "ms", {"test": True})
    
    # 获取统计信息
    stats = optimizer.get_optimization_stats()
    print(f"缓存命中率: {stats['cache_stats']['hit_rate']:.2f}")
    print(f"总指标数: {stats['monitor_stats']['total_metrics']}")
    
    # 停止优化器
    optimizer.stop_optimization()