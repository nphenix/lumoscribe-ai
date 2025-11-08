#!/usr/bin/env python3
"""
GJB438C批量合规检查器
实现批量文档合规性检查，支持并发处理和性能优化
"""

import json
import logging
import asyncio
from typing import Dict, List, Optional, Any, Union, Tuple
from datetime import datetime
from enum import Enum
from dataclasses import dataclass
import uuid
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import psutil

# 核心基础设施
from core.base_service import BaseService
from core.config import settings

# 数据模型
from .models import (
    BatchComplianceRequest, BatchComplianceResponse, ComplianceCheckRequest,
    ComplianceCheckResponse, ComplianceAnalysisResult, ComplianceScore,
    ComplianceLevel
)
from core.models.gjb438c_models import GJB438CTemplate

# 错误处理
from services.gjb438c_error_handler import get_error_handler, start_monitoring, end_monitoring, log_event

# 导入已实现的组件
from .rule_engine import ComplianceRuleEngine
from .ai_agent import AIComplianceAgent, AgentContext
from .knowledge_graph import KnowledgeGraphEngine


class BatchProcessingStatus(str, Enum):
    """批量处理状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class BatchJob:
    """批量任务数据类"""
    job_id: str
    templates: List[GJB438CTemplate]
    status: BatchProcessingStatus
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    results: List[ComplianceCheckResponse] = None
    errors: List[str] = None
    
    def __post_init__(self):
        if self.results is None:
            self.results = []
        if self.errors is None:
            self.errors = []


class BatchComplianceChecker(BaseService):
    """
    GJB438C批量合规检查器
    
    功能特性：
    1. 批量文档合规性检查
    2. 支持并发处理和性能优化
    3. 集成现有的错误处理机制
    4. 实时进度监控和状态管理
    5. 资源管理和负载均衡
    6. 结果聚合和汇总报告生成
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """初始化批量合规检查器"""
        super().__init__()
        
        self.config = config or {}
        self.error_handler = get_error_handler()
        
        # 处理配置
        self.max_concurrent_checks = self.config.get("max_concurrent_checks", 3)
        self.timeout_per_check = self.config.get("timeout_per_check", 300)  # 5分钟
        self.enable_progress_monitoring = self.config.get("enable_progress_monitoring", True)
        self.enable_resource_monitoring = self.config.get("enable_resource_monitoring", True)
        
        # 初始化组件
        self.rule_engine = ComplianceRuleEngine()
        self.ai_agent = AIComplianceAgent()
        self.knowledge_graph = KnowledgeGraphEngine()
        
        # 任务管理
        self.active_jobs: Dict[str, BatchJob] = {}
        self.job_history: List[BatchJob] = []
        self.max_history_size = self.config.get("max_history_size", 100)
        
        # 性能监控
        self.performance_metrics = {
            "total_checks": 0,
            "successful_checks": 0,
            "failed_checks": 0,
            "average_processing_time": 0.0,
            "total_processing_time": 0.0,
            "peak_memory_usage": 0.0,
            "peak_cpu_usage": 0.0
        }
        
        # 线程池
        self.executor = ThreadPoolExecutor(max_workers=self.max_concurrent_checks)
        
        self.logger.info(f"GJB438C批量合规检查器初始化完成，最大并发数: {self.max_concurrent_checks}")
    
    async def check_batch_compliance(self, request: BatchComplianceRequest) -> BatchComplianceResponse:
        """
        批量合规检查
        
        Args:
            request: 批量合规检查请求
            
        Returns:
            BatchComplianceResponse: 批量检查响应
        """
        start_time = datetime.utcnow()
        batch_id = str(uuid.uuid4())
        
        # 开始性能监控
        monitor_id = start_monitoring("batch_compliance_check", batch_id)
        
        try:
            log_event("info", "batch_compliance_check_start", f"开始批量合规检查，批次ID: {batch_id}", {
                "template_count": len(request.templates),
                "max_concurrent_checks": self.max_concurrent_checks,
                "enable_ai_analysis": request.enable_ai_analysis,
                "enable_knowledge_graph": request.enable_knowledge_graph
            })
            
            # 创建批量任务
            batch_job = BatchJob(
                job_id=batch_id,
                templates=request.templates,
                status=BatchProcessingStatus.RUNNING,
                created_at=start_time,
                started_at=start_time
            )
            
            self.active_jobs[batch_id] = batch_job
            
            # 验证输入
            validation_result = self._validate_batch_request(request)
            if not validation_result["valid"]:
                end_monitoring(monitor_id, False)
                return BatchComplianceResponse(
                    success=False,
                    individual_results=[],
                    summary_report=None,
                    message=f"批量请求验证失败: {validation_result['error']}",
                    request_id=batch_id,
                    total_processing_time=0.0,
                    average_processing_time=0.0,
                    total_templates=len(request.templates),
                    successful_checks=0,
                    failed_checks=0,
                    error_code="VALIDATION_FAILED",
                    error_details=validation_result
                )
            
            # 执行批量检查
            if self.enable_progress_monitoring:
                self._start_progress_monitoring(batch_id, len(request.templates))
            
            individual_results = await self._execute_batch_checks(request, batch_id)
            
            # 生成汇总报告
            summary_report = await self._generate_summary_report(individual_results, request)
            
            # 更新任务状态
            batch_job.status = BatchProcessingStatus.COMPLETED
            batch_job.completed_at = datetime.utcnow()
            batch_job.results = individual_results
            
            # 更新性能指标
            self._update_performance_metrics(individual_results, start_time)
            
            # 清理资源
            if self.enable_progress_monitoring:
                self._stop_progress_monitoring(batch_id)
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            average_time = processing_time / len(request.templates) if request.templates else 0
            
            log_event("info", "batch_compliance_check_success", f"批量合规检查完成，批次ID: {batch_id}", {
                "total_templates": len(request.templates),
                "successful_checks": len([r for r in individual_results if r.success]),
                "failed_checks": len([r for r in individual_results if not r.success]),
                "total_processing_time": processing_time,
                "average_processing_time": average_time
            })
            
            end_monitoring(monitor_id, True)
            
            return BatchComplianceResponse(
                success=True,
                individual_results=individual_results,
                summary_report=summary_report,
                message="批量合规检查完成",
                request_id=batch_id,
                total_processing_time=processing_time,
                average_processing_time=average_time,
                total_templates=len(request.templates),
                successful_checks=len([r for r in individual_results if r.success]),
                failed_checks=len([r for r in individual_results if not r.success])
            )
            
        except Exception as e:
            error_msg = f"批量合规检查失败: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            # 更新任务状态
            if batch_id in self.active_jobs:
                self.active_jobs[batch_id].status = BatchProcessingStatus.FAILED
                self.active_jobs[batch_id].errors = [error_msg]
                self.active_jobs[batch_id].completed_at = datetime.utcnow()
            
            end_monitoring(monitor_id, False)
            
            return BatchComplianceResponse(
                success=False,
                individual_results=[],
                summary_report=None,
                message=error_msg,
                request_id=batch_id,
                total_processing_time=processing_time,
                average_processing_time=0.0,
                total_templates=len(request.templates),
                successful_checks=0,
                failed_checks=len(request.templates),
                error_code="BATCH_CHECK_FAILED",
                error_details={"error": str(e), "type": type(e).__name__}
            )
        finally:
            # 移除活动任务
            if batch_id in self.active_jobs:
                completed_job = self.active_jobs.pop(batch_id)
                self.job_history.append(completed_job)
                
                # 限制历史记录大小
                if len(self.job_history) > self.max_history_size:
                    self.job_history = self.job_history[-self.max_history_size:]

    async def check_batch_compliance_compat(self, templates: List[GJB438CTemplate], **kwargs) -> BatchComplianceResponse:
        """
        批量合规检查（兼容方法）
        
        Args:
            templates: 模板列表
            **kwargs: 其他参数
            
        Returns:
            BatchComplianceResponse: 批量检查响应
        """
        # 创建批量请求
        request = BatchComplianceRequest(
            templates=templates,
            max_concurrent_checks=kwargs.get("max_concurrent_checks", 3),
            check_categories=kwargs.get("check_categories", []),
            compliance_level_threshold=kwargs.get("compliance_level_threshold", ComplianceLevel.MINOR),
            enable_ai_analysis=kwargs.get("enable_ai_analysis", True),
            enable_knowledge_graph=kwargs.get("enable_knowledge_graph", True),
            include_suggestions=kwargs.get("include_suggestions", True),
            output_format=kwargs.get("output_format", "both"),
            generate_summary_report=kwargs.get("generate_summary_report", True)
        )
        
        return await self.check_batch_compliance(request)
    
    def _validate_batch_request(self, request: BatchComplianceRequest) -> Dict[str, Any]:
        """验证批量请求"""
        try:
            # 检查模板列表
            if not request.templates:
                return {"valid": False, "error": "模板列表不能为空"}
            
            if len(request.templates) > 100:  # 限制最大数量
                return {"valid": False, "error": "单次批量检查模板数量不能超过100个"}
            
            # 检查每个模板
            for i, template in enumerate(request.templates):
                if not template.metadata.template_id:
                    return {"valid": False, "error": f"第{i+1}个模板缺少ID"}
                
                if not template.metadata.template_name:
                    return {"valid": False, "error": f"第{i+1}个模板缺少名称"}
            
            # 检查并发数
            if request.max_concurrent_checks < 1 or request.max_concurrent_checks > 10:
                return {"valid": False, "error": "并发检查数必须在1-10之间"}
            
            return {"valid": True}
            
        except Exception as e:
            return {"valid": False, "error": f"请求验证异常: {str(e)}"}
    
    async def _execute_batch_checks(self, request: BatchComplianceRequest, batch_id: str) -> List[ComplianceCheckResponse]:
        """执行批量检查"""
        try:
            # 准备检查任务
            check_tasks = []
            
            for i, template in enumerate(request.templates):
                # 创建单个检查请求
                check_request = ComplianceCheckRequest(
                    template=template,
                    check_categories=request.check_categories,
                    compliance_level_threshold=request.compliance_level_threshold,
                    enable_ai_analysis=request.enable_ai_analysis,
                    enable_knowledge_graph=request.enable_knowledge_graph,
                    include_suggestions=request.include_suggestions,
                    include_detailed_analysis=False  # BatchComplianceRequest中没有此属性，使用默认值
                )
                
                # 创建异步任务
                task = self._create_check_task(check_request, i, batch_id)
                check_tasks.append(task)
            
            # 执行并发检查
            results = await asyncio.gather(*check_tasks, return_exceptions=True)
            
            # 处理结果
            individual_results = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    # 处理异常
                    error_response = ComplianceCheckResponse(
                        success=False,
                        analysis_result=None,
                        message=f"检查失败: {str(result)}",
                        request_id=f"{batch_id}_{i}",
                        processing_time=0.0,
                        error_code="CHECK_FAILED",
                        error_details={"error": str(result), "type": type(result).__name__}
                    )
                    individual_results.append(error_response)
                else:
                    individual_results.append(result)
            
            return individual_results
            
        except Exception as e:
            self.logger.error(f"批量检查执行失败: {e}")
            return []
    
    def _create_check_task(self, check_request: ComplianceCheckRequest, index: int, batch_id: str) -> asyncio.Task:
        """创建检查任务"""
        async def check_task():
            try:
                # 记录开始时间
                start_time = time.time()
                
                # 资源监控
                if self.enable_resource_monitoring:
                    initial_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
                    initial_cpu = psutil.cpu_percent()
                
                # 执行合规检查
                if check_request.enable_ai_analysis:
                    # 使用AI代理进行分析
                    context = AgentContext(template=check_request.template)
                    analysis_result = await self.ai_agent.analyze_compliance_with_ai(context)
                    
                    response = ComplianceCheckResponse(
                        success=True,
                        analysis_result=analysis_result,
                        message="AI合规分析完成",
                        request_id=f"{batch_id}_{index}",
                        processing_time=time.time() - start_time
                    )
                else:
                    # 使用规则引擎进行检查
                    response = await self.rule_engine.check_compliance(check_request)
                    response.request_id = f"{batch_id}_{index}"
                
                # 资源监控记录
                if self.enable_resource_monitoring:
                    final_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
                    final_cpu = psutil.cpu_percent()
                    
                    # 更新峰值使用量
                    self.performance_metrics["peak_memory_usage"] = max(
                        self.performance_metrics["peak_memory_usage"],
                        final_memory - initial_memory
                    )
                    self.performance_metrics["peak_cpu_usage"] = max(
                        self.performance_metrics["peak_cpu_usage"],
                        final_cpu - initial_cpu
                    )
                
                # 更新进度
                if self.enable_progress_monitoring:
                    self._update_progress(batch_id, index + 1)
                
                return response
                
            except Exception as e:
                self.logger.error(f"检查任务 {index} 失败: {e}")
                return ComplianceCheckResponse(
                    success=False,
                    analysis_result=None,
                    message=f"检查失败: {str(e)}",
                    request_id=f"{batch_id}_{index}",
                    processing_time=0.0,
                    error_code="TASK_FAILED",
                    error_details={"error": str(e), "type": type(e).__name__}
                )
        
        # 创建异步任务
        return asyncio.create_task(check_task())
    
    def _start_progress_monitoring(self, batch_id: str, total_templates: int):
        """开始进度监控"""
        try:
            progress_data = {
                "batch_id": batch_id,
                "total_templates": total_templates,
                "completed_templates": 0,
                "start_time": datetime.utcnow().isoformat(),
                "estimated_completion": None
            }
            
            # 这里可以集成到外部监控系统
            self.logger.info(f"开始进度监控: {batch_id}, 总数: {total_templates}")
            
        except Exception as e:
            self.logger.error(f"进度监控启动失败: {e}")
    
    def _update_progress(self, batch_id: str, completed_count: int):
        """更新进度"""
        try:
            # 这里可以更新外部监控系统
            total_templates = len(self.active_jobs[batch_id].templates)
            progress_percentage = (completed_count / total_templates * 100) if total_templates > 0 else 0
            self.logger.info(f"更新进度 {batch_id}: {completed_count}/{total_templates} ({progress_percentage:.1f}%)")
            
        except Exception as e:
            self.logger.error(f"进度更新失败: {e}")
    
    def _stop_progress_monitoring(self, batch_id: str):
        """停止进度监控"""
        try:
            self.logger.info(f"停止进度监控: {batch_id}")
        except Exception as e:
            self.logger.error(f"进度监控停止失败: {e}")
    
    async def _generate_summary_report(self, individual_results: List[ComplianceCheckResponse], request: BatchComplianceRequest) -> Dict[str, Any]:
        """生成汇总报告"""
        try:
            # 统计信息
            total_templates = len(individual_results)
            successful_checks = len([r for r in individual_results if r.success])
            failed_checks = total_templates - successful_checks
            
            # 合规性统计
            all_violations = []
            compliance_scores = []
            total_processing_time = 0.0
            
            for result in individual_results:
                if result.success and result.analysis_result:
                    all_violations.extend(result.analysis_result.violations)
                    compliance_scores.append(result.analysis_result.compliance_score.overall_score)
                
                total_processing_time += result.processing_time
            
            # 计算平均指标
            average_compliance_score = sum(compliance_scores) / len(compliance_scores) if compliance_scores else 0.0
            average_processing_time = total_processing_time / total_templates if total_templates > 0 else 0.0
            
            # 违规统计
            violation_stats = {
                "total_violations": len(all_violations),
                "by_category": {},
                "by_level": {},
                "by_type": {}
            }
            
            for violation in all_violations:
                # 按类别统计 - 兼容枚举和字符串
                category = violation.category.value if hasattr(violation.category, 'value') else str(violation.category)
                violation_stats["by_category"][category] = violation_stats["by_category"].get(category, 0) + 1
                
                # 按级别统计 - 兼容枚举和字符串
                level = violation.level.value if hasattr(violation.level, 'value') else str(violation.level)
                violation_stats["by_level"][level] = violation_stats["by_level"].get(level, 0) + 1
                
                # 按类型统计 - 兼容枚举和字符串
                vtype = violation.violation_type.value if hasattr(violation.violation_type, 'value') else str(violation.violation_type)
                violation_stats["by_type"][vtype] = violation_stats["by_type"].get(vtype, 0) + 1
            
            # 生成汇总报告
            summary_report = {
                "batch_summary": {
                    "total_templates": total_templates,
                    "successful_checks": successful_checks,
                    "failed_checks": failed_checks,
                    "success_rate": (successful_checks / total_templates * 100) if total_templates > 0 else 0.0,
                    "total_processing_time": total_processing_time,
                    "average_processing_time": average_processing_time
                },
                "compliance_summary": {
                    "average_compliance_score": average_compliance_score,
                    "total_violations": len(all_violations),
                    "violation_statistics": violation_stats,
                    "compliance_distribution": self._calculate_compliance_distribution(compliance_scores)
                },
                "performance_metrics": {
                    "peak_memory_usage": self.performance_metrics["peak_memory_usage"],
                    "peak_cpu_usage": self.performance_metrics["peak_cpu_usage"],
                    "concurrent_checks": self.max_concurrent_checks,
                    "throughput": total_templates / total_processing_time if total_processing_time > 0 else 0.0  # 模板/秒
                },
                "recommendations": self._generate_batch_recommendations(individual_results, violation_stats),
                "generated_at": datetime.utcnow().isoformat()
            }
            
            return summary_report
            
        except Exception as e:
            self.logger.error(f"汇总报告生成失败: {e}")
            return {"error": str(e)}
    
    def _calculate_compliance_distribution(self, compliance_scores: List[float]) -> Dict[str, Any]:
        """计算合规性分布"""
        try:
            if not compliance_scores:
                return {"ranges": {}, "percentages": {}}
            
            # 定义评分区间
            ranges = {
                "excellent": {"min": 90, "max": 100, "count": 0},
                "good": {"min": 80, "max": 89.9, "count": 0},
                "fair": {"min": 60, "max": 79.9, "count": 0},
                "poor": {"min": 0, "max": 59.9, "count": 0}
            }
            
            # 统计各区间数量
            for score in compliance_scores:
                for range_name, range_info in ranges.items():
                    if range_info["min"] <= score <= range_info["max"]:
                        range_info["count"] += 1
                        break
            
            # 计算百分比
            total_count = len(compliance_scores)
            percentages = {}
            for range_name, range_info in ranges.items():
                percentages[range_name] = (range_info["count"] / total_count * 100) if total_count > 0 else 0.0
            
            return {
                "ranges": ranges,
                "percentages": percentages
            }
            
        except Exception as e:
            self.logger.error(f"合规性分布计算失败: {e}")
            return {"error": str(e)}
    
    def _generate_batch_recommendations(self, individual_results: List[ComplianceCheckResponse], violation_stats: Dict[str, Any]) -> List[str]:
        """生成批量改进建议"""
        try:
            recommendations = []
            
            # 基于整体成功率建议
            success_rate = len([r for r in individual_results if r.success]) / len(individual_results) if individual_results else 0.0
            
            if success_rate < 0.8:
                recommendations.append("批量检查成功率较低，建议检查模板质量和系统资源")
            
            # 基于违规统计建议
            total_violations = violation_stats.get("total_violations", 0)
            if total_violations > 0:
                # 找出最常见的违规类别
                by_category = violation_stats.get("by_category", {})
                if by_category:
                    max_category = max(by_category.items(), key=lambda x: x[1])
                    recommendations.append(f"最常见的违规类别是'{max_category[0]}'，建议重点关注该类别的合规性要求")
                
                # 找出最常见的违规级别
                by_level = violation_stats.get("by_level", {})
                if by_level:
                    max_level = max(by_level.items(), key=lambda x: x[1])
                    if max_level[0] in ["critical", "major"]:
                        recommendations.append(f"存在较多{max_level[0]}级别违规，建议立即进行整改")
            
            # 基于性能指标建议
            peak_memory = self.performance_metrics.get("peak_memory_usage", 0)
            if peak_memory > 1000:  # 超过1GB
                recommendations.append("内存使用峰值较高，建议优化并发数或增加系统内存")
            
            # 基于处理时间建议
            avg_processing_time = self.performance_metrics.get("average_processing_time", 0)
            if avg_processing_time > 60:  # 超过1分钟
                recommendations.append("平均处理时间较长，建议优化检查算法或增加并发数")
            
            return recommendations[:10]  # 最多返回10个建议
            
        except Exception as e:
            self.logger.error(f"批量建议生成失败: {e}")
            return []
    
    def _update_performance_metrics(self, individual_results: List[ComplianceCheckResponse], start_time: datetime):
        """更新性能指标"""
        try:
            total_time = (datetime.utcnow() - start_time).total_seconds()
            total_checks = len(individual_results)
            successful_checks = len([r for r in individual_results if r.success])
            failed_checks = total_checks - successful_checks
            
            # 更新累计指标
            self.performance_metrics["total_checks"] += total_checks
            self.performance_metrics["successful_checks"] += successful_checks
            self.performance_metrics["failed_checks"] += failed_checks
            self.performance_metrics["total_processing_time"] += total_time
            
            # 计算平均处理时间
            if self.performance_metrics["total_checks"] > 0:
                self.performance_metrics["average_processing_time"] = (
                    self.performance_metrics["total_processing_time"] / self.performance_metrics["total_checks"]
                )
            
            self.logger.info(f"性能指标更新: 总检查数={self.performance_metrics['total_checks']}, "
                           f"成功率={successful_checks/total_checks*100:.1f}%, "
                           f"平均处理时间={self.performance_metrics['average_processing_time']:.2f}秒")
            
        except Exception as e:
            self.logger.error(f"性能指标更新失败: {e}")
    
    def get_batch_status(self, batch_id: str) -> Optional[Dict[str, Any]]:
        """获取批量任务状态"""
        try:
            if batch_id in self.active_jobs:
                job = self.active_jobs[batch_id]
                
                return {
                    "batch_id": job.job_id,
                    "status": job.status.value,
                    "total_templates": len(job.templates),
                    "created_at": job.created_at.isoformat(),
                    "started_at": job.started_at.isoformat() if job.started_at else None,
                    "completed_at": job.completed_at.isoformat() if job.completed_at else None,
                    "progress": {
                        "completed": len(job.results) if job.results else 0,
                        "total": len(job.templates)
                    }
                }
            else:
                # 检查历史记录
                for job in self.job_history:
                    if job.job_id == batch_id:
                        return {
                            "batch_id": job.job_id,
                            "status": job.status.value,
                            "total_templates": len(job.templates),
                            "created_at": job.created_at.isoformat(),
                            "started_at": job.started_at.isoformat() if job.started_at else None,
                            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
                            "is_historical": True
                        }
            
            return None
            
        except Exception as e:
            self.logger.error(f"获取批量状态失败: {e}")
            return None
    
    def cancel_batch_job(self, batch_id: str) -> bool:
        """取消批量任务"""
        try:
            if batch_id in self.active_jobs:
                job = self.active_jobs[batch_id]
                if job.status in [BatchProcessingStatus.PENDING, BatchProcessingStatus.RUNNING]:
                    job.status = BatchProcessingStatus.CANCELLED
                    job.completed_at = datetime.utcnow()
                    self.logger.info(f"批量任务已取消: {batch_id}")
                    return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"取消批量任务失败: {e}")
            return False
    
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """实现BaseService的抽象方法"""
        # 转换输入数据为请求对象
        if "templates" in input_data:
            request = BatchComplianceRequest(**input_data)
            result = await self.check_batch_compliance(request)
            return result.model_dump()
        
        return {"error": "无效的输入数据"}
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        base_health = await super().health_check()
        
        # 添加批量检查器特定的健康检查
        batch_health = {
            "active_jobs": len(self.active_jobs),
            "job_history_size": len(self.job_history),
            "max_concurrent_checks": self.max_concurrent_checks,
            "performance_metrics": self.performance_metrics,
            "system_resources": {
                "memory_usage_mb": psutil.Process().memory_info().rss / 1024 / 1024,
                "cpu_usage_percent": psutil.cpu_percent(),
                "available_memory_mb": psutil.virtual_memory().available / 1024 / 1024
            },
            "component_status": {
                "rule_engine": "available",
                "ai_agent": "available",
                "knowledge_graph": "available"
            }
        }
        
        # 检查组件状态
        try:
            # 简单的组件健康检查
            self.rule_engine.health_check()
            batch_health["component_status"]["rule_engine"] = "healthy"
        except Exception:
            batch_health["component_status"]["rule_engine"] = "unhealthy"
        
        try:
            self.ai_agent.health_check()
            batch_health["component_status"]["ai_agent"] = "healthy"
        except Exception:
            batch_health["component_status"]["ai_agent"] = "unhealthy"
        
        try:
            self.knowledge_graph.health_check()
            batch_health["component_status"]["knowledge_graph"] = "healthy"
        except Exception:
            batch_health["component_status"]["knowledge_graph"] = "unhealthy"
        
        base_health.update(batch_health)
        return base_health