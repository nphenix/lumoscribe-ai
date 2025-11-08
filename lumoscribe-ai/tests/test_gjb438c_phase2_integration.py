#!/usr/bin/env python3
"""
GJB438C第二阶段集成测试
验证模板字段填充、格式验证、智能填充、批量处理和报告生成功能
"""

import asyncio
import json
import logging
import pytest
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any

# 导入测试组件
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from services.gjb438c_template_field_filler import (
    TemplateFieldFiller, TemplateFillRequest, TemplateFillResponse,
    FieldFillRequest, FieldFillResponse
)
from services.gjb438c_format_validator import (
    GJB438CFormatValidator, FormatValidationRequest, FormatValidationResponse
)
from services.gjb438c_intelligent_filler import (
    GJB438CIntelligentFiller, IntelligentFillRequest, IntelligentFillResponse,
    FillContext
)
from services.gjb438c_batch_field_filler import (
    GJB438CBatchFieldFiller, BatchFillRequest, BatchFillResponse
)
from services.gjb438c_fill_report_generator import (
    GJB438CFillReportGenerator, ReportGenerationRequest, ReportGenerationResponse
)

# 数据模型
from core.models.gjb438c_models import (
    GJB438CTemplate, TemplateField, DocumentElement, FieldType,
    ConstraintType, ValidationRule, FieldConstraint, FieldValidation,
    TemplateMetadata, ProcessingStatus
)

# 模板解析器
from services.gjb438c_template_parser import GJB438CTemplateParser, TemplateParseRequest

# 错误处理
from services.gjb438c_error_handler import get_error_handler


class TestGJB438CPhase2Integration:
    """GJB438C第二阶段集成测试类"""
    
    def __init__(self):
        """初始化测试类"""
        self.logger = logging.getLogger(__name__)
        
        # 测试数据目录
        self.test_data_dir = Path(__file__).parent / "test_data" / "phase2"
        self.test_output_dir = Path(__file__).parent / "test_output" / "phase2"
        
        # 确保目录存在
        self.test_data_dir.mkdir(parents=True, exist_ok=True)
        self.test_output_dir.mkdir(parents=True, exist_ok=True)
        
        # 初始化组件
        self._init_components()
        
        # 创建测试数据
        self._create_test_data()
    
    def _init_components(self):
        """初始化测试组件"""
        try:
            self.field_filler = TemplateFieldFiller()
            self.format_validator = GJB438CFormatValidator()
            self.intelligent_filler = GJB438CIntelligentFiller()
            self.batch_filler = GJB438CBatchFieldFiller()
            self.report_generator = GJB438CFillReportGenerator()
            
            self.logger.info("所有组件初始化成功")
            
        except Exception as e:
            self.logger.error(f"组件初始化失败: {e}")
            raise
    
    def _create_test_data(self):
        """创建测试数据"""
        # 创建测试模板
        self.test_template = self._create_test_template()
        
        # 创建测试模板列表
        self.test_templates = [self._create_test_template(i) for i in range(3)]
    
    def _create_test_template(self, index: int = 0) -> GJB438CTemplate:
        """创建测试模板"""
        # 创建元数据
        metadata = TemplateMetadata(
            template_id=f"test_template_{index}",
            template_name=f"测试模板_{index}",
            template_version="1.0.0",
            template_type="test",
            gjb438c_standard="GJB438C-2022",
            document_category="测试文档",
            file_format="docx",
            processing_status=ProcessingStatus.PENDING
        )
        
        # 创建字段
        fields = [
            TemplateField(
                field_id=f"field_{index}_1",
                field_name="文档标题",
                field_type=FieldType.STRING,
                display_name="文档标题",
                description="文档的标题",
                constraints=[
                    FieldConstraint(
                        constraint_type=ConstraintType.REQUIRED,
                        description="必填字段"
                    )
                ],
                validations=[
                    FieldValidation(
                        rule_type=ValidationRule.MIN_LENGTH,
                        rule_value=5,
                        rule_description="最小长度5个字符"
                    ),
                    FieldValidation(
                        rule_type=ValidationRule.MAX_LENGTH,
                        rule_value=100,
                        rule_description="最大长度100个字符"
                    )
                ]
            ),
            TemplateField(
                field_id=f"field_{index}_2",
                field_name="版本号",
                field_type=FieldType.STRING,
                display_name="版本号",
                description="文档版本号",
                default_value="V1.0.0",
                constraints=[
                    FieldConstraint(
                        constraint_type=ConstraintType.REQUIRED,
                        description="必填字段"
                    )
                ],
                validations=[
                    FieldValidation(
                        rule_type=ValidationRule.REGEX,
                        rule_pattern=r"^V\d+\.\d+(\.\d+)?$",
                        rule_description="版本号格式：V主版本.次版本.修订版本"
                    )
                ]
            ),
            TemplateField(
                field_id=f"field_{index}_3",
                field_name="编制日期",
                field_type=FieldType.DATE,
                display_name="编制日期",
                description="文档编制日期",
                constraints=[
                    FieldConstraint(
                        constraint_type=ConstraintType.REQUIRED,
                        description="必填字段"
                    )
                ]
            ),
            TemplateField(
                field_id=f"field_{index}_4",
                field_name="文档编号",
                field_type=FieldType.STRING,
                display_name="文档编号",
                description="文档唯一编号",
                constraints=[
                    FieldConstraint(
                        constraint_type=ConstraintType.REQUIRED,
                        description="必填字段"
                    )
                ],
                validations=[
                    FieldValidation(
                        rule_type=ValidationRule.REGEX,
                        rule_pattern=r"^[A-Z]{2,4}-\d{4}-\d{3}$",
                        rule_description="文档编号格式：缩写-年份-序号"
                    )
                ]
            )
        ]
        
        # 创建文档元素
        elements = [
            DocumentElement(
                element_id=f"element_{index}_1",
                element_type="heading",
                content="测试文档标题",
                order=0
            ),
            DocumentElement(
                element_id=f"element_{index}_2",
                element_type="paragraph",
                content="这是一个测试文档，用于验证GJB438C模板字段填充功能。",
                order=1
            )
        ]
        
        # 创建模板
        template = GJB438CTemplate(
            metadata=metadata,
            elements=elements,
            fields=fields,
            raw_content="测试文档内容\n包含标题、版本号、编制日期和文档编号等字段。"
        )
        
        return template
    
    async def test_template_field_filler(self) -> bool:
        """测试模板字段填充器"""
        try:
            self.logger.info("开始测试模板字段填充器")
            
            # 创建填充请求
            fill_request = TemplateFillRequest(
                template_id=self.test_template.metadata.template_id,
                template=self.test_template,
                fill_all_fields=True,
                require_confirmation_for_required=False,
                max_concurrent_fields=3,
                timeout_per_field=30
            )
            
            # 执行填充
            fill_response = await self.field_filler.fill_template(fill_request)
            
            # 验证结果
            assert fill_response.success, "模板填充应该成功"
            assert fill_response.filled_count > 0, "应该有字段被填充"
            assert len(fill_response.filled_fields) > 0, "应该有填充结果"
            
            # 验证填充的字段
            for field_result in fill_response.filled_fields:
                assert field_result.filled_value is not None, "填充值不应为空"
                assert field_result.validation_passed, "填充值应该通过验证"
                assert field_result.confidence_score > 0.0, "置信度应该大于0"
            
            self.logger.info(f"模板字段填充器测试通过，填充了 {fill_response.filled_count} 个字段")
            
            # 保存测试结果
            await self._save_test_result("field_filler", fill_response.model_dump())
            
            return True
            
        except Exception as e:
            self.logger.error(f"模板字段填充器测试失败: {e}")
            return False
    
    async def test_format_validator(self) -> bool:
        """测试格式验证器"""
        try:
            self.logger.info("开始测试格式验证器")
            
            # 创建验证请求
            validation_request = FormatValidationRequest(
                template_id=self.test_template.metadata.template_id,
                template=self.test_template,
                validation_levels=["field", "document", "format", "compliance"],
                strict_mode=False,
                include_suggestions=True,
                check_compliance=True,
                max_concurrent_validations=5,
                timeout_per_validation=30
            )
            
            # 执行验证
            validation_response = await self.format_validator.validate_format(validation_request)
            
            # 验证结果
            assert validation_response.success, "格式验证应该成功"
            assert validation_response.total_validations > 0, "应该有验证结果"
            assert len(validation_response.validation_results) > 0, "应该有验证详情"
            
            # 验证各级验证结果
            assert len(validation_response.field_level_results) > 0, "应该有字段级验证结果"
            assert len(validation_response.document_level_results) > 0, "应该有文档级验证结果"
            
            # 验证评分
            assert validation_response.overall_score >= 0.0, "整体评分应该大于等于0"
            assert validation_response.compliance_score >= 0.0, "合规性评分应该大于等于0"
            
            self.logger.info(f"格式验证器测试通过，总验证数: {validation_response.total_validations}")
            
            # 保存测试结果
            await self._save_test_result("format_validator", validation_response.model_dump())
            
            return True
            
        except Exception as e:
            self.logger.error(f"格式验证器测试失败: {e}")
            return False
    
    async def test_intelligent_filler(self) -> bool:
        """测试智能填充器"""
        try:
            self.logger.info("开始测试智能填充器")
            
            # 创建填充上下文
            context = FillContext(
                template_id=self.test_template.metadata.template_id,
                field_id=self.test_template.fields[0].field_id,
                field_name=self.test_template.fields[0].field_name,
                field_type=self.test_template.fields[0].field_type,
                document_context=self.test_template.raw_content,
                constraints=self.test_template.fields[0].constraints,
                validations=self.test_template.fields[0].validations
            )
            
            # 创建智能填充请求
            intelligent_request = IntelligentFillRequest(
                context=context,
                preferred_methods=["contextual_inference", "pattern_matching", "knowledge_based"],
                max_suggestions=3,
                min_confidence=0.6,
                primary_model="glm_4",
                enable_collaboration=True,
                timeout=60
            )
            
            # 执行智能填充
            intelligent_response = await self.intelligent_filler.intelligent_fill(intelligent_request)
            
            # 验证结果
            assert intelligent_response.success, "智能填充应该成功"
            assert len(intelligent_response.suggestions) > 0, "应该有填充建议"
            assert intelligent_response.primary_suggestion is not None, "应该有主要建议"
            
            # 验证建议质量
            primary_suggestion = intelligent_response.primary_suggestion
            assert primary_suggestion.confidence_score >= 0.6, "主要建议置信度应该大于等于0.6"
            assert primary_suggestion.validation_passed, "主要建议应该通过验证"
            
            self.logger.info(f"智能填充器测试通过，生成了 {len(intelligent_response.suggestions)} 个建议")
            
            # 保存测试结果
            await self._save_test_result("intelligent_filler", intelligent_response.model_dump())
            
            return True
            
        except Exception as e:
            self.logger.error(f"智能填充器测试失败: {e}")
            return False
    
    async def test_batch_field_filler(self) -> bool:
        """测试批量字段填充器"""
        try:
            self.logger.info("开始测试批量字段填充器")
            
            # 创建批量填充请求
            batch_request = BatchFillRequest(
                templates=self.test_templates,
                processing_mode="concurrent",
                max_workers=3,
                batch_size=2,
                retry_strategy="exponential",
                max_retries=2,
                memory_limit_mb=1024.0,
                enable_memory_monitoring=True,
                fill_all_fields=True,
                enable_intelligent_fill=True,
                enable_progress_tracking=True,
                save_intermediate_results=True,
                output_directory=str(self.test_output_dir)
            )
            
            # 执行批量填充
            batch_response = await self.batch_filler.batch_fill(batch_request)
            
            # 验证结果
            assert batch_response.success, "批量填充应该成功"
            assert batch_response.processed_count > 0, "应该有模板被处理"
            assert batch_response.successful_count > 0, "应该有成功的模板"
            
            # 验证性能指标
            assert batch_response.processing_time > 0.0, "处理时间应该大于0"
            assert batch_response.processing_rate > 0.0, "处理速率应该大于0"
            
            self.logger.info(f"批量字段填充器测试通过，处理了 {batch_response.processed_count} 个模板")
            
            # 保存测试结果
            await self._save_test_result("batch_field_filler", batch_response.model_dump())
            
            return True
            
        except Exception as e:
            self.logger.error(f"批量字段填充器测试失败: {e}")
            return False
    
    async def test_report_generator(self) -> bool:
        """测试报告生成器"""
        try:
            self.logger.info("开始测试报告生成器")
            
            # 先执行填充和验证以获取数据
            fill_request = TemplateFillRequest(
                template_id=self.test_template.metadata.template_id,
                template=self.test_template,
                fill_all_fields=True
            )
            fill_response = await self.field_filler.fill_template(fill_request)
            
            validation_request = FormatValidationRequest(
                template_id=self.test_template.metadata.template_id,
                template=self.test_template,
                validation_levels=["field", "document", "format"]
            )
            validation_response = await self.format_validator.validate_format(validation_request)
            
            # 创建报告生成请求
            report_request = ReportGenerationRequest(
                report_type="comprehensive",
                output_formats=["json", "markdown"],
                template_data=self.test_template,
                fill_response=fill_response,
                validation_response=validation_response,
                include_details=True,
                include_suggestions=True,
                output_directory=str(self.test_output_dir),
                file_prefix="test_report"
            )
            
            # 执行报告生成
            report_response = await self.report_generator.generate_report(report_request)
            
            # 验证结果
            assert report_response.success, "报告生成应该成功"
            assert len(report_response.generated_files) > 0, "应该有生成的文件"
            assert report_response.quality_metrics is not None, "应该有质量指标"
            
            # 验证生成的文件
            for file_path in report_response.generated_files:
                assert Path(file_path).exists(), f"生成的文件应该存在: {file_path}"
            
            self.logger.info(f"报告生成器测试通过，生成了 {len(report_response.generated_files)} 个文件")
            
            # 保存测试结果
            await self._save_test_result("report_generator", report_response.model_dump())
            
            return True
            
        except Exception as e:
            self.logger.error(f"报告生成器测试失败: {e}")
            return False
    
    async def test_integration_workflow(self) -> bool:
        """测试集成工作流"""
        try:
            self.logger.info("开始测试集成工作流")
            
            # 1. 模板解析（假设已有）
            template = self.test_template
            
            # 2. 格式验证
            validation_request = FormatValidationRequest(
                template_id=template.metadata.template_id,
                template=template,
                validation_levels=["field", "document", "format", "compliance"]
            )
            validation_response = await self.format_validator.validate_format(validation_request)
            
            # 3. 智能填充
            fill_request = TemplateFillRequest(
                template_id=template.metadata.template_id,
                template=template,
                fill_all_fields=True,
                enable_intelligent_fill=True
            )
            fill_response = await self.field_filler.fill_template(fill_request)
            
            # 4. 批量处理（模拟）
            batch_request = BatchFillRequest(
                templates=[template],
                processing_mode="concurrent",
                fill_all_fields=True
            )
            batch_response = await self.batch_filler.batch_fill(batch_request)
            
            # 5. 报告生成
            report_request = ReportGenerationRequest(
                report_type="comprehensive",
                output_formats=["json", "markdown"],
                template_data=template,
                fill_response=fill_response,
                validation_response=validation_response,
                output_directory=str(self.test_output_dir),
                file_prefix="integration_test"
            )
            report_response = await self.report_generator.generate_report(report_request)
            
            # 验证整个工作流
            assert validation_response.success, "验证步骤应该成功"
            assert fill_response.success, "填充步骤应该成功"
            assert batch_response.success, "批量处理步骤应该成功"
            assert report_response.success, "报告生成步骤应该成功"
            
            # 验证数据一致性
            assert fill_response.filled_count == batch_response.successful_count, "填充数量应该一致"
            
            workflow_result = {
                "validation": validation_response.model_dump(),
                "filling": fill_response.model_dump(),
                "batch": batch_response.model_dump(),
                "report": report_response.model_dump()
            }
            
            self.logger.info("集成工作流测试通过")
            
            # 保存测试结果
            await self._save_test_result("integration_workflow", workflow_result)
            
            return True
            
        except Exception as e:
            self.logger.error(f"集成工作流测试失败: {e}")
            return False
    
    async def _save_test_result(self, test_name: str, result: Dict[str, Any]):
        """保存测试结果"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{test_name}_result_{timestamp}.json"
            file_path = self.test_output_dir / filename
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False, default=str)
            
            self.logger.info(f"测试结果已保存: {file_path}")
            
        except Exception as e:
            self.logger.error(f"保存测试结果失败: {e}")
    
    async def run_all_tests(self) -> Dict[str, bool]:
        """运行所有测试"""
        self.logger.info("开始运行GJB438C第二阶段集成测试")
        
        test_results = {}
        
        # 运行各项测试
        tests = [
            ("template_field_filler", self.test_template_field_filler),
            ("format_validator", self.test_format_validator),
            ("intelligent_filler", self.test_intelligent_filler),
            ("batch_field_filler", self.test_batch_field_filler),
            ("report_generator", self.test_report_generator),
            ("integration_workflow", self.test_integration_workflow)
        ]
        
        for test_name, test_func in tests:
            try:
                self.logger.info(f"运行测试: {test_name}")
                result = await test_func()
                test_results[test_name] = result
                
                if result:
                    self.logger.info(f"测试 {test_name} 通过")
                else:
                    self.logger.error(f"测试 {test_name} 失败")
                    
            except Exception as e:
                self.logger.error(f"测试 {test_name} 异常: {e}")
                test_results[test_name] = False
        
        # 生成测试摘要
        passed_tests = sum(1 for result in test_results.values() if result)
        total_tests = len(test_results)
        
        summary = {
            "total_tests": total_tests,
            "passed_tests": passed_tests,
            "failed_tests": total_tests - passed_tests,
            "success_rate": (passed_tests / total_tests * 100) if total_tests > 0 else 0.0,
            "test_results": test_results,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # 保存测试摘要
        await self._save_test_result("test_summary", summary)
        
        self.logger.info(f"所有测试完成，通过率: {summary['success_rate']:.1f}%")
        
        return test_results


# 主测试函数
async def main():
    """主测试函数"""
    # 设置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # 创建测试实例
    tester = TestGJB438CPhase2Integration()
    
    # 运行所有测试
    test_results = await tester.run_all_tests()
    
    # 输出结果
    print("\n" + "="*50)
    print("GJB438C第二阶段集成测试结果")
    print("="*50)
    
    for test_name, result in test_results.items():
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{test_name}: {status}")
    
    passed_tests = sum(1 for result in test_results.values() if result)
    total_tests = len(test_results)
    success_rate = (passed_tests / total_tests * 100) if total_tests > 0 else 0.0
    
    print(f"\n总计: {passed_tests}/{total_tests} 测试通过 ({success_rate:.1f}%)")
    
    if success_rate == 100.0:
        print("🎉 所有测试都通过了！")
        return True
    else:
        print("⚠️  有测试失败，请检查日志")
        return False


if __name__ == "__main__":
    # 运行测试
    success = asyncio.run(main())
    exit(0 if success else 1)