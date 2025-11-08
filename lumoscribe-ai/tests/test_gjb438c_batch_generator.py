#!/usr/bin/env python3
"""
GJB438C批量文档生成CLI工具测试
"""

import pytest
import asyncio
import tempfile
import shutil
from pathlib import Path
import sys
import json

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from cli.gjb438c_batch_generator import GJB438CBatchGenerator
from core.models.gjb438c_models import TemplateParserConfig


class TestGJB438CBatchGenerator:
    """GJB438C批量生成器测试类"""
    
    @pytest.fixture
    def temp_dirs(self):
        """创建临时目录"""
        temp_dir = Path(tempfile.mkdtemp())
        template_dir = temp_dir / "templates"
        output_dir = temp_dir / "output"
        
        template_dir.mkdir()
        output_dir.mkdir()
        
        yield template_dir, output_dir
        
        # 清理
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def sample_template_file(self, temp_dirs):
        """创建示例模板文件"""
        template_dir, _ = temp_dirs
        
        # 创建一个简单的文本模板文件
        sample_content = """
GJB438C软件需求规格说明模板

文档编号：{文档编号}
创建日期：{创建日期}
版本号：{版本号}

1. 概述
1.1 项目背景
本项目是_______项目，主要目标是_______。

1.2 系统概述
系统名称：{系统名称}
系统版本：{系统版本}

2. 功能需求
2.1 核心功能
- 功能1：{功能1描述}
- 功能2：{功能2描述}
- 功能3：{功能3描述}

2.2 性能要求
- 响应时间：<响应时间>秒
- 并发用户数：<并发用户数>个
- 数据处理量：<数据处理量>条/秒

3. 接口需求
3.1 硬件接口
- CPU：{CPU要求}
- 内存：{内存要求}GB
- 存储：{存储要求}GB

3.2 软件接口
- 操作系统：{操作系统}
- 数据库：{数据库类型}
- 中间件：{中间件名称}

4. 质量要求
4.1 可靠性
- 系统可用性：{可用性要求}%
- 故障恢复时间：<故障恢复时间>分钟

4.2 安全性
- 数据加密：{数据加密要求}
- 访问控制：{访问控制要求}

5. 验收标准
5.1 功能验收
- 所有功能正常运行：是/否
- 性能指标达标：是/否

5.2 文档验收
- 技术文档完整性：是/否
- 用户手册完整性：是/否
        """
        
        template_file = template_dir / "08软件需求规格说明-438C.txt"
        with open(template_file, 'w', encoding='utf-8') as f:
            f.write(sample_content)
        
        return template_file
    
    @pytest.fixture
    def generator_config(self):
        """创建生成器配置"""
        return TemplateParserConfig(
            enable_ai_enhancement=False,  # 测试时禁用AI
            enable_cache=False,
            strategy="hi_res",
            infer_table_structure=True,
            chunk_by_title=True
        )
    
    def test_generator_initialization(self, temp_dirs, generator_config):
        """测试生成器初始化"""
        template_dir, output_dir = temp_dirs
        
        generator = GJB438CBatchGenerator(
            template_dir=str(template_dir),
            output_dir=str(output_dir),
            config=generator_config
        )
        
        assert generator is not None
        assert generator.template_dir == template_dir
        assert generator.output_dir == output_dir
        assert generator.config is not None
        assert generator.parser is not None
        assert generator.template_mapping is not None
        assert len(generator.template_mapping) > 0
    
    @pytest.mark.asyncio
    async def test_parse_single_template(self, temp_dirs, sample_template_file, generator_config):
        """测试单个模板解析"""
        template_dir, output_dir = temp_dirs
        
        generator = GJB438CBatchGenerator(
            template_dir=str(template_dir),
            output_dir=str(output_dir),
            config=generator_config
        )
        
        template_info = generator._extract_template_info(sample_template_file)
        
        result = await generator._parse_single_template(template_info)
        
        # 验证结果结构
        assert "template_info" in result
        assert "parse_response" in result
        assert "processing_time" in result
        assert "success" in result
        assert "elements_count" in result
        assert "fields_count" in result
        assert "tables_count" in result
        
        # 验证解析成功
        assert result["success"] is True
        assert result["elements_count"] > 0
        assert result["fields_count"] > 0
        assert result["processing_time"] > 0
    
    def test_extract_template_info(self, sample_template_file):
        """测试模板信息提取"""
        generator = GJB438CBatchGenerator(
            template_dir="dummy",
            output_dir="dummy"
        )
        
        template_info = generator._extract_template_info(sample_template_file)
        
        # 验证信息结构
        assert "file_path" in template_info
        assert "file_name" in template_info
        assert "template_code" in template_info
        assert "template_name" in template_info
        assert "file_format" in template_info
        assert "priority" in template_info
        
        # 验证具体内容
        assert template_info["file_name"] == "08软件需求规格说明-438C.txt"
        assert template_info["template_code"] == "08"
        assert template_info["template_name"] == "软件需求规格说明"
        assert template_info["file_format"] == "txt"
        assert template_info["priority"] == 1  # 08是高优先级
    
    def test_template_mapping(self):
        """测试模板映射"""
        generator = GJB438CBatchGenerator(
            template_dir="dummy",
            output_dir="dummy"
        )
        
        mapping = generator.template_mapping
        
        # 验证关键模板
        assert "08" in mapping
        assert mapping["08"] == "软件需求规格说明"
        assert "12" in mapping
        assert mapping["12"] == "软件详细设计说明"
        assert "19" in mapping
        assert mapping["19"] == "软件测试报告"
        assert "26" in mapping
        assert mapping["26"] == "软件质量保证报告"
        
        # 验证映射完整性
        assert len(mapping) >= 30  # 至少30个模板
    
    @pytest.mark.asyncio
    async def test_generate_batch_report(self, temp_dirs, sample_template_file, generator_config):
        """测试批量报告生成"""
        template_dir, output_dir = temp_dirs
        
        generator = GJB438CBatchGenerator(
            template_dir=str(template_dir),
            output_dir=str(output_dir),
            config=generator_config
        )
        
        # 模拟多个结果
        template_info = generator._extract_template_info(sample_template_file)
        result1 = await generator._parse_single_template(template_info)
        result2 = await generator._parse_single_template(template_info)
        
        results = [result1, result2]
        report = await generator._generate_batch_report(results)
        
        # 验证报告结构
        assert "summary" in report
        assert "template_types" in report
        assert "failed_templates" in report
        assert "processing_timestamp" in report
        assert "generator_version" in report
        
        # 验证摘要信息
        summary = report["summary"]
        assert "total_templates" in summary
        assert "successful_templates" in summary
        assert "failed_templates" in summary
        assert "success_rate" in summary
        assert "total_elements" in summary
        assert "total_fields" in summary
        assert "total_tables" in summary
        assert "total_processing_time" in summary
        assert "average_processing_time" in summary
        
        # 验证数值
        assert summary["total_templates"] == 2
        assert summary["successful_templates"] == 2
        assert summary["failed_templates"] == 0
        assert summary["success_rate"] == 100.0
        assert summary["total_elements"] > 0
        assert summary["total_fields"] > 0
    
    @pytest.mark.asyncio
    async def test_generate_all_serial(self, temp_dirs, sample_template_file, generator_config):
        """测试串行批量生成"""
        template_dir, output_dir = temp_dirs
        
        generator = GJB438CBatchGenerator(
            template_dir=str(template_dir),
            output_dir=str(output_dir),
            config=generator_config
        )
        
        # 创建另一个模板文件
        template_file2 = template_dir / "12软件详细设计说明-438C.txt"
        with open(template_file2, 'w', encoding='utf-8') as f:
            f.write("GJB438C软件详细设计说明模板\n\n设计内容：{设计内容}")
        
        # 执行批量生成（串行）
        report = await generator.generate_all(max_workers=1)
        
        # 验证报告
        assert report is not None
        assert report["summary"]["total_templates"] >= 2  # 至少2个模板
        assert report["summary"]["successful_templates"] == 2
        assert report["summary"]["success_rate"] == 100.0
        
        # 验证输出文件
        output_files = list(output_dir.glob("*"))
        assert len(output_files) >= 3  # 至少有2个结果文件 + 1个报告文件
        
        # 验证JSON结果文件
        result_files = list(output_dir.glob("batch_results_*.json"))
        assert len(result_files) == 1
        
        with open(result_files[0], 'r', encoding='utf-8') as f:
            results = json.load(f)
            assert len(results) == 2
            assert all("success" in r for r in results)
    
    def test_save_results(self, temp_dirs, generator_config):
        """测试结果保存"""
        template_dir, output_dir = temp_dirs
        
        generator = GJB438CBatchGenerator(
            template_dir=str(template_dir),
            output_dir=str(output_dir),
            config=generator_config
        )
        
        # 模拟结果数据
        mock_results = [
            {
                "template_info": {
                    "template_name": "测试模板",
                    "file_name": "test.txt"
                },
                "success": True,
                "elements_count": 10,
                "fields_count": 5,
                "tables_count": 2,
                "processing_time": 1.5
            }
        ]
        
        mock_report = {
            "summary": {
                "total_templates": 1,
                "successful_templates": 1,
                "failed_templates": 0,
                "success_rate": 100.0
            },
            "template_types": {},
            "failed_templates": [],
            "processing_timestamp": "2024-01-01T00:00:00",
            "generator_version": "1.0.0"
        }
        
        # 保存结果
        generator._save_results(mock_results, mock_report)
        
        # 验证文件存在
        result_files = list(output_dir.glob("batch_results_*.json"))
        report_files = list(output_dir.glob("batch_report_*.json"))
        md_files = list(output_dir.glob("batch_report_*.md"))
        
        assert len(result_files) == 1
        assert len(report_files) == 1
        assert len(md_files) == 1
        
        # 验证内容
        with open(result_files[0], 'r', encoding='utf-8') as f:
            saved_results = json.load(f)
            assert len(saved_results) == 1
            assert saved_results[0]["success"] is True
        
        with open(report_files[0], 'r', encoding='utf-8') as f:
            saved_report = json.load(f)
            assert saved_report["summary"]["total_templates"] == 1
        
        with open(md_files[0], 'r', encoding='utf-8') as f:
            md_content = f.read()
            assert "GJB438C批量文档生成报告" in md_content
            assert "处理摘要" in md_content
    
    def test_error_handling(self, temp_dirs, generator_config):
        """测试错误处理"""
        template_dir, output_dir = temp_dirs
        
        generator = GJB438CBatchGenerator(
            template_dir=str(template_dir),
            output_dir=str(output_dir),
            config=generator_config
        )
        
        # 创建无效模板文件
        invalid_template = template_dir / "invalid.txt"
        with open(invalid_template, 'w', encoding='utf-8') as f:
            f.write("")
        
        template_info = generator._extract_template_info(invalid_template)
        
        # 测试解析错误处理
        import asyncio
        async def test_parse():
            return await generator._parse_single_template(template_info)
        
        result = asyncio.run(test_parse())
        
        # 验证错误处理
        assert result is not None
        assert "success" in result
        assert "error" in result


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v", "-s"])