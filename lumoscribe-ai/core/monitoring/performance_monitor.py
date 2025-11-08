#!/usr/bin/env python3
"""
Lumoscribe AI - 性能监控系统
基于Phase 1架构设计的性能监控和指标收集
"""

import time
import json
import asyncio
import logging
from typing import Dict, Any, Optional, List, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque
from threading import Lock
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from core.config import settings
from core.cache.enhanced_manager import enhanced_cache_manager

logger = logging.getLogger(__name__)

class MetricType(Enum):
    """指标类型"""
    REQUEST_COUNT = "request_count"
    REQUEST_DURATION = "request_duration"
    ERROR_COUNT = "error_count"
    CACHE_HIT_RATE = "cache_hit_rate"
    DATABASE_QUERY_TIME = "database_query_time"
    MEMORY_USAGE = "memory_usage"
    CPU_USAGE = "cpu_usage"

@dataclass
class MetricPoint:
    """指标数据点"""
    timestamp: datetime
    value: float
    tags: Dict[str, str] = field(default_factory=dict)
    metric_type: MetricType = None

class PerformanceMetrics:
    """性能指标收集器"""
    
    def __init__(self):
        self._metrics: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self._counters: Dict[str, int] = defaultdict(int)
        self._timers: Dict[str, float] = {}
        self._lock = Lock()
        
        # 性能阈值
        self._slow_request_threshold = 1.0  # 1秒
        self._error_rate_threshold = 0.05  # 5%
        self._cache_miss_threshold = 0.2  # 20%
        
        # 启动时间
        self._start_time = time.time()
        
        # 报告间隔
        self._report_interval = 60  # 60秒
        self._last_report_time = time.time()
    
    def record_request_start(self, request_id: str) -> None:
        """记录请求开始"""
        with self._lock:
            self._timers[f"{request_id}_start"] = time.time()
    
    def record_request_end(self, request_id: str, status_code: int, tags: Dict[str, str] = None) -> None:
        """记录请求结束"""
        with self._lock:
            start_time = self._timers.get(f"{request_id}_start")
            if start_time:
                duration = time.time() - start_time
                
                # 记录请求持续时间
                self._add_metric_point(
                    MetricType.REQUEST_DURATION,
                    duration,
                    tags={**tags, "status_code": str(status_code)}
                )
                
                # 记录请求计数
                self._increment_counter(
                    MetricType.REQUEST_COUNT.value,
                    tags={**tags, "status_code": str(status_code)}
                )
                
                # 记录错误计数
                if status_code >= 400:
                    self._increment_counter(
                            MetricType.ERROR_COUNT.value,
                            tags={**tags, "status_code": str(status_code)}
                        )
                
                # 检查慢请求
                if duration > self._slow_request_threshold:
                    logger.warning(f"慢请求检测: {request_id} 耗时 {duration:.2f}秒")
                
                # 清理计时器
                del self._timers[f"{request_id}_start"]
    
    def record_cache_hit(self, hit: bool, cache_key: str = None, cache_level: str = None) -> None:
        """记录缓存命中"""
        with self._lock:
            if hit:
                self._increment_counter(
                    "cache_hit",
                    tags={"cache_level": cache_level, "cache_key": cache_key[:20] if cache_key else "unknown"}
                )
            else:
                self._increment_counter(
                    "cache_miss",
                    tags={"cache_level": cache_level, "cache_key": cache_key[:20] if cache_key else "unknown"}
                )
    
    def record_database_query(self, query: str, duration: float, tags: Dict[str, str] = None) -> None:
        """记录数据库查询"""
        with self._lock:
            self._add_metric_point(
                MetricType.DATABASE_QUERY_TIME,
                duration,
                tags={**tags, "query": query[:50]}  # 截断长查询
            )
    
    def record_memory_usage(self, memory_mb: float, tags: Dict[str, str] = None) -> None:
        """记录内存使用"""
        with self._lock:
            self._add_metric_point(
                MetricType.MEMORY_USAGE,
                memory_mb,
                tags=tags
            )
    
    def record_cpu_usage(self, cpu_percent: float, tags: Dict[str, str] = None) -> None:
        """记录CPU使用"""
        with self._lock:
            self._add_metric_point(
                MetricType.CPU_USAGE,
                cpu_percent,
                tags=tags
            )
    
    def _add_metric_point(self, metric_type: MetricType, value: float, tags: Dict[str, str] = None) -> None:
        """添加指标数据点"""
        point = MetricPoint(
            timestamp=datetime.utcnow(),
            value=value,
            tags=tags or {},
            metric_type=metric_type
        )
        
        metric_key = metric_type.value
        self._metrics[metric_key].append(point)
    
    def _increment_counter(self, metric_type: str, tags: Dict[str, str] = None) -> None:
        """递增计数器"""
        self._counters[metric_type] += 1
        
        # 记录计数器作为指标点
        point = MetricPoint(
            timestamp=datetime.utcnow(),
            value=self._counters[metric_type],
            tags=tags or {},
            metric_type=MetricType(metric_type) if metric_type in MetricType.__members__ else None
        )
        
        metric_key = metric_type
        self._metrics[metric_key].append(point)
    
    def get_metrics_summary(self, minutes: int = 5) -> Dict[str, Any]:
        """获取指标摘要"""
        cutoff_time = datetime.utcnow() - timedelta(minutes=minutes)
        summary = {}
        
        for metric_key, points in self._metrics.items():
            # 过滤时间范围内的点
            recent_points = [p for p in points if p.timestamp >= cutoff_time]
            
            if not recent_points:
                continue
                
            # 计算统计信息
            values = [p.value for p in recent_points]
            if values:
                summary[metric_key] = {
                    "count": len(values),
                    "min": min(values),
                    "max": max(values),
                    "avg": sum(values) / len(values),
                    "latest": values[-1].value if values else None,
                    "points": len(recent_points)
                }
        
        return summary
    
    def get_alerts(self) -> List[Dict[str, Any]]:
        """获取性能警报"""
        alerts = []
        summary = self.get_metrics_summary()
        
        # 检查错误率
        total_requests = summary.get("request_count", {}).get("count", 0)
        error_requests = summary.get("error_count", {}).get("count", 0)
        
        if total_requests > 0:
            error_rate = error_requests / total_requests
            if error_rate > self._error_rate_threshold:
                alerts.append({
                    "type": "error_rate",
                    "severity": "warning",
                    "message": f"错误率过高: {error_rate:.2%}",
                    "timestamp": datetime.utcnow().isoformat(),
                    "value": error_rate
                })
        
        # 检查缓存命中率
        cache_hits = summary.get("cache_hit", {}).get("count", 0)
        cache_misses = summary.get("cache_miss", {}).get("count", 0)
        total_cache_requests = cache_hits + cache_misses
        
        if total_cache_requests > 0:
            cache_hit_rate = cache_hits / total_cache_requests
            cache_miss_rate = cache_misses / total_cache_requests
            
            if cache_miss_rate > self._cache_miss_threshold:
                alerts.append({
                    "type": "cache_miss_rate",
                    "severity": "warning",
                    "message": f"缓存未命中率过高: {cache_miss_rate:.2%}",
                    "timestamp": datetime.utcnow().isoformat(),
                    "value": cache_miss_rate
                })
        
        # 检查平均响应时间
        avg_duration = summary.get("request_duration", {}).get("avg", 0)
        if avg_duration > self._slow_request_threshold:
            alerts.append({
                "type": "slow_response",
                "severity": "warning",
                "message": f"平均响应时间过长: {avg_duration:.2f}秒",
                "timestamp": datetime.utcnow().isoformat(),
                "value": avg_duration
            })
        
        return alerts
    
    async def collect_system_metrics(self) -> None:
        """收集系统指标"""
        try:
            import psutil
            
            # 内存使用
            memory = psutil.virtual_memory()
            self.record_memory_usage(
                memory.used / (1024 * 1024),  # MB
                tags={"total": str(memory.total / (1024 * 1024)), "available": str(memory.available / (1024 * 1024))}
            )
            
            # CPU使用
            cpu_percent = psutil.cpu_percent(interval=1)
            self.record_cpu_usage(cpu_percent, tags={"core_count": str(psutil.cpu_count())})
            
        except ImportError:
            logger.warning("psutil未安装，跳过系统指标收集")
        except Exception as e:
            logger.error(f"收集系统指标失败: {e}")
    
    def should_report(self) -> bool:
        """检查是否应该生成报告"""
        return time.time() - self._last_report_time >= self._report_interval
    
    async def generate_report(self) -> Dict[str, Any]:
        """生成性能报告"""
        summary = self.get_metrics_summary()
        alerts = self.get_alerts()
        
        report = {
            "timestamp": datetime.utcnow().isoformat(),
            "uptime_seconds": time.time() - self._start_time,
            "metrics": summary,
            "alerts": alerts,
            "cache_stats": enhanced_cache_manager.get_stats()
        }
        
        self._last_report_time = time.time()
        
        # 记录报告到缓存
        try:
            await enhanced_cache_manager.set(
                f"performance_report_{datetime.utcnow().strftime('%Y%m%d_%H%M')}",
                report,
                ttl=3600  # 1小时
            )
        except Exception as e:
            logger.error(f"保存性能报告到缓存失败: {e}")
        
        return report
    
    async def get_cached_reports(self, hours: int = 24) -> List[Dict[str, Any]]:
        """获取缓存中的性能报告"""
        reports = []
        current_time = datetime.utcnow()
        
        for i in range(hours):
            report_time = current_time - timedelta(hours=i+1)
            report_key = f"performance_report_{report_time.strftime('%Y%m%d_%H%M')}"
            
            try:
                report = await enhanced_cache_manager.get(report_key)
                if report:
                    reports.append(report)
            except Exception as e:
                logger.error(f"获取缓存报告失败: {e}")
        
        return reports

# 全局性能指标实例
performance_metrics = PerformanceMetrics()