#!/usr/bin/env python3
"""
GJB438C合规检查CLI工具
提供命令行接口用于GJB438C合规性检查和报告生成
"""

import asyncio
import argparse
import json
import sys
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
import click

# 添加项目路径
sys.path.append(str(Path(__file__).parent.parent))

# 导入Phase 3组件
from services.compliance.models import (
    ComplianceAnalysisRequest, ComplianceAnalysisResult, ComplianceScore,
    ComplianceViolation, ComplianceCategory, ComplianceLevel, ViolationType,
    ComplianceReportRequest, ComplianceReport
)
from services.compliance.rule_engine import ComplianceRuleEngine
from services.compliance.knowledge_graph import KnowledgeGraphEngine
from services.compliance.ai_agent import AIComplianceAgent
from services.compliance.batch_checker import BatchComplianceChecker
from services.compliance.fix_suggester import SmartFixSuggester
from services.compliance.report_generator import ComplianceReportGenerator

# 导入现有组件
from core.models.gjb438c_models import GJB438CTemplate
from services.gjb438c_template_parser import GJB438CTemplateParser
from services.gjb438c_error_handler import get_error_handler, setup_logging


# 设置日志
logger = logging.getLogger(__name__)


class GJB438CComplianceCLI:
    """GJB438C合规检查CLI类"""
    
    def __init__(self):
        """初始化CLI"""
        self.error_handler = get_error_handler()
        
        # 初始化组件
        self.rule_engine = ComplianceRuleEngine()
        self.knowledge_graph = KnowledgeGraphEngine()
        self.ai_agent = AIComplianceAgent()
        self.batch_checker = BatchComplianceChecker()
        self.fix_suggester = SmartFixSuggester()
        self.report_generator = ComplianceReportGenerator()
        
        # 初始化模板解析器
        self.template_parser = GJB438CTemplateParser()
        
        logger.info("GJB438C合规检查CLI初始化完成")
    
    async def check_single_document(self, input_path: str, output_dir: str, 
                                   categories: List[str], include_ai: bool,
                                   include_fixes: bool, report_formats: List[str]) -> Dict[str, Any]:
        """
        检查单个文档的合规性
        
        Args:
            input_path: 输入文档路径
            output_dir: 输出目录
            categories: 检查类别
            include_ai: 是否包含AI分析
            include_fixes: 是否包含修复建议
            report_formats: 报告格式
            
        Returns:
            检查结果
        """
        try:
            logger.info(f"开始检查文档: {input_path}")
            
            # 解析模板
            template = await self.template_parser.parse_template(input_path)
            if not template:
                return {"success": False, "error": "模板解析失败"}
            
            # 转换检查类别
            check_categories = []
            for cat in categories:
                try:
                    check_categories.append(ComplianceCategory(cat))
                except ValueError:
                    logger.warning(f"无效的检查类别: {cat}")
            
            # 创建分析请求
            analysis_request = ComplianceAnalysisRequest(
                template=template,
                check_categories=check_categories,
                analysis_options={
                    "strict_mode": True,
                    "include_warnings": True,
                    "max_violations": 100
                }
            )
            
            # 执行规则引擎分析
            logger.info("执行规则引擎分析...")
            analysis_result = await self.rule_engine.analyze_compliance(analysis_request)
            
            # AI增强分析
            if include_ai:
                logger.info("执行AI增强分析...")
                ai_analysis = await self.ai_agent.analyze_compliance_with_ai(
                    template=template,
                    initial_violations=analysis_result.violations
                )
                
                # 合并AI分析结果
                if ai_analysis and ai_analysis.get("enhanced_violations"):
                    analysis_result.violations.extend(ai_analysis["enhanced_violations"])
            
            # 生成修复建议
            fix_suggestions = None
            if include_fixes and analysis_result.violations:
                logger.info("生成修复建议...")
                fix_suggestions = await self.fix_suggester.generate_fix_suggestions(
                    violations=analysis_result.violations,
                    template=template
                )
            
            # 生成报告
            logger.info("生成合规报告...")
            report_request = ComplianceReportRequest(
                analysis_result=analysis_result,
                template=template,
                check_categories=check_categories,
                output_formats=report_formats,
                include_executive_summary=True,
                include_detailed_analysis=True,
                include_recommendations=include_fixes,
                include_technical_details=True
            )
            
            report = await self.report_generator.generate_compliance_report(report_request)
            
            # 保存结果
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # 保存分析结果
            result_file = output_path / f"compliance_result_{timestamp}.json"
            with open(result_file, 'w', encoding='utf-8') as f:
                json.dump(analysis_result.model_dump(), f, ensure_ascii=False, indent=2, default=str)
            
            # 保存修复建议
            if fix_suggestions:
                fix_file = output_path / f"fix_suggestions_{timestamp}.json"
                with open(fix_file, 'w', encoding='utf-8') as f:
                    json.dump(fix_suggestions.model_dump(), f, ensure_ascii=False, indent=2, default=str)
            
            # 保存报告
            report_files = []
            if "json" in report_formats and report.json_content:
                json_report_file = output_path / f"compliance_report_{timestamp}.json"
                with open(json_report_file, 'w', encoding='utf-8') as f:
                    f.write(report.json_content)
                report_files.append(str(json_report_file))
            
            if "markdown" in report_formats and report.markdown_content:
                md_report_file = output_path / f"compliance_report_{timestamp}.md"
                with open(md_report_file, 'w', encoding='utf-8') as f:
                    f.write(report.markdown_content)
                report_files.append(str(md_report_file))
            
            result = {
                "success": True,
                "template_id": template.metadata.template_id,
                "template_name": template.metadata.template_name,
                "overall_score": analysis_result.compliance_score.overall_score,
                "compliance_level": analysis_result.compliance_score.compliance_level.value,
                "total_violations": len(analysis_result.violations),
                "result_file": str(result_file),
                "report_files": report_files,
                "fix_suggestions_file": str(fix_file) if fix_suggestions else None
            }
            
            logger.info(f"文档检查完成: {template.metadata.template_name}")
            return result
            
        except Exception as e:
            error_msg = f"文档检查失败: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return {"success": False, "error": error_msg}
    
    async def check_batch_documents(self, input_dir: str, output_dir: str,
                                   categories: List[str], include_ai: bool,
                                   include_fixes: bool, report_formats: List[str],
                                   max_concurrent: int) -> Dict[str, Any]:
        """
        批量检查文档的合规性
        
        Args:
            input_dir: 输入目录
            output_dir: 输出目录
            categories: 检查类别
            include_ai: 是否包含AI分析
            include_fixes: 是否包含修复建议
            report_formats: 报告格式
            max_concurrent: 最大并发数
            
        Returns:
            批量检查结果
        """
        try:
            logger.info(f"开始批量检查文档，目录: {input_dir}")
            
            # 查找所有文档
            input_path = Path(input_dir)
            if not input_path.exists():
                return {"success": False, "error": f"输入目录不存在: {input_dir}"}
            
            # 支持的文件扩展名
            supported_extensions = ['.docx', '.pdf', '.txt', '.md']
            document_files = []
            
            for ext in supported_extensions:
                document_files.extend(input_path.glob(f"*{ext}"))
                document_files.extend(input_path.glob(f"**/*{ext}"))
            
            if not document_files:
                return {"success": False, "error": f"在目录 {input_dir} 中未找到支持的文档文件"}
            
            logger.info(f"找到 {len(document_files)} 个文档文件")
            
            # 解析所有模板
            templates = []
            failed_files = []
            
            for file_path in document_files:
                try:
                    template = await self.template_parser.parse_template(str(file_path))
                    if template:
                        templates.append(template)
                    else:
                        failed_files.append(str(file_path))
                except Exception as e:
                    logger.error(f"解析文件失败 {file_path}: {e}")
                    failed_files.append(str(file_path))
            
            if not templates:
                return {"success": False, "error": "没有成功解析的模板文件"}
            
            logger.info(f"成功解析 {len(templates)} 个模板")
            
            # 转换检查类别
            check_categories = []
            for cat in categories:
                try:
                    check_categories.append(ComplianceCategory(cat))
                except ValueError:
                    logger.warning(f"无效的检查类别: {cat}")
            
            # 执行批量合规检查
            logger.info("执行批量合规检查...")
            batch_result = await self.batch_checker.check_batch_compliance(
                templates=templates,
                check_categories=check_categories,
                max_concurrent=max_concurrent,
                include_ai_analysis=include_ai,
                include_fix_suggestions=include_fixes
            )
            
            # 保存批量结果
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # 保存批量结果摘要
            summary_file = output_path / f"batch_summary_{timestamp}.json"
            with open(summary_file, 'w', encoding='utf-8') as f:
                json.dump(batch_result.model_dump(), f, ensure_ascii=False, indent=2, default=str)
            
            # 生成批量报告
            batch_report_request = ComplianceReportRequest(
                analysis_result=batch_result.results[0] if batch_result.results else None,
                template=templates[0] if templates else None,
                check_categories=check_categories,
                output_formats=report_formats,
                include_executive_summary=True,
                include_detailed_analysis=True,
                include_recommendations=include_fixes,
                include_technical_details=True
            )
            
            # 生成自定义批量报告
            batch_report_content = self._generate_batch_report(batch_result, templates, failed_files)
            
            # 保存批量报告
            report_files = []
            if "json" in report_formats:
                json_report_file = output_path / f"batch_report_{timestamp}.json"
                with open(json_report_file, 'w', encoding='utf-8') as f:
                    json.dump(batch_report_content, f, ensure_ascii=False, indent=2, default=str)
                report_files.append(str(json_report_file))
            
            if "markdown" in report_formats:
                md_report_file = output_path / f"batch_report_{timestamp}.md"
                with open(md_report_file, 'w', encoding='utf-8') as f:
                    f.write(self._format_batch_report_markdown(batch_report_content))
                report_files.append(str(md_report_file))
            
            # 保存每个文档的详细结果
            detail_files = []
            for i, result in enumerate(batch_result.results):
                detail_file = output_path / f"detail_{i+1}_{timestamp}.json"
                with open(detail_file, 'w', encoding='utf-8') as f:
                    json.dump(result.model_dump(), f, ensure_ascii=False, indent=2, default=str)
                detail_files.append(str(detail_file))
            
            result = {
                "success": True,
                "total_files": len(document_files),
                "successful_files": len(templates),
                "failed_files": len(failed_files),
                "overall_score": batch_result.overall_score,
                "compliance_level": batch_result.compliance_level.value,
                "total_violations": batch_result.total_violations,
                "processing_time": batch_result.processing_time,
                "summary_file": str(summary_file),
                "report_files": report_files,
                "detail_files": detail_files,
                "failed_file_list": failed_files
            }
            
            logger.info(f"批量检查完成: {len(templates)} 个成功, {len(failed_files)} 个失败")
            return result
            
        except Exception as e:
            error_msg = f"批量检查失败: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return {"success": False, "error": error_msg}
    
    def _generate_batch_report(self, batch_result, templates, failed_files) -> Dict[str, Any]:
        """生成批量报告内容"""
        return {
            "report_metadata": {
                "report_type": "batch_compliance",
                "generation_time": datetime.now().isoformat(),
                "generator_version": "3.0.0",
                "standard": "GJB438C-2022"
            },
            "summary": {
                "total_files": len(templates) + len(failed_files),
                "successful_files": len(templates),
                "failed_files": len(failed_files),
                "overall_score": batch_result.overall_score,
                "compliance_level": batch_result.compliance_level.value,
                "total_violations": batch_result.total_violations,
                "processing_time": batch_result.processing_time
            },
            "results": [result.model_dump() for result in batch_result.results],
            "statistics": batch_result.statistics.model_dump() if batch_result.statistics else {},
            "failed_files": failed_files,
            "recommendations": self._generate_batch_recommendations(batch_result)
        }
    
    def _format_batch_report_markdown(self, batch_report_content: Dict[str, Any]) -> str:
        """格式化批量报告为Markdown"""
        lines = [
            "# GJB438C批量合规检查报告",
            "",
            f"**生成时间**: {batch_report_content['report_metadata']['generation_time']}",
            f"**检查标准**: {batch_report_content['report_metadata']['standard']}",
            "",
            "## 检查摘要",
            "",
            f"- **总文件数**: {batch_report_content['summary']['total_files']}",
            f"- **成功文件数**: {batch_report_content['summary']['successful_files']}",
            f"- **失败文件数**: {batch_report_content['summary']['failed_files']}",
            f"- **总体评分**: {batch_report_content['summary']['overall_score']:.1f}/100",
            f"- **合规级别**: {batch_report_content['summary']['compliance_level']}",
            f"- **总违规数**: {batch_report_content['summary']['total_violations']}",
            f"- **处理时间**: {batch_report_content['summary']['processing_time']:.2f}秒",
            "",
            "## 详细结果",
            ""
        ]
        
        for i, result in enumerate(batch_report_content['results'], 1):
            lines.append(f"### {i}. {result.get('template_name', 'Unknown')}")
            lines.append(f"- **模板ID**: {result.get('template_id', 'Unknown')}")
            lines.append(f"- **评分**: {result.get('compliance_score', {}).get('overall_score', 0):.1f}/100")
            lines.append(f"- **违规数**: {len(result.get('violations', []))}")
            lines.append("")
        
        if batch_report_content['failed_files']:
            lines.append("## 失败文件")
            lines.append("")
            for failed_file in batch_report_content['failed_files']:
                lines.append(f"- {failed_file}")
            lines.append("")
        
        if batch_report_content['recommendations']:
            lines.append("## 建议")
            lines.append("")
            for rec in batch_report_content['recommendations']:
                lines.append(f"- {rec}")
            lines.append("")
        
        lines.append("---")
        lines.append("*本报告基于GJB438C-2022标准自动生成*")
        
        return "\n".join(lines)
    
    def _generate_batch_recommendations(self, batch_result) -> List[str]:
        """生成批量检查建议"""
        recommendations = []
        
        if batch_result.compliance_level in [ComplianceLevel.CRITICAL, ComplianceLevel.MAJOR]:
            recommendations.append("发现严重合规性问题，建议立即进行全面整改")
        
        if batch_result.total_violations > batch_result.total_templates * 5:
            recommendations.append("违规数量较多，建议建立系统性的合规检查流程")
        
        if batch_result.overall_score < 70:
            recommendations.append("整体合规评分较低，建议加强GJB438C标准培训")
        
        if batch_result.failed_templates > 0:
            recommendations.append(f"有{batch_result.failed_templates}个文件处理失败，建议检查文件格式和内容")
        
        if batch_result.statistics and batch_result.statistics.avg_processing_time > 30:
            recommendations.append("处理时间较长，建议优化文档结构和内容")
        
        if not recommendations:
            recommendations.append("整体合规性良好，建议保持当前水平并持续改进")
        
        return recommendations


# CLI命令定义
@click.group()
@click.option('--log-level', default='INFO', help='日志级别')
@click.pass_context
def cli(ctx, log_level):
    """GJB438C合规检查CLI工具"""
    setup_logging(level=log_level)
    ctx.ensure_object(dict)
    ctx.obj['cli'] = GJB438CComplianceCLI()


@cli.command()
@click.argument('input_path', type=click.Path(exists=True))
@click.option('--output-dir', '-o', default='./compliance_output', help='输出目录')
@click.option('--categories', '-c', multiple=True, 
              type=click.Choice(['document_structure', 'field_validation', 'content_format', 'standard_compliance', 'approval_workflow']),
              default=['document_structure', 'field_validation', 'standard_compliance'],
              help='检查类别')
@click.option('--include-ai', is_flag=True, help='包含AI增强分析')
@click.option('--include-fixes', is_flag=True, help='包含修复建议')
@click.option('--report-formats', '-f', multiple=True,
              type=click.Choice(['json', 'markdown', 'html']),
              default=['json', 'markdown'],
              help='报告格式')
@click.pass_context
def check(ctx, input_path, output_dir, categories, include_ai, include_fixes, report_formats):
    """检查单个文档的合规性"""
    async def run_check():
        cli_instance = ctx.obj['cli']
        result = await cli_instance.check_single_document(
            input_path=input_path,
            output_dir=output_dir,
            categories=list(categories),
            include_ai=include_ai,
            include_fixes=include_fixes,
            report_formats=list(report_formats)
        )
        
        if result['success']:
            click.echo(f"✓ 文档检查完成")
            click.echo(f"  模板名称: {result['template_name']}")
            click.echo(f"  合规评分: {result['overall_score']:.1f}/100")
            click.echo(f"  合规级别: {result['compliance_level']}")
            click.echo(f"  违规数量: {result['total_violations']}")
            click.echo(f"  结果文件: {result['result_file']}")
            if result['report_files']:
                click.echo(f"  报告文件: {', '.join(result['report_files'])}")
            if result['fix_suggestions_file']:
                click.echo(f"  修复建议: {result['fix_suggestions_file']}")
        else:
            click.echo(f"✗ 文档检查失败: {result['error']}")
            sys.exit(1)
    
    asyncio.run(run_check())


@cli.command()
@click.argument('input_dir', type=click.Path(exists=True))
@click.option('--output-dir', '-o', default='./batch_compliance_output', help='输出目录')
@click.option('--categories', '-c', multiple=True,
              type=click.Choice(['document_structure', 'field_validation', 'content_format', 'standard_compliance', 'approval_workflow']),
              default=['document_structure', 'field_validation', 'standard_compliance'],
              help='检查类别')
@click.option('--include-ai', is_flag=True, help='包含AI增强分析')
@click.option('--include-fixes', is_flag=True, help='包含修复建议')
@click.option('--report-formats', '-f', multiple=True,
              type=click.Choice(['json', 'markdown', 'html']),
              default=['json', 'markdown'],
              help='报告格式')
@click.option('--max-concurrent', '-m', default=3, help='最大并发数')
@click.pass_context
def batch(ctx, input_dir, output_dir, categories, include_ai, include_fixes, report_formats, max_concurrent):
    """批量检查文档的合规性"""
    async def run_batch():
        cli_instance = ctx.obj['cli']
        result = await cli_instance.check_batch_documents(
            input_dir=input_dir,
            output_dir=output_dir,
            categories=list(categories),
            include_ai=include_ai,
            include_fixes=include_fixes,
            report_formats=list(report_formats),
            max_concurrent=max_concurrent
        )
        
        if result['success']:
            click.echo(f"✓ 批量检查完成")
            click.echo(f"  总文件数: {result['total_files']}")
            click.echo(f"  成功文件数: {result['successful_files']}")
            click.echo(f"  失败文件数: {result['failed_files']}")
            click.echo(f"  总体评分: {result['overall_score']:.1f}/100")
            click.echo(f"  合规级别: {result['compliance_level']}")
            click.echo(f"  总违规数: {result['total_violations']}")
            click.echo(f"  处理时间: {result['processing_time']:.2f}秒")
            click.echo(f"  摘要文件: {result['summary_file']}")
            if result['report_files']:
                click.echo(f"  报告文件: {', '.join(result['report_files'])}")
            if result['failed_file_list']:
                click.echo(f"  失败文件: {', '.join(result['failed_file_list'])}")
        else:
            click.echo(f"✗ 批量检查失败: {result['error']}")
            sys.exit(1)
    
    asyncio.run(run_batch())


@cli.command()
@click.pass_context
def init(ctx):
    """初始化知识图谱"""
    async def run_init():
        cli_instance = ctx.obj['cli']
        click.echo("正在初始化知识图谱...")
        
        try:
            result = await cli_instance.knowledge_graph.build_knowledge_graph()
            if result['success']:
                click.echo("✓ 知识图谱初始化完成")
                click.echo(f"  节点数: {result['node_count']}")
                click.echo(f"  关系数: {result['relation_count']}")
            else:
                click.echo(f"✗ 知识图谱初始化失败: {result.get('error', 'Unknown error')}")
                sys.exit(1)
        except Exception as e:
            click.echo(f"✗ 知识图谱初始化异常: {e}")
            sys.exit(1)
    
    asyncio.run(run_init())


@cli.command()
@click.argument('query')
@click.option('--max-results', '-r', default=10, help='最大结果数')
@click.pass_context
def query(ctx, query, max_results):
    """查询知识图谱"""
    async def run_query():
        cli_instance = ctx.obj['cli']
        click.echo(f"正在查询知识图谱: {query}")
        
        try:
            result = await cli_instance.knowledge_graph.query_knowledge_graph(
                query=query,
                max_results=max_results
            )
            
            if result:
                click.echo(f"✓ 查询完成，找到 {len(result.get('nodes', []))} 个节点")
                
                for i, node in enumerate(result.get('nodes', []), 1):
                    click.echo(f"{i}. {node.get('name', 'Unknown')} ({node.get('type', 'Unknown')})")
                    if node.get('description'):
                        click.echo(f"   {node['description']}")
                
                if result.get('relations'):
                    click.echo(f"\n关系数: {len(result['relations'])}")
            else:
                click.echo("✗ 查询失败或无结果")
        except Exception as e:
            click.echo(f"✗ 查询异常: {e}")
            sys.exit(1)
    
    asyncio.run(run_query())


@cli.command()
@click.pass_context
def health(ctx):
    """健康检查"""
    async def run_health():
        cli_instance = ctx.obj['cli']
        
        components = [
            ("规则引擎", cli_instance.rule_engine),
            ("知识图谱", cli_instance.knowledge_graph),
            ("AI代理", cli_instance.ai_agent),
            ("批量检查器", cli_instance.batch_checker),
            ("修复建议器", cli_instance.fix_suggester),
            ("报告生成器", cli_instance.report_generator)
        ]
        
        click.echo("组件健康检查:")
        
        all_healthy = True
        for name, component in components:
            try:
                health = await component.health_check()
                status = "✓ 健康" if health.get('status') == 'healthy' else "✗ 异常"
                click.echo(f"  {name}: {status}")
                
                if health.get('status') != 'healthy':
                    all_healthy = False
                    if 'error' in health:
                        click.echo(f"    错误: {health['error']}")
            except Exception as e:
                click.echo(f"  {name}: ✗ 异常 - {e}")
                all_healthy = False
        
        if all_healthy:
            click.echo("\n✓ 所有组件运行正常")
        else:
            click.echo("\n✗ 部分组件存在问题")
            sys.exit(1)
    
    asyncio.run(run_health())


if __name__ == '__main__':
    cli()