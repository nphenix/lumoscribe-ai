#!/usr/bin/env python3
"""
Lumoscribe AI - 性能监控端点
基于Phase 1架构设计的性能监控API
"""

from fastapi import APIRouter, Depends, Query
from typing import Dict, Any, List
from core.dependencies import get_settings
from core.monitoring.middleware import get_performance_metrics, get_performance_reports
from core.error_handling import handle_errors

router = APIRouter()

@router.get("/metrics", summary="获取性能指标")
@handle_errors(default_error_code=500, default_message="获取性能指标失败")
async def get_metrics(
    settings = Depends(get_settings)
) -> Dict[str, Any]:
    """获取性能指标"""
    return await get_performance_metrics()

@router.get("/reports", summary="获取性能报告")
@handle_errors(default_error_code=500, default_message="获取性能报告失败")
async def get_reports(
    hours: int = Query(24, ge=1, le=168, description="获取最近N小时的报告"),
    settings = Depends(get_settings)
) -> Dict[str, Any]:
    """获取性能报告"""
    return await get_performance_reports(hours)

@router.get("/health", summary="性能监控健康检查")
@handle_errors(default_error_code=500, default_message="性能监控健康检查失败")
async def health_check(
    settings = Depends(get_settings)
) -> Dict[str, Any]:
    """性能监控健康检查"""
    try:
        from core.monitoring.performance_monitor import performance_metrics
        
        # 检查性能监控系统是否正常运行
        uptime = performance_metrics._start_time > 0
        
        return {
            "status": "healthy" if uptime else "unhealthy",
            "uptime_seconds": uptime,
            "timestamp": performance_metrics._start_time,
            "metrics_enabled": settings.METRICS_ENABLED
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }