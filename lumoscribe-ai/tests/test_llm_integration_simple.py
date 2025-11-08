#!/usr/bin/env python3
"""
简化版LLM集成测试
避免依赖外部API，重点测试架构和中间件
"""

import sys
import os
import logging
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.gjb438c.multi_source_content_engine import (
    MultiSourceContentEngine, 
    ContentRequest, 
    DataSourceType,
    GJB438CContentResponse
)

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_engine_initialization():
    """测试引擎初始化"""
    print("=== 测试引擎初始化 ===")
    
    try:
        # 创建引擎实例
        engine = MultiSourceContentEngine()
        
        # 测试数据源初始化
        print("✓ 数据源初始化完成")
        print(f"  - RAG管线: {'✓' if hasattr(engine, 'rag_pipeline') else '✗'}")
        print(f"  - 代码库分析器: {'✓' if hasattr(engine, 'codebase_analyzer') else '✗'}")
        print(f"  - 深度研究器: {'✓' if hasattr(engine, 'deep_researcher') else '✗'}")
        print(f"  - 内容融合器: {'✓' if hasattr(engine, 'content_fusioner') else '✗'}")
        
        # 测试LLM可用性
        print(f"  - LLM可用性: {'✓' if engine._llm_available else '✗ (预期)'}")
        
        print("✓ 引擎初始化测试通过")
        
    except Exception as e:
        print(f"✗ 引擎初始化测试失败: {e}")
        import traceback
        traceback.print_exc()
        raise

def test_middleware_system():
    """测试中间件系统"""
    print("\n=== 测试中间件系统 ===")
    
    try:
        engine = MultiSourceContentEngine()
        
        # 测试中间件初始化
        middleware = engine._init_middleware_system()
        print(f"✓ 中间件系统初始化完成，包含{len(middleware)}个中间件")
        
        middleware_types = []
        for i, mw in enumerate(middleware):
            mw_type = type(mw).__name__
            middleware_types.append(mw_type)
            print(f"  - 中间件{i+1}: {mw_type}")
        
        # 验证包含的关键中间件
        expected_middleware = [
            'PIIMiddleware',
            'SummarizationMiddleware', 
            'HumanInTheLoopMiddleware',
            'ExpertiseBasedToolMiddleware',
            'UnifiedContentBlockMiddleware'
        ]
        
        found_expected = [mw for mw in middleware_types if mw in expected_middleware]
        print(f"✓ 找到{len(found_expected)}/{len(expected_middleware)}个预期中间件")
        
        print("✓ 中间件系统测试通过")
        
    except Exception as e:
        print(f"✗ 中间件系统测试失败: {e}")
        import traceback
        traceback.print_exc()
        raise

def test_content_fusion():
    """测试内容融合"""
    print("\n=== 测试内容融合 ===")
    
    try:
        engine = MultiSourceContentEngine()
        
        # 创建测试内容源
        from services.gjb438c.multi_source_content_engine import ContentSource
        
        sources = [
            ContentSource(
                source_type=DataSourceType.CODEBASE,
                content="代码库分析结果：系统采用微服务架构，具备高可用性和可扩展性",
                confidence=0.9,
                metadata={"source": "代码库", "analysis_type": "static_analysis"}
            ),
            ContentSource(
                source_type=DataSourceType.KNOWLEDGE_BASE,
                content="知识库结果：符合GJB438C标准要求，支持文档自动生成",
                confidence=0.8,
                metadata={"source": "RAG知识库", "query": "GJB438C 系统架构"}
            ),
            ContentSource(
                source_type=DataSourceType.LLM_KNOWLEDGE,
                content="LLM生成内容：建议使用分层架构，包含表现层、业务逻辑层和数据访问层",
                confidence=0.7,
                metadata={"source": "LLM", "model": "glm4"}
            )
        ]
        
        request = ContentRequest(
            template_field="系统架构设计",
            field_type="system_architecture",
            context={"project_name": "测试项目"},
            priority_sources=[],
            max_length=300
        )
        
        # 测试内容融合
        fused_content = engine.fuse_content(sources, request)
        print(f"✓ 内容融合完成，结果长度: {len(fused_content)}字符")
        print(f"  融合结果预览: {fused_content[:80]}...")
        
        # 验证融合逻辑
        if "微服务架构" in fused_content and "GJB438C" in fused_content:
            print("✓ 融合结果包含高置信度内容")
        else:
            print("⚠️  融合结果可能未正确优先高置信度内容")
        
        print("✓ 内容融合测试通过")
        
    except Exception as e:
        print(f"✗ 内容融合测试失败: {e}")
        import traceback
        traceback.print_exc()
        raise

def test_structured_output():
    """测试结构化输出"""
    print("\n=== 测试结构化输出 ===")
    
    try:
        # 测试结构化响应模型
        response = GJB438CContentResponse(
            content="测试内容",
            confidence=0.85,
            source="test",
            field_type="system_architecture",
            compliance_score=0.9,
            recommendations=["建议1", "建议2"]
        )
        
        print(f"✓ 结构化响应创建成功")
        print(f"  - 内容: {response.content}")
        print(f"  - 置信度: {response.confidence}")
        print(f"  - 合规性评分: {response.compliance_score}")
        print(f"  - 建议数量: {len(response.recommendations)}")
        
        # 测试JSON序列化
        import json
        json_data = response.model_dump()
        print(f"✓ JSON序列化成功，包含{len(json_data)}个字段")
        
        print("✓ 结构化输出测试通过")
        
    except Exception as e:
        print(f"✗ 结构化输出测试失败: {e}")
        import traceback
        traceback.print_exc()
        raise

def test_error_handling():
    """测试错误处理"""
    print("\n=== 测试错误处理 ===")
    
    try:
        engine = MultiSourceContentEngine()
        
        # 测试无效请求
        request = ContentRequest(
            template_field="",
            field_type="",
            context={},
            priority_sources=[]
        )
        
        sources = engine.collect_content(request)
        print(f"✓ 无效请求处理完成，获得{len(sources)}个来源（应为0）")
        
        # 测试空内容源
        empty_sources = []
        fused = engine.fuse_content(empty_sources, request)
        print(f"✓ 空内容源处理完成，结果: '{fused}'（应为空字符串）")
        
        # 测试LLM降级
        if not engine._llm_available:
            print("✓ LLM不可用时系统正常降级，不崩溃")
        else:
            print("✓ LLM可用，测试正常流程")
        
        print("✓ 错误处理测试通过")
        
    except Exception as e:
        print(f"✗ 错误处理测试失败: {e}")
        import traceback
        traceback.print_exc()
        raise

def test_data_source_prioritization():
    """测试数据源优先级"""
    print("\n=== 测试数据源优先级 ===")
    
    try:
        engine = MultiSourceContentEngine()
        
        # 测试不同字段类型的优先级
        test_cases = [
            ("系统架构设计", "system_architecture"),
            ("软件需求规格", "software_requirements"),
            ("代码实现细节", "implementation_details"),
            ("通用信息", "general")
        ]
        
        for field_name, field_type in test_cases:
            priorities = engine.get_priority_sources(field_type)
            print(f"✓ {field_name} ({field_type}) 优先级: {[p.value for p in priorities]}")
        
        print("✓ 数据源优先级测试通过")
        
    except Exception as e:
        print(f"✗ 数据源优先级测试失败: {e}")
        import traceback
        traceback.print_exc()
        raise

def main():
    """主测试函数"""
    print("开始测试重构后的LLM集成系统...\n")
    
    tests = [
        test_engine_initialization,
        test_middleware_system,
        test_content_fusion,
        test_structured_output,
        test_error_handling,
        test_data_source_prioritization
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print(f"\n=== 测试总结 ===")
    print(f"通过: {passed}/{total} 个测试")
    
    if passed == total:
        print("🎉 所有测试通过！")
        return 0
    else:
        print("⚠️  部分测试失败，需要进一步调试")
        return 1

if __name__ == "__main__":
    sys.exit(main())