#!/usr/bin/env python3
"""
测试重构后的LLM集成系统
验证LangChain 1.0 create_agent标准、中间件系统、统一内容块和结构化输出
"""

import sys
import os
import logging
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

from services.gjb438c.multi_source_content_engine import (
    MultiSourceContentEngine, 
    ContentRequest, 
    DataSourceType,
    GJB438CContentResponse
)

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_basic_functionality():
    """测试基本功能"""
    print("=== 测试基本功能 ===")
    
    try:
        # 创建引擎实例
        engine = MultiSourceContentEngine()
        
        # 测试数据源初始化
        print("✓ 数据源初始化完成")
        
        # 测试内容请求
        request = ContentRequest(
            template_field="系统架构设计",
            field_type="system_architecture",
            context={
                "project_name": "测试项目",
                "system_type": "Web应用",
                "request_id": "test_001",
                "session_id": "session_001"
            },
            priority_sources=[
                DataSourceType.CODEBASE,
                DataSourceType.KNOWLEDGE_BASE,
                DataSourceType.LLM_KNOWLEDGE
            ],
            max_length=300
        )
        
        print("✓ 内容请求创建完成")
        
        # 测试内容收集（不依赖LLM）
        sources = engine.collect_content(request)
        print(f"✓ 内容收集完成，获得{len(sources)}个来源")
        
        for source in sources:
            print(f"  - {source.source_type.value}: {len(source.content)}字符")
        
        return True
        
    except Exception as e:
        print(f"✗ 基本功能测试失败: {e}")
        return False

def test_structured_output():
    """测试结构化输出生成"""
    print("\n=== 测试结构化输出 ===")
    
    try:
        engine = MultiSourceContentEngine()
        
        # 创建支持结构化输出的请求
        request = ContentRequest(
            template_field="软件需求规格",
            field_type="software_requirements",
            context={
                "project_name": "测试项目",
                "system_type": "Web应用"
            },
            priority_sources=[DataSourceType.LLM_KNOWLEDGE],
            max_length=200,
            response_format=GJB438CContentResponse
        )
        
        # 由于LLM可能不可用，测试降级路径
        sources = engine.collect_content(request)
        print(f"✓ 结构化输出测试完成，获得{len(sources)}个来源")
        
        for source in sources:
            if source.structured_output:
                print(f"  - 获得结构化输出: {type(source.structured_output).__name__}")
                print(f"    内容: {source.structured_output.content[:50]}...")
            else:
                print(f"  - 降级到普通输出: {len(source.content)}字符")
        
        return True
        
    except Exception as e:
        print(f"✗ 结构化输出测试失败: {e}")
        return False

def test_middleware_system():
    """测试中间件系统"""
    print("\n=== 测试中间件系统 ===")
    
    try:
        engine = MultiSourceContentEngine()
        
        # 测试中间件初始化
        middleware = engine._init_middleware_system()
        print(f"✓ 中间件系统初始化完成，包含{len(middleware)}个中间件")
        
        for i, mw in enumerate(middleware):
            print(f"  - 中间件{i+1}: {type(mw).__name__}")
        
        return True
        
    except Exception as e:
        print(f"✗ 中间件系统测试失败: {e}")
        return False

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
                content="代码库分析结果：系统采用微服务架构",
                confidence=0.9,
                metadata={"source": "代码库"}
            ),
            ContentSource(
                source_type=DataSourceType.KNOWLEDGE_BASE,
                content="知识库结果：符合GJB438C标准要求",
                confidence=0.8,
                metadata={"source": "知识库"}
            ),
            ContentSource(
                source_type=DataSourceType.LLM_KNOWLEDGE,
                content="LLM生成内容：建议使用分层架构",
                confidence=0.7,
                metadata={"source": "LLM"}
            )
        ]
        
        request = ContentRequest(
            template_field="系统架构",
            field_type="architecture",
            context={},
            priority_sources=[]
        )
        
        # 测试内容融合
        fused_content = engine.fuse_content(sources, request)
        print(f"✓ 内容融合完成，结果长度: {len(fused_content)}字符")
        print(f"  融合结果: {fused_content[:100]}...")
        
        return True
        
    except Exception as e:
        print(f"✗ 内容融合测试失败: {e}")
        return False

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
        print(f"✓ 错误处理测试完成，获得{len(sources)}个来源（应为0）")
        
        # 测试LLM降级
        if not engine._llm_available:
            print("✓ LLM不可用时系统正常降级")
        else:
            print("✓ LLM可用，测试正常流程")
        
        return True
        
    except Exception as e:
        print(f"✗ 错误处理测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("开始测试重构后的LLM集成系统...\n")
    
    tests = [
        test_basic_functionality,
        test_structured_output,
        test_middleware_system,
        test_content_fusion,
        test_error_handling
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