#!/usr/bin/env python3
"""
GJB438C模板解析器错误处理和日志记录模块
提供统一的错误处理、日志记录和性能监控功能
"""

import logging
import traceback
import json
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
import asyncio
from dataclasses import dataclass, asdict
import psutil
import time

# 异常类型
from core.exceptions.base import LumoscribeException


class ErrorSeverity(str, Enum):
    """错误严重程度枚举"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ErrorCategory(str, Enum):
    """错误类别枚举"""
    PARSING = "parsing"
    VALIDATION = "validation"
    AI_PROCESSING = "ai_processing"
    CACHE = "cache"
    NETWORK = "network"
    FILE_SYSTEM = "file_system"
    CONFIGURATION = "configuration"
    MEMORY = "memory"
    TIMEOUT = "timeout"
    UNKNOWN = "unknown"


@dataclass
class ErrorInfo:
    """错误信息数据类"""
    error_id: str
    timestamp: datetime
    severity: ErrorSeverity
    category: ErrorCategory
    error_type: str
    error_message: str
    stack_trace: Optional[str] = None
    context: Optional[Dict[str, Any]] = None
    resolved: bool = False
    resolution_time: Optional[datetime] = None
    resolution_action: Optional[str] = None


@dataclass
class PerformanceMetric:
    """性能指标数据类"""
    metric_id: str
    timestamp: datetime
    operation_type: str
    operation_id: str
    start_time: float
    end_time: float
    duration: float
    memory_usage_mb: Optional[float] = None
    cpu_usage_percent: Optional[float] = None
    success: bool = True
    error_info: Optional[ErrorInfo] = None


@dataclass
class LogEntry:
    """日志条目数据类"""
    log_id: str
    timestamp: datetime
    level: str
    logger_name: str
    message: str
    context: Optional[Dict[str, Any]] = None
    error_info: Optional[ErrorInfo] = None
    performance_info: Optional[PerformanceMetric] = None


class GJB438CErrorHandler:
    """
    GJB438C模板解析器错误处理和日志记录系统
    
    功能特性：
    1. 统一错误分类和处理
    2. 结构化日志记录
    3. 性能监控和指标收集
    4. 错误恢复和重试机制
    5. 告警和通知
    """
    
    def __init__(self, log_file_path: Optional[str] = None, metrics_file_path: Optional[str] = None):
        """初始化错误处理器"""
        self.log_file_path = log_file_path or "logs/gjb438c_parser.log"
        self.metrics_file_path = metrics_file_path or "logs/gjb438c_metrics.json"
        
        # 确保日志目录存在
        Path(self.log_file_path).parent.mkdir(parents=True, exist_ok=True)
        Path(self.metrics_file_path).parent.mkdir(parents=True, exist_ok=True)
        
        # 错误和指标存储
        self.errors: List[ErrorInfo] = []
        self.metrics: List[PerformanceMetric] = []
        self.logs: List[LogEntry] = []
        
        # 性能监控
        self._current_operations: Dict[str, float] = {}
        
        # 设置日志记录器
        self._setup_logger()
        
        # 错误处理策略
        self.error_strategies = {
            ErrorCategory.PARSING: self._handle_parsing_error,
            ErrorCategory.VALIDATION: self._handle_validation_error,
            ErrorCategory.AI_PROCESSING: self._handle_ai_processing_error,
            ErrorCategory.CACHE: self._handle_cache_error,
            ErrorCategory.NETWORK: self._handle_network_error,
            ErrorCategory.FILE_SYSTEM: self._handle_file_system_error,
            ErrorCategory.CONFIGURATION: self._handle_configuration_error,
            ErrorCategory.MEMORY: self._handle_memory_error,
            ErrorCategory.TIMEOUT: self._handle_timeout_error,
            ErrorCategory.UNKNOWN: self._handle_unknown_error
        }
        
        self.logger.info("GJB438C错误处理系统初始化完成")
    
    def _setup_logger(self):
        """设置日志记录器"""
        self.logger = logging.getLogger("gjb438c_parser")
        self.logger.setLevel(logging.DEBUG)
        
        # 清除现有处理器
        self.logger.handlers.clear()
        
        # 文件处理器（添加错误处理）
        try:
            file_handler = logging.FileHandler(self.log_file_path, encoding='utf-8')
            file_handler.setLevel(logging.DEBUG)
        except (OSError, IOError) as e:
            # 如果文件处理器失败，只使用控制台处理器
            print(f"警告：无法创建文件日志处理器 {e}，将仅使用控制台输出")
            file_handler = None
        
        # 控制台处理器（避免句柄错误）
        try:
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
        except (OSError, IOError) as e:
            print(f"警告：无法创建控制台日志处理器 {e}")
            console_handler = None
        
        # 格式化器
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # 添加处理器
        if file_handler:
            self.logger.addHandler(file_handler)
        if console_handler:
            self.logger.addHandler(console_handler)
    
    def categorize_error(self, exception: Exception, context: Optional[Dict[str, Any]] = None) -> ErrorCategory:
        """错误分类"""
        exception_type = type(exception).__name__
        error_message = str(exception).lower()
        
        # 基于异常类型分类
        if "ImportError" in exception_type or "ModuleNotFoundError" in exception_type:
            return ErrorCategory.CONFIGURATION
        elif "FileNotFoundError" in exception_type or "PermissionError" in exception_type:
            return ErrorCategory.FILE_SYSTEM
        elif "ConnectionError" in exception_type or "TimeoutError" in exception_type:
            return ErrorCategory.NETWORK
        elif "ValidationError" in exception_type or "ValueError" in exception_type:
            return ErrorCategory.VALIDATION
        elif "MemoryError" in exception_type:
            return ErrorCategory.MEMORY
        elif "asyncio" in exception_type.lower() or "timeout" in error_message:
            return ErrorCategory.TIMEOUT
        
        # 基于错误消息分类
        if any(keyword in error_message for keyword in ["parse", "解析", "partition"]):
            return ErrorCategory.PARSING
        elif any(keyword in error_message for keyword in ["ai", "model", "llm", "agent"]):
            return ErrorCategory.AI_PROCESSING
        elif any(keyword in error_message for keyword in ["cache", "缓存"]):
            return ErrorCategory.CACHE
        
        return ErrorCategory.UNKNOWN
    
    def determine_severity(self, exception: Exception, category: ErrorCategory) -> ErrorSeverity:
        """确定错误严重程度"""
        # 关键错误类别
        if category in [ErrorCategory.MEMORY, ErrorCategory.CONFIGURATION]:
            return ErrorSeverity.CRITICAL
        
        # 基于异常类型
        exception_type = type(exception).__name__
        if "Critical" in exception_type or "Fatal" in exception_type:
            return ErrorSeverity.CRITICAL
        elif "Error" in exception_type and "Warning" not in exception_type:
            return ErrorSeverity.HIGH
        elif "Warning" in exception_type:
            return ErrorSeverity.MEDIUM
        else:
            return ErrorSeverity.LOW
    
    async def handle_error(self, exception: Exception, context: Optional[Dict[str, Any]] = None, 
                         operation_id: Optional[str] = None) -> ErrorInfo:
        """统一错误处理"""
        try:
            # 生成错误ID
            error_id = f"error_{int(time.time() * 1000)}_{hash(str(exception)) % 10000}"
            
            # 错误分类
            category = self.categorize_error(exception, context)
            severity = self.determine_severity(exception, category)
            
            # 创建错误信息
            error_info = ErrorInfo(
                error_id=error_id,
                timestamp=datetime.utcnow(),
                severity=severity,
                category=category,
                error_type=type(exception).__name__,
                error_message=str(exception),
                stack_trace=traceback.format_exc(),
                context=context or {},
                resolved=False
            )
            
            # 记录错误
            self.errors.append(error_info)
            self._log_error(error_info)
            
            # 应用错误处理策略
            strategy = self.error_strategies.get(category, self._handle_unknown_error)
            resolution = await strategy(exception, error_info, context)
            
            if resolution:
                error_info.resolved = True
                error_info.resolution_time = datetime.utcnow()
                error_info.resolution_action = resolution
            
            # 发送告警（如果需要）
            if severity in [ErrorSeverity.HIGH, ErrorSeverity.CRITICAL]:
                await self._send_alert(error_info)
            
            return error_info
            
        except Exception as e:
            # 错误处理器本身的错误
            fallback_error = ErrorInfo(
                error_id=f"fallback_error_{int(time.time())}",
                timestamp=datetime.utcnow(),
                severity=ErrorSeverity.CRITICAL,
                category=ErrorCategory.UNKNOWN,
                error_type="ErrorHandlerException",
                error_message=f"错误处理器异常: {str(e)}",
                stack_trace=traceback.format_exc(),
                context={"original_exception": str(exception)},
                resolved=False
            )
            
            self.errors.append(fallback_error)
            self._log_error(fallback_error)
            return fallback_error
    
    async def _handle_parsing_error(self, exception: Exception, error_info: ErrorInfo, 
                                 context: Optional[Dict[str, Any]]) -> Optional[str]:
        """处理解析错误"""
        try:
            # 尝试使用备用解析方法
            if "unstructured" in str(exception).lower():
                return "使用备用解析方法"
            
            # 尝试清理输入数据
            if context and "template_content" in context:
                content = context["template_content"]
                if isinstance(content, bytes):
                    try:
                        # 尝试不同编码
                        content.decode('utf-8')
                        return "使用UTF-8编码解析"
                    except UnicodeDecodeError:
                        try:
                            content.decode('gbk')
                            return "使用GBK编码解析"
                        except:
                            pass
            
            return "解析错误处理完成"
            
        except Exception as e:
            self.logger.error(f"解析错误处理失败: {e}")
            return None
    
    async def _handle_validation_error(self, exception: Exception, error_info: ErrorInfo,
                                   context: Optional[Dict[str, Any]]) -> Optional[str]:
        """处理验证错误"""
        try:
            # 尝试修正验证规则
            if "validation" in str(exception).lower():
                return "修正验证规则并重新验证"
            
            # 尝试使用默认值
            if context and "field_value" in context:
                return "使用字段默认值"
            
            return "验证错误处理完成"
            
        except Exception as e:
            self.logger.error(f"验证错误处理失败: {e}")
            return None
    
    async def _handle_ai_processing_error(self, exception: Exception, error_info: ErrorInfo,
                                     context: Optional[Dict[str, Any]]) -> Optional[str]:
        """处理AI处理错误"""
        try:
            # 尝试切换模型
            if "model" in str(exception).lower() or "api" in str(exception).lower():
                return "切换到备用AI模型"
            
            # 尝试重试
            if "timeout" in str(exception).lower() or "connection" in str(exception).lower():
                return "重试AI处理请求"
            
            # 尝试使用备用分析方法
            return "使用备用分析方法"
            
        except Exception as e:
            self.logger.error(f"AI处理错误处理失败: {e}")
            return None
    
    async def _handle_cache_error(self, exception: Exception, error_info: ErrorInfo,
                               context: Optional[Dict[str, Any]]) -> Optional[str]:
        """处理缓存错误"""
        try:
            # 清理缓存
            if "corruption" in str(exception).lower() or "invalid" in str(exception).lower():
                return "清理并重建缓存"
            
            # 禁用缓存
            if "permission" in str(exception).lower() or "access" in str(exception).lower():
                return "禁用缓存功能"
            
            return "缓存错误处理完成"
            
        except Exception as e:
            self.logger.error(f"缓存错误处理失败: {e}")
            return None
    
    async def _handle_network_error(self, exception: Exception, error_info: ErrorInfo,
                                context: Optional[Dict[str, Any]]) -> Optional[str]:
        """处理网络错误"""
        try:
            # 重试机制
            if "timeout" in str(exception).lower():
                return "增加超时时间并重试"
            
            # 使用离线模式
            if "connection" in str(exception).lower():
                return "切换到离线模式"
            
            return "网络错误处理完成"
            
        except Exception as e:
            self.logger.error(f"网络错误处理失败: {e}")
            return None
    
    async def _handle_file_system_error(self, exception: Exception, error_info: ErrorInfo,
                                     context: Optional[Dict[str, Any]]) -> Optional[str]:
        """处理文件系统错误"""
        try:
            # 创建目录
            if "not found" in str(exception).lower() and "directory" in str(exception).lower():
                return "创建所需目录"
            
            # 使用临时目录
            if "permission" in str(exception).lower():
                return "使用临时目录"
            
            return "文件系统错误处理完成"
            
        except Exception as e:
            self.logger.error(f"文件系统错误处理失败: {e}")
            return None
    
    async def _handle_configuration_error(self, exception: Exception, error_info: ErrorInfo,
                                      context: Optional[Dict[str, Any]]) -> Optional[str]:
        """处理配置错误"""
        try:
            # 使用默认配置
            if "missing" in str(exception).lower():
                return "使用默认配置"
            
            # 重新加载配置
            if "invalid" in str(exception).lower():
                return "重新加载配置文件"
            
            return "配置错误处理完成"
            
        except Exception as e:
            self.logger.error(f"配置错误处理失败: {e}")
            return None
    
    async def _handle_memory_error(self, exception: Exception, error_info: ErrorInfo,
                                context: Optional[Dict[str, Any]]) -> Optional[str]:
        """处理内存错误"""
        try:
            # 清理缓存
            self.errors.clear()
            self.metrics.clear()
            self.logs.clear()
            
            # 强制垃圾回收
            import gc
            gc.collect()
            
            return "内存清理完成"
            
        except Exception as e:
            self.logger.error(f"内存错误处理失败: {e}")
            return None
    
    async def _handle_timeout_error(self, exception: Exception, error_info: ErrorInfo,
                                 context: Optional[Dict[str, Any]]) -> Optional[str]:
        """处理超时错误"""
        try:
            # 增加超时时间
            if context and "timeout" in context:
                new_timeout = context["timeout"] * 2
                return f"增加超时时间到 {new_timeout} 秒"
            
            # 分批处理
            return "分批处理大数据"
            
        except Exception as e:
            self.logger.error(f"超时错误处理失败: {e}")
            return None
    
    async def _handle_unknown_error(self, exception: Exception, error_info: ErrorInfo,
                                context: Optional[Dict[str, Any]]) -> Optional[str]:
        """处理未知错误"""
        try:
            # 记录详细信息
            self.logger.error(f"未知错误类型: {type(exception).__name__}, 消息: {str(exception)}")
            
            # 生成错误报告
            return "生成错误报告并继续处理"
            
        except Exception as e:
            self.logger.error(f"未知错误处理失败: {e}")
            return None
    
    def _log_error(self, error_info: ErrorInfo):
        """记录错误日志"""
        log_message = (
            f"[{error_info.severity.value.upper()}] "
            f"{error_info.category.value}: {error_info.error_message} "
            f"(ID: {error_info.error_id})"
        )
        
        if error_info.severity == ErrorSeverity.CRITICAL:
            self.logger.critical(log_message)
        elif error_info.severity == ErrorSeverity.HIGH:
            self.logger.error(log_message)
        elif error_info.severity == ErrorSeverity.MEDIUM:
            self.logger.warning(log_message)
        else:
            self.logger.info(log_message)
        
        # 记录堆栈跟踪
        if error_info.stack_trace:
            self.logger.debug(f"Stack trace for {error_info.error_id}:\n{error_info.stack_trace}")
    
    async def _send_alert(self, error_info: ErrorInfo):
        """发送告警"""
        try:
            alert_message = (
                f"GJB438C解析器告警\n"
                f"错误ID: {error_info.error_id}\n"
                f"严重程度: {error_info.severity.value}\n"
                f"错误类别: {error_info.category.value}\n"
                f"错误类型: {error_info.error_type}\n"
                f"错误消息: {error_info.error_message}\n"
                f"时间: {error_info.timestamp.isoformat()}"
            )
            
            # 这里可以集成邮件、短信、钉钉等告警方式
            self.logger.critical(f"ALERT: {alert_message}")
            
        except Exception as e:
            self.logger.error(f"发送告警失败: {e}")
    
    def start_performance_monitoring(self, operation_type: str, operation_id: str) -> str:
        """开始性能监控"""
        monitor_id = f"perf_{operation_id}_{int(time.time() * 1000)}"
        
        self._current_operations[monitor_id] = {
            "operation_type": operation_type,
            "operation_id": operation_id,
            "start_time": time.time(),
            "start_memory": self._get_memory_usage(),
            "start_cpu": self._get_cpu_usage()
        }
        
        return monitor_id
    
    def end_performance_monitoring(self, monitor_id: str, success: bool = True, 
                               error_info: Optional[ErrorInfo] = None) -> PerformanceMetric:
        """结束性能监控"""
        if monitor_id not in self._current_operations:
            # 创建默认指标
            return PerformanceMetric(
                metric_id=monitor_id,
                timestamp=datetime.utcnow(),
                operation_type="unknown",
                operation_id="unknown",
                start_time=0.0,
                end_time=time.time(),
                duration=0.0,
                success=success,
                error_info=error_info
            )
        
        operation = self._current_operations.pop(monitor_id)
        
        # 计算指标
        end_time = time.time()
        duration = end_time - operation["start_time"]
        end_memory = self._get_memory_usage()
        end_cpu = self._get_cpu_usage()
        
        metric = PerformanceMetric(
            metric_id=monitor_id,
            timestamp=datetime.utcnow(),
            operation_type=operation["operation_type"],
            operation_id=operation["operation_id"],
            start_time=operation["start_time"],
            end_time=end_time,
            duration=duration,
            memory_usage_mb=end_memory - operation["start_memory"] if end_memory and operation["start_memory"] else None,
            cpu_usage_percent=end_cpu,
            success=success,
            error_info=error_info
        )
        
        # 记录指标
        self.metrics.append(metric)
        self._log_performance_metric(metric)
        
        return metric
    
    def _get_memory_usage(self) -> Optional[float]:
        """获取内存使用量（MB）"""
        try:
            process = psutil.Process()
            memory_info = process.memory_info()
            return memory_info.rss / 1024 / 1024  # 转换为MB
        except Exception:
            return None
    
    def _get_cpu_usage(self) -> Optional[float]:
        """获取CPU使用率"""
        try:
            return psutil.cpu_percent(interval=None)
        except Exception:
            return None
    
    def _log_performance_metric(self, metric: PerformanceMetric):
        """记录性能指标日志"""
        log_message = (
            f"[PERFORMANCE] {metric.operation_type} "
            f"({metric.operation_id}): {metric.duration:.3f}s"
        )
        
        if metric.memory_usage_mb is not None:
            log_message += f", Memory: {metric.memory_usage_mb:.2f}MB"
        
        if metric.cpu_usage_percent is not None:
            log_message += f", CPU: {metric.cpu_usage_percent:.1f}%"
        
        if not metric.success:
            log_message += " [FAILED]"
        
        self.logger.info(log_message)
    
    def log_structured_event(self, level: str, event_type: str, message: str,
                           context: Optional[Dict[str, Any]] = None):
        """记录结构化事件日志"""
        log_entry = LogEntry(
            log_id=f"log_{int(time.time() * 1000)}",
            timestamp=datetime.utcnow(),
            level=level,
            logger_name="gjb438c_parser",
            message=message,
            context=context or {"event_type": event_type}
        )
        
        self.logs.append(log_entry)
        
        # 记录到标准日志
        log_message = f"[{event_type}] {message}"
        if context:
            log_message += f" | Context: {json.dumps(context, ensure_ascii=False)}"
        
        getattr(self.logger, level.lower(), self.logger.info)(log_message)
    
    def get_error_statistics(self, hours: int = 24) -> Dict[str, Any]:
        """获取错误统计"""
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        recent_errors = [e for e in self.errors if e.timestamp >= cutoff_time]
        
        stats = {
            "total_errors": len(recent_errors),
            "by_severity": {},
            "by_category": {},
            "by_type": {},
            "resolved_count": sum(1 for e in recent_errors if e.resolved),
            "unresolved_count": sum(1 for e in recent_errors if not e.resolved),
            "resolution_rate": 0.0
        }
        
        # 按严重程度统计
        for severity in ErrorSeverity:
            count = sum(1 for e in recent_errors if e.severity == severity)
            stats["by_severity"][severity.value] = count
        
        # 按类别统计
        for category in ErrorCategory:
            count = sum(1 for e in recent_errors if e.category == category)
            stats["by_category"][category.value] = count
        
        # 按类型统计
        for error in recent_errors:
            error_type = error.error_type
            stats["by_type"][error_type] = stats["by_type"].get(error_type, 0) + 1
        
        # 计算解决率
        if stats["total_errors"] > 0:
            stats["resolution_rate"] = stats["resolved_count"] / stats["total_errors"]
        
        return stats
    
    def get_performance_statistics(self, hours: int = 24) -> Dict[str, Any]:
        """获取性能统计"""
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        recent_metrics = [m for m in self.metrics if m.timestamp >= cutoff_time]
        
        if not recent_metrics:
            return {"message": "没有最近的性能数据"}
        
        stats = {
            "total_operations": len(recent_metrics),
            "successful_operations": sum(1 for m in recent_metrics if m.success),
            "failed_operations": sum(1 for m in recent_metrics if not m.success),
            "success_rate": 0.0,
            "by_operation_type": {},
            "performance": {
                "avg_duration": 0.0,
                "min_duration": float('inf'),
                "max_duration": 0.0,
                "avg_memory_usage": 0.0,
                "avg_cpu_usage": 0.0
            }
        }
        
        # 计算成功率
        if stats["total_operations"] > 0:
            stats["success_rate"] = stats["successful_operations"] / stats["total_operations"]
        
        # 按操作类型统计
        for metric in recent_metrics:
            op_type = metric.operation_type
            if op_type not in stats["by_operation_type"]:
                stats["by_operation_type"][op_type] = {
                    "count": 0,
                    "success_count": 0,
                    "total_duration": 0.0
                }
            
            stats["by_operation_type"][op_type]["count"] += 1
            if metric.success:
                stats["by_operation_type"][op_type]["success_count"] += 1
            stats["by_operation_type"][op_type]["total_duration"] += metric.duration
        
        # 计算性能指标
        durations = [m.duration for m in recent_metrics]
        memory_usages = [m.memory_usage_mb for m in recent_metrics if m.memory_usage_mb is not None]
        cpu_usages = [m.cpu_usage_percent for m in recent_metrics if m.cpu_usage_percent is not None]
        
        stats["performance"]["avg_duration"] = sum(durations) / len(durations)
        stats["performance"]["min_duration"] = min(durations)
        stats["performance"]["max_duration"] = max(durations)
        
        if memory_usages:
            stats["performance"]["avg_memory_usage"] = sum(memory_usages) / len(memory_usages)
        
        if cpu_usages:
            stats["performance"]["avg_cpu_usage"] = sum(cpu_usages) / len(cpu_usages)
        
        return stats
    
    def export_metrics(self, file_path: Optional[str] = None) -> str:
        """导出性能指标"""
        try:
            metrics_data = {
                "export_timestamp": datetime.utcnow().isoformat(),
                "errors": [asdict(error) for error in self.errors],
                "metrics": [asdict(metric) for metric in self.metrics],
                "logs": [asdict(log) for log in self.logs[-100:]]  # 最近100条日志
            }
            
            # 转换datetime对象为字符串
            def convert_datetime(obj):
                if isinstance(obj, datetime):
                    return obj.isoformat()
                elif isinstance(obj, dict):
                    return {k: convert_datetime(v) for k, v in obj.items()}
                elif isinstance(obj, list):
                    return [convert_datetime(item) for item in obj]
                else:
                    return obj
            
            metrics_data = convert_datetime(metrics_data)
            
            # 保存到文件
            export_path = file_path or self.metrics_file_path
            with open(export_path, 'w', encoding='utf-8') as f:
                json.dump(metrics_data, f, indent=2, ensure_ascii=False)
            
            return export_path
            
        except Exception as e:
            self.logger.error(f"导出指标失败: {e}")
            raise
    
    def clear_old_data(self, days: int = 7):
        """清理旧数据"""
        try:
            cutoff_time = datetime.utcnow() - timedelta(days=days)
            
            # 清理错误数据
            self.errors = [e for e in self.errors if e.timestamp >= cutoff_time]
            
            # 清理指标数据
            self.metrics = [m for m in self.metrics if m.timestamp >= cutoff_time]
            
            # 清理日志数据
            self.logs = [l for l in self.logs if l.timestamp >= cutoff_time]
            
            self.logger.info(f"清理了{days}天前的旧数据")
            
        except Exception as e:
            self.logger.error(f"清理旧数据失败: {e}")
    
    def get_health_status(self) -> Dict[str, Any]:
        """获取健康状态"""
        recent_errors = self.get_error_statistics(hours=1)
        recent_performance = self.get_performance_statistics(hours=1)
        
        # 计算健康分数
        health_score = 100.0
        
        # 错误影响
        if recent_errors["total_errors"] > 0:
            error_penalty = min(50, recent_errors["total_errors"] * 5)
            health_score -= error_penalty
        
        # 性能影响
        if "performance" in recent_performance:
            avg_duration = recent_performance["performance"]["avg_duration"]
            if avg_duration > 10.0:  # 超过10秒
                performance_penalty = min(30, (avg_duration - 10.0) * 2)
                health_score -= performance_penalty
        
        # 成功率影响
        if "success_rate" in recent_performance:
            success_rate = recent_performance["success_rate"]
            if success_rate < 0.9:  # 成功率低于90%
                success_penalty = (0.9 - success_rate) * 100
                health_score -= success_penalty
        
        health_score = max(0, health_score)
        
        return {
            "health_score": health_score,
            "status": "healthy" if health_score >= 80 else "degraded" if health_score >= 60 else "unhealthy",
            "recent_errors": recent_errors,
            "recent_performance": recent_performance,
            "data_points": {
                "total_errors": len(self.errors),
                "total_metrics": len(self.metrics),
                "total_logs": len(self.logs)
            }
        }


# 全局错误处理器实例
_global_error_handler = None


def get_error_handler() -> GJB438CErrorHandler:
    """获取全局错误处理器实例"""
    global _global_error_handler
    if _global_error_handler is None:
        _global_error_handler = GJB438CErrorHandler()
    return _global_error_handler


async def handle_template_error(exception: Exception, context: Optional[Dict[str, Any]] = None,
                            operation_id: Optional[str] = None) -> ErrorInfo:
    """全局模板错误处理函数"""
    handler = get_error_handler()
    return await handler.handle_error(exception, context, operation_id)


def start_monitoring(operation_type: str, operation_id: str) -> str:
    """开始性能监控"""
    handler = get_error_handler()
    return handler.start_performance_monitoring(operation_type, operation_id)


def end_monitoring(monitor_id: str, success: bool = True, 
                  error_info: Optional[ErrorInfo] = None) -> PerformanceMetric:
    """结束性能监控"""
    handler = get_error_handler()
    return handler.end_performance_monitoring(monitor_id, success, error_info)


def log_event(level: str, event_type: str, message: str,
             context: Optional[Dict[str, Any]] = None):
    """记录结构化事件"""
    handler = get_error_handler()
    handler.log_structured_event(level, event_type, message, context)