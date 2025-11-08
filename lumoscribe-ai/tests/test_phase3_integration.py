#!/usr/bin/env python3
"""
Phase 3集成测试
测试GJB438C合规检查模块的完整功能
"""

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
import unittest
from unittest.mock import Mock, patch, AsyncMock

# 设置测试环境
import sys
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
from core.models.gjb438c_models import GJB438CTemplate, TemplateMetadata, TemplateElement, TemplateField
from services.gjb438c_error_handler import get_error_handler


class TestPhase3Integration(unittest.TestCase):
    """Phase 3集成测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.logger = logging.getLogger(__name__)
        self.error_handler = get_error_handler()
        
        # 创建测试数据
        self.test_template = self._create_test_template()
        self.test_analysis_request = self._create_test_analysis_request()
        
        # 初始化组件
        self.rule_engine = ComplianceRuleEngine()
        self.knowledge_graph = KnowledgeGraphEngine()
        self.ai_agent = AIComplianceAgent()
        self.batch_checker = BatchComplianceChecker()
        self.fix_suggester = SmartFixSuggester()
        self.report_generator = ComplianceReportGenerator()
    
    def _create_test_template(self) -> GJB438CTemplate:
        """创建测试模板"""
        metadata = TemplateMetadata(
            template_name="测试软件需求规格说明书",
            template_id="TEST-SRS-001",
            template_type="software_requirements",
            version="1.0",
            description="用于测试的GJB438C软件需求规格说明书模板"
        )
        
        # 创建测试元素
        elements = [
            TemplateElement(
                element_id="cover_page",
                element_type="cover_page",
                title="封面",
                content="封面内容",
                level=1,
                order=1,
                required=True,
                metadata={}
            ),
            TemplateElement(
                element_id="revision_history",
                element_type="revision_history",
                title="修订记录",
                content="修订记录内容",
                level=1,
                order=2,
                required=True,
                metadata={}
            ),
            TemplateElement(
                element_id="table_of_contents",
                element_type="table_of_contents",
                title="目录",
                content="目录内容",
                level=1,
                order=3,
                required=True,
                metadata={}
            ),
            TemplateElement(
                element_id="scope",
                element_type="scope",
                title="范围",
                content="软件需求范围说明",
                level=1,
                order=4,
                required=True,
                metadata={}
            ),
            TemplateElement(
                element_id="requirements",
                element_type="requirements",
                title="需求",
                content="软件需求详细说明",
                level=1,
                order=5,
                required=True,
                metadata={}
            )
        ]
        
        # 创建测试字段
        fields = [
            TemplateField(
                field_id="doc_title",
                field_name="文档标题",
                field_type="text",
                required=True,
                validation_rules={"min_length": 5, "max_length": 100},
                default_value="软件需求规格说明书",
                description="文档的标题",
                metadata={}
            ),
            TemplateField(
                field_id="doc_number",
                field_name="文档编号",
                field_type="text",
                required=True,
                validation_rules={"pattern": r"^[A-Z]{2}-\d{4}-\d{3}$"},
                default_value="SRS-2024-001",
                description="文档的唯一编号",
                metadata={}
            ),
            TemplateField(
                field_id="version",
                field_name="版本号",
                field_type="text",
                required=True,
                validation_rules={"pattern": r"^\d+\.\d+$"},
                default_value="1.0",
                description="文档版本号",
                metadata={}
            ),
            TemplateField(
                field_id="approval_date",
                field_name="批准日期",
                field_type="date",
                required=True,
                validation_rules={},
                default_value="",
                description="文档批准日期",
                metadata={}
            ),
            TemplateField(
                field_id="prepared_by",
                field_name="编制人",
                field_type="text",
                required=True,
                validation_rules={"min_length": 2},
                default_value="",
                description="文档编制人",
                metadata={}
            )
        ]
        
        return GJB438CTemplate(
            metadata=metadata,
            elements=elements,
            fields=fields,
            tables=[],
            content="完整的测试模板内容",
            raw_content="原始测试模板内容"
        )
    
    def _create_test_analysis_request(self) -> ComplianceAnalysisRequest:
        """创建测试分析请求"""
        return ComplianceAnalysisRequest(
            template=self.test_template,
            check_categories=[
                ComplianceCategory.DOCUMENT_STRUCTURE,
                ComplianceCategory.FIELD_VALIDATION,
                ComplianceCategory.CONTENT_FORMAT,
                ComplianceCategory.STANDARD_COMPLIANCE
            ],
            analysis_options={
                "strict_mode": True,
                "include_warnings": True,
                "max_violations": 100
            }
        )
    
    def _create_test_violations(self) -> List[ComplianceViolation]:
        """创建测试违规"""
        return [
            ComplianceViolation(
                violation_id="V001",
                title="缺少必需字段",
                description="文档缺少必需的'批准日期'字段",
                category=ComplianceCategory.FIELD_VALIDATION,
                level=ComplianceLevel.MAJOR,
                violation_type=ViolationType.MISSING_REQUIRED_FIELD,
                field_id="approval_date",
                element_id="cover_page",
                standard_reference="GJB438C-2022 5.2.1",
                auto_fixable=True,
                suggested_fix="添加批准日期字段并填写有效日期",
                confidence=0.95
            ),
            ComplianceViolation(
                violation_id="V002",
                title="文档编号格式错误",
                description="文档编号不符合GJB438C标准格式要求",
                category=ComplianceCategory.FIELD_VALIDATION,
                level=ComplianceLevel.MINOR,
                violation_type=ViolationType.INVALID_FORMAT,
                field_id="doc_number",
                element_id="cover_page",
                standard_reference="GJB438C-2022 5.2.2",
                auto_fixable=True,
                suggested_fix="将文档编号格式修改为'XX-YYYY-NNN'格式",
                confidence=0.88
            ),
            ComplianceViolation(
                violation_id="V003",
                title="缺少修订记录",
                description="文档缺少修订记录章节",
                category=ComplianceCategory.DOCUMENT_STRUCTURE,
                level=ComplianceLevel.CRITICAL,
                violation_type=ViolationType.MISSING_REQUIRED_SECTION,
                element_id="revision_history",
                standard_reference="GJB438C-2022 5.1.3",
                auto_fixable=False,
                suggested_fix="添加修订记录章节，包含版本历史和修改说明",
                confidence=0.92
            )
        ]
    
    def _create_test_compliance_score(self) -> ComplianceScore:
        """创建测试合规评分"""
        return ComplianceScore(
            overall_score=78.5,
            compliance_level=ComplianceLevel.MAJOR,
            category_scores={
                ComplianceCategory.DOCUMENT_STRUCTURE: 85.0,
                ComplianceCategory.FIELD_VALIDATION: 70.0,
                ComplianceCategory.CONTENT_FORMAT: 80.0,
                ComplianceCategory.STANDARD_COMPLIANCE: 75.0
            },
            total_violations=3,
            critical_violations=1,
            major_violations=1,
            minor_violations=1,
            auto_fixable_violations=2,
            analyzed_at=datetime.utcnow()
        )
    
    def _create_test_analysis_result(self) -> ComplianceAnalysisResult:
        """创建测试分析结果"""
        return ComplianceAnalysisResult(
            template_id=self.test_template.metadata.template_id,
            template_name=self.test_template.metadata.template_name,
            violations=self._create_test_violations(),
            compliance_score=self._create_test_compliance_score(),
            analysis_summary="发现3个违规项，其中1个严重，1个重要，1个轻微",
            recommendations=[
                "优先修复严重违规项：添加修订记录章节",
                "修复文档编号格式错误",
                "添加批准日期字段"
            ],
            analysis_time=datetime.utcnow(),
            analyzer_version="3.0.0"
        )
    
    async def test_rule_engine(self):
        """测试规则引擎"""
        try:
            self.logger.info("开始测试规则引擎")
            
            # 执行合规性分析
            result = await self.rule_engine.analyze_compliance(self.test_analysis_request)
            
            # 验证结果
            self.assertIsNotNone(result)
            self.assertEqual(result.template_id, self.test_template.metadata.template_id)
            self.assertEqual(result.template_name, self.test_template.metadata.template_name)
            self.assertIsInstance(result.violations, list)
            self.assertIsNotNone(result.compliance_score)
            
            # 验证评分计算
            self.assertGreaterEqual(result.compliance_score.overall_score, 0)
            self.assertLessEqual(result.compliance_score.overall_score, 100)
            
            self.logger.info(f"规则引擎测试完成，发现{len(result.violations)}个违规项")
            return True
            
        except Exception as e:
            self.logger.error(f"规则引擎测试失败: {e}")
            return False
    
    async def test_knowledge_graph_engine(self):
        """测试知识图谱引擎"""
        try:
            self.logger.info("开始测试知识图谱引擎")
            
            # 构建知识图谱
            build_result = await self.knowledge_graph.build_knowledge_graph()
            self.assertTrue(build_result["success"])
            
            # 查询知识图谱
            query_result = await self.knowledge_graph.query_knowledge_graph(
                query="GJB438C软件需求规格说明书标准要求",
                max_results=5
            )
            
            self.assertIsNotNone(query_result)
            self.assertIsInstance(query_result.get("nodes"), list)
            self.assertIsInstance(query_result.get("relations"), list)
            
            # 语义分析
            analysis_result = await self.knowledge_graph.analyze_semantic_relations(
                self.test_template
            )
            
            self.assertIsNotNone(analysis_result)
            self.assertIsInstance(analysis_result.get("relations"), list)
            
            self.logger.info("知识图谱引擎测试完成")
            return True
            
        except Exception as e:
            self.logger.error(f"知识图谱引擎测试失败: {e}")
            return False
    
    async def test_ai_compliance_agent(self):
        """测试AI合规代理"""
        try:
            self.logger.info("开始测试AI合规代理")
            
            # 创建测试分析结果
            test_result = self._create_test_analysis_result()
            
            # 执行AI分析
            ai_analysis = await self.ai_agent.analyze_compliance_with_ai(
                template=self.test_template,
                initial_violations=test_result.violations
            )
            
            self.assertIsNotNone(ai_analysis)
            self.assertIsInstance(ai_analysis.get("ai_insights"), list)
            self.assertIsInstance(ai_analysis.get("enhanced_violations"), list)
            
            # 测试智能修复建议
            fix_suggestions = await self.ai_agent.suggest_intelligent_fixes(
                violations=test_result.violations,
                template=self.test_template
            )
            
            self.assertIsNotNone(fix_suggestions)
            self.assertIsInstance(fix_suggestions, list)
            
            self.logger.info("AI合规代理测试完成")
            return True
            
        except Exception as e:
            self.logger.error(f"AI合规代理测试失败: {e}")
            return False
    
    async def test_batch_compliance_checker(self):
        """测试批量合规检查器"""
        try:
            self.logger.info("开始测试批量合规检查器")
            
            # 创建多个测试模板
            test_templates = [self.test_template] * 3  # 3个相同模板用于测试
            
            # 执行批量检查
            batch_result = await self.batch_checker.check_batch_compliance(
                templates=test_templates,
                check_categories=[
                    ComplianceCategory.DOCUMENT_STRUCTURE,
                    ComplianceCategory.FIELD_VALIDATION
                ],
                max_concurrent=2
            )
            
            self.assertIsNotNone(batch_result)
            self.assertEqual(batch_result.total_templates, 3)
            self.assertEqual(len(batch_result.results), 3)
            
            # 验证每个结果
            for result in batch_result.results:
                self.assertIsNotNone(result)
                self.assertIsNotNone(result.compliance_score)
            
            self.logger.info(f"批量合规检查器测试完成，处理了{batch_result.total_templates}个模板")
            return True
            
        except Exception as e:
            self.logger.error(f"批量合规检查器测试失败: {e}")
            return False
    
    async def test_smart_fix_suggester(self):
        """测试智能修复建议器"""
        try:
            self.logger.info("开始测试智能修复建议器")
            
            # 创建测试违规
            test_violations = self._create_test_violations()
            
            # 生成修复建议
            fix_suggestions = await self.fix_suggester.generate_fix_suggestions(
                violations=test_violations,
                template=self.test_template,
                strategy_priority=["auto_fix", "ai_enhanced", "template_based"]
            )
            
            self.assertIsNotNone(fix_suggestions)
            self.assertIsInstance(fix_suggestions.suggestions, list)
            self.assertGreater(len(fix_suggestions.suggestions), 0)
            
            # 验证建议内容
            for suggestion in fix_suggestions.suggestions:
                self.assertIsNotNone(suggestion.violation_id)
                self.assertIsNotNone(suggestion.fix_type)
                self.assertIsNotNone(suggestion.description)
            
            # 测试修复效果预测
            effect_prediction = await self.fix_suggester.predict_fix_effectiveness(
                suggestions=fix_suggestions.suggestions,
                template=self.test_template
            )
            
            self.assertIsNotNone(effect_prediction)
            self.assertIsInstance(effect_prediction.get("overall_improvement"), (int, float))
            
            self.logger.info(f"智能修复建议器测试完成，生成了{len(fix_suggestions.suggestions)}个建议")
            return True
            
        except Exception as e:
            self.logger.error(f"智能修复建议器测试失败: {e}")
            return False
    
    async def test_compliance_report_generator(self):
        """测试合规报告生成器"""
        try:
            self.logger.info("开始测试合规报告生成器")
            
            # 创建测试分析结果
            test_result = self._create_test_analysis_result()
            
            # 创建报告请求
            report_request = ComplianceReportRequest(
                analysis_result=test_result,
                template=self.test_template,
                check_categories=[
                    ComplianceCategory.DOCUMENT_STRUCTURE,
                    ComplianceCategory.FIELD_VALIDATION,
                    ComplianceCategory.CONTENT_FORMAT,
                    ComplianceCategory.STANDARD_COMPLIANCE
                ],
                output_formats=["json", "markdown"],
                include_executive_summary=True,
                include_detailed_analysis=True,
                include_recommendations=True,
                include_technical_details=True
            )
            
            # 生成报告
            report = await self.report_generator.generate_compliance_report(report_request)
            
            # 验证报告
            self.assertIsNotNone(report)
            self.assertIsNotNone(report.report_id)
            self.assertEqual(report.template_id, test_result.template_id)
            self.assertEqual(report.template_name, test_result.template_name)
            
            # 验证报告内容
            self.assertIsNotNone(report.executive_summary)
            self.assertIsNotNone(report.detailed_analysis)
            self.assertIsNotNone(report.violation_details)
            self.assertIsNotNone(report.recommendations)
            self.assertIsNotNone(report.json_content)
            self.assertIsNotNone(report.markdown_content)
            
            # 验证JSON内容
            json_data = json.loads(report.json_content)
            self.assertIn("report_metadata", json_data)
            self.assertIn("executive_summary", json_data)
            self.assertIn("compliance_score", json_data)
            
            self.logger.info("合规报告生成器测试完成")
            return True
            
        except Exception as e:
            self.logger.error(f"合规报告生成器测试失败: {e}")
            return False
    
    async def test_full_integration(self):
        """测试完整集成流程"""
        try:
            self.logger.info("开始完整集成测试")
            
            # 步骤1：规则引擎分析
            rule_result = await self.rule_engine.analyze_compliance(self.test_analysis_request)
            self.assertIsNotNone(rule_result)
            
            # 步骤2：AI代理增强分析
            ai_analysis = await self.ai_agent.analyze_compliance_with_ai(
                template=self.test_template,
                initial_violations=rule_result.violations
            )
            self.assertIsNotNone(ai_analysis)
            
            # 步骤3：智能修复建议
            fix_suggestions = await self.fix_suggester.generate_fix_suggestions(
                violations=rule_result.violations,
                template=self.test_template
            )
            self.assertIsNotNone(fix_suggestions)
            
            # 步骤4：生成合规报告
            report_request = ComplianceReportRequest(
                analysis_result=rule_result,
                template=self.test_template,
                check_categories=list(ComplianceCategory),
                output_formats=["json", "markdown"],
                include_executive_summary=True,
                include_detailed_analysis=True,
                include_recommendations=True,
                include_technical_details=True
            )
            
            report = await self.report_generator.generate_compliance_report(report_request)
            self.assertIsNotNone(report)
            
            # 步骤5：批量处理测试
            test_templates = [self.test_template] * 2
            batch_result = await self.batch_checker.check_batch_compliance(
                templates=test_templates,
                check_categories=list(ComplianceCategory),
                max_concurrent=2
            )
            self.assertIsNotNone(batch_result)
            
            self.logger.info("完整集成测试完成")
            return True
            
        except Exception as e:
            self.logger.error(f"完整集成测试失败: {e}")
            return False
    
    async def test_performance(self):
        """性能测试"""
        try:
            self.logger.info("开始性能测试")
            
            import time
            
            # 测试单个文档处理性能
            start_time = time.time()
            result = await self.rule_engine.analyze_compliance(self.test_analysis_request)
            single_doc_time = time.time() - start_time
            
            self.logger.info(f"单个文档处理时间: {single_doc_time:.2f}秒")
            self.assertLess(single_doc_time, 30.0, "单个文档处理时间应小于30秒")
            
            # 测试批量处理性能
            test_templates = [self.test_template] * 5
            start_time = time.time()
            batch_result = await self.batch_checker.check_batch_compliance(
                templates=test_templates,
                check_categories=[ComplianceCategory.DOCUMENT_STRUCTURE],
                max_concurrent=3
            )
            batch_time = time.time() - start_time
            
            self.logger.info(f"批量处理5个文档时间: {batch_time:.2f}秒")
            self.assertLess(batch_time, 60.0, "批量处理5个文档时间应小于60秒")
            
            # 计算吞吐量
            throughput = len(test_templates) / batch_time
            self.logger.info(f"批量处理吞吐量: {throughput:.2f}文档/秒")
            
            # 测试报告生成性能
            test_result = self._create_test_analysis_result()
            report_request = ComplianceReportRequest(
                analysis_result=test_result,
                template=self.test_template,
                output_formats=["json", "markdown"],
                include_executive_summary=True,
                include_detailed_analysis=True,
                include_recommendations=True
            )
            
            start_time = time.time()
            report = await self.report_generator.generate_compliance_report(report_request)
            report_time = time.time() - start_time
            
            self.logger.info(f"报告生成时间: {report_time:.2f}秒")
            self.assertLess(report_time, 10.0, "报告生成时间应小于10秒")
            
            self.logger.info("性能测试完成")
            return True
            
        except Exception as e:
            self.logger.error(f"性能测试失败: {e}")
            return False
    
    async def test_error_handling(self):
        """错误处理测试"""
        try:
            self.logger.info("开始错误处理测试")
            
            # 测试空模板处理
            empty_request = ComplianceAnalysisRequest(
                template=None,
                check_categories=[ComplianceCategory.DOCUMENT_STRUCTURE]
            )
            
            try:
                result = await self.rule_engine.analyze_compliance(empty_request)
                self.fail("应该抛出异常")
            except Exception as e:
                self.logger.info(f"正确捕获异常: {e}")
            
            # 测试无效输出格式
            test_result = self._create_test_analysis_result()
            report_request = ComplianceReportRequest(
                analysis_result=test_result,
                template=self.test_template,
                output_formats=["invalid_format"]
            )
            
            report = await self.report_generator.generate_compliance_report(report_request)
            self.assertIsNotNone(report)  # 应该返回默认格式
            
            # 测试批量处理中的部分失败
            test_templates = [self.test_template, None, self.test_template]
            batch_result = await self.batch_checker.check_batch_compliance(
                templates=test_templates,
                check_categories=[ComplianceCategory.DOCUMENT_STRUCTURE],
                max_concurrent=2
            )
            
            self.assertIsNotNone(batch_result)
            self.assertGreater(batch_result.failed_templates, 0)
            
            self.logger.info("错误处理测试完成")
            return True
            
        except Exception as e:
            self.logger.error(f"错误处理测试失败: {e}")
            return False
    
    async def run_all_tests(self):
        """运行所有测试"""
        test_methods = [
            self.test_rule_engine,
            self.test_knowledge_graph_engine,
            self.test_ai_compliance_agent,
            self.test_batch_compliance_checker,
            self.test_smart_fix_suggester,
            self.test_compliance_report_generator,
            self.test_full_integration,
            self.test_performance,
            self.test_error_handling
        ]
        
        results = []
        for test_method in test_methods:
            try:
                self.logger.info(f"运行测试: {test_method.__name__}")
                result = await test_method()
                results.append((test_method.__name__, result))
                self.logger.info(f"测试 {test_method.__name__}: {'通过' if result else '失败'}")
            except Exception as e:
                self.logger.error(f"测试 {test_method.__name__} 异常: {e}")
                results.append((test_method.__name__, False))
        
        # 统计结果
        passed = sum(1 for _, result in results if result)
        total = len(results)
        
        self.logger.info(f"测试完成: {passed}/{total} 通过")
        
        for test_name, result in results:
            status = "✓" if result else "✗"
            self.logger.info(f"{status} {test_name}")
        
        return passed, total


async def main():
    """主测试函数"""
    # 设置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    logger = logging.getLogger(__name__)
    logger.info("开始Phase 3集成测试")
    
    # 创建测试实例
    test_instance = TestPhase3Integration()
    test_instance.setUp()
    
    try:
        # 运行所有测试
        passed, total = await test_instance.run_all_tests()
        
        # 输出测试结果
        success_rate = (passed / total) * 100 if total > 0 else 0
        logger.info(f"测试完成率: {success_rate:.1f}% ({passed}/{total})")
        
        if passed == total:
            logger.info("✓ 所有测试通过！Phase 3集成测试成功")
            return True
        else:
            logger.warning(f"✗ {total - passed} 个测试失败")
            return False
            
    except Exception as e:
        logger.error(f"测试执行异常: {e}")
        return False


if __name__ == "__main__":
    # 运行测试
    success = asyncio.run(main())
    exit(0 if success else 1)