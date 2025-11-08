#!/usr/bin/env python3
"""
GJB438C批量字段填充处理器 - 核心组件
遵循批量文档处理最佳实践的并发处理和内存管理系统
"""

import json
import asyncio
import logging
import psutil
import gc
from typing import Dict, List, Optional, Any, Union, Tuple, Iterator
from datetime import datetime, timedelta
from enum import Enum
import uuid
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
import threading
import time
from pydantic import BaseModel, Field

# 核心基础设施
from core.base_service import BaseService
from core.config import settings

# 数据模型
from core.models.gjb438c_models import (
    GJB438CTemplate, TemplateField, DocumentElement, FieldType,
    ConstraintType, ValidationRule, FieldConstraint, FieldValidation,
    ProcessingStatus
)

# 填充组件
from services.gjb438c_template_field_filler import (
    TemplateFieldFiller, TemplateFillRequest, TemplateFillResponse,
    FieldFillRequest, FieldFillResponse
)
from services.gjb438c_intelligent_filler import (
    GJB438CIntelligentFiller, IntelligentFillRequest, IntelligentFillResponse,
    FillContext, FillSuggestion
)

# 错误处理
from services.gjb438c_error_handler import (
    GJB438CErrorHandler, get_error_handler, handle_template_error,
    start_monitoring, end_monitoring, log_event
)

# 异常处理
from core.exceptions.base import LumoscribeException


class BatchStatus(str, Enum):
    """批量处理状态枚举"""
    PENDING = "pending"                     # 待处理
    INITIALIZING = "initializing"           # 初始化中
    PROCESSING = "processing"               # 处理中
    PAUSED = "paused"                     # 已暂停
    COMPLETED = "completed"                 # 已完成
    FAILED = "failed"                       # 处理失败
    CANCELLED = "cancelled"                 # 已取消


class ProcessingMode(str, Enum):
    """处理模式枚举"""
    SEQUENTIAL = "sequential"               # 顺序处理
    CONCURRENT = "concurrent"               # 并发处理
    BATCH = "batch"                         # 批量处理
    ADAPTIVE = "adaptive"                   # 自适应处理


class RetryStrategy(str, Enum):
    """重试策略枚举"""
    NONE = "none"                          # 不重试
    FIXED = "fixed"                         # 固定间隔重试
    EXPONENTIAL = "exponential"             # 指数退避重试
    ADAPTIVE = "adaptive"                   # 自适应重试


@dataclass
class BatchProgress:
    """批量处理进度"""
    batch_id: str
    total_templates: int
    processed_templates: int = 0
    successful_templates: int = 0
    failed_templates: int = 0
    skipped_templates: int = 0
    current_template: Optional[str] = None
    start_time: datetime = field(default_factory=datetime.utcnow)
    estimated_completion: Optional[datetime] = None
    processing_rate: float = 0.0  # 模板/秒
    
    @property
    def completion_percentage(self) -> float:
        """完成百分比"""
        if self.total_templates == 0:
            return 0.0
        return (self.processed_templates / self.total_templates) * 100.0
    
    @property
    def success_rate(self) -> float:
        """成功率"""
        if self.processed_templates == 0:
            return 0.0
        return (self.successful_templates / self.processed_templates) * 100.0


@dataclass
class MemoryUsage:
    """内存使用情况"""
    total_mb: float
    used_mb: float
    available_mb: float
    percentage: float
    process_mb: float
    
    @classmethod
    def get_current(cls) -> 'MemoryUsage':
        """获取当前内存使用情况"""
        memory = psutil.virtual_memory()
        process = psutil.Process()
        process_memory = process.memory_info()
        
        return cls(
            total_mb=memory.total / 1024 / 1024,
            used_mb=memory.used / 1024 / 1024,
            available_mb=memory.available / 1024 / 1024,
            percentage=memory.percent,
            process_mb=process_memory.rss / 1024 / 1024
        )


class BatchFillRequest(BaseModel):
    """批量填充请求模型"""
    batch_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="批次ID")
    templates: List[GJB438CTemplate] = Field(..., description="模板列表")
    
    # 处理配置
    processing_mode: ProcessingMode = Field(default=ProcessingMode.CONCURRENT, description="处理模式")
    max_workers: int = Field(default=3, ge=1, le=20, description="最大工作线程数")
    batch_size: int = Field(default=10, ge=1, le=100, description="批量大小")
    
    # 重试配置
    retry_strategy: RetryStrategy = Field(default=RetryStrategy.EXPONENTIAL, description="重试策略")
    max_retries: int = Field(default=3, ge=0, le=10, description="最大重试次数")
    retry_delay: float = Field(default=1.0, ge=0.1, le=60.0, description="重试延迟（秒）")
    
    # 内存管理
    memory_limit_mb: float = Field(default=2048.0, ge=512.0, description="内存限制（MB）")
    gc_threshold: float = Field(default=0.8, ge=0.5, le=0.95, description="垃圾回收阈值")
    enable_memory_monitoring: bool = Field(default=True, description="启用内存监控")
    
    # 填充配置
    fill_all_fields: bool = Field(default=True, description="填充所有字段")
    require_confirmation_for_required: bool = Field(default=True, description="必填字段需要确认")
    enable_intelligent_fill: bool = Field(default=True, description="启用智能填充")
    
    # 进度和监控
    enable_progress_tracking: bool = Field(default=True, description="启用进度跟踪")
    progress_callback: Optional[str] = Field(None, description="进度回调函数名")
    enable_performance_monitoring: bool = Field(default=True, description="启用性能监控")
    
    # 输出配置
    save_intermediate_results: bool = Field(default=False, description="保存中间结果")
    output_directory: Optional[str] = Field(None, description="输出目录")
    
    # 元数据
    request_id: Optional[str] = Field(None, description="请求ID")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="请求时间")


class BatchFillResponse(BaseModel):
    """批量填充响应模型"""
    success: bool = Field(..., description="批量填充是否成功")
    batch_id: str = Field(..., description="批次ID")
    
    # 处理结果
    processed_templates: List[TemplateFillResponse] = Field(default_factory=list, description="已处理模板")
    failed_templates: List[Dict[str, Any]] = Field(default_factory=list, description="失败模板")
    skipped_templates: List[Dict[str, Any]] = Field(default_factory=list, description="跳过模板")
    
    # 统计信息
    total_templates: int = Field(..., description="总模板数")
    processed_count: int = Field(default=0, description="已处理模板数")
    successful_count: int = Field(default=0, description="成功模板数")
    failed_count: int = Field(default=0, description="失败模板数")
    skipped_count: int = Field(default=0, description="跳过模板数")
    
    # 性能指标
    processing_time: float = Field(..., description="总处理时间（秒）")
    average_processing_time: float = Field(default=0.0, description="平均处理时间（秒）")
    processing_rate: float = Field(default=0.0, description="处理速率（模板/秒）")
    
    # 内存使用
    peak_memory_usage: float = Field(default=0.0, description="峰值内存使用（MB）")
    average_memory_usage: float = Field(default=0.0, description="平均内存使用（MB）")
    
    # 重试统计
    total_retries: int = Field(default=0, description="总重试次数")
    retry_success_rate: float = Field(default=0.0, description="重试成功率")
    
    # 元数据
    request_id: Optional[str] = Field(None, description="请求ID")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="响应时间")
    
    # 错误信息
    error_message: Optional[str] = Field(None, description="错误消息")
    error_details: Optional[Dict[str, Any]] = Field(None, description="错误详情")


class GJB438CBatchFieldFiller(BaseService):
    """
    GJB438C批量字段填充处理器核心类
    
    功能特性：
    1. 遵循批量文档处理最佳实践
    2. 并发处理和内存管理
    3. 错误恢复和重试机制
    4. 进度跟踪和性能监控
    5. 自适应处理策略
    6. 资源优化和垃圾回收
    """
    
    def __init__(self):
        """初始化批量字段填充处理器"""
        super().__init__()
        
        # 初始化填充组件
        try:
            self.field_filler = TemplateFieldFiller()
            self.intelligent_filler = GJB438CIntelligentFiller()
            self.logger.info("填充组件初始化成功")
        except Exception as e:
            self.logger.error(f"填充组件初始化失败: {e}")
            raise
        
        # 批量处理状态
        self._batch_progress: Dict[str, BatchProgress] = {}
        self._batch_status: Dict[str, BatchStatus] = {}
        self._cancel_events: Dict[str, threading.Event] = {}
        
        # 性能监控
        self._performance_metrics: Dict[str, List[float]] = {}
        self._memory_usage_history: Dict[str, List[MemoryUsage]] = {}
        
        # 线程池
        self._executor: Optional[ThreadPoolExecutor] = None
        
        # 错误处理器
        self.error_handler = get_error_handler()
        
        # 内存管理
        self._memory_lock = threading.Lock()
        self._gc_lock = threading.Lock()
        
        self.logger.info("GJB438C批量字段填充处理器初始化完成")
    
    async def batch_fill(self, request: BatchFillRequest) -> BatchFillResponse:
        """
        批量填充模板
        
        Args:
            request: 批量填充请求
            
        Returns:
            BatchFillResponse: 批量填充响应
        """
        start_time = datetime.utcnow()
        request_id = request.request_id or str(uuid.uuid4())
        
        # 开始性能监控
        monitor_id = start_monitoring("batch_filling", request_id)
        
        try:
            log_event("info", "batch_filling_start", f"开始批量填充，请求ID: {request_id}", {
                "batch_id": request.batch_id,
                "total_templates": len(request.templates),
                "processing_mode": request.processing_mode.value,
                "max_workers": request.max_workers,
                "batch_size": request.batch_size
            })
            
            # 初始化批量处理
            await self._initialize_batch_processing(request)
            
            # 执行批量填充
            if request.processing_mode == ProcessingMode.SEQUENTIAL:
                results = await self._sequential_fill(request)
            elif request.processing_mode == ProcessingMode.CONCURRENT:
                results = await self._concurrent_fill(request)
            elif request.processing_mode == ProcessingMode.BATCH:
                results = await self._batch_fill_mode(request)
            elif request.processing_mode == ProcessingMode.ADAPTIVE:
                results = await self._adaptive_fill(request)
            else:
                raise ValueError(f"不支持的处理模式: {request.processing_mode}")
            
            # 清理批量处理状态
            await self._cleanup_batch_processing(request.batch_id)
            
            # 构建响应
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            response = BatchFillResponse(
                success=len(results["failed_templates"]) == 0,
                batch_id=request.batch_id,
                processed_templates=results["processed_templates"],
                failed_templates=results["failed_templates"],
                skipped_templates=results["skipped_templates"],
                total_templates=len(request.templates),
                processed_count=len(results["processed_templates"]),
                successful_count=sum(1 for t in results["processed_templates"] if t.success),
                failed_count=len(results["failed_templates"]),
                skipped_count=len(results["skipped_templates"]),
                processing_time=processing_time,
                average_processing_time=processing_time / len(request.templates) if request.templates else 0.0,
                processing_rate=len(request.templates) / processing_time if processing_time > 0 else 0.0,
                peak_memory_usage=self._get_peak_memory_usage(request.batch_id),
                average_memory_usage=self._get_average_memory_usage(request.batch_id),
                total_retries=results["total_retries"],
                retry_success_rate=results["retry_success_rate"],
                request_id=request_id
            )
            
            # 保存中间结果
            if request.save_intermediate_results:
                await self._save_intermediate_results(request, response)
            
            log_event("info", "batch_filling_complete", f"批量填充完成，请求ID: {request_id}", {
                "batch_id": request.batch_id,
                "processed_count": response.processed_count,
                "successful_count": response.successful_count,
                "failed_count": response.failed_count,
                "processing_time": processing_time,
                "processing_rate": response.processing_rate
            })
            
            end_monitoring(monitor_id, True)
            return response
            
        except Exception as e:
            error_msg = f"批量填充失败: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            # 处理错误
            error_info = await handle_template_error(e, {
                "operation": "batch_filling",
                "batch_id": request.batch_id,
                "request_id": request_id,
                "processing_time": processing_time
            }, request_id)
            
            end_monitoring(monitor_id, False, error_info)
            
            return BatchFillResponse(
                success=False,
                batch_id=request.batch_id,
                processed_templates=[],
                failed_templates=[],
                skipped_templates=[],
                total_templates=len(request.templates),
                processed_count=0,
                successful_count=0,
                failed_count=0,
                skipped_count=0,
                processing_time=processing_time,
                average_processing_time=0.0,
                processing_rate=0.0,
                total_retries=0,
                retry_success_rate=0.0,
                error_message=error_msg,
                error_details={"error": str(e), "type": type(e).__name__},
                request_id=request_id
            )
    
    async def _initialize_batch_processing(self, request: BatchFillRequest):
        """初始化批量处理"""
        # 初始化进度跟踪
        progress = BatchProgress(
            batch_id=request.batch_id,
            total_templates=len(request.templates)
        )
        self._batch_progress[request.batch_id] = progress
        
        # 初始化状态
        self._batch_status[request.batch_id] = BatchStatus.INITIALIZING
        
        # 初始化取消事件
        self._cancel_events[request.batch_id] = threading.Event()
        
        # 初始化性能监控
        self._performance_metrics[request.batch_id] = []
        self._memory_usage_history[request.batch_id] = []
        
        # 初始化线程池
        if self._executor is None:
            self._executor = ThreadPoolExecutor(max_workers=request.max_workers)
        
        # 记录初始内存使用
        if request.enable_memory_monitoring:
            initial_memory = MemoryUsage.get_current()
            self._memory_usage_history[request.batch_id].append(initial_memory)
        
        self.logger.info(f"批量处理初始化完成，批次ID: {request.batch_id}")
    
    async def _cleanup_batch_processing(self, batch_id: str):
        """清理批量处理状态"""
        # 清理状态
        self._batch_progress.pop(batch_id, None)
        self._batch_status.pop(batch_id, None)
        self._cancel_events.pop(batch_id, None)
        
        # 清理性能数据
        self._performance_metrics.pop(batch_id, None)
        self._memory_usage_history.pop(batch_id, None)
        
        # 强制垃圾回收
        with self._gc_lock:
            gc.collect()
        
        self.logger.info(f"批量处理状态清理完成，批次ID: {batch_id}")
    
    async def _sequential_fill(self, request: BatchFillRequest) -> Dict[str, Any]:
        """顺序填充处理"""
        self._batch_status[request.batch_id] = BatchStatus.PROCESSING
        
        processed_templates = []
        failed_templates = []
        skipped_templates = []
        total_retries = 0
        retry_success_count = 0
        
        for i, template in enumerate(request.templates):
            # 检查是否取消
            if self._cancel_events[request.batch_id].is_set():
                break
            
            # 更新进度
            progress = self._batch_progress[request.batch_id]
            progress.processed_templates = i
            progress.current_template = template.metadata.template_id
            
            # 内存监控
            if request.enable_memory_monitoring:
                await self._monitor_memory_usage(request.batch_id, request)
            
            try:
                # 处理单个模板
                template_result, retries = await self._process_single_template(
                    template, request, i
                )
                
                total_retries += retries
                if retries > 0 and template_result.success:
                    retry_success_count += 1
                
                processed_templates.append(template_result)
                progress.successful_templates += 1
                
                # 进度回调
                if request.progress_callback:
                    await self._call_progress_callback(request, progress)
                
            except Exception as e:
                error_info = {
                    "template_id": template.metadata.template_id,
                    "error": str(e),
                    "type": type(e).__name__
                }
                failed_templates.append(error_info)
                progress.failed_templates += 1
                
                self.logger.error(f"模板处理失败: {template.metadata.template_id}, 错误: {e}")
        
        # 更新最终进度
        progress = self._batch_progress[request.batch_id]
        progress.processed_templates = len(request.templates)
        progress.current_template = None
        
        retry_success_rate = retry_success_count / total_retries if total_retries > 0 else 0.0
        
        return {
            "processed_templates": processed_templates,
            "failed_templates": failed_templates,
            "skipped_templates": skipped_templates,
            "total_retries": total_retries,
            "retry_success_rate": retry_success_rate
        }
    
    async def _concurrent_fill(self, request: BatchFillRequest) -> Dict[str, Any]:
        """并发填充处理"""
        self._batch_status[request.batch_id] = BatchStatus.PROCESSING
        
        processed_templates = []
        failed_templates = []
        skipped_templates = []
        total_retries = 0
        retry_success_count = 0
        
        # 创建信号量限制并发数
        semaphore = asyncio.Semaphore(request.max_workers)
        
        async def process_template_with_semaphore(template: GJB438CTemplate, index: int):
            async with semaphore:
                # 检查是否取消
                if self._cancel_events[request.batch_id].is_set():
                    return None, 0
                
                # 更新进度
                progress = self._batch_progress[request.batch_id]
                progress.current_template = template.metadata.template_id
                
                # 内存监控
                if request.enable_memory_monitoring:
                    await self._monitor_memory_usage(request.batch_id, request)
                
                try:
                    # 处理单个模板
                    template_result, retries = await self._process_single_template(
                        template, request, index
                    )
                    
                    # 更新进度
                    progress.processed_templates += 1
                    if template_result.success:
                        progress.successful_templates += 1
                    else:
                        progress.failed_templates += 1
                    
                    return template_result, retries
                    
                except Exception as e:
                    error_info = {
                        "template_id": template.metadata.template_id,
                        "error": str(e),
                        "type": type(e).__name__
                    }
                    failed_templates.append(error_info)
                    progress.failed_templates += 1
                    
                    self.logger.error(f"模板处理失败: {template.metadata.template_id}, 错误: {e}")
                    return None, 0
        
        # 创建并发任务
        tasks = [
            process_template_with_semaphore(template, i)
            for i, template in enumerate(request.templates)
        ]
        
        # 执行并发任务
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理结果
        for result, retries in results:
            if isinstance(result, Exception):
                self.logger.error(f"并发任务异常: {result}")
                continue
            
            if result is not None:
                processed_templates.append(result)
                total_retries += retries
                if retries > 0 and result.success:
                    retry_success_count += 1
        
        # 更新最终进度
        progress = self._batch_progress[request.batch_id]
        progress.processed_templates = len(request.templates)
        progress.current_template = None
        
        retry_success_rate = retry_success_count / total_retries if total_retries > 0 else 0.0
        
        return {
            "processed_templates": processed_templates,
            "failed_templates": failed_templates,
            "skipped_templates": skipped_templates,
            "total_retries": total_retries,
            "retry_success_rate": retry_success_rate
        }
    
    async def _batch_fill_mode(self, request: BatchFillRequest) -> Dict[str, Any]:
        """批量填充处理模式"""
        self._batch_status[request.batch_id] = BatchStatus.PROCESSING
        
        processed_templates = []
        failed_templates = []
        skipped_templates = []
        total_retries = 0
        retry_success_count = 0
        
        # 分批处理
        batch_size = request.batch_size
        total_templates = len(request.templates)
        
        for batch_start in range(0, total_templates, batch_size):
            # 检查是否取消
            if self._cancel_events[request.batch_id].is_set():
                break
            
            batch_end = min(batch_start + batch_size, total_templates)
            batch_templates = request.templates[batch_start:batch_end]
            
            self.logger.info(f"处理批次 {batch_start//batch_size + 1}: {len(batch_templates)} 个模板")
            
            # 并发处理当前批次
            batch_request = BatchFillRequest(
                **request.model_dump(),
                templates=batch_templates,
                processing_mode=ProcessingMode.CONCURRENT
            )
            
            batch_result = await self._concurrent_fill(batch_request)
            
            # 合并结果
            processed_templates.extend(batch_result["processed_templates"])
            failed_templates.extend(batch_result["failed_templates"])
            skipped_templates.extend(batch_result["skipped_templates"])
            total_retries += batch_result["total_retries"]
            retry_success_count += int(batch_result["retry_success_rate"] * batch_result["total_retries"])
            
            # 批次间内存清理
            if request.enable_memory_monitoring:
                await self._force_gc_if_needed(request.batch_id, request)
        
        retry_success_rate = retry_success_count / total_retries if total_retries > 0 else 0.0
        
        return {
            "processed_templates": processed_templates,
            "failed_templates": failed_templates,
            "skipped_templates": skipped_templates,
            "total_retries": total_retries,
            "retry_success_rate": retry_success_rate
        }
    
    async def _adaptive_fill(self, request: BatchFillRequest) -> Dict[str, Any]:
        """自适应填充处理"""
        self._batch_status[request.batch_id] = BatchStatus.PROCESSING
        
        # 根据系统资源自适应选择处理模式
        memory_usage = MemoryUsage.get_current()
        
        if memory_usage.percentage > 80.0:
            # 内存使用率高，使用顺序处理
            self.logger.info("内存使用率高，使用顺序处理模式")
            return await self._sequential_fill(request)
        elif len(request.templates) > 50:
            # 模板数量多，使用批量处理
            self.logger.info("模板数量多，使用批量处理模式")
            return await self._batch_fill_mode(request)
        else:
            # 默认使用并发处理
            self.logger.info("使用并发处理模式")
            return await self._concurrent_fill(request)
    
    async def _process_single_template(self, template: GJB438CTemplate, 
                                   request: BatchFillRequest, index: int) -> Tuple[TemplateFillResponse, int]:
        """处理单个模板"""
        retries = 0
        
        for attempt in range(request.max_retries + 1):
            try:
                # 构建填充请求
                fill_request = TemplateFillRequest(
                    template_id=template.metadata.template_id,
                    template=template,
                    fill_all_fields=request.fill_all_fields,
                    require_confirmation_for_required=request.require_confirmation_for_required,
                    max_concurrent_fields=5,
                    timeout_per_field=60
                )
                
                # 执行填充
                fill_response = await self.field_filler.fill_template(fill_request)
                
                # 如果启用智能填充且失败，尝试智能填充
                if not fill_response.success and request.enable_intelligent_fill:
                    await self._try_intelligent_fill(template, fill_response)
                
                return fill_response, retries
                
            except Exception as e:
                retries += 1
                
                if attempt < request.max_retries:
                    # 计算重试延迟
                    delay = self._calculate_retry_delay(request.retry_strategy, request.retry_delay, attempt)
                    
                    self.logger.warning(f"模板处理失败，{delay}秒后重试 (尝试 {attempt + 1}/{request.max_retries + 1}): {e}")
                    
                    await asyncio.sleep(delay)
                else:
                    # 最后一次尝试失败
                    raise e
    
    async def _try_intelligent_fill(self, template: GJB438CTemplate, fill_response: TemplateFillResponse):
        """尝试智能填充失败的字段"""
        try:
            for failed_field in fill_response.failed_fields:
                # 查找对应的模板字段
                template_field = next(
                    (f for f in template.fields if f.field_id == failed_field.field_id),
                    None
                )
                
                if template_field:
                    # 构建智能填充请求
                    context = FillContext(
                        template_id=template.metadata.template_id,
                        field_id=template_field.field_id,
                        field_name=template_field.field_name,
                        field_type=template_field.field_type,
                        document_context=template.raw_content,
                        constraints=template_field.constraints,
                        validations=template_field.validations
                    )
                    
                    intelligent_request = IntelligentFillRequest(
                        context=context,
                        max_suggestions=1,
                        min_confidence=0.6
                    )
                    
                    # 执行智能填充
                    intelligent_response = await self.intelligent_filler.intelligent_fill(intelligent_request)
                    
                    if intelligent_response.success and intelligent_response.primary_suggestion:
                        # 更新失败字段的结果
                        failed_field.filled_value = intelligent_response.primary_suggestion.value
                        failed_field.success = True
                        failed_field.fill_status = "completed"
                        failed_field.confidence_score = intelligent_response.primary_suggestion.confidence_score
                        
                        self.logger.info(f"智能填充成功修复字段: {failed_field.field_id}")
        
        except Exception as e:
            self.logger.warning(f"智能填充尝试失败: {e}")
    
    def _calculate_retry_delay(self, strategy: RetryStrategy, base_delay: float, attempt: int) -> float:
        """计算重试延迟"""
        if strategy == RetryStrategy.NONE:
            return 0.0
        elif strategy == RetryStrategy.FIXED:
            return base_delay
        elif strategy == RetryStrategy.EXPONENTIAL:
            return base_delay * (2 ** attempt)
        elif strategy == RetryStrategy.ADAPTIVE:
            # 自适应延迟：基于失败次数增加延迟
            return base_delay * (1 + attempt * 0.5)
        else:
            return base_delay
    
    async def _monitor_memory_usage(self, batch_id: str, request: BatchFillRequest):
        """监控内存使用"""
        if not request.enable_memory_monitoring:
            return
        
        try:
            current_memory = MemoryUsage.get_current()
            self._memory_usage_history[batch_id].append(current_memory)
            
            # 检查是否超过内存限制
            if current_memory.process_mb > request.memory_limit_mb:
                self.logger.warning(f"内存使用超过限制: {current_memory.process_mb:.2f}MB > {request.memory_limit_mb:.2f}MB")
                
                # 强制垃圾回收
                await self._force_gc_if_needed(batch_id, request)
            
            # 检查是否需要垃圾回收
            if current_memory.percentage > request.gc_threshold * 100:
                await self._force_gc_if_needed(batch_id, request)
                
        except Exception as e:
            self.logger.error(f"内存监控失败: {e}")
    
    async def _force_gc_if_needed(self, batch_id: str, request: BatchFillRequest):
        """在需要时强制垃圾回收"""
        try:
            with self._gc_lock:
                # 记录GC前内存
                before_gc = MemoryUsage.get_current()
                
                # 执行垃圾回收
                gc.collect()
                
                # 记录GC后内存
                after_gc = MemoryUsage.get_current()
                
                memory_freed = before_gc.process_mb - after_gc.process_mb
                
                self.logger.info(f"执行垃圾回收，释放内存: {memory_freed:.2f}MB")
                
        except Exception as e:
            self.logger.error(f"强制垃圾回收失败: {e}")
    
    async def _call_progress_callback(self, request: BatchFillRequest, progress: BatchProgress):
        """调用进度回调"""
        try:
            if request.progress_callback:
                # 这里可以实现具体的回调逻辑
                # 例如发送WebSocket消息、写入日志文件等
                pass
        except Exception as e:
            self.logger.error(f"进度回调失败: {e}")
    
    def _get_peak_memory_usage(self, batch_id: str) -> float:
        """获取峰值内存使用"""
        memory_history = self._memory_usage_history.get(batch_id, [])
        if not memory_history:
            return 0.0
        
        return max(memory.process_mb for memory in memory_history)
    
    def _get_average_memory_usage(self, batch_id: str) -> float:
        """获取平均内存使用"""
        memory_history = self._memory_usage_history.get(batch_id, [])
        if not memory_history:
            return 0.0
        
        total_memory = sum(memory.process_mb for memory in memory_history)
        return total_memory / len(memory_history)
    
    async def _save_intermediate_results(self, request: BatchFillRequest, response: BatchFillResponse):
        """保存中间结果"""
        try:
            if not request.output_directory:
                return
            
            output_dir = Path(request.output_directory)
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # 保存JSON格式结果
            json_file = output_dir / f"batch_result_{request.batch_id}.json"
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(response.model_dump(), f, indent=2, ensure_ascii=False, default=str)
            
            # 保存Markdown格式结果
            md_file = output_dir / f"batch_result_{request.batch_id}.md"
            with open(md_file, 'w', encoding='utf-8') as f:
                f.write(f"# 批量填充结果报告\n\n")
                f.write(f"**批次ID**: {request.batch_id}\n")
                f.write(f"**处理时间**: {response.processing_time:.2f}秒\n")
                f.write(f"**总模板数**: {response.total_templates}\n")
                f.write(f"**成功数**: {response.successful_count}\n")
                f.write(f"**失败数**: {response.failed_count}\n")
                f.write(f"**处理速率**: {response.processing_rate:.2f}模板/秒\n\n")
                
                if response.failed_templates:
                    f.write("## 失败模板\n\n")
                    for failed in response.failed_templates:
                        f.write(f"- **{failed.get('template_id', 'Unknown')}**: {failed.get('error', 'Unknown error')}\n")
            
            self.logger.info(f"中间结果已保存到: {output_dir}")
            
        except Exception as e:
            self.logger.error(f"保存中间结果失败: {e}")
    
    def get_batch_progress(self, batch_id: str) -> Optional[BatchProgress]:
        """获取批量处理进度"""
        return self._batch_progress.get(batch_id)
    
    def get_batch_status(self, batch_id: str) -> Optional[BatchStatus]:
        """获取批量处理状态"""
        return self._batch_status.get(batch_id)
    
    async def cancel_batch(self, batch_id: str) -> bool:
        """取消批量处理"""
        try:
            if batch_id in self._cancel_events:
                self._cancel_events[batch_id].set()
                self._batch_status[batch_id] = BatchStatus.CANCELLED
                self.logger.info(f"批量处理已取消，批次ID: {batch_id}")
                return True
            else:
                self.logger.warning(f"未找到批次，无法取消: {batch_id}")
                return False
        except Exception as e:
            self.logger.error(f"取消批量处理失败: {e}")
            return False
    
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """实现BaseService的抽象方法"""
        request = BatchFillRequest(**input_data)
        response = await self.batch_fill(request)
        
        # 返回标准响应格式
        return response.model_dump()
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        base_health = await super().health_check()
        
        # 添加批量填充器特定的健康检查
        filler_health = {
            "field_filler_available": self.field_filler is not None,
            "intelligent_filler_available": self.intelligent_filler is not None,
            "active_batches": len(self._batch_progress),
            "thread_pool_available": self._executor is not None,
            "current_memory_usage": MemoryUsage.get_current().process_mb
        }
        
        base_health.update(filler_health)
        return base_health