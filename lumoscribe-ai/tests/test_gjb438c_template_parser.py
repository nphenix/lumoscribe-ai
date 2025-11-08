#!/usr/bin/env python3
"""
GJB438C模板解析器测试用例
测试所有核心功能和集成组件
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import asyncio
import json
import pytest
from datetime import datetime
from typing import Dict, Any

# 导入测试目标
from services.gjb438c_template_parser import GJB438CTemplateParser
from services.gjb438c_langchain_agent import GJB438CLangChainAgent
from services.gjb438c_error_handler import GJB438CErrorHandler

from core.models.gjb438c_models import (
    TemplateParseRequest, TemplateParseResponse, TemplateParserConfig,
    FieldType, ConstraintType, ValidationRule, ProcessingStatus
)
from services.gjb438c_error_handler import ErrorCategory, ErrorSeverity


class TestGJB438CTemplateParser:
    """GJB438C模板解析器测试类"""
    
    @pytest.fixture
    def parser(self):
        """创建解析器实例"""
        config = TemplateParserConfig(
            enable_ai_enhancement=False,  # 测试时禁用AI以避免依赖
            enable_cache=False,
            strategy="hi_res",
            infer_table_structure=True,
            chunk_by_title=True
        )
        return GJB438CTemplateParser(config)
    
    @pytest.fixture
    def sample_docx_content(self):
        """示例DOCX内容"""
        content = """
        这是一个测试文档
        
        # 软件需求规格书
        
        1. 项目信息
        项目名称：{项目名称}
        项目编号：{项目编号}
        版本号：{版本号}
        
        2. 技术要求
        CPU要求：{CPU要求}
        内存要求：{内存要求}
        存储空间：{存储空间}
        
        3. 功能描述
        主要功能：
        - 功能描述1：{功能描述1}
        - 功能描述2：{功能描述2}
        - 功能描述3：{功能描述3}
        
        4. 验收标准
        性能指标：
        | 指标名称 | 要求值 | 测试结果 |
        |----------|--------|----------|
        | 响应时间 | {响应时间}ms | ______ |
        | 吞吐量 | {吞吐量}TPS | ______ |
        | 并发用户 | {并发用户数} | ______ |
        """
        return content.encode('utf-8')
    
    @pytest.fixture
    def sample_text_content(self):
        """示例文本内容"""
        return """
        GJB438C技术文档模板
        
        文档标题：【文档标题】
        文档编号：XX-XXXX-XX
        创建日期：2024年XX月XX日
        
        1. 概述
        本文档描述了_______的技术要求。
        
        2. 技术规格
        2.1 硬件要求
        - 处理器：$处理器型号$
        - 内存：____GB
        - 存储：____GB
        
        2.2 软件要求
        - 操作系统：{操作系统}
        - 数据库：{数据库类型}
        - 中间件：{中间件名称}
        
        3. 测试用例
        3.1 功能测试
        测试用例1：{{测试用例1}}
        测试用例2：{{测试用例2}}
        
        3.2 性能测试
        响应时间：<响应时间>秒
        并发数：<并发数>个
        """
    
    def test_parser_initialization(self, parser):
        """测试解析器初始化"""
        assert parser is not None
        assert parser.config is not None
        assert parser.field_rules is not None
        assert len(parser.field_rules) > 0
        assert parser.error_handler is not None
    
    def test_template_id_generation(self, parser):
        """测试模板ID生成"""
        content1 = "test content 1"
        content2 = "test content 2"
        
        id1 = parser._generate_template_id(content1)
        id2 = parser._generate_template_id(content2)
        
        assert id1 != id2
        assert id1.startswith("template_")
        assert id2.startswith("template_")
        assert len(id1) == len("template_") + 16  # MD5 hash前16位
    
    @pytest.mark.asyncio
    async def test_parse_text_template(self, parser, sample_text_content):
        """测试解析文本模板"""
        request = TemplateParseRequest(
            template_content=sample_text_content,
            file_format="txt",
            use_ai_enhancement=False,
            use_cache=False
        )
        
        response = await parser.parse_template(request)
        
        # 验证响应结构
        assert response.success is True
        assert response.template is not None
        assert response.processing_time > 0
        assert response.request_id is not None
        
        # 验证模板数据
        template = response.template
        assert template.metadata is not None
        assert template.fields is not None
        assert template.elements is not None
        
        # 验证字段识别
        fields = template.fields
        field_names = [field.field_name for field in fields]
        
        # 检查是否识别到预期的字段
        expected_fields = ["文档标题", "处理器型号", "操作系统", "数据库类型", "响应时间", "并发数"]
        for expected_field in expected_fields:
            assert any(expected_field in name for name in field_names), f"未识别到字段: {expected_field}"
        
        # 验证字段类型
        for field in fields:
            assert field.field_type in FieldType
            assert field.field_id is not None
            assert field.confidence_score is not None
            assert 0.0 <= field.confidence_score <= 1.0
    
    @pytest.mark.asyncio
    async def test_parse_docx_template(self, parser, sample_docx_content):
        """测试解析DOCX模板"""
        request = TemplateParseRequest(
            template_content=sample_docx_content,
            file_format="docx",
            use_ai_enhancement=False,
            use_cache=False
        )
        
        response = await parser.parse_template(request)
        
        # 验证响应结构
        assert response.success is True
        assert response.template is not None
        
        # 验证模板数据
        template = response.template
        fields = template.fields
        tables = template.tables
        
        # 验证字段识别
        field_names = [field.field_name for field in fields]
        expected_fields = ["项目名称", "项目编号", "版本号", "CPU要求", "内存要求", "存储空间"]
        for expected_field in expected_fields:
            assert any(expected_field in name for name in field_names), f"未识别到字段: {expected_field}"
        
        # 验证表格识别
        assert len(tables) > 0, "应该识别到表格"
        
        # 验证表格结构
        table = tables[0]
        assert table.table_id is not None
        assert table.rows > 0
        assert table.columns > 0
    
    def test_field_extraction_rules(self, parser):
        """测试字段提取规则"""
        rules = parser.field_rules
        
        # 验证规则数量
        assert len(rules) >= 7  # 至少包含基本规则
        
        # 验证规则结构
        for rule in rules:
            assert rule.rule_id is not None
            assert rule.rule_name is not None
            assert rule.pattern is not None
            # 修复枚举类型检查
            if isinstance(rule.field_type, str):
                assert rule.field_type in [ft.value for ft in FieldType]
            else:
                assert isinstance(rule.field_type, FieldType)
            assert 1 <= rule.priority <= 10
            assert rule.description is not None
        
        # 验证优先级排序
        priorities = [rule.priority for rule in rules]
        assert priorities == sorted(priorities), "规则应该按优先级排序"
    
    def test_field_name_cleaning(self, parser):
        """测试字段名清理"""
        test_cases = [
            ("{字段名}", "字段名"),
            ("【字段名】", "字段名"),
            ("XXX", ""),
            ("field_name_123", "field_name123"),
            ("字段@#$%名", "字段名"),
            ("  字段名  ", "字段名"),
        ]
        
        for input_name, expected_output in test_cases:
            cleaned_name = parser._clean_field_name(input_name)
            assert cleaned_name == expected_output, f"输入: {input_name}, 期望: {expected_output}, 实际: {cleaned_name}"
    
    def test_element_type_mapping(self, parser):
        """测试元素类型映射"""
        test_cases = [
            ("Title", "HEADING"),
            ("NarrativeText", "PARAGRAPH"),
            ("Table", "TABLE"),
            ("ListItem", "LIST"),
            ("Image", "IMAGE"),
            ("Unknown", "PARAGRAPH"),  # 默认类型
        ]
        
        for unstructured_type, expected_type in test_cases:
            mapped_type = parser._map_element_type(unstructured_type)
            # 修复大小写问题
            actual_value = mapped_type.value.upper() if hasattr(mapped_type, 'value') else str(mapped_type).upper()
            assert actual_value == expected_type.upper(), f"输入: {unstructured_type}, 期望: {expected_type}, 实际: {actual_value}"
    
    def test_html_table_parsing(self, parser):
        """测试HTML表格解析"""
        html_table = """
        <table>
            <tr>
                <th>指标名称</th>
                <th>要求值</th>
                <th>测试结果</th>
            </tr>
            <tr>
                <td>响应时间</td>
                <td>100ms</td>
                <td>95ms</td>
            </tr>
            <tr>
                <td>吞吐量</td>
                <td>1000TPS</td>
                <td>1050TPS</td>
            </tr>
        </table>
        """
        
        table_info = parser._parse_html_table(html_table, "test_table")
        
        assert table_info is not None
        assert table_info.table_id == "test_table"
        assert table_info.rows == 2
        assert table_info.columns == 3
        assert len(table_info.headers) == 3
        assert table_info.headers[0] == "指标名称"
        assert len(table_info.data) == 2
        assert table_info.data[0][0] == "响应时间"
    
    def test_template_metadata_building(self, parser):
        """测试模板元数据构建"""
        from core.models.gjb438c_models import TemplateMetadata
        
        template_id = "test_template_123"
        request = TemplateParseRequest(
            template_content="test content",
            file_format="txt",
            options={
                "template_name": "测试模板",
                "template_version": "1.0.0",
                "template_type": "test",
                "gjb438c_standard": "GJB438C-2022"
            }
        )
        
        start_time = datetime.utcnow()
        metadata = parser._build_template_metadata(template_id, request, start_time)
        
        assert metadata.template_id == template_id
        assert metadata.template_name == "测试模板"
        assert metadata.template_version == "1.0.0"
        assert metadata.template_type == "test"
        assert metadata.gjb438c_standard == "GJB438C-2022"
        assert metadata.file_format == "txt"
        assert metadata.processing_status == ProcessingStatus.PROCESSING
    
    def test_processing_metrics_building(self, parser):
        """测试处理指标构建"""
        start_time = datetime.utcnow()
        
        metrics = parser._build_processing_metrics(start_time, 10, 5, 2)
        
        assert metrics.processing_time >= 0
        assert metrics.elements_count == 10
        assert metrics.fields_count == 5
        assert metrics.tables_count == 2
        assert 0.0 <= metrics.confidence_score <= 1.0
        assert 0.0 <= metrics.completeness_score <= 1.0
        assert 0.0 <= metrics.accuracy_score <= 1.0
    
    @pytest.mark.asyncio
    async def test_cache_operations(self, parser, sample_text_content):
        """测试缓存操作"""
        request = TemplateParseRequest(
            template_content=sample_text_content,
            file_format="txt",
            use_ai_enhancement=False,
            use_cache=True
        )
        
        # 第一次解析（应该缓存结果）
        response1 = await parser.parse_template(request)
        assert response1.success is True
        assert response1.cache_hit is False
        
        # 第二次解析（应该使用缓存）
        response2 = await parser.parse_template(request)
        assert response2.success is True
        assert response2.cache_hit is True
        
        # 验证缓存内容一致性
        assert response1.template.metadata.template_id == response2.template.metadata.template_id
    
    @pytest.mark.asyncio
    async def test_error_handling(self, parser):
        """测试错误处理"""
        # 测试无效文件格式
        request = TemplateParseRequest(
            template_content=b"invalid binary content",
            file_format="unknown_format",
            use_ai_enhancement=False,
            use_cache=False
        )
        
        response = await parser.parse_template(request)
        
        # 应该有错误处理机制，不崩溃
        assert response is not None
        assert response.request_id is not None
        assert response.processing_time >= 0
    
    @pytest.mark.asyncio
    async def test_health_check(self, parser):
        """测试健康检查"""
        health = await parser.health_check()
        
        assert health is not None
        assert "service" in health
        assert "status" in health
        assert "unstructured_available" in health
        assert "langchain_available" in health
        assert "field_rules_count" in health
        assert "cache_size" in health
        assert "config" in health
        assert "error_handler" in health
        assert "recent_errors" in health
        assert "recent_performance" in health
    
    def test_error_handler_initialization(self):
        """测试错误处理器初始化"""
        error_handler = GJB438CErrorHandler()
        
        assert error_handler is not None
        assert error_handler.errors == []
        assert error_handler.metrics == []
        assert error_handler.logs == []
        assert error_handler.error_strategies is not None
        assert len(error_handler.error_strategies) > 0
    
    def test_error_categorization(self):
        """测试错误分类"""
        error_handler = GJB438CErrorHandler()
        
        # 测试不同类型的错误分类
        test_cases = [
            (ValueError("validation failed"), ErrorCategory.VALIDATION),
            (FileNotFoundError("file not found"), ErrorCategory.FILE_SYSTEM),
            (ConnectionError("connection failed"), ErrorCategory.NETWORK),
            (ImportError("module not found"), ErrorCategory.CONFIGURATION),
            (MemoryError("out of memory"), ErrorCategory.MEMORY),
            (TimeoutError("operation timeout"), ErrorCategory.TIMEOUT),
        ]
        
        for exception, expected_category in test_cases:
            category = error_handler.categorize_error(exception)
            assert category == expected_category, f"异常: {exception}, 期望类别: {expected_category}, 实际类别: {category}"
    
    def test_error_severity_determination(self):
        """测试错误严重程度确定"""
        error_handler = GJB438CErrorHandler()
        
        # 测试不同严重程度的错误
        test_cases = [
            (ValueError("minor error"), ErrorSeverity.LOW),
            (UserWarning("warning message"), ErrorSeverity.MEDIUM),
            (RuntimeError("serious error"), ErrorSeverity.HIGH),
            (MemoryError("critical error"), ErrorSeverity.CRITICAL),
        ]
        
        for exception, expected_severity in test_cases:
            category = error_handler.categorize_error(exception)
            severity = error_handler.determine_severity(exception, category)
            # 修复枚举比较
            assert severity.value == expected_severity.value, f"异常: {exception}, 期望严重程度: {expected_severity.value}, 实际严重程度: {severity.value}"
    
    def test_performance_monitoring(self):
        """测试性能监控"""
        error_handler = GJB438CErrorHandler()
        
        # 开始监控
        monitor_id = error_handler.start_performance_monitoring("test_operation", "test_123")
        assert monitor_id is not None
        assert monitor_id.startswith("perf_test_123_")
        
        # 模拟一些处理时间
        import time
        time.sleep(0.1)
        
        # 结束监控
        metric = error_handler.end_performance_monitoring(monitor_id, True)
        
        assert metric is not None
        assert metric.operation_type == "test_operation"
        assert metric.operation_id == "test_123"
        assert metric.duration >= 0.1
        assert metric.success is True
        assert metric.metric_id == monitor_id
    
    def test_error_statistics(self):
        """测试错误统计"""
        error_handler = GJB438CErrorHandler()
        
        # 模拟添加一些错误
        import asyncio
        from datetime import timedelta
        
        now = datetime.utcnow()
        
        # 创建一些测试错误
        error1 = asyncio.create_task(error_handler.handle_error(
            ValueError("test error 1"),
            {"operation": "test1"},
            "test_1"
        ))
        error2 = asyncio.create_task(error_handler.handle_error(
            RuntimeError("test error 2"),
            {"operation": "test2"},
            "test_2"
        ))
        
        # 等待错误处理完成
        asyncio.run(error1)
        asyncio.run(error2)
        
        # 获取统计信息
        stats = error_handler.get_error_statistics(hours=24)
        
        assert "total_errors" in stats
        assert "by_severity" in stats
        assert "by_category" in stats
        assert "by_type" in stats
        assert "resolved_count" in stats
        assert "unresolved_count" in stats
        assert "resolution_rate" in stats
        assert stats["total_errors"] >= 2
    
    def test_performance_statistics(self):
        """测试性能统计"""
        error_handler = GJB438CErrorHandler()
        
        # 模拟添加一些性能指标
        monitor_id1 = error_handler.start_performance_monitoring("op1", "test_1")
        monitor_id2 = error_handler.start_performance_monitoring("op2", "test_2")
        
        # 结束监控
        metric1 = error_handler.end_performance_monitoring(monitor_id1, True)
        metric2 = error_handler.end_performance_monitoring(monitor_id2, False)
        
        # 获取统计信息
        stats = error_handler.get_performance_statistics(hours=24)
        
        assert "total_operations" in stats
        assert "successful_operations" in stats
        assert "failed_operations" in stats
        assert "success_rate" in stats
        assert "by_operation_type" in stats
        assert "performance" in stats
        assert stats["total_operations"] >= 2
        assert stats["successful_operations"] >= 1
        assert stats["failed_operations"] >= 1
    
    def test_health_status(self):
        """测试健康状态"""
        error_handler = GJB438CErrorHandler()
        
        health = error_handler.get_health_status()
        
        assert "health_score" in health
        assert "status" in health
        assert "recent_errors" in health
        assert "recent_performance" in health
        assert "data_points" in health
        
        assert 0 <= health["health_score"] <= 100
        assert health["status"] in ["healthy", "degraded", "unhealthy"]


class TestGJB438CLangChainAgent:
    """GJB438C LangChain代理测试类"""
    
    @pytest.fixture
    def agent(self):
        """创建代理实例"""
        try:
            return GJB438CLangChainAgent()
        except Exception as e:
            pytest.skip(f"LangChain代理初始化失败: {e}")
    
    def test_agent_initialization(self, agent):
        """测试代理初始化"""
        assert agent is not None
        assert agent.agents is not None
        assert agent.tools is not None
        assert len(agent.agents) > 0
        assert len(agent.tools) > 0
    
    def test_agent_status(self, agent):
        """测试代理状态"""
        status = agent.get_agent_status()
        
        assert status is not None
        assert "total_agents" in status
        assert "available_agents" in status
        assert "unavailable_agents" in status
        assert "tools_count" in status
        assert status["total_agents"] >= 0


# 集成测试类
class TestGJB438CIntegration:
    """GJB438C集成测试类"""
    
    @pytest.mark.asyncio
    async def test_full_pipeline(self):
        """测试完整的处理流水线"""
        # 创建解析器
        config = TemplateParserConfig(
            enable_ai_enhancement=False,  # 避免外部依赖
            enable_cache=True,
            strategy="hi_res"
        )
        parser = GJB438CTemplateParser(config)
        
        # 创建测试内容
        test_content = """
        GJB438C集成测试文档
        
        文档信息：
        标题：【文档标题】
        编号：{文档编号}
        版本：{文档版本}
        
        技术要求：
        1. 硬件要求
           - CPU：$CPU型号$
           - 内存：____GB
           - 存储：____GB
        
        2. 软件要求
           - 操作系统：{操作系统}
           - 数据库：{数据库类型}
        
        测试表格：
        | 测试项 | 要求值 | 实际值 |
        |---------|--------|--------|
        | 响应时间 | <100ms | ____ |
        | 吞吐量 | >1000TPS | ____ |
        """
        
        # 执行解析
        request = TemplateParseRequest(
            template_content=test_content,
            file_format="txt",
            use_ai_enhancement=False,
            use_cache=True,
            options={
                "template_name": "集成测试模板",
                "template_type": "integration_test"
            }
        )
        
        response = await parser.parse_template(request)
        
        # 验证响应
        assert response.success is True
        assert response.template is not None
        
        template = response.template
        assert len(template.fields) >= 1  # 至少应该识别到1个字段
        assert len(template.tables) >= 1  # 至少应该识别到1个表格
        assert len(template.elements) >= 1  # 至少应该有1个元素
        
        # 验证字段类型多样性
        field_types = set(field.field_type for field in template.fields)
        assert FieldType.STRING in field_types
        
        # 验证缓存功能
        response2 = await parser.parse_template(request)
        assert response2.cache_hit is True
        
        # 验证健康检查
        health = await parser.health_check()
        assert health["status"] in ["healthy", "degraded"]
        assert health["recent_errors"]["total_errors"] >= 0


# 性能测试类
class TestGJB438CPerformance:
    """GJB438C性能测试类"""
    
    @pytest.mark.asyncio
    async def test_large_document_parsing(self):
        """测试大文档解析性能"""
        # 创建大文档内容
        large_content = """
        GJB438C大文档性能测试
        
        """ + "这是一个很长的文档内容。" * 1000 + """
        
        字段列表：
        """ + "\n".join(f"字段{i}：{{字段{i}}}" for i in range(100)) + """
        
        表格数据：
        """ + "\n".join(f"""
        | 列{i} | 数据{i} | 说明{i} |
        |-----|-------|-------|
        | 值{i} | 数据{i} | 说明{i} |
        """ for i in range(50))
        
        config = TemplateParserConfig(
            enable_ai_enhancement=False,
            enable_cache=False,
            timeout=60  # 60秒超时
        )
        parser = GJB438CTemplateParser(config)
        
        request = TemplateParseRequest(
            template_content=large_content,
            file_format="txt",
            use_ai_enhancement=False,
            use_cache=False
        )
        
        start_time = datetime.utcnow()
        response = await parser.parse_template(request)
        end_time = datetime.utcnow()
        
        # 验证性能
        processing_time = (end_time - start_time).total_seconds()
        assert processing_time < 30.0, f"处理时间过长: {processing_time}秒"
        assert response.success is True
        
        # 验证结果质量
        assert len(response.template.fields) >= 50  # 至少应该识别到50个字段
        assert response.processing_time > 0
    
    @pytest.mark.asyncio
    async def test_concurrent_parsing(self):
        """测试并发解析性能"""
        config = TemplateParserConfig(
            enable_ai_enhancement=False,
            enable_cache=True,
            max_concurrent_tasks=5
        )
        parser = GJB438CTemplateParser(config)
        
        # 创建多个解析任务
        test_contents = [
            f"测试文档{i}：字段{{field{i}}}：值{i}" for i in range(10)
        ]
        
        requests = [
            TemplateParseRequest(
                template_content=content,
                file_format="txt",
                use_ai_enhancement=False,
                use_cache=True
            )
            for content in test_contents
        ]
        
        # 并发执行
        start_time = datetime.utcnow()
        tasks = [parser.parse_template(req) for req in requests]
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        end_time = datetime.utcnow()
        
        # 验证并发性能
        processing_time = (end_time - start_time).total_seconds()
        assert processing_time < 60.0, f"并发处理时间过长: {processing_time}秒"
        
        # 验证所有响应都成功
        successful_responses = [r for r in responses if isinstance(r, TemplateParseResponse) and r.success]
        assert len(successful_responses) >= 8, f"成功的响应太少: {len(successful_responses)}/10"


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v", "--tb=short"])