#!/usr/bin/env python3
"""
LangChain 1.0 多模型支持演示脚本

演示如何在运行时动态切换不同的LLM模型提供者
"""

import asyncio
import json
from datetime import datetime
from core.integrations.langchain import (
    DynamicModelRouter,
    create_document_generation_chain,
    get_model_info
)


async def demonstrate_multimodal_routing():
    """演示多模型路由功能"""
    print("🚀 LangChain 1.0 多模型支持演示")
    print("=" * 50)
    
    # 创建动态模型路由器
    router = DynamicModelRouter()
    
    # 1. 显示当前模型信息
    print("\n📄 当前模型信息:")
    model_info = router.get_model_info()
    print(json.dumps(model_info, indent=2, ensure_ascii=False))
    
    # 2. 演示动态模型切换
    print("\n🔄 动态模型切换演示:")
    
    # 演示Ollama多模型切换（同一提供者下的不同模型）
    print("\n🔄 Ollama多模型切换演示:")
    
    ollama_models = [
        {
            'name': 'Llama 3.2 3B',
            'model': 'llama3.2:3b'
        },
        {
            'name': 'Llama 3.2 1B',
            'model': 'llama3.2:1b'
        },
        {
            'name': 'Mistral 7B',
            'model': 'mistral:7b'
        },
        {
            'name': 'Gemma 2 9B',
            'model': 'gemma2:9b'
        }
    ]
    
    for model_info in ollama_models:
        print(f"\n--- 切换到 {model_info['name']} ---")
        
        # 切换到不同的Ollama模型
        success = await router.switch_model('ollama', {
            'model': model_info['model'],
            'api_base': 'http://localhost:11434/v1'
        })
        
        if success:
            print(f"✅ 成功切换到 {model_info['name']}")
            
            # 显示切换后的模型信息
            current_info = router.get_model_info()
            print(f"📊 当前模型: {current_info['model']}")
            print(f"🔧 提供者: {current_info['provider']}")
        else:
            print(f"❌ 切换到 {model_info['name']} 失败（可能需要先下载模型）")
    
    # 3. 演示文档生成链
    print("\n📝 文档生成链演示:")
    
    test_requirements = """
    请生成一个关于人工智能发展趋势的报告，要求包含以下内容：
    1. 当前AI技术的主要发展方向
    2. 未来3-5年的技术趋势预测
    3. 对企业和个人的影响分析
    """
    
    # 使用当前配置创建文档生成链
    chain = create_document_generation_chain()
    print(f"使用模型: {router.get_model_info()['model']}")
    print("正在生成文档...")
    
    try:
        # 注意：这里只是演示链的创建，实际调用需要有效的API密钥
        result = "文档生成链已成功创建（演示模式）"
        print(f"✅ 文档生成链创建成功")
        print(f"📋 结果: {result}")
    except Exception as e:
        print(f"⚠️  生成过程中遇到预期的API错误（演示模式）: {e}")
        print("💡 这是正常的，因为我们使用的是测试配置")
    
    # 4. 显示支持的模型提供者
    print("\n🎯 支持的模型提供者:")
    model_info = router.get_model_info()
    for i, provider in enumerate(model_info['supported_providers'], 1):
        print(f"{i}. {provider.upper()}")
    
    print("\n🎉 演示完成！")
    print("\n📋 使用说明:")
    print("1. 通过环境变量 LLM_PROVIDER 设置默认提供者")
    print("2. 通过 DynamicModelRouter.switch_model() 动态切换")
    print("3. 支持 OpenAI、Anthropic、Ollama 三种提供者")
    print("4. 所有配置都可以通过环境变量进行管理")


async def demonstrate_environment_configuration():
    """演示环境配置"""
    print("\n🔧 环境配置演示")
    print("=" * 30)
    
    print("\n推荐的环境变量配置:")
    env_config = {
        "# 模型提供者选择": "",
        "LLM_PROVIDER": "ollama",  # openai/anthropic/ollama
        "# OpenAI配置": "",
        "OPENAI_API_KEY": "your-openai-api-key",
        "OPENAI_API_BASE": "https://api.openai.com/v1",
        "OPENAI_MODEL": "gpt-4o",
        "# Ollama配置": "",
        "OLLAMA_API_BASE": "http://localhost:11434/v1",
        "OLLAMA_MODEL": "llama3.2:3b",
        "# Anthropic配置": "",
        "ANTHROPIC_API_KEY": "your-anthropic-api-key",
        "ANTHROPIC_API_BASE": "https://api.anthropic.com/v1",
        "ANTHROPIC_MODEL": "claude-3-haiku-20240307",
        "# 通用配置": "",
        "LLM_TEMPERATURE": "0.7",
        "LLM_MAX_TOKENS": "4096"
    }
    
    for key, value in env_config.items():
        if key.startswith("#"):
            print(f"{key}")
        else:
            print(f"{key}={value}")


async def main():
    """主函数"""
    try:
        # 运行多模型路由演示
        await demonstrate_multimodal_routing()
        
        # 运行环境配置演示
        await demonstrate_environment_configuration()
        
        print("\n" + "=" * 50)
        print("✨ 演示脚本执行完成！")
        print("📖 更多信息请查看项目文档和配置文件")
        
    except KeyboardInterrupt:
        print("\n⚠️  演示被用户中断")
    except Exception as e:
        print(f"\n❌ 演示过程中发生错误: {e}")


if __name__ == "__main__":
    asyncio.run(main())