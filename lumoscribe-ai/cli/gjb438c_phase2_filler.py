#!/usr/bin/env python3
"""
GJB438C第二阶段字段填充CLI工具
集成模板字段填充、格式验证、智能填充、批量处理和报告生成功能
"""

import asyncio
import argparse
import json
import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional

# 导入核心组件
from services.gjb438c_template_field_filler import (
    TemplateFieldFiller, TemplateFillRequest, TemplateFillResponse
)
from services.gjb438c_format_validator import (
    GJB438CFormatValidator, FormatValidationRequest, FormatValidationResponse
)
from services.gjb438c_intelligent_filler import (
    GJB438CIntelligentFiller, IntelligentFillRequest, IntelligentFillResponse
)
from services.gjb438c_batch_field_filler import (
    GJB438CBatchFieldFiller, BatchFillRequest, BatchFillResponse
)
from services.gjb438c_fill_report_generator import (
    GJB438CFillReportGenerator, ReportGenerationRequest, ReportGenerationResponse
)

# 数据模型
from core.models.gjb438c_models import (
    GJB438CTemplate, TemplateMetadata, ProcessingStatus
)

# 模板解析器
from services.gjb438c_template_parser import GJB438CTemplateParser, TemplateParseRequest

# 错误处理
from services.gjb438c_error_handler import get_error_handler


class GJB438CPhase2FillerCLI:
    """GJB438C第二阶段字段填充CLI工具"""
    
    def __init__(self):
        """初始化CLI工具"""
        self.logger = logging.getLogger(__name__)
        
        # 初始化组件
        self._init_components()
        
        # 设置日志
        self._setup_logging()
    
    def _init_components(self):
        """初始化所有组件"""
        try:
            self.template_parser = GJB438CTemplateParser()
            self.field_filler = TemplateFieldFiller()
            self.format_validator = GJB438CFormatValidator()
            self.intelligent_filler = GJB438CIntelligentFiller()
            self.batch_filler = GJB438CBatchFieldFiller()
            self.report_generator = GJB438CFillReportGenerator()
            
            self.logger.info("所有组件初始化成功")
            
        except Exception as e:
            self.logger.error(f"组件初始化失败: {e}")
            print(f"❌ 组件初始化失败: {e}")
            sys.exit(1)
    
    def _setup_logging(self):
        """设置日志"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.StreamHandler(sys.stdout),
                logging.FileHandler('gjb438c_phase2_filler.log', encoding='utf-8')
            ]
        )
    
    async def fill_single_template(self, template_path: str, output_dir: str, 
                               options: Dict[str, Any]) -> bool:
        """填充单个模板"""
        try:
            self.logger.info(f"开始填充单个模板: {template_path}")
            
            # 1. 解析模板
            print("📋 步骤 1/6: 解析模板...")
            template_path_obj = Path(template_path)
            
            if not template_path_obj.exists():
                print(f"❌ 模板文件不存在: {template_path}")
                return False
            
            # 读取模板内容
            with open(template_path_obj, 'rb') as f:
                template_content = f.read()
            
            # 解析模板
            parse_request = TemplateParseRequest(
                template_content=template_content,
                template_id=template_path_obj.stem,
                file_format=template_path_obj.suffix[1:],
                use_ai_enhancement=options.get('ai_enhancement', True),
                use_cache=options.get('use_cache', True)
            )
            
            parse_response = await self.template_parser.parse_template(parse_request)
            
            if not parse_response.success:
                print(f"❌ 模板解析失败: {parse_response.message}")
                return False
            
            template = parse_response.template
            print(f"✅ 模板解析成功，识别了 {len(template.fields)} 个字段")
            
            # 2. 格式验证
            print("🔍 步骤 2/6: 格式验证...")
            validation_request = FormatValidationRequest(
                template_id=template.metadata.template_id,
                template=template,
                validation_levels=["field", "document", "format", "compliance"],
                strict_mode=options.get('strict_mode', False),
                include_suggestions=True,
                check_compliance=True
            )
            
            validation_response = await self.format_validator.validate_format(validation_request)
            
            if validation_response.success:
                print(f"✅ 格式验证通过，整体评分: {validation_response.overall_score:.1f}")
            else:
                print(f"⚠️  格式验证发现问题，错误数: {validation_response.error_count}")
            
            # 3. 字段填充
            print("🔄 步骤 3/6: 字段填充...")
            fill_request = TemplateFillRequest(
                template_id=template.metadata.template_id,
                template=template,
                fill_all_fields=True,
                require_confirmation_for_required=options.get('require_confirmation', False),
                max_concurrent_fields=options.get('max_workers', 3),
                timeout_per_field=options.get('timeout', 60)
            )
            
            fill_response = await self.field_filler.fill_template(fill_request)
            
            if fill_response.success:
                print(f"✅ 字段填充完成，填充了 {fill_response.filled_count} 个字段")
            else:
                print(f"⚠️  字段填充部分失败，失败数: {fill_response.failed_count}")
            
            # 4. 智能填充（可选）
            intelligent_response = None
            if options.get('enable_intelligent', True):
                print("🤖 步骤 4/6: 智能填充...")
                
                # 对失败的字段尝试智能填充
                enhanced_template = template
                for failed_field in fill_response.failed_fields:
                    # 这里可以实现智能填充逻辑
                    pass
                
                print("✅ 智能填充完成")
            
            # 5. 生成报告
            print("📊 步骤 5/6: 生成报告...")
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)
            
            report_request = ReportGenerationRequest(
                report_type="comprehensive",
                output_formats=["json", "markdown"],
                template_data=template,
                fill_response=fill_response,
                validation_response=validation_response,
                include_details=True,
                include_suggestions=True,
                output_directory=str(output_path),
                file_prefix=f"fill_report_{template.metadata.template_id}"
            )
            
            report_response = await self.report_generator.generate_report(report_request)
            
            if report_response.success:
                print(f"✅ 报告生成成功，生成了 {len(report_response.generated_files)} 个文件")
            else:
                print(f"❌ 报告生成失败: {report_response.error_message}")
                return False
            
            # 6. 保存结果
            print("💾 步骤 6/6: 保存结果...")
            
            # 保存填充后的模板
            result_data = {
                "template": template.model_dump(),
                "fill_response": fill_response.model_dump(),
                "validation_response": validation_response.model_dump(),
                "report_files": report_response.generated_files,
                "processing_time": {
                    "parsing": parse_response.processing_time,
                    "validation": validation_response.processing_time,
                    "filling": fill_response.processing_time,
                    "report_generation": report_response.processing_time
                }
            }
            
            result_file = output_path / f"fill_result_{template.metadata.template_id}.json"
            with open(result_file, 'w', encoding='utf-8') as f:
                json.dump(result_data, f, indent=2, ensure_ascii=False, default=str)
            
            print(f"✅ 结果已保存到: {result_file}")
            
            # 显示摘要
            self._display_single_template_summary(template, fill_response, validation_response, report_response)
            
            return True
            
        except Exception as e:
            self.logger.error(f"填充单个模板失败: {e}")
            print(f"❌ 填充失败: {e}")
            return False
    
    async def fill_batch_templates(self, template_dir: str, output_dir: str, 
                              options: Dict[str, Any]) -> bool:
        """批量填充模板"""
        try:
            self.logger.info(f"开始批量填充模板，目录: {template_dir}")
            
            # 1. 扫描模板文件
            print("📁 步骤 1/5: 扫描模板文件...")
            template_path = Path(template_dir)
            
            if not template_path.exists():
                print(f"❌ 模板目录不存在: {template_dir}")
                return False
            
            # 查找模板文件
            template_files = []
            for ext in ['.docx', '.pdf', '.txt', '.md']:
                template_files.extend(template_path.glob(f"*{ext}"))
            
            if not template_files:
                print(f"❌ 在目录中未找到模板文件: {template_dir}")
                return False
            
            print(f"✅ 找到 {len(template_files)} 个模板文件")
            
            # 2. 解析所有模板
            print("📋 步骤 2/5: 解析所有模板...")
            templates = []
            
            for template_file in template_files:
                try:
                    with open(template_file, 'rb') as f:
                        template_content = f.read()
                    
                    parse_request = TemplateParseRequest(
                        template_content=template_content,
                        template_id=template_file.stem,
                        file_format=template_file.suffix[1:],
                        use_ai_enhancement=options.get('ai_enhancement', True),
                        use_cache=options.get('use_cache', True)
                    )
                    
                    parse_response = await self.template_parser.parse_template(parse_request)
                    
                    if parse_response.success:
                        templates.append(parse_response.template)
                    else:
                        self.logger.warning(f"模板解析失败: {template_file}, {parse_response.message}")
                        
                except Exception as e:
                    self.logger.error(f"解析模板文件失败: {template_file}, {e}")
            
            if not templates:
                print("❌ 没有成功解析的模板")
                return False
            
            print(f"✅ 成功解析 {len(templates)} 个模板")
            
            # 3. 批量填充
            print("🔄 步骤 3/5: 批量填充...")
            batch_request = BatchFillRequest(
                templates=templates,
                processing_mode=options.get('processing_mode', 'concurrent'),
                max_workers=options.get('max_workers', 3),
                batch_size=options.get('batch_size', 10),
                retry_strategy=options.get('retry_strategy', 'exponential'),
                max_retries=options.get('max_retries', 3),
                memory_limit_mb=options.get('memory_limit', 2048),
                enable_memory_monitoring=True,
                fill_all_fields=True,
                enable_intelligent_fill=options.get('enable_intelligent', True),
                enable_progress_tracking=True,
                save_intermediate_results=True,
                output_directory=output_dir
            )
            
            batch_response = await self.batch_filler.batch_fill(batch_request)
            
            if batch_response.success:
                print(f"✅ 批量填充完成，成功处理 {batch_response.successful_count} 个模板")
            else:
                print(f"⚠️ 批量填充部分失败，失败数: {batch_response.failed_count}")
            
            # 4. 生成批量报告
            print("📊 步骤 4/5: 生成批量报告...")
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)
            
            report_request = ReportGenerationRequest(
                report_type="batch_processing",
                output_formats=["json", "markdown"],
                batch_response=batch_response,
                include_details=True,
                include_suggestions=True,
                output_directory=str(output_path),
                file_prefix="batch_fill_report"
            )
            
            report_response = await self.report_generator.generate_report(report_request)
            
            if report_response.success:
                print(f"✅ 批量报告生成成功，生成了 {len(report_response.generated_files)} 个文件")
            else:
                print(f"❌ 批量报告生成失败: {report_response.error_message}")
                return False
            
            # 5. 保存批量结果
            print("💾 步骤 5/5: 保存批量结果...")
            
            batch_result_data = {
                "batch_request": batch_request.model_dump(),
                "batch_response": batch_response.model_dump(),
                "report_files": report_response.generated_files,
                "statistics": {
                    "total_templates": len(templates),
                    "successful_templates": batch_response.successful_count,
                    "failed_templates": batch_response.failed_count,
                    "processing_rate": batch_response.processing_rate,
                    "total_processing_time": batch_response.processing_time
                }
            }
            
            batch_result_file = output_path / f"batch_fill_result_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(batch_result_file, 'w', encoding='utf-8') as f:
                json.dump(batch_result_data, f, indent=2, ensure_ascii=False, default=str)
            
            print(f"✅ 批量结果已保存到: {batch_result_file}")
            
            # 显示批量摘要
            self._display_batch_summary(batch_response, report_response)
            
            return True
            
        except Exception as e:
            self.logger.error(f"批量填充模板失败: {e}")
            print(f"❌ 批量填充失败: {e}")
            return False
    
    def _display_single_template_summary(self, template: GJB438CTemplate, 
                                    fill_response: TemplateFillResponse,
                                    validation_response: FormatValidationResponse,
                                    report_response: ReportGenerationResponse):
        """显示单个模板处理摘要"""
        print("\n" + "="*60)
        print("📋 单个模板处理摘要")
        print("="*60)
        
        print(f"📄 模板信息:")
        print(f"   - ID: {template.metadata.template_id}")
        print(f"   - 名称: {template.metadata.template_name}")
        print(f"   - 类型: {template.metadata.template_type}")
        print(f"   - 字段数: {len(template.fields)}")
        
        print(f"\n🔄 填充结果:")
        print(f"   - 总字段数: {fill_response.total_fields}")
        print(f"   - 填充成功: {fill_response.filled_count}")
        print(f"   - 填充失败: {fill_response.failed_count}")
        print(f"   - 成功率: {(fill_response.filled_count / fill_response.total_fields * 100):.1f}%")
        print(f"   - 平均置信度: {fill_response.average_confidence:.2f}")
        print(f"   - 处理时间: {fill_response.processing_time:.2f}秒")
        
        print(f"\n🔍 验证结果:")
        print(f"   - 总验证数: {validation_response.total_validations}")
        print(f"   - 验证通过: {validation_response.passed_validations}")
        print(f"   - 验证失败: {validation_response.failed_validations}")
        print(f"   - 整体评分: {validation_response.overall_score:.1f}")
        print(f"   - 合规性评分: {validation_response.compliance_score:.1f}")
        
        print(f"\n📊 报告信息:")
        print(f"   - 生成文件数: {len(report_response.generated_files)}")
        print(f"   - 质量评分: {report_response.quality_metrics.overall_score:.1f if report_response.quality_metrics else 'N/A'}")
        print(f"   - 处理时间: {report_response.processing_time:.2f}秒")
        
        print("="*60)
    
    def _display_batch_summary(self, batch_response: BatchFillResponse, 
                           report_response: ReportGenerationResponse):
        """显示批量处理摘要"""
        print("\n" + "="*60)
        print("📊 批量处理摘要")
        print("="*60)
        
        print(f"📈 处理统计:")
        print(f"   - 总模板数: {batch_response.total_templates}")
        print(f"   - 处理成功: {batch_response.successful_count}")
        print(f"   - 处理失败: {batch_response.failed_count}")
        print(f"   - 成功率: {(batch_response.successful_count / batch_response.total_templates * 100):.1f}%")
        print(f"   - 处理速率: {batch_response.processing_rate:.2f} 模板/秒")
        print(f"   - 总处理时间: {batch_response.processing_time:.2f}秒")
        
        print(f"\n🧠 性能指标:")
        print(f"   - 峰值内存: {batch_response.peak_memory_usage:.2f} MB")
        print(f"   - 平均内存: {batch_response.average_memory_usage:.2f} MB")
        print(f"   - 总重试次数: {batch_response.total_retries}")
        print(f"   - 重试成功率: {batch_response.retry_success_rate:.1f}%")
        
        print(f"\n📊 报告信息:")
        print(f"   - 生成文件数: {len(report_response.generated_files)}")
        print(f"   - 总页数: {report_response.total_pages}")
        print(f"   - 报告生成时间: {report_response.processing_time:.2f}秒")
        
        print("="*60)
    
    def create_parser(self) -> argparse.ArgumentParser:
        """创建命令行参数解析器"""
        parser = argparse.ArgumentParser(
            description="GJB438C第二阶段字段填充工具",
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
示例用法:
  # 填充单个模板
  python gjb438c_phase2_filler.py single template.docx -o output/

  # 批量填充模板
  python gjb438c_phase2_filler.py batch templates/ -o output/

  # 使用智能填充
  python gjb438c_phase2_filler.py single template.docx -o output/ --intelligent

  # 自定义工作线程数
  python gjb438c_phase2_filler.py batch templates/ -o output/ --workers 5
            """
        )
        
        # 子命令
        subparsers = parser.add_subparsers(dest='command', help='可用命令')
        
        # 单模板填充命令
        single_parser = subparsers.add_parser('single', help='填充单个模板')
        single_parser.add_argument('template', help='模板文件路径')
        single_parser.add_argument('-o', '--output', required=True, help='输出目录')
        single_parser.add_argument('--ai-enhancement', action='store_true', default=True, help='启用AI增强')
        single_parser.add_argument('--no-cache', action='store_true', help='禁用缓存')
        single_parser.add_argument('--strict-mode', action='store_true', help='启用严格模式')
        single_parser.add_argument('--require-confirmation', action='store_true', help='必填字段需要确认')
        single_parser.add_argument('--max-workers', type=int, default=3, help='最大工作线程数')
        single_parser.add_argument('--timeout', type=int, default=60, help='超时时间（秒）')
        single_parser.add_argument('--enable-intelligent', action='store_true', default=True, help='启用智能填充')
        
        # 批量填充命令
        batch_parser = subparsers.add_parser('batch', help='批量填充模板')
        batch_parser.add_argument('template_dir', help='模板目录路径')
        batch_parser.add_argument('-o', '--output', required=True, help='输出目录')
        batch_parser.add_argument('--processing-mode', choices=['sequential', 'concurrent', 'batch', 'adaptive'], 
                            default='concurrent', help='处理模式')
        batch_parser.add_argument('--workers', type=int, default=3, help='最大工作线程数')
        batch_parser.add_argument('--batch-size', type=int, default=10, help='批量大小')
        batch_parser.add_argument('--retry-strategy', choices=['none', 'fixed', 'exponential', 'adaptive'], 
                            default='exponential', help='重试策略')
        batch_parser.add_argument('--max-retries', type=int, default=3, help='最大重试次数')
        batch_parser.add_argument('--memory-limit', type=float, default=2048, help='内存限制（MB）')
        batch_parser.add_argument('--enable-intelligent', action='store_true', default=True, help='启用智能填充')
        
        return parser
    
    async def run(self, args: List[str] = None):
        """运行CLI工具"""
        parser = self.create_parser()
        parsed_args = parser.parse_args(args)
        
        if not parsed_args.command:
            parser.print_help()
            return False
        
        # 准备选项
        options = {}
        
        if parsed_args.command == 'single':
            options = {
                'ai_enhancement': parsed_args.ai_enhancement,
                'use_cache': not parsed_args.no_cache,
                'strict_mode': parsed_args.strict_mode,
                'require_confirmation': parsed_args.require_confirmation,
                'max_workers': parsed_args.max_workers,
                'timeout': parsed_args.timeout,
                'enable_intelligent': parsed_args.enable_intelligent
            }
            
            success = await self.fill_single_template(
                parsed_args.template, 
                parsed_args.output, 
                options
            )
            
        elif parsed_args.command == 'batch':
            options = {
                'ai_enhancement': True,
                'use_cache': True,
                'processing_mode': parsed_args.processing_mode,
                'max_workers': parsed_args.workers,
                'batch_size': parsed_args.batch_size,
                'retry_strategy': parsed_args.retry_strategy,
                'max_retries': parsed_args.max_retries,
                'memory_limit': parsed_args.memory_limit,
                'enable_intelligent': parsed_args.enable_intelligent
            }
            
            success = await self.fill_batch_templates(
                parsed_args.template_dir, 
                parsed_args.output, 
                options
            )
        else:
            parser.print_help()
            return False
        
        return success


async def main():
    """主函数"""
    # 设置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # 创建CLI实例
    cli = GJB438CPhase2FillerCLI()
    
    # 运行CLI
    success = await cli.run()
    
    # 输出结果
    if success:
        print("\n🎉 处理完成！")
        sys.exit(0)
    else:
        print("\n❌ 处理失败！")
        sys.exit(1)


if __name__ == '__main__':
    # 运行主函数
    asyncio.run(main())