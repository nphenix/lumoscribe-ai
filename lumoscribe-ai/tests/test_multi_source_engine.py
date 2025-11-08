"""
测试多源内容收集引擎
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from services.gjb438c.multi_source_content_engine import (
    MultiSourceContentEngine,
    ContentRequest,
    DataSourceType
)

def test_multi_source_engine():
    """测试多源内容引擎"""
    print("=== 多源内容收集引擎测试 ===")
    
    # 初始化引擎
    engine = MultiSourceContentEngine()
    
    # 测试内容请求
    test_requests = [
        ContentRequest(
            template_field="系统架构描述",
            field_type="system_architecture",
            context={
                "project_name": "Lumoscribe AI",
                "system_type": "AI文档处理平台"
            },
            priority_sources=engine.get_priority_sources("system_architecture"),
            max_length=500
        ),
        ContentRequest(
            template_field="软件接口设计",
            field_type="api_interface",
            context={
                "project_name": "Lumoscribe AI",
                "module": "文档处理服务"
            },
            priority_sources=engine.get_priority_sources("implementation_details"),
            max_length=400
        ),
        ContentRequest(
            template_field="数据存储方案",
            field_type="database_design",
            context={
                "project_name": "Lumoscribe AI",
                "data_type": "文档和向量数据"
            },
            priority_sources=engine.get_priority_sources("technical_standards"),
            max_length=300
        )
    ]
    
    # 测试每个请求
    for i, request in enumerate(test_requests, 1):
        print(f"\n--- 测试请求 {i}: {request.template_field} ---")
        print(f"字段类型: {request.field_type}")
        print(f"优先级数据源: {[s.value for s in request.priority_sources]}")
        
        # 收集内容
        sources = engine.collect_content(request)
        
        print(f"收集到 {len(sources)} 个内容源:")
        for source in sources:
            print(f"  - {source.source_type.value}: 置信度={source.confidence:.2f}, 长度={len(source.content)}")
        
        # 融合内容
        if sources:
            fused_content = engine.fuse_content(sources, request)
            print(f"融合后内容长度: {len(fused_content)}")
            print(f"融合内容预览: {fused_content[:100]}...")
        else:
            print("未收集到有效内容")
    
    print("\n=== 测试完成 ===")

def test_llm_integration():
    """测试LLM集成（需要API密钥）"""
    print("\n=== LLM集成测试 ===")
    
    engine = MultiSourceContentEngine()
    
    # 检查环境变量中的API密钥
    zhipu_key = os.getenv("ZHIPU_API_KEY")
    kat_key = os.getenv("KAT_API_KEY")
    
    if zhipu_key or kat_key:
        print("发现API密钥，初始化LLM模型...")
        engine.init_llm_models(zhipu_key, kat_key)
        
        # 测试LLM内容生成
        request = ContentRequest(
            template_field="软件质量保证措施",
            field_type="quality_assurance",
            context={"project_name": "Lumoscribe AI"},
            priority_sources=[DataSourceType.LLM_KNOWLEDGE],
            max_length=300
        )
        
        sources = engine.collect_content(request)
        if sources:
            print(f"LLM生成内容: {sources[0].content}")
        else:
            print("LLM内容生成失败")
    else:
        print("未找到API密钥，跳过LLM测试")
        print("提示：设置环境变量 ZHIPU_API_KEY 和/或 KAT_API_KEY 来启用LLM功能")

if __name__ == "__main__":
    test_multi_source_engine()
    test_llm_integration()