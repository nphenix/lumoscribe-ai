#!/usr/bin/env python3
"""
GJB438C填充报告生成器 - 核心组件
生成JSON和Markdown格式报告，支持合规性检查和质量评估
"""

import json
import asyncio
import logging
from typing import Dict, List, Optional, Any, Union, Tuple
from datetime import datetime
from enum import Enum
import uuid
from pathlib import Path
import jinja2
from dataclasses import dataclass, field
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
from services.gjb438c_template_field_filler import TemplateFillResponse, FieldFillResponse
from services.gjb438c_batch_field_filler import BatchFillResponse
from services.gjb438c_format_validator import FormatValidationResponse, ValidationResult

# 错误处理
from services.gjb438c_error_handler import (
    GJB438CErrorHandler, get_error_handler, handle_template_error,
    start_monitoring, end_monitoring, log_event
)

# 异常处理
from core.exceptions.base import LumoscribeException


class ReportFormat(str, Enum):
    """报告格式枚举"""
    JSON = "json"
    MARKDOWN = "markdown"
    HTML = "html"
    PDF = "pdf"
    EXCEL = "excel"


class ReportType(str, Enum):
    """报告类型枚举"""
    SINGLE_TEMPLATE = "single_template"         # 单模板报告
    BATCH_PROCESSING = "batch_processing"       # 批量处理报告
    VALIDATION_SUMMARY = "validation_summary"   # 验证摘要报告
    QUALITY_ASSESSMENT = "quality_assessment"   # 质量评估报告
    COMPREHENSIVE = "comprehensive"           # 综合报告


class QualityLevel(str, Enum):
    """质量等级枚举"""
    EXCELLENT = "excellent"      # 优秀
    GOOD = "good"               # 良好
    ACCEPTABLE = "acceptable"     # 可接受
    POOR = "poor"              # 差
    CRITICAL = "critical"        # 严重


@dataclass
class QualityMetrics:
    """质量指标"""
    completeness_score: float = 0.0      # 完整性评分
    accuracy_score: float = 0.0          # 准确性评分
    consistency_score: float = 0.0        # 一致性评分
    compliance_score: float = 0.0         # 合规性评分
    
    @property
    def overall_score(self) -> float:
        """总体评分"""
        return (
            self.completeness_score * 0.3 +
            self.accuracy_score * 0.3 +
            self.consistency_score * 0.2 +
            self.compliance_score * 0.2
        )
    
    @property
    def quality_level(self) -> QualityLevel:
        """质量等级"""
        if self.overall_score >= 90.0:
            return QualityLevel.EXCELLENT
        elif self.overall_score >= 80.0:
            return QualityLevel.GOOD
        elif self.overall_score >= 70.0:
            return QualityLevel.ACCEPTABLE
        elif self.overall_score >= 60.0:
            return QualityLevel.POOR
        else:
            return QualityLevel.CRITICAL


class ReportGenerationRequest(BaseModel):
    """报告生成请求模型"""
    report_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="报告ID")
    report_type: ReportType = Field(..., description="报告类型")
    output_formats: List[ReportFormat] = Field(..., description="输出格式列表")
    
    # 数据输入
    template_data: Optional[GJB438CTemplate] = Field(None, description="模板数据")
    fill_response: Optional[TemplateFillResponse] = Field(None, description="填充响应")
    batch_response: Optional[BatchFillResponse] = Field(None, description="批量填充响应")
    validation_response: Optional[FormatValidationResponse] = Field(None, description="验证响应")
    
    # 报告配置
    include_details: bool = Field(default=True, description="包含详细信息")
    include_charts: bool = Field(default=False, description="包含图表")
    include_suggestions: bool = Field(default=True, description="包含改进建议")
    language: str = Field(default="zh", description="报告语言")
    
    # 输出配置
    output_directory: str = Field(..., description="输出目录")
    file_prefix: Optional[str] = Field(None, description="文件前缀")
    compress_output: bool = Field(default=False, description="压缩输出")
    
    # 元数据
    request_id: Optional[str] = Field(None, description="请求ID")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="请求时间")


class ReportGenerationResponse(BaseModel):
    """报告生成响应模型"""
    success: bool = Field(..., description="报告生成是否成功")
    report_id: str = Field(..., description="报告ID")
    
    # 生成的文件
    generated_files: List[str] = Field(default_factory=list, description="生成的文件列表")
    
    # 质量评估
    quality_metrics: Optional[QualityMetrics] = Field(None, description="质量指标")
    
    # 统计信息
    total_pages: int = Field(default=0, description="总页数")
    file_sizes: Dict[str, int] = Field(default_factory=dict, description="文件大小")
    
    # 处理信息
    processing_time: float = Field(..., description="处理时间（秒）")
    
    # 元数据
    request_id: Optional[str] = Field(None, description="请求ID")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="响应时间")
    
    # 错误信息
    error_message: Optional[str] = Field(None, description="错误消息")
    error_details: Optional[Dict[str, Any]] = Field(None, description="错误详情")


class GJB438CFillReportGenerator(BaseService):
    """
    GJB438C填充报告生成器核心类
    
    功能特性：
    1. 生成JSON和Markdown格式报告
    2. 实现批量报告生成和进度跟踪
    3. 支持合规性检查和质量评估
    4. 集成性能指标和错误统计
    5. 模板化报告生成
    6. 多格式输出支持
    """
    
    def __init__(self):
        """初始化报告生成器"""
        super().__init__()
        
        # 初始化模板引擎
        self._init_template_engine()
        
        # 报告模板
        self._init_report_templates()
        
        # 错误处理器
        self.error_handler = get_error_handler()
        
        # 生成缓存
        self._generation_cache = {}
        
        self.logger.info("GJB438C填充报告生成器初始化完成")
    
    def _init_template_engine(self):
        """初始化模板引擎"""
        try:
            # 创建Jinja2环境
            self.template_env = jinja2.Environment(
                loader=jinja2.DictLoader({}),
                autoescape=jinja2.select_autoescape(['html', 'xml']),
                trim_blocks=True,
                lstrip_blocks=True
            )
            
            # 添加自定义过滤器
            self.template_env.filters['datetime'] = self._format_datetime
            self.template_env.filters['duration'] = self._format_duration
            self.template_env.filters['percentage'] = self._format_percentage
            self.template_env.filters['quality_level'] = self._format_quality_level
            
            self.logger.info("模板引擎初始化成功")
            
        except Exception as e:
            self.logger.error(f"模板引擎初始化失败: {e}")
            raise
    
    def _init_report_templates(self):
        """初始化报告模板"""
        self.report_templates = {
            # JSON报告模板
            ReportFormat.JSON: {
                "single_template": self._get_json_single_template(),
                "batch_processing": self._get_json_batch_template(),
                "validation_summary": self._get_json_validation_template(),
                "quality_assessment": self._get_json_quality_template()
            },
            
            # Markdown报告模板
            ReportFormat.MARKDOWN: {
                "single_template": self._get_markdown_template(ReportType.SINGLE_TEMPLATE),
                "batch_processing": self._get_markdown_template(ReportType.BATCH_PROCESSING),
                "validation_summary": self._get_markdown_template(ReportType.VALIDATION_SUMMARY),
                "quality_assessment": self._get_markdown_template(ReportType.QUALITY_ASSESSMENT)
            }
        }
    
    async def generate_report(self, request: ReportGenerationRequest) -> ReportGenerationResponse:
        """
        生成填充报告
        
        Args:
            request: 报告生成请求
            
        Returns:
            ReportGenerationResponse: 报告生成响应
        """
        start_time = datetime.utcnow()
        request_id = request.request_id or str(uuid.uuid4())
        
        # 开始性能监控
        monitor_id = start_monitoring("report_generation", request_id)
        
        try:
            log_event("info", "report_generation_start", f"开始生成报告，请求ID: {request_id}", {
                "report_id": request.report_id,
                "report_type": request.report_type.value,
                "output_formats": [fmt.value for fmt in request.output_formats],
                "output_directory": request.output_directory
            })
            
            # 创建输出目录
            output_dir = Path(request.output_directory)
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # 生成报告
            generated_files = []
            file_sizes = {}
            
            for format_type in request.output_formats:
                try:
                    # 生成特定格式的报告
                    format_files = await self._generate_format_report(
                        format_type, request, output_dir
                    )
                    
                    generated_files.extend(format_files)
                    
                    # 记录文件大小
                    for file_path in format_files:
                        if Path(file_path).exists():
                            file_sizes[file_path] = Path(file_path).stat().st_size
                
                except Exception as e:
                    self.logger.error(f"生成 {format_type.value} 格式报告失败: {e}")
            
            # 计算质量指标
            quality_metrics = await self._calculate_quality_metrics(request)
            
            # 压缩输出（如果需要）
            if request.compress_output and generated_files:
                archive_file = await self._compress_reports(generated_files, output_dir, request.report_id)
                generated_files.append(archive_file)
            
            # 构建响应
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            response = ReportGenerationResponse(
                success=len(generated_files) > 0,
                report_id=request.report_id,
                generated_files=generated_files,
                quality_metrics=quality_metrics,
                total_pages=self._estimate_total_pages(generated_files),
                file_sizes=file_sizes,
                processing_time=processing_time,
                request_id=request_id
            )
            
            log_event("info", "report_generation_complete", f"报告生成完成，请求ID: {request_id}", {
                "report_id": request.report_id,
                "generated_files_count": len(generated_files),
                "processing_time": processing_time,
                "quality_score": quality_metrics.overall_score if quality_metrics else 0.0
            })
            
            end_monitoring(monitor_id, True)
            return response
            
        except Exception as e:
            error_msg = f"报告生成失败: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            # 处理错误
            error_info = await handle_template_error(e, {
                "operation": "report_generation",
                "report_id": request.report_id,
                "request_id": request_id,
                "processing_time": processing_time
            }, request_id)
            
            end_monitoring(monitor_id, False, error_info)
            
            return ReportGenerationResponse(
                success=False,
                report_id=request.report_id,
                generated_files=[],
                processing_time=processing_time,
                error_message=error_msg,
                error_details={"error": str(e), "type": type(e).__name__},
                request_id=request_id
            )
    
    async def _generate_format_report(self, format_type: ReportFormat, 
                                   request: ReportGenerationRequest, 
                                   output_dir: Path) -> List[str]:
        """生成特定格式的报告"""
        generated_files = []
        
        # 获取报告模板
        templates = self.report_templates.get(format_type, {})
        template_content = templates.get(request.report_type.value)
        
        if not template_content:
            raise ValueError(f"未找到 {format_type.value} 格式的 {request.report_type.value} 报告模板")
        
        # 准备模板数据
        template_data = await self._prepare_template_data(request)
        
        # 生成报告内容
        if format_type == ReportFormat.JSON:
            content = await self._generate_json_report(template_data, request)
            file_extension = ".json"
        elif format_type == ReportFormat.MARKDOWN:
            content = await self._generate_markdown_report(template_data, request)
            file_extension = ".md"
        else:
            raise ValueError(f"不支持的报告格式: {format_type.value}")
        
        # 生成文件名
        file_prefix = request.file_prefix or f"report_{request.report_type.value}"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{file_prefix}_{timestamp}{file_extension}"
        file_path = output_dir / filename
        
        # 写入文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        generated_files.append(str(file_path))
        
        self.logger.info(f"生成 {format_type.value} 格式报告: {file_path}")
        
        return generated_files
    
    async def _prepare_template_data(self, request: ReportGenerationRequest) -> Dict[str, Any]:
        """准备模板数据"""
        template_data = {
            "report_id": request.report_id,
            "report_type": request.report_type.value,
            "generation_time": datetime.utcnow(),
            "language": request.language,
            "include_details": request.include_details,
            "include_charts": request.include_charts,
            "include_suggestions": request.include_suggestions
        }
        
        # 根据报告类型添加特定数据
        if request.report_type == ReportType.SINGLE_TEMPLATE:
            template_data.update(await self._prepare_single_template_data(request))
        elif request.report_type == ReportType.BATCH_PROCESSING:
            template_data.update(await self._prepare_batch_processing_data(request))
        elif request.report_type == ReportType.VALIDATION_SUMMARY:
            template_data.update(await self._prepare_validation_summary_data(request))
        elif request.report_type == ReportType.QUALITY_ASSESSMENT:
            template_data.update(await self._prepare_quality_assessment_data(request))
        elif request.report_type == ReportType.COMPREHENSIVE:
            template_data.update(await self._prepare_comprehensive_data(request))
        
        return template_data
    
    async def _prepare_single_template_data(self, request: ReportGenerationRequest) -> Dict[str, Any]:
        """准备单模板报告数据"""
        data = {}
        
        if request.template_data:
            data["template"] = request.template_data.model_dump()
        
        if request.fill_response:
            data["fill_response"] = request.fill_response.model_dump()
            
            # 统计信息
            data["fill_statistics"] = {
                "total_fields": request.fill_response.total_fields,
                "filled_count": request.fill_response.filled_count,
                "failed_count": request.fill_response.failed_count,
                "skipped_count": request.fill_response.skipped_count,
                "success_rate": (request.fill_response.filled_count / request.fill_response.total_fields * 100) if request.fill_response.total_fields > 0 else 0.0,
                "average_confidence": request.fill_response.average_confidence
            }
        
        if request.validation_response:
            data["validation_response"] = request.validation_response.model_dump()
            
            # 验证统计
            data["validation_statistics"] = {
                "total_validations": request.validation_response.total_validations,
                "passed_validations": request.validation_response.passed_validations,
                "failed_validations": request.validation_response.failed_validations,
                "overall_score": request.validation_response.overall_score,
                "compliance_score": request.validation_response.compliance_score,
                "error_count": request.validation_response.error_count,
                "warning_count": request.validation_response.warning_count
            }
        
        return data
    
    async def _prepare_batch_processing_data(self, request: ReportGenerationRequest) -> Dict[str, Any]:
        """准备批量处理报告数据"""
        data = {}
        
        if request.batch_response:
            data["batch_response"] = request.batch_response.model_dump()
            
            # 批量处理统计
            data["batch_statistics"] = {
                "total_templates": request.batch_response.total_templates,
                "processed_count": request.batch_response.processed_count,
                "successful_count": request.batch_response.successful_count,
                "failed_count": request.batch_response.failed_count,
                "skipped_count": request.batch_response.skipped_count,
                "success_rate": (request.batch_response.successful_count / request.batch_response.total_templates * 100) if request.batch_response.total_templates > 0 else 0.0,
                "processing_rate": request.batch_response.processing_rate,
                "average_processing_time": request.batch_response.average_processing_time,
                "total_retries": request.batch_response.total_retries,
                "retry_success_rate": request.batch_response.retry_success_rate
            }
            
            # 性能指标
            data["performance_metrics"] = {
                "peak_memory_usage": request.batch_response.peak_memory_usage,
                "average_memory_usage": request.batch_response.average_memory_usage,
                "processing_time": request.batch_response.processing_time
            }
        
        return data
    
    async def _prepare_validation_summary_data(self, request: ReportGenerationRequest) -> Dict[str, Any]:
        """准备验证摘要报告数据"""
        data = {}
        
        if request.validation_response:
            data["validation_response"] = request.validation_response.model_dump()
            
            # 按级别分类的验证结果
            data["validation_by_level"] = {
                "field_level": {
                    "total": len(request.validation_response.field_level_results),
                    "passed": sum(1 for r in request.validation_response.field_level_results if r.passed),
                    "failed": sum(1 for r in request.validation_response.field_level_results if not r.passed)
                },
                "document_level": {
                    "total": len(request.validation_response.document_level_results),
                    "passed": sum(1 for r in request.validation_response.document_level_results if r.passed),
                    "failed": sum(1 for r in request.validation_response.document_level_results if not r.passed)
                },
                "format_level": {
                    "total": len(request.validation_response.format_level_results),
                    "passed": sum(1 for r in request.validation_response.format_level_results if r.passed),
                    "failed": sum(1 for r in request.validation_response.format_level_results if not r.passed)
                },
                "compliance_level": {
                    "total": len(request.validation_response.compliance_level_results),
                    "passed": sum(1 for r in request.validation_response.compliance_level_results if r.passed),
                    "failed": sum(1 for r in request.validation_response.compliance_level_results if not r.passed)
                }
            }
            
            # 按严重程度分类
            data["validation_by_severity"] = {
                "info_count": request.validation_response.info_count,
                "warning_count": request.validation_response.warning_count,
                "error_count": request.validation_response.error_count,
                "critical_count": request.validation_response.critical_count
            }
        
        return data
    
    async def _prepare_quality_assessment_data(self, request: ReportGenerationRequest) -> Dict[str, Any]:
        """准备质量评估报告数据"""
        data = {}
        
        # 计算质量指标
        quality_metrics = await self._calculate_quality_metrics(request)
        if quality_metrics:
            data["quality_metrics"] = {
                "completeness_score": quality_metrics.completeness_score,
                "accuracy_score": quality_metrics.accuracy_score,
                "consistency_score": quality_metrics.consistency_score,
                "compliance_score": quality_metrics.compliance_score,
                "overall_score": quality_metrics.overall_score,
                "quality_level": quality_metrics.quality_level.value
            }
            
            # 质量等级说明
            data["quality_level_description"] = self._get_quality_level_description(quality_metrics.quality_level)
        
        # 改进建议
        if request.include_suggestions:
            data["improvement_suggestions"] = await self._generate_improvement_suggestions(request, quality_metrics)
        
        return data
    
    async def _prepare_comprehensive_data(self, request: ReportGenerationRequest) -> Dict[str, Any]:
        """准备综合报告数据"""
        data = {}
        
        # 合并所有类型的数据
        data.update(await self._prepare_single_template_data(request))
        data.update(await self._prepare_batch_processing_data(request))
        data.update(await self._prepare_validation_summary_data(request))
        data.update(await self._prepare_quality_assessment_data(request))
        
        # 综合分析
        data["comprehensive_analysis"] = {
            "overall_status": "success" if all([
                not request.fill_response or request.fill_response.success,
                not request.validation_response or request.validation_response.overall_score >= 70.0
            ]) else "needs_improvement",
            "key_findings": await self._generate_key_findings(request),
            "recommendations": await self._generate_comprehensive_recommendations(request)
        }
        
        return data
    
    async def _generate_json_report(self, template_data: Dict[str, Any], request: ReportGenerationRequest) -> str:
        """生成JSON格式报告"""
        try:
            # 添加元数据
            report_data = {
                "metadata": {
                    "report_id": template_data["report_id"],
                    "report_type": template_data["report_type"],
                    "generation_time": template_data["generation_time"].isoformat(),
                    "generator": "GJB438CFillReportGenerator",
                    "version": "1.0.0"
                },
                "data": template_data
            }
            
            return json.dumps(report_data, indent=2, ensure_ascii=False, default=str)
            
        except Exception as e:
            self.logger.error(f"生成JSON报告失败: {e}")
            raise
    
    async def _generate_markdown_report(self, template_data: Dict[str, Any], request: ReportGenerationRequest) -> str:
        """生成Markdown格式报告"""
        try:
            # 使用模板生成Markdown
            template_content = self._get_markdown_template(request.report_type)
            template = self.template_env.from_string(template_content)
            
            return template.render(**template_data)
            
        except Exception as e:
            self.logger.error(f"生成Markdown报告失败: {e}")
            # 备用方案：生成简单的Markdown
            return await self._generate_simple_markdown(template_data, request)
    
    async def _generate_simple_markdown(self, template_data: Dict[str, Any], request: ReportGenerationRequest) -> str:
        """生成简单的Markdown报告"""
        lines = []
        
        # 标题
        lines.append(f"# {self._get_report_title(request.report_type)}")
        lines.append("")
        
        # 基本信息
        lines.append("## 基本信息")
        lines.append("")
        lines.append(f"- **报告ID**: {template_data['report_id']}")
        lines.append(f"- **报告类型**: {template_data['report_type']}")
        lines.append(f"- **生成时间**: {template_data['generation_time'].strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("")
        
        # 根据报告类型添加内容
        if request.report_type == ReportType.SINGLE_TEMPLATE:
            lines.extend(await self._generate_single_template_markdown(template_data))
        elif request.report_type == ReportType.BATCH_PROCESSING:
            lines.extend(await self._generate_batch_processing_markdown(template_data))
        elif request.report_type == ReportType.VALIDATION_SUMMARY:
            lines.extend(await self._generate_validation_summary_markdown(template_data))
        elif request.report_type == ReportType.QUALITY_ASSESSMENT:
            lines.extend(await self._generate_quality_assessment_markdown(template_data))
        
        return "\n".join(lines)
    
    async def _calculate_quality_metrics(self, request: ReportGenerationRequest) -> Optional[QualityMetrics]:
        """计算质量指标"""
        try:
            metrics = QualityMetrics()
            
            # 完整性评分
            if request.fill_response:
                metrics.completeness_score = (
                    request.fill_response.filled_count / request.fill_response.total_fields * 100
                    if request.fill_response.total_fields > 0 else 0.0
                )
            
            # 准确性评分
            if request.fill_response:
                metrics.accuracy_score = request.fill_response.average_confidence * 100
            
            # 一致性评分
            if request.validation_response:
                passed_validations = request.validation_response.passed_validations
                total_validations = request.validation_response.total_validations
                metrics.consistency_score = (
                    passed_validations / total_validations * 100
                    if total_validations > 0 else 0.0
                )
            
            # 合规性评分
            if request.validation_response:
                metrics.compliance_score = request.validation_response.compliance_score
            
            return metrics
            
        except Exception as e:
            self.logger.error(f"计算质量指标失败: {e}")
            return None
    
    def _get_quality_level_description(self, level: QualityLevel) -> str:
        """获取质量等级描述"""
        descriptions = {
            QualityLevel.EXCELLENT: "优秀 - 所有指标均达到最高标准",
            QualityLevel.GOOD: "良好 - 大部分指标达到良好标准",
            QualityLevel.ACCEPTABLE: "可接受 - 基本满足要求，但有改进空间",
            QualityLevel.POOR: "较差 - 存在较多问题，需要改进",
            QualityLevel.CRITICAL: "严重 - 存在严重问题，需要立即处理"
        }
        return descriptions.get(level, "未知等级")
    
    async def _generate_improvement_suggestions(self, request: ReportGenerationRequest, 
                                            quality_metrics: Optional[QualityMetrics]) -> List[str]:
        """生成改进建议"""
        suggestions = []
        
        if not quality_metrics:
            return suggestions
        
        # 基于各项指标生成建议
        if quality_metrics.completeness_score < 80.0:
            suggestions.append("提高字段填充完整性，确保所有必填字段都有值")
        
        if quality_metrics.accuracy_score < 80.0:
            suggestions.append("提高填充值准确性，使用更智能的填充算法")
        
        if quality_metrics.consistency_score < 80.0:
            suggestions.append("改进格式一致性，确保所有字段都符合验证规则")
        
        if quality_metrics.compliance_score < 80.0:
            suggestions.append("加强GJB438C标准合规性，完善文档结构和内容")
        
        return suggestions
    
    async def _generate_key_findings(self, request: ReportGenerationRequest) -> List[str]:
        """生成关键发现"""
        findings = []
        
        # 分析填充结果
        if request.fill_response:
            if request.fill_response.failed_count > 0:
                findings.append(f"有 {request.fill_response.failed_count} 个字段填充失败")
            
            if request.fill_response.average_confidence < 0.8:
                findings.append("整体填充置信度较低，建议改进填充算法")
        
        # 分析验证结果
        if request.validation_response:
            if request.validation_response.error_count > 0:
                findings.append(f"发现 {request.validation_response.error_count} 个验证错误")
            
            if request.validation_response.overall_score < 70.0:
                findings.append("文档整体质量评分偏低，需要改进")
        
        return findings
    
    async def _generate_comprehensive_recommendations(self, request: ReportGenerationRequest) -> List[str]:
        """生成综合建议"""
        recommendations = []
        
        # 基于所有数据生成综合建议
        if request.fill_response and request.validation_response:
            fill_success_rate = (
                request.fill_response.filled_count / request.fill_response.total_fields * 100
                if request.fill_response.total_fields > 0 else 0.0
            )
            
            if fill_success_rate < 90.0 or request.validation_response.overall_score < 80.0:
                recommendations.append("建议重新审视模板设计和填充策略")
            
            if request.fill_response.processing_time > 10.0:
                recommendations.append("建议优化处理性能，考虑并行处理")
        
        return recommendations
    
    def _estimate_total_pages(self, generated_files: List[str]) -> int:
        """估算总页数"""
        # 简单估算：每个文件约5页
        return len(generated_files) * 5
    
    async def _compress_reports(self, files: List[str], output_dir: Path, report_id: str) -> str:
        """压缩报告文件"""
        try:
            import zipfile
            
            archive_path = output_dir / f"reports_{report_id}.zip"
            
            with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file_path in files:
                    if Path(file_path).exists():
                        zipf.write(file_path, Path(file_path).name)
            
            self.logger.info(f"报告文件已压缩: {archive_path}")
            return str(archive_path)
            
        except Exception as e:
            self.logger.error(f"压缩报告文件失败: {e}")
            return ""
    
    # 模板方法
    def _get_json_single_template(self) -> str:
        """获取JSON单模板报告模板"""
        return """
        {
            "template": {{ template | tojson }},
            "fill_response": {{ fill_response | tojson }},
            "validation_response": {{ validation_response | tojson }}
        }
        """
    
    def _get_json_batch_template(self) -> str:
        """获取JSON批量处理报告模板"""
        return """
        {
            "batch_response": {{ batch_response | tojson }},
            "batch_statistics": {{ batch_statistics | tojson }},
            "performance_metrics": {{ performance_metrics | tojson }}
        }
        """
    
    def _get_json_validation_template(self) -> str:
        """获取JSON验证摘要报告模板"""
        return """
        {
            "validation_response": {{ validation_response | tojson }},
            "validation_statistics": {{ validation_statistics | tojson }},
            "validation_by_level": {{ validation_by_level | tojson }},
            "validation_by_severity": {{ validation_by_severity | tojson }}
        }
        """
    
    def _get_json_quality_template(self) -> str:
        """获取JSON质量评估报告模板"""
        return """
        {
            "quality_metrics": {{ quality_metrics | tojson }},
            "quality_level_description": {{ quality_level_description }},
            "improvement_suggestions": {{ improvement_suggestions | tojson }}
        }
        """
    
    def _get_markdown_template(self, report_type: ReportType) -> str:
        """获取Markdown报告模板"""
        templates = {
            ReportType.SINGLE_TEMPLATE: """
# 单模板填充报告

## 基本信息
- 报告ID: {{ report_id }}
- 生成时间: {{ generation_time | datetime }}

## 填充结果
{% if fill_statistics %}
- 总字段数: {{ fill_statistics.total_fields }}
- 填充成功: {{ fill_statistics.filled_count }}
- 填充失败: {{ fill_statistics.failed_count }}
- 成功率: {{ fill_statistics.success_rate | percentage }}
- 平均置信度: {{ fill_statistics.average_confidence | percentage }}
{% endif %}

## 验证结果
{% if validation_statistics %}
- 总验证数: {{ validation_statistics.total_validations }}
- 验证通过: {{ validation_statistics.passed_validations }}
- 验证失败: {{ validation_statistics.failed_validations }}
- 整体评分: {{ validation_statistics.overall_score }}
{% endif %}
            """,
            
            ReportType.BATCH_PROCESSING: """
# 批量处理报告

## 基本信息
- 报告ID: {{ report_id }}
- 生成时间: {{ generation_time | datetime }}

## 处理统计
{% if batch_statistics %}
- 总模板数: {{ batch_statistics.total_templates }}
- 处理成功: {{ batch_statistics.successful_count }}
- 处理失败: {{ batch_statistics.failed_count }}
- 成功率: {{ batch_statistics.success_rate | percentage }}
- 处理速率: {{ batch_statistics.processing_rate }} 模板/秒
{% endif %}

## 性能指标
{% if performance_metrics %}
- 峰值内存: {{ performance_metrics.peak_memory_usage }} MB
- 平均内存: {{ performance_metrics.average_memory_usage }} MB
- 处理时间: {{ performance_metrics.processing_time | duration }}
{% endif %}
            """,
            
            ReportType.VALIDATION_SUMMARY: """
# 验证摘要报告

## 基本信息
- 报告ID: {{ report_id }}
- 生成时间: {{ generation_time | datetime }}

## 验证统计
{% if validation_statistics %}
- 总验证数: {{ validation_statistics.total_validations }}
- 验证通过: {{ validation_statistics.passed_validations }}
- 验证失败: {{ validation_statistics.failed_validations }}
- 整体评分: {{ validation_statistics.overall_score }}
- 合规性评分: {{ validation_statistics.compliance_score }}
{% endif %}

## 按级别分类
{% if validation_by_level %}
### 字段级验证
- 总数: {{ validation_by_level.field_level.total }}
- 通过: {{ validation_by_level.field_level.passed }}
- 失败: {{ validation_by_level.field_level.failed }}

### 文档级验证
- 总数: {{ validation_by_level.document_level.total }}
- 通过: {{ validation_by_level.document_level.passed }}
- 失败: {{ validation_by_level.document_level.failed }}
{% endif %}
            """,
            
            ReportType.QUALITY_ASSESSMENT: """
# 质量评估报告

## 基本信息
- 报告ID: {{ report_id }}
- 生成时间: {{ generation_time | datetime }}

## 质量指标
{% if quality_metrics %}
- 完整性评分: {{ quality_metrics.completeness_score | percentage }}
- 准确性评分: {{ quality_metrics.accuracy_score | percentage }}
- 一致性评分: {{ quality_metrics.consistency_score | percentage }}
- 合规性评分: {{ quality_metrics.compliance_score | percentage }}
- **总体评分: {{ quality_metrics.overall_score | percentage }}**
- **质量等级: {{ quality_metrics.quality_level | quality_level }}**

### 质量等级说明
{{ quality_level_description }}
{% endif %}

## 改进建议
{% if improvement_suggestions %}
{% for suggestion in improvement_suggestions %}
- {{ suggestion }}
{% endfor %}
{% endif %}
            """
        }
        
        return templates.get(report_type, "# 报告模板未找到")
    
    # Jinja2过滤器
    def _format_datetime(self, value) -> str:
        """格式化日期时间"""
        if isinstance(value, str):
            return value
        return value.strftime("%Y-%m-%d %H:%M:%S") if value else ""
    
    def _format_duration(self, value) -> str:
        """格式化持续时间"""
        if isinstance(value, (int, float)):
            if value < 60:
                return f"{value:.2f}秒"
            elif value < 3600:
                minutes = int(value // 60)
                seconds = value % 60
                return f"{minutes}分{seconds:.1f}秒"
            else:
                hours = int(value // 3600)
                minutes = int((value % 3600) // 60)
                return f"{hours}小时{minutes}分钟"
        return str(value)
    
    def _format_percentage(self, value) -> str:
        """格式化百分比"""
        if isinstance(value, (int, float)):
            return f"{value:.1f}%"
        return str(value)
    
    def _format_quality_level(self, value) -> str:
        """格式化质量等级"""
        level_mapping = {
            QualityLevel.EXCELLENT: "优秀",
            QualityLevel.GOOD: "良好",
            QualityLevel.ACCEPTABLE: "可接受",
            QualityLevel.POOR: "较差",
            QualityLevel.CRITICAL: "严重"
        }
        return level_mapping.get(value, str(value))
    
    def _get_report_title(self, report_type: ReportType) -> str:
        """获取报告标题"""
        titles = {
            ReportType.SINGLE_TEMPLATE: "单模板填充报告",
            ReportType.BATCH_PROCESSING: "批量处理报告",
            ReportType.VALIDATION_SUMMARY: "验证摘要报告",
            ReportType.QUALITY_ASSESSMENT: "质量评估报告",
            ReportType.COMPREHENSIVE: "综合报告"
        }
        return titles.get(report_type, "未知报告类型")
    
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """实现BaseService的抽象方法"""
        request = ReportGenerationRequest(**input_data)
        response = await self.generate_report(request)
        
        # 返回标准响应格式
        return response.model_dump()
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        base_health = await super().health_check()
        
        # 添加报告生成器特定的健康检查
        generator_health = {
            "template_engine_available": self.template_env is not None,
            "report_templates_count": sum(len(templates) for templates in self.report_templates.values()),
            "cache_size": len(self._generation_cache),
            "supported_formats": [fmt.value for fmt in ReportFormat],
            "supported_types": [t.value for t in ReportType]
        }
        
        base_health.update(generator_health)
        return base_health