#!/usr/bin/env python3
"""
Lumoscribe AI - 性能监控中间件
基于Phase 1架构设计的性能监控中间件
"""

import time
import uuid
import asyncio
import logging
from typing import Dict, Any, Optional
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from core.monitoring.performance_monitor import performance_metrics
from core.cache.enhanced_manager import enhanced_cache_manager

logger = logging.getLogger(__name__)

class PerformanceMonitoringMiddleware(BaseHTTPMiddleware):
    """性能监控中间件"""
    
    def __init__(self, app, enabled: bool = True):
        super().__init__(app)
        self.enabled = enabled
    
    async def dispatch(self, request: Request, call_next):
        """处理请求并收集性能指标"""
        if not self.enabled:
            return await call_next(request)
        
        # 生成请求ID
        request_id = str(uuid.uuid4())
        
        # 记录请求开始
        performance_metrics.record_request_start(request_id)
        
        # 添加请求ID到请求状态
        request.state.request_id = request_id
        request.state.start_time = time.time()
        
        try:
            # 处理请求
            response = await call_next(request)
           
            # 记录请求结束
            performance_metrics.record_request_end(
                request_id,
                response.status_code,
                tags={
                    "method": request.method,
                    "path": str(request.url),
                    "user_agent": request.headers.get("user-agent", ""),
                    "content_type": request.headers.get("content-type", "")
                }
            )
           
            # 添加性能头部到响应
            process_time = time.time() - request.state.start_time
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time"] = f"{process_time:.3f}s"
           
            # 记录缓存统计
            cache_stats = enhanced_cache_manager.get_stats()
            response.headers["X-Cache-Hit-Rate"] = f"{cache_stats.get('hit_rate', '0%')}"
           
            return response
           
        except Exception as e:
            # 记录错误
            performance_metrics.record_request_end(
                request_id,
                500,
                tags={
                    "method": request.method,
                    "path": str(request.url),
                    "error": str(e)
                }
            )
           
            # 重新抛出异常
            raise
    
    async def collect_background_metrics(self):
        """后台任务：收集系统指标"""
        while True:
            try:
                await performance_metrics.collect_system_metrics()
                await asyncio.sleep(30)  # 每30秒收集一次
            except Exception as e:
                logger.error(f"后台指标收集失败: {e}")
                await asyncio.sleep(60)  # 出错时等待更长时间
    
    async def generate_periodic_reports(self):
        """后台任务：生成定期报告"""
        while True:
            try:
                await asyncio.sleep(60)  # 每分钟检查一次
                
                if performance_metrics.should_report():
                    report = await performance_metrics.generate_report()
                    
                    # 记录报告到日志
                    logger.info(f"性能报告生成: {report['timestamp']}")
                    
                    # 检查警报
                    alerts = report.get('alerts', [])
                    for alert in alerts:
                        if alert.get('severity') == 'critical':
                            logger.critical(f"性能警报: {alert['message']}")
                        elif alert.get('severity') == 'warning':
                            logger.warning(f"性能警告: {alert['message']}")
                    
                    # 保存报告到缓存
                    await enhanced_cache_manager.set(
                        f"performance_report_{report['timestamp'].replace(':', '').replace('-', '')}",
                        report,
                        ttl=86400  # 24小时
                    )
            except Exception as e:
                logger.error(f"定期报告生成失败: {e}")
                await asyncio.sleep(300)  # 出错时等待更长时间
    
    @classmethod
    def start_background_tasks(cls, app):
        """启动后台监控任务"""
        # 创建中间件实例
        middleware = cls(app)
        
        # 尝试启动后台任务
        try:
            # 检查是否有运行的事件循环
            loop = asyncio.get_running_loop()
            # 如果有运行的事件循环，创建任务
            asyncio.create_task(middleware.collect_background_metrics())
            asyncio.create_task(middleware.generate_periodic_reports())
            logger.info("性能监控后台任务已启动")
        except RuntimeError:
            # 没有运行的事件循环，跳过后台任务
            logger.warning("没有运行的事件循环，跳过后台任务启动")
        
        # 返回中间件实例，用于app.add_middleware()
        return middleware
    
    async def collect_background_metrics(self):
        """后台任务：收集系统指标"""
        while True:
            try:
                await performance_metrics.collect_system_metrics()
                await asyncio.sleep(30)  # 每30秒收集一次
            except Exception as e:
                logger.error(f"后台指标收集失败: {e}")
                await asyncio.sleep(60)  # 出错时等待更长时间
    
    async def generate_periodic_reports(self):
        """后台任务：生成定期报告"""
        while True:
            try:
                await asyncio.sleep(60)  # 每分钟检查一次
                
                if performance_metrics.should_report():
                    report = await performance_metrics.generate_report()
                    
                    # 记录报告到日志
                    logger.info(f"性能报告生成: {report['timestamp']}")
                    
                    # 检查警报
                    alerts = report.get('alerts', [])
                    for alert in alerts:
                        if alert.get('severity') == 'critical':
                            logger.critical(f"性能警报: {alert['message']}")
                        elif alert.get('severity') == 'warning':
                            logger.warning(f"性能警告: {alert['message']}")
                    
                    # 保存报告到缓存
                    await enhanced_cache_manager.set(
                        f"performance_report_{report['timestamp'].replace(':', '').replace('-', '')}",
                        report,
                        ttl=86400  # 24小时
                    )
            except Exception as e:
                logger.error(f"定期报告生成失败: {e}")
                await asyncio.sleep(300)  # 出错时等待更长时间
    
    @classmethod
    def start_background_tasks(cls, app):
        """启动后台监控任务"""
        # 创建中间件实例
        middleware = cls(app)
        
        # 尝试启动后台任务
        try:
            # 检查是否有运行的事件循环
            loop = asyncio.get_running_loop()
            # 如果有运行的事件循环，创建任务
            asyncio.create_task(middleware.collect_background_metrics())
            asyncio.create_task(middleware.generate_periodic_reports())
            logger.info("性能监控后台任务已启动")
        except RuntimeError:
            # 没有运行的事件循环，跳过后台任务
            logger.warning("没有运行的事件循环，跳过后台任务启动")
        
        return middleware

# 性能监控端点
async def get_performance_metrics(request: Request) -> Dict[str, Any]:
    """获取性能指标端点"""
    try:
        # 获取指标摘要
        summary = performance_metrics.get_metrics_summary()
        
        # 获取缓存统计
        cache_stats = enhanced_cache_manager.get_stats()
        
        # 获取最近的报告
        reports = await performance_metrics.get_cached_reports(hours=24)
        
        # 获取警报
        alerts = performance_metrics.get_alerts()
        
        return {
            "timestamp": time.time(),
            "uptime_seconds": time.time() - performance_metrics._start_time,
            "metrics": summary,
            "cache_stats": cache_stats,
            "recent_reports": reports,
            "alerts": alerts
        }
    except Exception as e:
        logger.error(f"获取性能指标失败: {e}")
        return {
            "error": str(e),
            "timestamp": time.time()
        }

async def get_performance_reports(request: Request) -> Dict[str, Any]:
    """获取性能报告端点"""
    try:
        hours = int(request.query_params.get("hours", 24))
        reports = await performance_metrics.get_cached_reports(hours=hours)
        
        return {
            "timestamp": time.time(),
            "hours": hours,
            "reports": reports,
            "count": len(reports)
        }
    except Exception as e:
        logger.error(f"获取性能报告失败: {e}")
        return {
            "error": str(e),
            "timestamp": time.time()
        }