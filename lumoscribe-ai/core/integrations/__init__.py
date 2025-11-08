#!/usr/bin/env python3
"""
Lumoscribe AI - LangChain集成模块初始化
提供向量化与嵌入模型的集成支持
"""

from .langchain import (
    # 核心模型创建函数
    create_chat_model,
    create_embedding_model,
    create_document_generation_chain,
    create_embedding_chain,
    
    # 动态模型路由
    DynamicModelRouter,
    
    # 基础Runnable类
    BaseLumoscribeRunnable,
    
    # 兼容性函数
    get_model_info,
    initialize_langchain_multimodal,
    
    # LangChain可用性标志
    LANGCHAIN_AVAILABLE,
    LANGCHAIN_CORE_AVAILABLE,
    OPENAI_AVAILABLE,
    OLLAMA_AVAILABLE
)

__all__ = [
    # 核心模型创建
    'create_chat_model',
    'create_embedding_model',
    'create_document_generation_chain',
    'create_embedding_chain',
    
    # 动态路由
    'DynamicModelRouter',
    
    # 基础类
    'BaseLumoscribeRunnable',
    
    # 兼容性
    'get_model_info',
    'initialize_langchain_multimodal',
    
    # 可用性标志
    'LANGCHAIN_AVAILABLE',
    'LANGCHAIN_CORE_AVAILABLE',
    'OPENAI_AVAILABLE',
    'OLLAMA_AVAILABLE'
]