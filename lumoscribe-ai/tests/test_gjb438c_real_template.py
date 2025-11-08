#!/usr/bin/env python3
"""
GJB438C模板解析器 - 真实模板测试
使用真实的GJB438C模板文件进行测试
"""

import pytest
import asyncio
from pathlib import Path
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.gjb438c_template_parser import GJB438CTemplateParser
from core.models.gjb438c_models import TemplateParseRequest


class TestGJB438CRealTemplate:
    """GJB438C真实模板测试类"""
    
    @pytest.fixture
    def parser(self):
        """创建解析器实例"""
        return GJB438CTemplateParser()
    
    @pytest.fixture
    def real_template_path(self):
        """真实模板文件路径"""
        template_dir = Path("E:/Lumoscribe AI/references/datasets/GJB438C 全套模版（共34份）")
        return template_dir / "软件研制任务书-438c.docx"
    
    @pytest.mark.asyncio
    async def test_parse_real_gjb438c_template(self, parser, real_template_path):
        """测试解析真实的GJB438C模板"""
        if not real_template_path.exists():
            pytest.skip(f"模板文件不存在: {real_template_path}")
        
        # 读取模板文件
        with open(real_template_path, 'rb') as f:
            template_content = f.read()
        
        request = TemplateParseRequest(
            template_content=template_content,
            file_format="docx",
            use_ai_enhancement=False,  # 先不使用AI增强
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
        assert template.elements is not None
        assert template.fields is not None
        
        # 验证至少识别到一些元素
        assert len(template.elements) > 0, "应该识别到文档元素"
        
        # 验证字段识别（可能有也可能没有字段）
        print(f"识别到 {len(template.fields)} 个字段")
        print(f"识别到 {len(template.elements)} 个元素")
        
        # 打印识别到的字段
        if template.fields:
            for field in template.fields:
                # 修复枚举类型问题
                field_type_value = field.field_type.value if hasattr(field.field_type, 'value') else str(field.field_type)
                print(f"字段: {field.field_name} ({field_type_value})")
                # 添加调试信息
                print(f"  - field_type类型: {type(field.field_type)}")
                print(f"  - field_id: {field.field_id}")
                print(f"  - confidence_score: {field.confidence_score}")
        
        # 打印识别到的元素类型
        element_types = {}
        for element in template.elements:
            # 修复枚举类型问题
            elem_type = element.element_type.value if hasattr(element.element_type, 'value') else str(element.element_type)
            element_types[elem_type] = element_types.get(elem_type, 0) + 1
        
        print("元素类型分布:")
        for elem_type, count in element_types.items():
            print(f"  {elem_type}: {count}")
        
        # 验证处理指标 - 修复属性访问问题
        if hasattr(template, 'processing_metrics') and template.processing_metrics:
            assert template.processing_metrics.processing_time > 0
            assert template.processing_metrics.elements_count > 0


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v", "-s"])