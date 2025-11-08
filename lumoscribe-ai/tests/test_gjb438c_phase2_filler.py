#!/usr/bin/env python3
"""
GJB438C Phase 2 填充组件测试
测试模板字段填充引擎、格式验证器、智能填充算法、批量填充处理器和报告生成器
"""

import asyncio
import json
import logging
import sys
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 核心模型
from core.models.gjb438c_models import (
    GJB438CTemplate, TemplateField, DocumentElement, FieldType,
    ConstraintType, ValidationRule, FieldConstraint, FieldValidation,
    ProcessingStatus, TemplateMetadata, DocumentElementType
)

# Phase 2 组件
try:
    from services.gjb438c_template_field_filler import (
        TemplateFieldFiller, TemplateFillRequest, FieldFillRequest,
        FillStrategy, FillStatus
    )
    from services.gjb438c_format_validator import (
        GJB438CFormatValidator, FormatValidationRequest, ValidationLevel
    )
    from services.gjb438c_intelligent_filler import (
        GJB438CIntelligentFiller, IntelligentFillRequest, FillContext, FillMethod
    )
    from services.gjb438c_batch_field_filler import (
        GJB438CBatchFieldFiller, BatchFillRequest, ProcessingMode
    )
    from services.gjb438c_fill_report_generator import (
        GJB438CFillReportGenerator, ReportGenerationRequest, ReportType, ReportFormat
    )
    PHASE2_COMPONENTS_AVAILABLE = True
except ImportError as e:
    PHASE2_COMPONENTS_AVAILABLE = False
    print(f"警告: Phase 2 组件导入失败: {e}")

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_sample_template() -> GJB438CTemplate:
    """创建示例模板"""
    # 创建模板字段
    fields = [
        TemplateField(
            field_id="field_001",
            field_name="文档标题",
            field_type=FieldType.STRING,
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
                    rule_value="5",
                    rule_description="标题至少5个字符"
                )
            ]
        ),
        TemplateField(
            field_id="field_002",
            field_name="版本号",
            field_type=FieldType.STRING,
            description="文档版本号",
            validations=[
                FieldValidation(
                    rule_type=ValidationRule.REGEX,
                    rule_pattern=r"^V\d+\.\d+(\.\d+)?$",
                    rule_description="版本号格式：V1.0.0"
                )
            ]
        ),
        TemplateField(
            field_id="field_003",
            field_name="编制日期",
            field_type=FieldType.DATE,
            description="文档编制日期",
            constraints=[
                FieldConstraint(
                    constraint_type=ConstraintType.REQUIRED,
                    description="必填字段"
                )
            ]
        ),
        TemplateField(
            field_id="field_004",
            field_name="编制单位",
            field_type=FieldType.SELECT,
            description="编制单位",
            constraints=[
                FieldConstraint(
                    constraint_type=ConstraintType.REQUIRED,
                    description="必填字段"
                )
            ]
        )
    ]
    
    # 创建文档元素
    elements = [
        DocumentElement(
            element_id="elem_001",
            element_type=DocumentElementType.HEADING,
            content="技术规范文档",
            level=1,
            field_ids=["field_001"]
        ),
        DocumentElement(
            element_id="elem_002",
            element_type=DocumentElementType.PARAGRAPH,
            content="本文档描述了技术规范的详细要求。",
            field_ids=[]
        )
    ]
    
    # 创建模板元数据
    metadata = TemplateMetadata(
        template_id="template_001",
        template_name="技术规范模板",
        template_version="V1.0.0",
        gjb438c_standard="GJB438C-2023",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    
    # 创建模板
    template = GJB438CTemplate(
        template_id="template_001",
        metadata=metadata,
        fields=fields,
        elements=elements,
        raw_content="# 技术规范文档\n\n本文档描述了技术规范的详细要求。",
        tables=[]
    )
    
    return template


async def test_template_field_filler():
    """测试模板字段填充引擎"""
    print("\n" + "="*60)
    print("测试模板字段填充引擎")
    print("="*60)
    
    try:
        # 检查组件是否可用
        if not PHASE2_COMPONENTS_AVAILABLE:
            print("✗ Phase 2 组件不可用，跳过测试")
            return False
        
        # 初始化填充引擎
        filler = TemplateFieldFiller()
        print("✓ 模板字段填充引擎初始化成功")
        
        # 创建示例模板
        template = create_sample_template()
        
        # 创建填充请求
        fill_request = TemplateFillRequest(
            template_id=template.template_id,
            template=template,
            fill_all_fields=True,
            default_strategy=FillStrategy.HYBRID,
            max_concurrent_fields=3,
            timeout_per_field=30
        )
        
        # 执行填充
        print("开始执行字段填充...")
        fill_response = await filler.fill_template(fill_request)
        
        # 输出结果
        print(f"填充状态: {'成功' if fill_response.success else '失败'}")
        print(f"总字段数: {fill_response.total_fields}")
        print(f"填充成功: {fill_response.filled_count}")
        print(f"填充失败: {fill_response.failed_count}")
        print(f"平均置信度: {fill_response.average_confidence:.2f}")
        print(f"处理时间: {fill_response.processing_time:.2f}秒")
        
        # 显示填充结果
        if fill_response.filled_fields:
            print("\n填充结果:")
            for field_result in fill_response.filled_fields:
                print(f"  - {field_result.field_name}: {field_result.filled_value} "
                      f"(置信度: {field_result.confidence_score:.2f})")
        
        if fill_response.failed_fields:
            print("\n失败字段:")
            for field_result in fill_response.failed_fields:
                print(f"  - {field_result.field_name}: {field_result.error_message}")
        
        # 健康检查
        health = await filler.health_check()
        print(f"\n健康检查: {health.get('status', 'unknown')}")
        
        return True
        
    except Exception as e:
        print(f"✗ 模板字段填充引擎测试失败: {e}")
        return False


async def test_format_validator():
    """测试格式验证器"""
    print("\n" + "="*60)
    print("测试格式验证器")
    print("="*60)
    
    try:
        # 检查组件是否可用
        if not PHASE2_COMPONENTS_AVAILABLE:
            print("✗ Phase 2 组件不可用，跳过测试")
            return False
        
        # 初始化验证器
        validator = GJB438CFormatValidator()
        print("✓ 格式验证器初始化成功")
        
        # 创建示例模板
        template = create_sample_template()
        
        # 设置一些字段值进行验证
        template.fields[0].default_value = "技术规范文档标题"
        template.fields[1].default_value = "V1.0.0"
        template.fields[2].default_value = "2023年12月1日"
        template.fields[3].default_value = "研发部"
        
        # 创建验证请求
        validation_request = FormatValidationRequest(
            template_id=template.template_id,
            template=template,
            validation_levels=[ValidationLevel.FIELD, ValidationLevel.DOCUMENT, ValidationLevel.FORMAT],
            strict_mode=False,
            include_suggestions=True,
            check_compliance=True
        )
        
        # 执行验证
        print("开始执行格式验证...")
        validation_response = await validator.validate_format(validation_request)
        
        # 输出结果
        print(f"验证状态: {'成功' if validation_response.success else '失败'}")
        print(f"总验证数: {validation_response.total_validations}")
        print(f"通过验证: {validation_response.passed_validations}")
        print(f"失败验证: {validation_response.failed_validations}")
        print(f"整体评分: {validation_response.overall_score:.1f}")
        print(f"合规性评分: {validation_response.compliance_score:.1f}")
        print(f"处理时间: {validation_response.processing_time:.2f}秒")
        
        # 按严重程度统计
        print(f"\n验证统计:")
        print(f"  - 信息: {validation_response.info_count}")
        print(f"  - 警告: {validation_response.warning_count}")
        print(f"  - 错误: {validation_response.error_count}")
        print(f"  - 严重: {validation_response.critical_count}")
        
        # 显示验证结果
        if validation_response.validation_results:
            print("\n验证结果:")
            for result in validation_response.validation_results[:5]:  # 只显示前5个
                print(f"  - {result.validation_type}: {result.message} "
                      f"({'通过' if result.passed else '失败'})")
        
        # 健康检查
        health = await validator.health_check()
        print(f"\n健康检查: {health.get('status', 'unknown')}")
        
        return True
        
    except Exception as e:
        print(f"✗ 格式验证器测试失败: {e}")
        return False


async def test_intelligent_filler():
    """测试智能填充算法"""
    print("\n" + "="*60)
    print("测试智能填充算法")
    print("="*60)
    
    try:
        # 检查组件是否可用
        if not PHASE2_COMPONENTS_AVAILABLE:
            print("✗ Phase 2 组件不可用，跳过测试")
            return False
        
        # 初始化智能填充器
        filler = GJB438CIntelligentFiller()
        print("✓ 智能填充算法初始化成功")
        
        # 创建示例模板
        template = create_sample_template()
        field = template.fields[0]  # 文档标题字段
        
        # 创建填充上下文
        context = FillContext(
            template_id=template.template_id,
            field_id=field.field_id,
            field_name=field.field_name,
            field_type=field.field_type,
            document_context=template.raw_content,
            field_context="文档标题字段",
            constraints=field.constraints,
            validations=field.validations
        )
        
        # 创建智能填充请求
        intelligent_request = IntelligentFillRequest(
            context=context,
            preferred_methods=[FillMethod.HYBRID_APPROACH],
            max_suggestions=3,
            min_confidence=0.6,
            enable_collaboration=True
        )
        
        # 执行智能填充
        print("开始执行智能填充...")
        intelligent_response = await filler.intelligent_fill(intelligent_request)
        
        # 输出结果
        print(f"填充状态: {'成功' if intelligent_response.success else '失败'}")
        print(f"总建议数: {intelligent_response.total_suggestions}")
        print(f"有效建议数: {intelligent_response.valid_suggestions}")
        print(f"平均置信度: {intelligent_response.average_confidence:.2f}")
        print(f"处理时间: {intelligent_response.processing_time:.2f}秒")
        
        # 显示建议
        if intelligent_response.suggestions:
            print("\n填充建议:")
            for i, suggestion in enumerate(intelligent_response.suggestions, 1):
                print(f"  {i}. {suggestion.value} "
                      f"(方法: {suggestion.method.value}, "
                      f"置信度: {suggestion.confidence_score:.2f})")
                if suggestion.reasoning:
                    print(f"     推理: {suggestion.reasoning}")
        
        if intelligent_response.primary_suggestion:
            print(f"\n主要建议: {intelligent_response.primary_suggestion.value}")
        
        # 健康检查
        health = await filler.health_check()
        print(f"\n健康检查: {health.get('status', 'unknown')}")
        
        return True
        
    except Exception as e:
        print(f"✗ 智能填充算法测试失败: {e}")
        return False


async def test_batch_field_filler():
    """测试批量填充处理器"""
    print("\n" + "="*60)
    print("测试批量填充处理器")
    print("="*60)
    
    try:
        # 检查组件是否可用
        if not PHASE2_COMPONENTS_AVAILABLE:
            print("✗ Phase 2 组件不可用，跳过测试")
            return False
        
        # 初始化批量填充器
        batch_filler = GJB438CBatchFieldFiller()
        print("✓ 批量填充处理器初始化成功")
        
        # 创建多个示例模板
        templates = []
        for i in range(3):
            template = create_sample_template()
            template.template_id = f"template_{i+1:03d}"
            template.metadata.template_id = template.template_id
            template.metadata.template_name = f"技术规范模板 {i+1}"
            templates.append(template)
        
        # 创建批量填充请求
        batch_request = BatchFillRequest(
            templates=templates,
            processing_mode=ProcessingMode.CONCURRENT,
            max_workers=2,
            batch_size=2,
            fill_all_fields=True,
            enable_intelligent_fill=True,
            enable_progress_tracking=True,
            enable_performance_monitoring=True
        )
        
        # 执行批量填充
        print("开始执行批量填充...")
        batch_response = await batch_filler.batch_fill(batch_request)
        
        # 输出结果
        print(f"批量填充状态: {'成功' if batch_response.success else '失败'}")
        print(f"总模板数: {batch_response.total_templates}")
        print(f"处理成功: {batch_response.successful_count}")
        print(f"处理失败: {batch_response.failed_count}")
        print(f"处理速率: {batch_response.processing_rate:.2f} 模板/秒")
        print(f"平均处理时间: {batch_response.average_processing_time:.2f}秒")
        print(f"总处理时间: {batch_response.processing_time:.2f}秒")
        print(f"峰值内存: {batch_response.peak_memory_usage:.2f}MB")
        print(f"平均内存: {batch_response.average_memory_usage:.2f}MB")
        
        # 显示处理结果
        if batch_response.processed_templates:
            print("\n处理结果:")
            for i, template_result in enumerate(batch_response.processed_templates, 1):
                print(f"  {i}. 模板 {template_result.template_id}: "
                      f"{'成功' if template_result.success else '失败'}")
                print(f"     填充字段: {template_result.filled_count}/{template_result.total_fields}")
        
        # 健康检查
        health = await batch_filler.health_check()
        print(f"\n健康检查: {health.get('status', 'unknown')}")
        
        return True
        
    except Exception as e:
        print(f"✗ 批量填充处理器测试失败: {e}")
        return False


async def test_fill_report_generator():
    """测试填充报告生成器"""
    print("\n" + "="*60)
    print("测试填充报告生成器")
    print("="*60)
    
    try:
        # 检查组件是否可用
        if not PHASE2_COMPONENTS_AVAILABLE:
            print("✗ Phase 2 组件不可用，跳过测试")
            return False
        
        # 初始化报告生成器
        generator = GJB438CFillReportGenerator()
        print("✓ 填充报告生成器初始化成功")
        
        # 创建示例模板和填充结果
        template = create_sample_template()
        
        # 模拟填充响应
        from services.gjb438c_template_field_filler import TemplateFillResponse, FieldFillResponse
        fill_response = TemplateFillResponse(
            success=True,
            template_id=template.template_id,
            filled_fields=[
                FieldFillResponse(
                    success=True,
                    field_id="field_001",
                    filled_value="技术规范文档标题",
                    fill_strategy=FillStrategy.AI_GENERATED,
                    confidence_score=0.9,
                    fill_status=FillStatus.COMPLETED,
                    processing_time=1.5,
                    validation_passed=True
                )
            ],
            failed_fields=[],
            skipped_fields=[],
            total_fields=len(template.fields),
            filled_count=1,
            failed_count=0,
            skipped_count=0,
            processing_time=2.0,
            average_confidence=0.9
        )
        
        # 创建输出目录
        output_dir = project_root / "test_output"
        output_dir.mkdir(exist_ok=True)
        
        # 创建报告生成请求
        report_request = ReportGenerationRequest(
            report_type=ReportType.SINGLE_TEMPLATE,
            output_formats=[ReportFormat.JSON, ReportFormat.MARKDOWN],
            template_data=template,
            fill_response=fill_response,
            output_directory=str(output_dir),
            include_details=True,
            include_suggestions=True
        )
        
        # 执行报告生成
        print("开始生成报告...")
        report_response = await generator.generate_report(report_request)
        
        # 输出结果
        print(f"报告生成状态: {'成功' if report_response.success else '失败'}")
        print(f"生成文件数: {len(report_response.generated_files)}")
        print(f"处理时间: {report_response.processing_time:.2f}秒")
        
        # 显示生成的文件
        if report_response.generated_files:
            print("\n生成的文件:")
            for file_path in report_response.generated_files:
                file_size = report_response.file_sizes.get(file_path, 0)
                print(f"  - {file_path} ({file_size} bytes)")
        
        # 显示质量指标
        if report_response.quality_metrics:
            metrics = report_response.quality_metrics
            print(f"\n质量指标:")
            print(f"  - 完整性评分: {metrics.completeness_score:.1f}")
            print(f"  - 准确性评分: {metrics.accuracy_score:.1f}")
            print(f"  - 一致性评分: {metrics.consistency_score:.1f}")
            print(f"  - 合规性评分: {metrics.compliance_score:.1f}")
            print(f"  - 总体评分: {metrics.overall_score:.1f}")
            print(f"  - 质量等级: {metrics.quality_level.value}")
        
        # 健康检查
        health = await generator.health_check()
        print(f"\n健康检查: {health.get('status', 'unknown')}")
        
        return True
        
    except Exception as e:
        print(f"✗ 填充报告生成器测试失败: {e}")
        return False


async def main():
    """主测试函数"""
    print("GJB438C Phase 2 填充组件测试")
    print("="*60)
    
    test_results = {}
    
    # 运行所有测试
    tests = [
        ("模板字段填充引擎", test_template_field_filler),
        ("格式验证器", test_format_validator),
        ("智能填充算法", test_intelligent_filler),
        ("批量填充处理器", test_batch_field_filler),
        ("填充报告生成器", test_fill_report_generator)
    ]
    
    for test_name, test_func in tests:
        try:
            print(f"\n开始测试: {test_name}")
            result = await test_func()
            test_results[test_name] = result
            print(f"{'✓' if result else '✗'} {test_name} 测试{'通过' if result else '失败'}")
        except Exception as e:
            test_results[test_name] = False
            print(f"✗ {test_name} 测试异常: {e}")
    
    # 输出测试总结
    print("\n" + "="*60)
    print("测试总结")
    print("="*60)
    
    passed_count = sum(1 for result in test_results.values() if result)
    total_count = len(test_results)
    
    for test_name, result in test_results.items():
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{test_name}: {status}")
    
    print(f"\n总计: {passed_count}/{total_count} 测试通过")
    
    if passed_count == total_count:
        print("🎉 所有测试通过！Phase 2 组件功能正常。")
        return True
    else:
        print("⚠️  部分测试失败，请检查相关组件。")
        return False


if __name__ == "__main__":
    # 运行测试
    success = asyncio.run(main())
    sys.exit(0 if success else 1)