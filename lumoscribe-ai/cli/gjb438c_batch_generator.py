#!/usr/bin/env python3
"""
GJB438C批量文档生成CLI工具
支持单命令生成所有GJB438C标准文档模板
"""

import asyncio
import argparse
import json
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import logging

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.gjb438c_template_parser import GJB438CTemplateParser
from core.models.gjb438c_models import (
    TemplateParseRequest, TemplateParseResponse, TemplateParserConfig,
    ProcessingStatus, FieldType
)
from services.gjb438c_error_handler import get_error_handler


class GJB438CBatchGenerator:
    """GJB438C批量文档生成器"""
    
    def __init__(self, template_dir: str, output_dir: str, config: Optional[TemplateParserConfig] = None):
        """
        初始化批量生成器
        
        Args:
            template_dir: 模板文件目录
            output_dir: 输出目录
            config: 解析器配置
        """
        self.template_dir = Path(template_dir)
        self.output_dir = Path(output_dir)
        self.config = config or TemplateParserConfig()
        self.parser = GJB438CTemplateParser(self.config)
        self.error_handler = get_error_handler()
        
        # 确保输出目录存在
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 设置日志
        self._setup_logging()
        
        # 模板文件映射
        self.template_mapping = {
            "01": "软件总体技术方案",
            "02": "软件开发计划", 
            "03": "软件配置管理计划",
            "04": "软件质量保证计划",
            "05": "软件标准化大纲",
            "06": "可靠性和可维护性大纲",
            "07": "安全性大纲",
            "08": "软件需求规格说明",
            "09": "接口需求规格说明",
            "10": "软件概要设计说明",
            "11": "数据库设计说明",
            "12": "软件详细设计说明",
            "13": "软件接口设计说明",
            "14": "软件可靠性和可维护性设计",
            "15": "软件测试计划",
            "16": "软件测试说明",
            "17": "软件测试记录",
            "18": "软件测评大纲",
            "19": "软件测试报告",
            "20": "软件用户手册",
            "21": "计算机编程手册",
            "22": "测试问题报告",
            "23": "软件变更报告",
            "24": "软件版本说明",
            "25": "软件产品规格说明",
            "26": "软件质量保证报告",
            "27": "软件标准化工作报告",
            "28": "研制总结报告",
            "29": "技术总结报告",
            "30": "软件安全性设计",
            "31": "软件配置管理报告"
        }
        
        self.logger.info(f"GJB438C批量生成器初始化完成")
        self.logger.info(f"模板目录: {self.template_dir}")
        self.logger.info(f"输出目录: {self.output_dir}")
    
    def _setup_logging(self):
        """设置日志"""
        log_file = self.output_dir / f"batch_generation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file, encoding='utf-8'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        
        self.logger = logging.getLogger(__name__)
    
    def _get_template_files(self) -> List[Path]:
        """获取所有模板文件"""
        template_files = []
        
        # 支持的文件扩展名
        extensions = ['.doc', '.docx', '.txt']  # 添加.txt支持测试文件
        
        for ext in extensions:
            template_files.extend(self.template_dir.glob(f"*{ext}"))
        
        # 按文件名排序
        template_files.sort(key=lambda x: x.name)
        
        # 调试输出找到的文件
        self.logger.info(f"扩展名: {extensions}")
        self.logger.info(f"搜索目录: {self.template_dir}")
        self.logger.info(f"找到的文件: {[f.name for f in template_files]}")
        self.logger.info(f"找到 {len(template_files)} 个模板文件")
        return template_files
    
    def _extract_template_info(self, file_path: Path) -> Dict[str, Any]:
        """提取模板信息"""
        file_name = file_path.name
        
        # 提取模板编号
        template_code = None
        template_name = None
        
        # 尝试从文件名提取编号
        import re
        match = re.match(r'^(\d+)', file_name)
        if match:
            template_code = match.group(1)
            template_name = self.template_mapping.get(template_code, f"未知模板-{template_code}")
        else:
            # 特殊处理
            if "软件研制任务书" in file_name:
                template_code = "task_book"
                template_name = "软件研制任务书"
            elif "文档标识号编制说明" in file_name:
                template_code = "doc_id"
                template_name = "文档标识号编制说明"
            elif "GJB 438C" in file_name and "word版" in file_name:
                template_code = "standard_doc"
                template_name = "GJB438C标准文档"
            else:
                template_code = "unknown"
                template_name = file_path.stem
        
        return {
            "file_path": str(file_path),
            "file_name": file_name,
            "file_size": file_path.stat().st_size if file_path.exists() else 0,
            "template_code": template_code,
            "template_name": template_name,
            "file_format": file_path.suffix.lstrip('.'),
            "priority": 1 if template_code in ["08", "12", "19", "26"] else 2  # 重要文档优先级高
        }
    
    async def _parse_single_template(self, template_info: Dict[str, Any]) -> Dict[str, Any]:
        """解析单个模板"""
        start_time = time.time()
        template_path = Path(template_info["file_path"])
        
        try:
            self.logger.info(f"开始解析模板: {template_info['template_name']} ({template_info['file_name']})")
            
            # 读取模板文件
            with open(template_path, 'rb') as f:
                template_content = f.read()
            
            # 创建解析请求
            request = TemplateParseRequest(
                template_content=template_content,
                file_format=template_info["file_format"],
                template_id=template_info["template_code"],
                use_ai_enhancement=self.config.enable_ai_enhancement,
                use_cache=self.config.enable_cache,
                options={
                    "template_name": template_info["template_name"],
                    "template_code": template_info["template_code"],
                    "priority": template_info["priority"]
                }
            )
            
            # 解析模板
            response = await self.parser.parse_template(request)
            
            # 计算处理时间
            processing_time = time.time() - start_time
            
            # 构建结果
            result = {
                "template_info": template_info,
                "parse_response": response.model_dump(),
                "processing_time": processing_time,
                "success": response.success,
                "elements_count": len(response.template.elements) if response.template else 0,
                "fields_count": len(response.template.fields) if response.template else 0,
                "tables_count": len(response.template.tables) if response.template else 0,
                "error": None if response.success else response.error_details
            }
            
            if response.success:
                self.logger.info(f"✅ {template_info['template_name']} 解析成功 - "
                               f"{result['elements_count']}元素, {result['fields_count']}字段, {result['tables_count']}表格")
            else:
                self.logger.error(f"❌ {template_info['template_name']} 解析失败: {response.error_details}")
            
            return result
            
        except Exception as e:
            processing_time = time.time() - start_time
            error_msg = f"解析模板时发生异常: {str(e)}"
            self.logger.error(f"❌ {template_info['template_name']} 异常: {error_msg}")
            
            return {
                "template_info": template_info,
                "parse_response": None,
                "processing_time": processing_time,
                "success": False,
                "elements_count": 0,
                "fields_count": 0,
                "tables_count": 0,
                "error": error_msg
            }
    
    async def _generate_batch_report(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """生成批量处理报告"""
        total_templates = len(results)
        successful_templates = sum(1 for r in results if r["success"])
        failed_templates = total_templates - successful_templates
        
        total_elements = sum(r["elements_count"] for r in results)
        total_fields = sum(r["fields_count"] for r in results)
        total_tables = sum(r["tables_count"] for r in results)
        total_time = sum(r["processing_time"] for r in results)
        
        # 按优先级统计
        high_priority_results = [r for r in results if r["template_info"]["priority"] == 1]
        high_priority_success = sum(1 for r in high_priority_results if r["success"])
        
        # 按模板类型统计
        template_types = {}
        for result in results:
            template_code = result["template_info"]["template_code"]
            if template_code not in template_types:
                template_types[template_code] = {
                    "name": result["template_info"]["template_name"],
                    "count": 0,
                    "success": 0,
                    "elements": 0,
                    "fields": 0,
                    "tables": 0
                }
            
            template_types[template_code]["count"] += 1
            template_types[template_code]["success"] += 1 if result["success"] else 0
            template_types[template_code]["elements"] += result["elements_count"]
            template_types[template_code]["fields"] += result["fields_count"]
            template_types[template_code]["tables"] += result["tables_count"]
        
        # 失败的模板
        failed_results = [r for r in results if not r["success"]]
        
        report = {
            "summary": {
                "total_templates": total_templates,
                "successful_templates": successful_templates,
                "failed_templates": failed_templates,
                "success_rate": round(successful_templates / total_templates * 100, 2) if total_templates > 0 else 0,
                "total_elements": total_elements,
                "total_fields": total_fields,
                "total_tables": total_tables,
                "total_processing_time": round(total_time, 2),
                "average_processing_time": round(total_time / total_templates, 2) if total_templates > 0 else 0,
                "high_priority_total": len(high_priority_results),
                "high_priority_success": high_priority_success,
                "high_priority_success_rate": round(high_priority_success / len(high_priority_results) * 100, 2) if high_priority_results else 0
            },
            "template_types": template_types,
            "failed_templates": [
                {
                    "template_name": r["template_info"]["template_name"],
                    "file_name": r["template_info"]["file_name"],
                    "error": r["error"]
                }
                for r in failed_results
            ],
            "processing_timestamp": datetime.now().isoformat(),
            "generator_version": "1.0.0"
        }
        
        return report
    
    def _save_results(self, results: List[Dict[str, Any]], report: Dict[str, Any]):
        """保存结果"""
        # 保存详细结果
        results_file = self.output_dir / f"batch_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2, default=str)
        
        # 保存报告
        report_file = self.output_dir / f"batch_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2, default=str)
        
        # 生成Markdown报告
        md_report_file = self.output_dir / f"batch_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        self._generate_markdown_report(report, md_report_file)
        
        self.logger.info(f"结果已保存:")
        self.logger.info(f"  - 详细结果: {results_file}")
        self.logger.info(f"  - JSON报告: {report_file}")
        self.logger.info(f"  - Markdown报告: {md_report_file}")
    
    def _generate_markdown_report(self, report: Dict[str, Any], output_file: Path):
        """生成Markdown格式报告"""
        summary = report["summary"]
        
        md_content = f"""# GJB438C批量文档生成报告

## 📊 处理摘要

- **总模板数**: {summary['total_templates']}
- **成功解析**: {summary['successful_templates']} ✅
- **解析失败**: {summary['failed_templates']} ❌
- **成功率**: {summary['success_rate']}%
- **总处理时间**: {summary.get('total_processing_time', 0)}秒
- **平均处理时间**: {summary.get('average_processing_time', 0)}秒

## 📋 内容统计

- **总元素数**: {summary.get('total_elements', 0)}
- **总字段数**: {summary.get('total_fields', 0)}
- **总表格数**: {summary.get('total_tables', 0)}

## 🎯 高优先级模板

- **高优先级模板数**: {summary.get('high_priority_total', 0)}
- **高优先级成功**: {summary.get('high_priority_success', 0)}
- **高优先级成功率**: {summary.get('high_priority_success_rate', 0)}%

## 📁 模板类型详情

| 模板编号 | 模板名称 | 数量 | 成功 | 元素 | 字段 | 表格 |
|-----------|----------|------|------|------|------|------|
"""
        
        for template_code, info in report["template_types"].items():
            md_content += f"| {template_code} | {info['name']} | {info['count']} | {info['success']} | {info['elements']} | {info['fields']} | {info['tables']} |\n"
        
        if report["failed_templates"]:
            md_content += "\n## ❌ 失败的模板\n\n"
            for failed in report["failed_templates"]:
                md_content += f"### {failed['template_name']}\n"
                md_content += f"- **文件**: {failed['file_name']}\n"
                md_content += f"- **错误**: {failed['error']}\n\n"
        
        md_content += f"""
## 📅 处理信息

- **处理时间**: {report['processing_timestamp']}
- **生成器版本**: {report['generator_version']}

---
*报告由Lumoscribe AI GJB438C批量生成器自动生成*
"""
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(md_content)
    
    async def generate_all(self, max_workers: int = 5):
        """
        批量生成所有模板
        
        Args:
            max_workers: 最大并发工作线程数
        """
        start_time = time.time()
        
        self.logger.info("🚀 开始批量生成GJB438C文档模板")
        
        # 获取所有模板文件
        template_files = self._get_template_files()
        
        if not template_files:
            self.logger.error("❌ 未找到任何模板文件")
            # 返回空报告而不是None
            return {
                "summary": {
                    "total_templates": 0,
                    "successful_templates": 0,
                    "failed_templates": 0,
                    "success_rate": 0.0,
                    "total_elements": 0,
                    "total_fields": 0,
                    "total_tables": 0,
                    "total_processing_time": 0.0,
                    "average_processing_time": 0.0,
                    "high_priority_total": 0,
                    "high_priority_success": 0,
                    "high_priority_success_rate": 0.0
                },
                "template_types": {},
                "failed_templates": [],
                "processing_timestamp": datetime.now().isoformat(),
                "generator_version": "1.0.0"
            }
        
        # 提取模板信息
        template_infos = [self._extract_template_info(f) for f in template_files]
        
        self.logger.info(f"📋 准备处理 {len(template_infos)} 个模板文件")
        
        # 并发处理模板
        results = []
        
        if max_workers == 1:
            # 串行处理
            for template_info in template_infos:
                result = await self._parse_single_template(template_info)
                results.append(result)
        else:
            # 并发处理
            loop = asyncio.get_event_loop()
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                # 创建任务
                tasks = [
                    loop.run_in_executor(
                        executor, 
                        self._parse_single_template, 
                        template_info
                    )
                    for template_info in template_infos
                ]
                
                # 等待所有任务完成
                results = await asyncio.gather(*tasks, return_exceptions=True)
                
                # 处理异常结果
                processed_results = []
                for i, result in enumerate(results):
                    if isinstance(result, Exception):
                        processed_results.append({
                            "template_info": template_infos[i],
                            "parse_response": None,
                            "processing_time": 0,
                            "success": False,
                            "elements_count": 0,
                            "fields_count": 0,
                            "tables_count": 0,
                            "error": f"并发处理异常: {str(result)}"
                        })
                    else:
                        processed_results.append(result)
                
                results = processed_results
        
        # 生成报告
        report = await self._generate_batch_report(results)
        
        # 保存结果
        self._save_results(results, report)
        
        # 输出最终统计
        total_time = time.time() - start_time
        self.logger.info("🎉 批量生成完成!")
        self.logger.info(f"⏱️  总用时: {total_time:.2f}秒")
        self.logger.info(f"📊 成功率: {report['summary']['success_rate']}%")
        self.logger.info(f"📋 处理模板: {report['summary']['total_templates']}个")
        self.logger.info(f"📄 识别元素: {report['summary']['total_elements']}个")
        self.logger.info(f"🏷️ 识别字段: {report['summary']['total_fields']}个")
        self.logger.info(f"📊 识别表格: {report['summary']['total_tables']}个")
        
        return report


async def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="GJB438C批量文档生成CLI工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  python gjb438c_batch_generator.py --template-dir ./templates --output-dir ./output
  python gjb438c_batch_generator.py --template-dir ./templates --output-dir ./output --workers 3 --ai-enhancement
  python gjb438c_batch_generator.py --template-dir ./templates --output-dir ./output --no-cache --high-priority-only
        """
    )
    
    # 基本参数
    parser.add_argument(
        '--template-dir', '-t',
        type=str,
        required=True,
        help='模板文件目录路径'
    )
    
    parser.add_argument(
        '--output-dir', '-o',
        type=str,
        required=True,
        help='输出目录路径'
    )
    
    # 性能参数
    parser.add_argument(
        '--workers', '-w',
        type=int,
        default=5,
        help='最大并发工作线程数 (默认: 5)'
    )
    
    parser.add_argument(
        '--timeout',
        type=int,
        default=300,
        help='单个模板处理超时时间，秒 (默认: 300)'
    )
    
    # 功能开关
    parser.add_argument(
        '--ai-enhancement',
        action='store_true',
        help='启用AI增强分析'
    )
    
    parser.add_argument(
        '--no-cache',
        action='store_true',
        help='禁用缓存'
    )
    
    parser.add_argument(
        '--high-priority-only',
        action='store_true',
        help='仅处理高优先级模板'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='详细输出'
    )
    
    args = parser.parse_args()
    
    # 验证参数
    template_dir = Path(args.template_dir)
    if not template_dir.exists():
        print(f"❌ 模板目录不存在: {template_dir}")
        sys.exit(1)
    
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 创建配置
    config = TemplateParserConfig(
        enable_ai_enhancement=args.ai_enhancement,
        enable_cache=not args.no_cache,
        timeout=args.timeout,
        max_concurrent_tasks=args.workers
    )
    
    # 设置日志级别
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        # 创建批量生成器
        generator = GJB438CBatchGenerator(
            template_dir=str(template_dir),
            output_dir=str(output_dir),
            config=config
        )
        
        # 开始批量生成
        report = await generator.generate_all(max_workers=args.workers)
        
        # 输出结果摘要
        summary = report["summary"]
        print(f"\n🎉 批量生成完成!")
        print(f"📊 成功率: {summary['success_rate']}%")
        print(f"⏱️  总用时: {summary['total_processing_time']}秒")
        print(f"📋 处理模板: {summary['total_templates']}个")
        print(f"📄 识别元素: {summary['total_elements']}个")
        print(f"🏷️ 识别字段: {summary['total_fields']}个")
        print(f"📊 识别表格: {summary['total_tables']}个")
        
        if summary['failed_templates'] > 0:
            print(f"\n⚠️  有 {summary['failed_templates']} 个模板解析失败，请查看详细报告")
            sys.exit(1)
        else:
            print("\n✅ 所有模板解析成功!")
            sys.exit(0)
            
    except KeyboardInterrupt:
        print("\n⏹️  用户中断操作")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 发生错误: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())