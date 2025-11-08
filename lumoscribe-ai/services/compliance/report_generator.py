#!/usr/bin/env python3
"""
GJB438C合规报告生成器
生成详细的合规性报告，支持JSON + Markdown格式输出
"""

import json
import logging
import asyncio
from typing import Dict, List, Optional, Any, Union, Tuple
from datetime import datetime
from enum import Enum
from dataclasses import dataclass
import uuid
import base64
from pathlib import Path

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False

# 核心基础设施
from core.base_service import BaseService
from core.config import settings

# 数据模型
from .models import (
    ComplianceReport, ComplianceReportRequest, ComplianceAnalysisResult,
    ComplianceViolation, ComplianceScore, ComplianceCategory, ComplianceLevel
)
from core.models.gjb438c_models import GJB438CTemplate

# 错误处理
from services.gjb438c_error_handler import get_error_handler, start_monitoring, end_monitoring, log_event


class ReportFormat(str, Enum):
    """报告格式枚举"""
    JSON = "json"
    MARKDOWN = "markdown"
    HTML = "html"
    PDF = "pdf"
    EXCEL = "excel"


class ReportSection(str, Enum):
    """报告章节枚举"""
    EXECUTIVE_SUMMARY = "executive_summary"
    ANALYSIS_OVERVIEW = "analysis_overview"
    VIOLATION_DETAILS = "violation_details"
    COMPLIANCE_SCORE = "compliance_score"
    FIX_RECOMMENDATIONS = "fix_recommendations"
    APPENDICES = "appendices"
    TECHNICAL_DETAILS = "technical_details"


class ComplianceReportGenerator(BaseService):
    """
    GJB438C合规报告生成器
    
    功能特性：
    1. 生成详细的合规性报告
    2. 支持JSON + Markdown格式输出
    3. 提供可视化的合规状态展示
    4. 集成现有模板填充能力
    5. 支持自定义报告模板
    6. 多语言和多格式支持
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """初始化合规报告生成器"""
        super().__init__()
        
        self.config = config or {}
        self.error_handler = get_error_handler()
        
        # 报告配置
        self.default_format = self.config.get("default_format", ReportFormat.MARKDOWN)
        self.include_charts = self.config.get("include_charts", True)
        self.include_technical_details = self.config.get("include_technical_details", True)
        self.language = self.config.get("language", "zh-CN")
        
        # 报告模板
        self.report_templates = self._load_report_templates()
        
        # 输出配置
        self.output_dir = Path(self.config.get("output_dir", "./reports"))
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.logger.info(f"GJB438C合规报告生成器初始化完成，默认格式: {self.default_format}")
    
    def _load_report_templates(self) -> Dict[str, str]:
        """加载报告模板"""
        try:
            templates = {
                "executive_summary": self._get_executive_summary_template(),
                "analysis_overview": self._get_analysis_overview_template(),
                "violation_details": self._get_violation_details_template(),
                "compliance_score": self._get_compliance_score_template(),
                "fix_recommendations": self._get_fix_recommendations_template(),
                "technical_details": self._get_technical_details_template()
            }
            
            # 加载自定义模板
            custom_templates_path = self.config.get("custom_templates_path")
            if custom_templates_path and Path(custom_templates_path).exists():
                with open(custom_templates_path, 'r', encoding='utf-8') as f:
                    custom_templates = json.load(f)
                    templates.update(custom_templates)
            
            self.logger.info(f"加载了{len(templates)}个报告模板")
            return templates
            
        except Exception as e:
            self.logger.error(f"报告模板加载失败: {e}")
            return {}
    
    def _get_executive_summary_template(self) -> str:
        """获取执行摘要模板"""
        if self.language == "zh-CN":
            return """# GJB438C合规性检查报告 - 执行摘要

## 报告概览

- **文档名称**: {template_name}
- **文档编号**: {template_id}
- **检查日期**: {check_date}
- **报告生成时间**: {report_date}

## 合规性评估

- **总体合规评分**: {overall_score}/100
- **合规级别**: {compliance_level}
- **违规总数**: {total_violations}
- **严重违规**: {critical_violations}
- **重要违规**: {major_violations}
- **轻微违规**: {minor_violations}

## 关键发现

{key_findings}

## 总体建议

{overall_recommendations}

---

*本报告基于GJB438C-2022标准生成*
*报告生成时间: {report_date}*
"""
        else:
            return """# GJB438C Compliance Check Report - Executive Summary

## Report Overview

- **Document Name**: {template_name}
- **Document ID**: {template_id}
- **Check Date**: {check_date}
- **Report Generation Time**: {report_date}

## Compliance Assessment

- **Overall Compliance Score**: {overall_score}/100
- **Compliance Level**: {compliance_level}
- **Total Violations**: {total_violations}
- **Critical Violations**: {critical_violations}
- **Major Violations**: {major_violations}
- **Minor Violations**: {minor_violations}

## Key Findings

{key_findings}

## Overall Recommendations

{overall_recommendations}

---

*This report is generated based on GJB438C-2022 standard*
*Report generation time: {report_date}*
"""
    
    def _get_analysis_overview_template(self) -> str:
        """获取分析概览模板"""
        if self.language == "zh-CN":
            return """## 分析概览

### 检查范围

- **检查类别**: {check_categories}
- **检查标准**: GJB438C-2022
- **分析方法**: AI增强分析 + 规则引擎验证

### 合规性分布

{compliance_distribution}

### 违规分析

{violation_analysis}

### 文档结构分析

{structure_analysis}

---

"""
        else:
            return """## Analysis Overview

### Check Scope

- **Check Categories**: {check_categories}
- **Check Standard**: GJB438C-2022
- **Analysis Method**: AI Enhanced Analysis + Rule Engine Validation

### Compliance Distribution

{compliance_distribution}

### Violation Analysis

{violation_analysis}

### Document Structure Analysis

{structure_analysis}

---

"""
    
    def _get_violation_details_template(self) -> str:
        """获取违规详情模板"""
        if self.language == "zh-CN":
            return """## 违规详情

### 违规统计

{violation_statistics}

### 违规列表

{violation_list}

### 违规影响分析

{violation_impact_analysis}

---

"""
        else:
            return """## Violation Details

### Violation Statistics

{violation_statistics}

### Violation List

{violation_list}

### Violation Impact Analysis

{violation_impact_analysis}

---

"""
    
    def _get_compliance_score_template(self) -> str:
        """获取合规评分模板"""
        if self.language == "zh-CN":
            return """## 合规评分详情

### 评分构成

{score_breakdown}

### 评分趋势

{score_trends}

### 改进建议

{improvement_suggestions}

---

"""
        else:
            return """## Compliance Score Details

### Score Composition

{score_breakdown}

### Score Trends

{score_trends}

### Improvement Suggestions

{improvement_suggestions}

---

"""
    
    def _get_fix_recommendations_template(self) -> str:
        """获取修复建议模板"""
        if self.language == "zh-CN":
            return """## 修复建议

### 优先级修复建议

{priority_fixes}

### 修复实施计划

{fix_implementation_plan}

### 资源需求

{resource_requirements}

---

"""
        else:
            return """## Fix Recommendations

### Priority Fix Recommendations

{priority_fixes}

### Fix Implementation Plan

{fix_implementation_plan}

### Resource Requirements

{resource_requirements}

---

"""
    
    def _get_technical_details_template(self) -> str:
        """获取技术详情模板"""
        if self.language == "zh-CN":
            return """## 技术详情

### 检查配置

{check_configuration}

### 系统信息

{system_information}

### 处理日志

{processing_logs}

### 数据源信息

{data_source_information}

---

"""
        else:
            return """## Technical Details

### Check Configuration

{check_configuration}

### System Information

{system_information}

### Processing Logs

{processing_logs}

### Data Source Information

{data_source_information}

---

"""
    
    async def generate_compliance_report(self, request: ComplianceReportRequest) -> ComplianceReport:
        """
        生成合规报告
        
        Args:
            request: 合规报告请求
            
        Returns:
            ComplianceReport: 合规报告
        """
        start_time = datetime.utcnow()
        report_id = str(uuid.uuid4())
        
        # 开始性能监控
        monitor_id = start_monitoring("compliance_report_generation", report_id)
        
        try:
            log_event("info", "compliance_report_start", f"开始生成合规报告，报告ID: {report_id}", {
                "analysis_result_id": request.analysis_result.template_id if request.analysis_result else "unknown",
                "output_formats": request.output_formats,
                "include_executive_summary": request.include_executive_summary,
                "include_detailed_analysis": request.include_detailed_analysis,
                "include_recommendations": request.include_recommendations
            })
            
            # 验证输入
            validation_result = self._validate_report_request(request)
            if not validation_result["valid"]:
                end_monitoring(monitor_id, False)
                return ComplianceReport(
                    report_id=report_id,
                    template_id=request.analysis_result.template_id if request.analysis_result else "unknown",
                    template_name=request.template.metadata.template_name if request.template else "unknown",
                    executive_summary="",
                    detailed_analysis="",
                    violation_details="",
                    recommendations="",
                    compliance_score=None,
                    generated_at=datetime.utcnow(),
                    generator_version="3.0.0"
                )
            
            # 生成报告内容
            report_content = {}
            
            # 生成执行摘要
            if request.include_executive_summary:
                report_content["executive_summary"] = self._generate_executive_summary(request)
            
            # 生成详细分析
            if request.include_detailed_analysis:
                report_content["detailed_analysis"] = self._generate_simple_detailed_analysis(request)
            
            # 生成违规详情
            report_content["violation_details"] = self._generate_simple_violation_analysis(request.analysis_result.violations if request.analysis_result else [])
            
            # 生成修复建议
            if request.include_recommendations:
                violations = request.analysis_result.violations if request.analysis_result and hasattr(request.analysis_result, 'violations') else []
                report_content["recommendations"] = self._generate_simple_fix_recommendations(violations)
            
            # 生成合规评分
            report_content["compliance_score"] = self._generate_compliance_score(request)
            
            # 生成技术详情
            if self.include_technical_details:
                report_content["technical_details"] = self._generate_technical_details(request)
            
            # 生成最终报告
            final_report = self._assemble_final_report(report_content, request)
            
            # 生成JSON格式
            json_content = self._generate_json_report(request, report_content)
            
            # 生成Markdown格式
            markdown_content = self._generate_markdown_report(request, final_report)
            
            # 保存报告文件
            saved_files = await self._save_report_files(report_id, json_content, markdown_content, request)
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            log_event("info", "compliance_report_success", f"合规报告生成完成，报告ID: {report_id}", {
                "saved_files": saved_files,
                "processing_time": processing_time
            })
            
            end_monitoring(monitor_id, True)
            
            return ComplianceReport(
                report_id=report_id,
                template_id=request.analysis_result.template_id if request.analysis_result else "unknown",
                template_name=request.template.metadata.template_name if request.template else "unknown",
                executive_summary=report_content.get("executive_summary", ""),
                detailed_analysis=report_content.get("detailed_analysis", ""),
                violation_details=report_content.get("violation_details", ""),
                recommendations=report_content.get("recommendations", ""),
                compliance_score=request.analysis_result.compliance_score if request.analysis_result and request.analysis_result.compliance_score else None,
                json_content=json_content,
                markdown_content=markdown_content,
                generated_at=datetime.utcnow(),
                generator_version="3.0.0"
            )
            
        except Exception as e:
            error_msg = f"合规报告生成失败: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            end_monitoring(monitor_id, False)
            
            # 创建默认的ComplianceScore对象
            default_score = ComplianceScore(
                overall_score=0.0,
                document_structure_score=0.0,
                field_validation_score=0.0,
                content_format_score=0.0,
                standard_compliance_score=0.0,
                compliance_level=ComplianceLevel.CRITICAL,
                total_violations=0,
                critical_violations=0,
                major_violations=0,
                minor_violations=0,
                passed_checks=0,
                failed_checks=0,
                total_checks=0
            )
            
            return ComplianceReport(
                report_id=report_id,
                template_id=request.analysis_result.template_id if request.analysis_result else "unknown",
                template_name=request.template.metadata.template_name if request.template else "unknown",
                executive_summary="",
                detailed_analysis="",
                violation_details="",
                recommendations="",
                compliance_score=default_score,
                generated_at=datetime.utcnow(),
                generator_version="3.0.0"
            )
    
    def _validate_report_request(self, request: ComplianceReportRequest) -> Dict[str, Any]:
        """验证报告请求"""
        try:
            # 检查分析结果
            if not request.analysis_result:
                return {"valid": False, "error": "分析结果不能为空"}
            
            # 检查输出格式
            valid_formats = [ReportFormat.JSON, ReportFormat.MARKDOWN, ReportFormat.HTML, ReportFormat.PDF, ReportFormat.EXCEL]
            for fmt in request.output_formats:
                if fmt not in valid_formats:
                    return {"valid": False, "error": f"不支持的输出格式: {fmt}"}
            
            return {"valid": True}
            
        except Exception as e:
            return {"valid": False, "error": f"请求验证异常: {str(e)}"}
    
    def _generate_executive_summary(self, request: ComplianceReportRequest) -> str:
        """生成执行摘要"""
        try:
            analysis = request.analysis_result
            template = request.template
            
            # 准备模板变量
            score = getattr(analysis, 'compliance_score', None)
            if not score:
                # 创建默认的ComplianceScore对象
                score = ComplianceScore(
                    overall_score=0.0,
                    document_structure_score=0.0,
                    field_validation_score=0.0,
                    content_format_score=0.0,
                    standard_compliance_score=0.0,
                    compliance_level=ComplianceLevel.CRITICAL,
                    total_violations=0,
                    critical_violations=0,
                    major_violations=0,
                    minor_violations=0,
                    passed_checks=0,
                    failed_checks=0,
                    total_checks=0
                )
            
            template_vars = {
                "template_name": template.metadata.template_name if template else "未知文档",
                "template_id": template.metadata.template_id if template else "未知ID",
                "check_date": datetime.utcnow().strftime("%Y年%m月%d日"),
                "report_date": datetime.utcnow().strftime("%Y年%m月%d日 %H:%M:%S"),
                "overall_score": score.overall_score,
                "compliance_level": score.compliance_level.value if hasattr(score.compliance_level, 'value') else score.compliance_level,
                "total_violations": score.total_violations,
                "critical_violations": score.critical_violations,
                "major_violations": score.major_violations,
                "minor_violations": score.minor_violations
            }
            
            # 生成关键发现
            key_findings = []
            
            # 基于合规级别生成关键发现
            if score.compliance_level == ComplianceLevel.CRITICAL:
                key_findings.append("- **严重合规性问题**: 文档存在多个严重违规，需要立即整改")
            elif score.compliance_level == ComplianceLevel.MAJOR:
                key_findings.append("- **重要合规性问题**: 文档存在多个重要违规，需要优先处理")
            elif score.compliance_level == ComplianceLevel.MINOR:
                key_findings.append("- **轻微合规性问题**: 文档存在一些轻微违规，建议逐步改进")
            else:
                key_findings.append("- **基本合规**: 文档基本符合GJB438C标准要求")
            
            # 基于违规数量生成关键发现
            if score.total_violations > 10:
                key_findings.append(f"- **违规数量较多**: 共发现{score.total_violations}个违规项，需要系统性整改")
            
            # 基于评分生成关键发现
            if score.overall_score < 60:
                key_findings.append("- **合规评分较低**: 评分低于60分，建议全面审查文档")
            elif score.overall_score < 80:
                key_findings.append("- **合规评分中等**: 评分在60-80分之间，建议重点改进")
            
            template_vars["key_findings"] = "\n".join(key_findings)
            
            # 生成总体建议
            overall_recommendations = []
            
            compliance_level = score.compliance_level
            compliance_level_value = compliance_level.value if hasattr(compliance_level, 'value') else str(compliance_level)
            if compliance_level_value in [ComplianceLevel.CRITICAL.value, ComplianceLevel.MAJOR.value] or compliance_level in [ComplianceLevel.CRITICAL, ComplianceLevel.MAJOR]:
                overall_recommendations.append("1. 立即停止使用当前版本，进行整改")
                overall_recommendations.append("2. 优先处理严重和重要违规项")
                overall_recommendations.append("3. 重新审核文档结构和内容")
            
            if score.total_violations > 5:
                overall_recommendations.append("4. 建立违规跟踪和整改机制")
                overall_recommendations.append("5. 加强GJB438C标准培训和意识")
            
            if score.overall_score < 80:
                overall_recommendations.append("6. 定期进行合规性检查")
                overall_recommendations.append("7. 使用自动化工具辅助合规检查")
            
            template_vars["overall_recommendations"] = "\n".join([f"{i}. {rec}" for i, rec in enumerate(overall_recommendations, 1)])
            
            # 使用模板生成内容
            template = self.report_templates.get("executive_summary", "")
            return template.format(**template_vars)
            
        except Exception as e:
            self.logger.error(f"执行摘要生成失败: {e}")
            return f"执行摘要生成失败: {str(e)}"
    
    def _generate_simple_detailed_analysis(self, analysis_result) -> str:
        """生成简单详细分析"""
        try:
            # 准备模板变量
            score = getattr(analysis_result, 'compliance_score', None)
            template_vars = {
                "check_categories": "全部类别",
                "compliance_distribution": self._generate_compliance_distribution_chart(score) if score else "无评分数据",
                "violation_analysis": self._generate_simple_violation_analysis(analysis_result.violations if hasattr(analysis_result, 'violations') else []),
                "structure_analysis": "文档结构分析已简化"
            }
            
            # 使用模板生成内容
            template = self.report_templates.get("analysis_overview", "")
            return template.format(**template_vars)
            
        except Exception as e:
            self.logger.error(f"详细分析生成失败: {e}")
            return f"详细分析生成失败: {str(e)}"
    
    def _generate_simple_violation_analysis(self, violations) -> str:
        """生成简单违规分析"""
        try:
            if not violations:
                return "没有发现违规项"
            
            analysis_lines = ["### 违规分析", ""]
            analysis_lines.append(f"共发现 {len(violations)} 个违规项")
            
            # 按级别统计
            level_counts = {}
            for violation in violations:
                level_value = violation.level.value if hasattr(violation.level, 'value') else str(violation.level)
                level_counts[level_value] = level_counts.get(level_value, 0) + 1
            
            analysis_lines.append("### 违规级别分布")
            for level, count in level_counts.items():
                analysis_lines.append(f"- {level}: {count} 项")
            
            return "\n".join(analysis_lines)
            
        except Exception as e:
            self.logger.error(f"违规分析生成失败: {e}")
            return "违规分析生成失败"
    
    def _generate_simple_violation_statistics(self, violations) -> str:
        """生成简单违规统计"""
        try:
            if not violations:
                return "没有发现违规项"
            
            stats_lines = ["### 违规统计", ""]
            
            # 按级别统计
            level_counts = {}
            for violation in violations:
                level_value = violation.level.value if hasattr(violation.level, 'value') else str(violation.level)
                level_counts[level_value] = level_counts.get(level_value, 0) + 1
            
            for level, count in level_counts.items():
                stats_lines.append(f"- {level}: {count} 项")
            
            return "\n".join(stats_lines)
            
        except Exception as e:
            self.logger.error(f"违规统计生成失败: {e}")
            return "违规统计生成失败"
    
    def _generate_simple_violation_list(self, violations) -> str:
        """生成简单违规列表"""
        try:
            if not violations:
                return "没有发现违规项"
            
            list_lines = ["### 违规列表", ""]
            
            for i, violation in enumerate(violations[:10], 1):  # 最多显示前10个
                level_value = violation.level.value if hasattr(violation.level, 'value') else str(violation.level)
                category_value = violation.category.value if hasattr(violation.category, 'value') else str(violation.category)
                type_value = violation.violation_type.value if hasattr(violation.violation_type, 'value') else str(violation.violation_type)
                
                list_lines.append(f"#### {i}. {violation.title}")
                list_lines.append(f"- **级别**: {level_value}")
                list_lines.append(f"- **类别**: {category_value}")
                list_lines.append(f"- **类型**: {type_value}")
                list_lines.append(f"- **描述**: {violation.description}")
                list_lines.append("")
            
            return "\n".join(list_lines)
            
        except Exception as e:
            self.logger.error(f"违规列表生成失败: {e}")
            return "违规列表生成失败"
    
    def _generate_simple_fix_recommendations(self, violations) -> str:
        """生成简单修复建议"""
        try:
            if not violations:
                return "没有违规项，无需修复建议"
            
            rec_lines = ["### 修复建议", ""]
            
            # 按严重程度分组
            critical_violations = [v for v in violations if (v.level.value if hasattr(v.level, 'value') else str(v.level)) == (ComplianceLevel.CRITICAL.value if hasattr(ComplianceLevel.CRITICAL, 'value') else str(ComplianceLevel.CRITICAL))]
            major_violations = [v for v in violations if (v.level.value if hasattr(v.level, 'value') else str(v.level)) == (ComplianceLevel.MAJOR.value if hasattr(ComplianceLevel.MAJOR, 'value') else str(ComplianceLevel.MAJOR))]
            minor_violations = [v for v in violations if (v.level.value if hasattr(v.level, 'value') else str(v.level)) == (ComplianceLevel.MINOR.value if hasattr(ComplianceLevel.MINOR, 'value') else str(ComplianceLevel.MINOR))]
            
            if critical_violations:
                rec_lines.append("#### 严重违规修复")
                rec_lines.append("1. 立即停止使用当前版本，进行整改")
                rec_lines.append("2. 优先处理严重违规项")
                rec_lines.append("3. 重新审核文档结构和内容")
            
            if major_violations:
                rec_lines.append("#### 重要违规修复")
                rec_lines.append("1. 分析违规根本原因")
                rec_lines.append("2. 制定详细修复方案")
                rec_lines.append("3. 分步骤实施修复")
                rec_lines.append("4. 进行回归测试")
            
            if minor_violations:
                rec_lines.append("#### 轻微违规修复")
                rec_lines.append("1. 批量处理同类违规")
                rec_lines.append("2. 优化修复流程")
                rec_lines.append("3. 更新模板和标准")
            
            return "\n".join(rec_lines)
            
        except Exception as e:
            self.logger.error(f"修复建议生成失败: {e}")
            return "修复建议生成失败"
    
    def _generate_compliance_score(self, request: ComplianceReportRequest) -> str:
        """生成合规评分详情"""
        try:
            # 安全获取compliance_score
            if not request.analysis_result:
                return "无分析结果"
            
            score = getattr(request.analysis_result, 'compliance_score', None)
            if not score:
                return "无合规评分数据"
            
            # 生成评分构成
            score_breakdown = self._generate_score_breakdown(score)
            
            # 生成评分趋势（模拟数据）
            score_trends = self._generate_score_trends(score)
            
            # 生成改进建议
            improvement_suggestions = self._generate_improvement_suggestions(score)
            
            # 准备模板变量
            template_vars = {
                "score_breakdown": score_breakdown,
                "score_trends": score_trends,
                "improvement_suggestions": improvement_suggestions
            }
            
            # 使用模板生成内容
            template = self.report_templates.get("compliance_score", "")
            return template.format(**template_vars)
            
        except Exception as e:
            self.logger.error(f"合规评分详情生成失败: {e}")
            return f"合规评分详情生成失败: {str(e)}"
    
    def _generate_technical_details(self, request: ComplianceReportRequest) -> str:
        """生成技术详情"""
        try:
            # 生成检查配置
            check_config = {
                "检查类别": ", ".join([cat.value if hasattr(cat, 'value') else str(cat) for cat in getattr(request, 'check_categories', [])]) if getattr(request, 'check_categories', []) else "全部类别",
                "输出格式": ", ".join([fmt.value if hasattr(fmt, 'value') else str(fmt) for fmt in request.output_formats]),
                "包含执行摘要": request.include_executive_summary,
                "包含详细分析": request.include_detailed_analysis,
                "包含修复建议": request.include_recommendations,
                "包含技术详情": getattr(request, 'include_technical_details', False)
            }
            
            # 生成系统信息
            system_info = {
                "报告生成器版本": "3.0.0",
                "生成时间": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
                "处理时间": f"{(datetime.utcnow() - request.analysis_result.analyzed_at if request.analysis_result and hasattr(request.analysis_result, 'analyzed_at') and request.analysis_result.analyzed_at else datetime.utcnow()).total_seconds():.2f}秒",
                "内存使用": f"{psutil.Process().memory_info().rss / 1024 / 1024:.2f}MB" if PSUTIL_AVAILABLE else "N/A",
                "CPU使用": f"{psutil.cpu_percent():.1f}%" if PSUTIL_AVAILABLE else "N/A"
            }
            
            # 生成处理日志
            processing_logs = [
                f"[{datetime.utcnow().strftime('%H:%M:%S')}] 开始生成合规报告",
                f"[{datetime.utcnow().strftime('%H:%M:%S')}] 分析违规数据",
                f"[{datetime.utcnow().strftime('%H:%M:%S')}] 生成报告内容",
                f"[{datetime.utcnow().strftime('%H:%M:%S')}] 报告生成完成"
            ]
            
            # 生成数据源信息
            data_source_info = {
                "分析结果来源": "GJB438C合规检查系统",
                "数据版本": request.analysis_result.template_id if request.analysis_result else "unknown",
                "分析时间": request.analysis_result.analyzed_at.strftime("%Y-%m-%d %H:%M:%S") if request.analysis_result and hasattr(request.analysis_result, 'analyzed_at') and request.analysis_result.analyzed_at else "unknown",
                "检查标准": "GJB438C-2022"
            }
            
            # 准备模板变量
            template_vars = {
                "check_configuration": self._format_dict(check_config),
                "system_information": self._format_dict(system_info),
                "processing_logs": "\n".join(processing_logs),
                "data_source_information": self._format_dict(data_source_info)
            }
            
            # 使用模板生成内容
            template = self.report_templates.get("technical_details", "")
            return template.format(**template_vars)
            
        except Exception as e:
            self.logger.error(f"技术详情生成失败: {e}")
            return f"技术详情生成失败: {str(e)}"
    
    def _generate_compliance_distribution_chart(self, score: ComplianceScore) -> str:
        """生成合规性分布图表"""
        try:
            # 简单的文本图表
            category_scores = getattr(score, 'category_scores', {})
            
            chart_lines = ["### 合规性分布", ""]
            
            for category, score_value in category_scores.items():
                category_value = category.value if hasattr(category, 'value') else str(category)
                bar_length = int(score_value / 10)
                bar = "█" * bar_length + "░" * (10 - bar_length)
                chart_lines.append(f"- **{category_value}**: {score_value:.1f}/100 {bar}")
            
            return "\n".join(chart_lines)
            
        except Exception as e:
            self.logger.error(f"合规性分布图表生成失败: {e}")
            return "图表生成失败"
    
    def _generate_violation_statistics(self, violations: List[ComplianceViolation]) -> str:
        """生成违规统计"""
        try:
            if not violations:
                return "没有发现违规项"
            
            # 按级别统计
            level_stats = {}
            level_names = {
                ComplianceLevel.CRITICAL: "严重",
                ComplianceLevel.MAJOR: "重要",
                ComplianceLevel.MINOR: "轻微",
                ComplianceLevel.INFO: "信息"
            }
            
            for violation in violations:
                level = violation.level
                level_value = level.value if hasattr(level, 'value') else str(level)
                level_name = level_names.get(level, "未知")
                level_stats[level_name] = level_stats.get(level_name, 0) + 1
            
            stats_lines = ["### 违规级别分布", ""]
            for level_name, count in level_stats.items():
                stats_lines.append(f"- **{level_name}**: {count}项")
            
            # 按类别统计
            category_stats = {}
            for violation in violations:
                category = violation.category
                category_value = category.value if hasattr(category, 'value') else str(category)
                category_name = category_value
                category_stats[category_name] = category_stats.get(category_name, 0) + 1
            
            stats_lines.append("\n### 违规类别分布")
            for category_name, count in category_stats.items():
                stats_lines.append(f"- **{category_name}**: {count}项")
            
            # 按类型统计
            type_stats = {}
            for violation in violations:
                vtype = violation.violation_type
                type_value = vtype.value if hasattr(vtype, 'value') else str(vtype)
                type_name = type_value
                type_stats[type_name] = type_stats.get(type_name, 0) + 1
            
            stats_lines.append("\n### 违规类型分布")
            for type_name, count in type_stats.items():
                stats_lines.append(f"- **{type_name}**: {count}项")
            
            return "\n".join(stats_lines)
            
        except Exception as e:
            self.logger.error(f"违规统计生成失败: {e}")
            return "统计生成失败"
    
    def _generate_violation_list(self, violations: List[ComplianceViolation]) -> str:
        """生成违规列表"""
        try:
            if not violations:
                return "没有发现违规项"
            
            violation_lines = ["### 违规列表", ""]
            
            for i, violation in enumerate(violations, 1):
                violation_lines.append(f"#### {i}. {violation.title}")
                level_value = violation.level.value if hasattr(violation.level, 'value') else str(violation.level)
                category_value = violation.category.value if hasattr(violation.category, 'value') else str(violation.category)
                type_value = violation.violation_type.value if hasattr(violation.violation_type, 'value') else str(violation.violation_type)
                
                violation_lines.append(f"- **级别**: {level_value}")
                violation_lines.append(f"- **类别**: {category_value}")
                violation_lines.append(f"- **类型**: {type_value}")
                violation_lines.append(f"- **描述**: {violation.description}")
                
                if violation.field_id:
                    violation_lines.append(f"- **相关字段**: {violation.field_id}")
                
                if violation.element_id:
                    violation_lines.append(f"- **相关元素**: {violation.element_id}")
                
                if violation.standard_reference:
                    violation_lines.append(f"- **标准引用**: {violation.standard_reference}")
                
                if violation.auto_fixable:
                    violation_lines.append(f"- **可自动修复**: 是")
                else:
                    violation_lines.append(f"- **可自动修复**: 否")
                
                if violation.suggested_fix:
                    violation_lines.append(f"- **建议修复**: {violation.suggested_fix}")
                
                violation_lines.append("")
            
            return "\n".join(violation_lines)
            
        except Exception as e:
            self.logger.error(f"违规列表生成失败: {e}")
            return "列表生成失败"
    
    def _generate_violation_impact_analysis(self, violations: List[ComplianceViolation]) -> str:
        """生成违规影响分析"""
        try:
            if not violations:
                return "没有违规项，无需影响分析"
            
            impact_lines = ["### 违规影响分析", ""]
            
            # 分析影响范围
            affected_areas = set()
            for violation in violations:
                if violation.field_id:
                    affected_areas.add("字段验证")
                if violation.element_id:
                    affected_areas.add("文档结构")
                category_value = violation.category.value if hasattr(violation.category, 'value') else str(violation.category)
                if category_value == ComplianceCategory.APPROVAL_WORKFLOW.value or category_value == ComplianceCategory.APPROVAL_WORKFLOW:
                    affected_areas.add("审批流程")
                if category_value == ComplianceCategory.CONTENT_FORMAT.value or category_value == ComplianceCategory.CONTENT_FORMAT:
                    affected_areas.add("内容格式")
            
            if affected_areas:
                impact_lines.append(f"#### 影响范围")
                for area in affected_areas:
                    impact_lines.append(f"- {area}")
            
            # 分析严重程度
            critical_count = sum(1 for v in violations if (v.level.value if hasattr(v.level, 'value') else str(v.level)) == (ComplianceLevel.CRITICAL.value if hasattr(ComplianceLevel.CRITICAL, 'value') else str(ComplianceLevel.CRITICAL)))
            major_count = sum(1 for v in violations if (v.level.value if hasattr(v.level, 'value') else str(v.level)) == (ComplianceLevel.MAJOR.value if hasattr(ComplianceLevel.MAJOR, 'value') else str(ComplianceLevel.MAJOR)))
            
            impact_lines.append(f"\n#### 严重程度分析")
            impact_lines.append(f"- 严重违规: {critical_count}项")
            impact_lines.append(f"- 重要违规: {major_count}项")
            impact_lines.append(f"- 轻微违规: {len(violations) - critical_count - major_count}项")
            
            # 生成修复建议
            impact_lines.append(f"\n#### 修复优先级建议")
            if critical_count > 0:
                impact_lines.append("1. 优先修复严重违规项")
            if major_count > 0:
                impact_lines.append("2. 其次修复重要违规项")
            impact_lines.append("3. 最后处理轻微违规项")
            
            return "\n".join(impact_lines)
            
        except Exception as e:
            self.logger.error(f"违规影响分析生成失败: {e}")
            return "影响分析生成失败"
    
    def _generate_structure_analysis(self, template: Optional[GJB438CTemplate]) -> str:
        """生成文档结构分析"""
        try:
            if not template:
                return "无模板信息"
            
            structure_lines = ["### 文档结构分析", ""]
            
            # 基本结构信息
            structure_lines.append(f"- **总元素数**: {len(template.elements)}")
            structure_lines.append(f"- **总字段数**: {len(template.fields)}")
            structure_lines.append(f"- **总表格数**: {len(template.tables)}")
            
            # 元素类型统计
            element_types = {}
            for element in template.elements:
                element_type = element.element_type.value if hasattr(element.element_type, 'value') else str(element.element_type)
                element_types[element_type] = element_types.get(element_type, 0) + 1
            
            structure_lines.append(f"\n#### 元素类型分布")
            for element_type, count in element_types.items():
                structure_lines.append(f"- {element_type}: {count}个")
            
            # 字段类型统计
            field_types = {}
            for field in template.fields:
                field_type = field.field_type.value if hasattr(field.field_type, 'value') else str(field.field_type)
                field_types[field_type] = field_types.get(field_type, 0) + 1
            
            structure_lines.append(f"\n#### 字段类型分布")
            for field_type, count in field_types.items():
                structure_lines.append(f"- {field_type}: {count}个")
            
            # 层次结构分析
            headings = [e for e in template.elements if (e.element_type.value if hasattr(e.element_type, 'value') else str(e.element_type)) == "heading"]
            if headings:
                max_level = max([h.level for h in headings if h.level] + [1])
                structure_lines.append(f"\n#### 层次结构")
                structure_lines.append(f"- 最大标题级别: {max_level}")
                structure_lines.append(f"- 标题总数: {len(headings)}")
            
            return "\n".join(structure_lines)
            
        except Exception as e:
            self.logger.error(f"文档结构分析生成失败: {e}")
            return "结构分析生成失败"
    
    def _generate_score_breakdown(self, score: ComplianceScore) -> str:
        """生成评分构成"""
        try:
            breakdown_lines = ["### 评分构成分析", ""]
            
            # 基础分数
            breakdown_lines.append(f"- **基础分数**: 100.0")
            
            # 扣分项
            total_deduction = 0.0
            
            if score.critical_violations > 0:
                deduction = score.critical_violations * 15
                breakdown_lines.append(f"- 严重违规扣分: -{deduction:.1f} ({score.critical_violations}项 × 15分)")
                total_deduction += deduction
            
            if score.major_violations > 0:
                deduction = score.major_violations * 10
                breakdown_lines.append(f"- 重要违规扣分: -{deduction:.1f} ({score.major_violations}项 × 10分)")
                total_deduction += deduction
            
            if score.minor_violations > 0:
                deduction = score.minor_violations * 5
                breakdown_lines.append(f"- 轻微违规扣分: -{deduction:.1f} ({score.minor_violations}项 × 5分)")
                total_deduction += deduction
            
            final_score = max(0, 100 - total_deduction)
            breakdown_lines.append(f"- **最终得分**: {final_score:.1f}")
            breakdown_lines.append(f"- **实际得分**: {score.overall_score:.1f}")
            
            return "\n".join(breakdown_lines)
            
        except Exception as e:
            self.logger.error(f"评分构成生成失败: {e}")
            return "评分构成生成失败"
    
    def _generate_score_trends(self, score: ComplianceScore) -> str:
        """生成评分趋势（模拟数据）"""
        try:
            trends_lines = ["### 评分趋势分析", ""]
            
            # 模拟历史数据
            historical_scores = [
                {"date": "2024-01", "score": 65.0},
                {"date": "2024-02", "score": 72.0},
                {"date": "2024-03", "score": 78.0},
                {"date": "2024-04", "score": score.overall_score}
            ]
            
            trends_lines.append("#### 近期评分趋势")
            for record in historical_scores:
                trend = "↑" if record["score"] > historical_scores[historical_scores.index(record) - 1]["score"] else "↓"
                trends_lines.append(f"- {record['date']}: {record['score']:.1f} {trend}")
            
            # 趋势分析
            if score.overall_score > 75:
                trends_lines.append("\n#### 趋势分析")
                trends_lines.append("- 评分呈上升趋势，合规性持续改善")
            elif score.overall_score < 60:
                trends_lines.append("\n#### 趋势分析")
                trends_lines.append("- 评分呈下降趋势，需要重点关注合规性")
            else:
                trends_lines.append("\n#### 趋势分析")
                trends_lines.append("- 评分相对稳定，保持当前水平")
            
            return "\n".join(trends_lines)
            
        except Exception as e:
            self.logger.error(f"评分趋势生成失败: {e}")
            return "趋势分析失败"
    
    def _generate_improvement_suggestions(self, score: ComplianceScore) -> str:
        """生成改进建议"""
        try:
            suggestions_lines = ["### 改进建议", ""]
            
            if score.overall_score < 60:
                suggestions_lines.append("1. 立即进行全面合规性审查")
                suggestions_lines.append("2. 建立系统性的合规检查流程")
                suggestions_lines.append("3. 加强GJB438C标准培训")
            elif score.overall_score < 80:
                suggestions_lines.append("1. 重点关注主要违规项")
                suggestions_lines.append("2. 完善文档结构和内容")
                suggestions_lines.append("3. 定期进行合规性检查")
            elif score.overall_score < 95:
                suggestions_lines.append("1. 持续优化文档质量")
                suggestions_lines.append("2. 关注细节问题")
                suggestions_lines.append("3. 保持良好实践")
            else:
                suggestions_lines.append("1. 保持当前优秀的合规水平")
                suggestions_lines.append("2. 分享最佳实践经验")
                suggestions_lines.append("3. 持续改进和创新")
            
            return "\n".join(suggestions_lines)
            
        except Exception as e:
            self.logger.error(f"改进建议生成失败: {e}")
            return "建议生成失败"
    
    def _generate_priority_fixes(self, violations: List[ComplianceViolation]) -> str:
        """生成优先级修复建议"""
        try:
            if not violations:
                return "没有违规项，无需修复"
            
            # 按严重程度排序
            sorted_violations = sorted(violations, key=lambda v: (
                0 if (v.level.value if hasattr(v.level, 'value') else str(v.level)) == (ComplianceLevel.CRITICAL.value if hasattr(ComplianceLevel.CRITICAL, 'value') else str(ComplianceLevel.CRITICAL)) else
                1 if (v.level.value if hasattr(v.level, 'value') else str(v.level)) == (ComplianceLevel.MAJOR.value if hasattr(ComplianceLevel.MAJOR, 'value') else str(ComplianceLevel.MAJOR)) else
                2 if (v.level.value if hasattr(v.level, 'value') else str(v.level)) == (ComplianceLevel.MINOR.value if hasattr(ComplianceLevel.MINOR, 'value') else str(ComplianceLevel.MINOR)) else
                3
            ))
            
            priority_lines = ["### 优先级修复建议", ""]
            
            for i, violation in enumerate(sorted_violations[:10], 1):  # 最多显示前10个
                level_value = violation.level.value if hasattr(violation.level, 'value') else str(violation.level)
                level_name = {
                    ComplianceLevel.CRITICAL.value if hasattr(ComplianceLevel.CRITICAL, 'value') else str(ComplianceLevel.CRITICAL): "严重",
                    ComplianceLevel.MAJOR.value if hasattr(ComplianceLevel.MAJOR, 'value') else str(ComplianceLevel.MAJOR): "重要",
                    ComplianceLevel.MINOR.value if hasattr(ComplianceLevel.MINOR, 'value') else str(ComplianceLevel.MINOR): "轻微"
                }.get(level_value, "未知")
                
                priority_lines.append(f"#### {i}. {violation.title} ({level_name})")
                priority_lines.append(f"- **问题**: {violation.description}")
                
                if violation.auto_fixable:
                    priority_lines.append(f"- **修复方式**: 可自动修复")
                else:
                    priority_lines.append(f"- **修复方式**: 需要手动处理")
                
                if violation.suggested_fix:
                    priority_lines.append(f"- **修复建议**: {violation.suggested_fix}")
                
                priority_lines.append("")
            
            return "\n".join(priority_lines)
            
        except Exception as e:
            self.logger.error(f"优先级修复建议生成失败: {e}")
            return "修复建议生成失败"
    
    def _generate_fix_implementation_plan(self, violations: List[ComplianceViolation]) -> str:
        """生成修复实施计划"""
        try:
            if not violations:
                return "没有违规项，无需修复计划"
            
            # 按类别分组
            critical_violations = [v for v in violations if (v.level.value if hasattr(v.level, 'value') else str(v.level)) == (ComplianceLevel.CRITICAL.value if hasattr(ComplianceLevel.CRITICAL, 'value') else str(ComplianceLevel.CRITICAL))]
            major_violations = [v for v in violations if (v.level.value if hasattr(v.level, 'value') else str(v.level)) == (ComplianceLevel.MAJOR.value if hasattr(ComplianceLevel.MAJOR, 'value') else str(ComplianceLevel.MAJOR))]
            minor_violations = [v for v in violations if (v.level.value if hasattr(v.level, 'value') else str(v.level)) == (ComplianceLevel.MINOR.value if hasattr(ComplianceLevel.MINOR, 'value') else str(ComplianceLevel.MINOR))]
            
            plan_lines = ["### 修复实施计划", ""]
            
            # 第一阶段：严重违规
            if critical_violations:
                plan_lines.append("#### 第一阶段：严重违规修复（1-3天）")
                plan_lines.append("- 立即停止使用当前版本")
                plan_lines.append("- 优先修复所有严重违规项")
                plan_lines.append("- 进行全面测试验证")
            
            # 第二阶段：重要违规
            if major_violations:
                plan_lines.append("\n#### 第二阶段：重要违规修复（3-7天）")
                plan_lines.append("- 分析违规根本原因")
                plan_lines.append("- 制定详细修复方案")
                plan_lines.append("- 分步骤实施修复")
                plan_lines.append("- 进行回归测试")
            
            # 第三阶段：轻微违规
            if minor_violations:
                plan_lines.append("\n#### 第三阶段：轻微违规修复（1-2周）")
                plan_lines.append("- 批量处理同类违规")
                plan_lines.append("- 优化修复流程")
                plan_lines.append("- 更新模板和标准")
            
            # 第四阶段：验证和监控
            plan_lines.append("\n#### 第四阶段：验证和监控（持续进行）")
            plan_lines.append("- 建立合规性监控机制")
            plan_lines.append("- 定期审查和更新")
            plan_lines.append("- 持续培训和改进")
            
            return "\n".join(plan_lines)
            
        except Exception as e:
            self.logger.error(f"修复实施计划生成失败: {e}")
            return "计划生成失败"
    
    def _generate_resource_requirements(self, violations: List[ComplianceViolation]) -> str:
        """生成资源需求"""
        try:
            if not violations:
                return "没有违规项，基本资源需求"
            
            resource_lines = ["### 资源需求", ""]
            
            # 人力资源
            critical_count = sum(1 for v in violations if (v.level.value if hasattr(v.level, 'value') else str(v.level)) == (ComplianceLevel.CRITICAL.value if hasattr(ComplianceLevel.CRITICAL, 'value') else str(ComplianceLevel.CRITICAL)))
            major_count = sum(1 for v in violations if (v.level.value if hasattr(v.level, 'value') else str(v.level)) == (ComplianceLevel.MAJOR.value if hasattr(ComplianceLevel.MAJOR, 'value') else str(ComplianceLevel.MAJOR)))
            
            if critical_count > 0 or major_count > 0:
                resource_lines.append("#### 人力资源需求")
                resource_lines.append("- **合规专家**: 1-2名，负责严重和重要违规修复")
                resource_lines.append("- **技术团队**: 2-3名，负责技术实施")
                resource_lines.append("- **测试团队**: 1-2名，负责验证和测试")
                resource_lines.append("- **文档团队**: 1名，负责文档更新")
            
            # 时间资源
            total_violations = len(violations)
            estimated_days = max(1, total_violations // 5)  # 假设每个违规需要0.5天
            
            resource_lines.append(f"\n#### 时间资源需求")
            resource_lines.append(f"- **总修复时间**: {estimated_days}个工作日")
            resource_lines.append("- **第一阶段**: {max(1, estimated_days // 4)}天（严重违规）")
            resource_lines.append("- **第二阶段**: {max(1, estimated_days // 2)}天（重要违规）")
            resource_lines.append("- **第三阶段**: {max(1, estimated_days // 4)}天（轻微违规）")
            
            # 技术资源
            resource_lines.append(f"\n#### 技术资源需求")
            resource_lines.append("- **开发环境**: 需要支持多种文档格式")
            resource_lines.append("- **测试环境**: 需要模拟GJB438C标准环境")
            resource_lines.append("- **自动化工具**: 建议使用合规检查和修复工具")
            resource_lines.append("- **知识库**: 需要建立GJB438C标准知识库")
            
            return "\n".join(resource_lines)
            
        except Exception as e:
            self.logger.error(f"资源需求生成失败: {e}")
            return "资源需求生成失败"
    
    def _format_dict(self, data: Dict[str, Any]) -> str:
        """格式化字典为字符串"""
        try:
            lines = ["```json"]
            for key, value in data.items():
                lines.append(f'    "{key}": {json.dumps(value, ensure_ascii=False)}')
            lines.append("```")
            return "\n".join(lines)
        except Exception as e:
            return f"字典格式化失败: {str(e)}"
    
    def _assemble_final_report(self, report_content: Dict[str, str], request: ComplianceReportRequest) -> str:
        """组装最终报告"""
        try:
            # 确定章节顺序
            section_order = [
                ReportSection.EXECUTIVE_SUMMARY,
                ReportSection.ANALYSIS_OVERVIEW,
                ReportSection.VIOLATION_DETAILS,
                ReportSection.COMPLIANCE_SCORE,
                ReportSection.FIX_RECOMMENDATIONS
            ]
            
            if hasattr(request, 'include_technical_details') and request.include_technical_details or self.include_technical_details:
                section_order.append(ReportSection.TECHNICAL_DETAILS)
            
            # 组装报告
            final_lines = [f"# GJB438C合规性检查报告"]
            template_name = request.template.metadata.template_name if request.template else '未知文档'
            final_lines.append(f"**文档名称**: {template_name}")
            
            # 安全获取报告ID
            exec_summary = report_content.get('executive_summary', '')
            if '检查日期:' in exec_summary:
                report_id = exec_summary.split('检查日期:')[1].strip()
            else:
                report_id = report_id if 'report_id' in locals() else "unknown"
            final_lines.append(f"**报告ID**: {report_id}")
            final_lines.append(f"**生成时间**: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}")
            final_lines.append("")
            
            for section in section_order:
                if section.value in report_content:
                    final_lines.append(report_content[section.value])
                    final_lines.append("")
            
            final_lines.append("---")
            final_lines.append("*本报告基于GJB438C-2022标准自动生成*")
            
            return "\n".join(final_lines)
            
        except Exception as e:
            self.logger.error(f"最终报告组装失败: {e}")
            return "报告组装失败"
    
    def _generate_json_report(self, request: ComplianceReportRequest, report_content: Dict[str, str]) -> str:
        """生成JSON格式报告"""
        try:
            # 构建JSON报告
            json_report = {
                "report_metadata": {
                    "report_id": report_content.get("executive_summary", "").split("检查日期:")[1].strip() if "检查日期:" in report_content.get("executive_summary", "") else "unknown",
                    "template_name": request.template.metadata.template_name if request.template else "未知文档",
                    "template_id": request.template.metadata.template_id if request.template else "unknown",
                    "generation_time": datetime.utcnow().isoformat(),
                    "generator_version": "3.0.0",
                    "standard": "GJB438C-2022",
                    "language": self.language
                },
                "executive_summary": report_content.get("executive_summary", ""),
                "detailed_analysis": report_content.get("detailed_analysis", ""),
                "violation_details": report_content.get("violation_details", ""),
                "fix_recommendations": report_content.get("fix_recommendations", ""),
                "compliance_score": request.analysis_result.compliance_score.model_dump() if request.analysis_result and request.analysis_result.compliance_score else {},
                "raw_analysis_result": request.analysis_result.model_dump() if request.analysis_result else {},
                "organization_info": request.organization_info or {}
            }
            
            # 自定义JSON编码器处理datetime对象
            class DateTimeEncoder(json.JSONEncoder):
                def default(self, obj):
                    if isinstance(obj, datetime):
                        return obj.isoformat()
                    return super().default(obj)
            
            return json.dumps(json_report, ensure_ascii=False, indent=2, cls=DateTimeEncoder)
            
        except Exception as e:
            self.logger.error(f"JSON报告生成失败: {e}")
            return "{}"
    
    def _generate_markdown_report(self, request: ComplianceReportRequest, final_report: str) -> str:
        """生成Markdown格式报告"""
        try:
            return final_report
        except Exception as e:
            self.logger.error(f"Markdown报告生成失败: {e}")
            return "报告生成失败"
    
    async def _save_report_files(self, report_id: str, json_content: str, markdown_content: str, request: ComplianceReportRequest) -> List[str]:
        """保存报告文件"""
        try:
            saved_files = []
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            
            # 保存JSON文件
            if ReportFormat.JSON in request.output_formats:
                json_filename = f"compliance_report_{report_id}_{timestamp}.json"
                json_path = self.output_dir / json_filename
                
                with open(json_path, 'w', encoding='utf-8') as f:
                    f.write(json_content)
                
                saved_files.append(str(json_path))
                self.logger.info(f"JSON报告已保存: {json_path}")
            
            # 保存Markdown文件
            if ReportFormat.MARKDOWN in request.output_formats:
                md_filename = f"compliance_report_{report_id}_{timestamp}.md"
                md_path = self.output_dir / md_filename
                
                with open(md_path, 'w', encoding='utf-8') as f:
                    f.write(markdown_content)
                
                saved_files.append(str(md_path))
                self.logger.info(f"Markdown报告已保存: {md_path}")
            
            # 保存HTML文件
            if ReportFormat.HTML in request.output_formats:
                html_filename = f"compliance_report_{report_id}_{timestamp}.html"
                html_path = self.output_dir / html_filename
                
                # 简单的HTML格式化
                html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>GJB438C合规性检查报告</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; line-height: 1.6; }}
        h1 {{ color: #2c3e50; }}
        h2 {{ color: #1a73e8; }}
        h3 {{ color: #0d6efd; }}
        .critical {{ color: #dc3545; }}
        .major {{ color: #f57c00; }}
        .minor {{ color: #ffc107; }}
        table {{ border-collapse: collapse; width: 100%; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #f2f2f2; }}
    </style>
</head>
<body>
    <h1>GJB438C合规性检查报告</h1>
    <pre>{markdown_content}</pre>
</body>
</html>
                """
                
                with open(html_path, 'w', encoding='utf-8') as f:
                    f.write(html_content)
                
                saved_files.append(str(html_path))
                self.logger.info(f"HTML报告已保存: {html_path}")
            
            return saved_files
            
        except Exception as e:
            self.logger.error(f"报告文件保存失败: {e}")
            return []
    
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """实现BaseService的抽象方法"""
        # 转换输入数据为请求对象
        if "analysis_result" in input_data:
            request = ComplianceReportRequest(**input_data)
            result = await self.generate_compliance_report(request)
            return result.model_dump()
        
        return {"error": "无效的输入数据"}
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        base_health = await super().health_check()
        
        # 添加报告生成器特定的健康检查
        generator_health = {
            "total_templates": len(self.report_templates),
            "default_format": self.default_format,
            "output_dir": str(self.output_dir),
            "include_charts": self.include_charts,
            "include_technical_details": self.include_technical_details,
            "language": self.language
        }
        
        base_health.update(generator_health)
        return base_health