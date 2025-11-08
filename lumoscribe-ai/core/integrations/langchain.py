#!/usr/bin/env python3
"""
Lumoscribe AI - LangChain 1.0集成模块
基于Phase 1架构设计的多模型支持实现
"""

import os
import json
import logging
from datetime import datetime
from typing import Any, Dict, Optional, Callable
try:
    from langchain_core.runnables import Runnable, RunnableConfig, RunnableLambda, RunnableParallel, RunnablePassthrough
    LANGCHAIN_CORE_AVAILABLE = True
except ImportError:
    # 如果LangChain core不可用，提供占位符实现
    Runnable = object
    RunnableConfig = dict
    RunnableLambda = object
    RunnableParallel = object
    RunnablePassthrough = object
    LANGCHAIN_CORE_AVAILABLE = False

# 尝试导入OpenAI组件，但不强制要求
try:
    from langchain_openai import ChatOpenAI
    from langchain_core.prompts import ChatPromptTemplate
    from langchain_core.callbacks import BaseCallbackHandler
    from langchain_core.exceptions import LangChainError
    OPENAI_AVAILABLE = True
except ImportError:
    # 如果OpenAI组件不可用，提供占位符实现
    ChatOpenAI = object
    ChatPromptTemplate = object
    BaseCallbackHandler = object
    LangChainError = Exception
    OPENAI_AVAILABLE = False

# 尝试导入Ollama组件
try:
    from langchain_ollama import ChatOllama
    OLLAMA_AVAILABLE = True
except ImportError:
    # 如果Ollama组件不可用，提供占位符实现
    ChatOllama = object
    OLLAMA_AVAILABLE = False

# 设置整体可用性标志
LANGCHAIN_AVAILABLE = LANGCHAIN_CORE_AVAILABLE
from ..config import settings
from ..exceptions.base import LumoscribeException as LumoscribeLangChainError

def initialize_langchain_multimodal():
    """多模型支持环境初始化LangChain 1.0"""
    # 禁用所有云端服务（离线模式）
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
    os.environ["LANGSMITH_TRACING_V2"] = "false"
    os.environ["LANGCHAIN_API_KEY"] = ""
    os.environ["LANGCHAIN_ENDPOINT"] = ""
    
    # 启用本地日志记录
    logging.basicConfig(level=logging.INFO)
    print(f"[OK] LangChain 1.0 已初始化为多模型支持模式")
    print(f"   当前模型提供者: {settings.LLM_PROVIDER}")

class LocalTracingCallback(BaseCallbackHandler):
    """本地追踪回调处理器"""
    
    def __init__(self, trace_dir: str = None):
        self.trace_dir = trace_dir or settings.LOCAL_TRACE_DIR
        self.logger = logging.getLogger(__name__)
        self._ensure_trace_dir()
    
    def _ensure_trace_dir(self):
        """确保追踪目录存在"""
        if not os.path.exists(self.trace_dir):
            os.makedirs(self.trace_dir, exist_ok=True)
    
    def on_chain_start(self, serialized, inputs, **kwargs):
        """链开始执行"""
        self.logger.info(f"Chain started: {serialized.get('name', 'unknown')}")
        self._log_event({
            "event": "chain_start",
            "chain_name": serialized.get('name', 'unknown'),
            "inputs": str(inputs)[:200] + "..." if len(str(inputs)) > 200 else str(inputs),
            "timestamp": datetime.now().isoformat()
        })
    
    def on_llm_start(self, serialized, prompts, **kwargs):
        """LLM开始执行"""
        self.logger.info(f"LLM started: {serialized.get('name', 'unknown')}")
        self._log_event({
            "event": "llm_start",
            "model": serialized.get('name', 'unknown'),
            "prompts_count": len(prompts),
            "timestamp": datetime.now().isoformat()
        })
    
    def on_chain_end(self, outputs, **kwargs):
        """链结束执行"""
        self.logger.info(f"Chain ended with output type: {type(outputs)}")
        self._log_event({
            "event": "chain_end",
            "output_type": str(type(outputs)),
            "timestamp": datetime.now().isoformat()
        })
    
    def on_chain_error(self, error, **kwargs):
        """链执行错误"""
        self.logger.error(f"Chain error: {error}")
        self._log_event({
            "event": "chain_error",
            "error": str(error),
            "timestamp": datetime.now().isoformat()
        })
    
    def _log_event(self, data: dict):
        """将事件写入本地文件"""
        try:
            log_file = os.path.join(
                self.trace_dir,
                f"trace_{datetime.now().strftime('%Y%m%d')}.log"
            )
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(data, ensure_ascii=False) + '\n')
        except Exception as e:
            self.logger.error(f"Failed to write trace log: {e}")

def create_chat_model(provider: str = None, model_config: Dict[str, Any] = None):
    """根据配置创建对应的聊天模型"""
    logger = logging.getLogger(__name__)
    provider = provider or settings.LLM_PROVIDER.lower()
    
    # 模型配置默认值
    config = model_config or {}
    temperature = config.get('temperature', settings.LLM_TEMPERATURE)
    max_tokens = config.get('max_tokens', settings.LLM_MAX_TOKENS)
    
    if provider == "openai":
        # 使用OpenAI兼容API
        try:
            return ChatOpenAI(
                model=config.get('model', settings.OPENAI_MODEL),
                openai_api_key=config.get('api_key', settings.OPENAI_API_KEY),
                openai_api_base=config.get('api_base', settings.OPENAI_API_BASE),
                temperature=temperature,
                max_tokens=max_tokens
            )
        except Exception as e:
            logger.error(f"OpenAI模型创建失败: {e}")
            return _create_placeholder_model(str(e))
    elif provider == "ollama":
        # 使用Ollama专用模型
        try:
            # 检查Ollama组件是否可用
            if not OLLAMA_AVAILABLE:
                raise ImportError("ChatOllama组件不可用")
            
            return ChatOllama(
                model=config.get('model', settings.OLLAMA_MODEL),
                temperature=temperature,
                max_tokens=max_tokens,
                base_url=config.get('api_base', settings.OLLAMA_API_BASE)
            )
        except Exception as e:
            logger.error(f"Ollama模型创建失败: {e}")
            return _create_placeholder_model(str(e))
    else:
        # 默认使用Ollama
        try:
            # 检查Ollama组件是否可用
            if not OLLAMA_AVAILABLE:
                raise ImportError("ChatOllama组件不可用")
            
            return ChatOllama(
                model=settings.OLLAMA_MODEL,
                temperature=settings.LLM_TEMPERATURE,
                max_tokens=settings.LLM_MAX_TOKENS,
                base_url=settings.OLLAMA_API_BASE
            )
        except Exception as e:
            logger.error(f"默认模型创建失败: {e}")
            return _create_placeholder_model(str(e))


def create_embedding_model(provider: str = None, model_config: Dict[str, Any] = None):
    """根据配置创建对应的嵌入模型"""
    import logging
    logger = logging.getLogger(__name__)
    
    # 尝试导入嵌入模型组件
    try:
        from langchain_openai import OpenAIEmbeddings
        OPENAI_EMBEDDINGS_AVAILABLE = True
    except ImportError:
        OPENAI_EMBEDDINGS_AVAILABLE = False
    
    try:
        from langchain_community.embeddings import OllamaEmbeddings
        OLLAMA_EMBEDDINGS_AVAILABLE = True
    except ImportError:
        OLLAMA_EMBEDDINGS_AVAILABLE = False
    
    provider = provider or settings.LLM_PROVIDER.lower()
    
    # 模型配置默认值
    config = model_config or {}
    api_key = config.get('api_key', settings.OPENAI_API_KEY)
    api_base = config.get('api_base', settings.OPENAI_API_BASE)
    
    if provider == "openai":
        # 使用OpenAI嵌入模型
        try:
            if not OPENAI_EMBEDDINGS_AVAILABLE:
                raise ImportError("OpenAIEmbeddings组件不可用")
            
            return OpenAIEmbeddings(
                model=config.get('embedding_model', settings.OPENAI_EMBEDDING_MODEL),
                openai_api_key=api_key,
                openai_api_base=api_base,
                dimensions=config.get('dimensions', 1536)  # text-embedding-3-large默认维度
            )
        except Exception as e:
            logger.error(f"OpenAI嵌入模型创建失败: {e}")
            return _create_placeholder_embeddings(str(e))
    elif provider == "ollama":
        # 使用Ollama嵌入模型
        try:
            if not OLLAMA_EMBEDDINGS_AVAILABLE:
                raise ImportError("OllamaEmbeddings组件不可用")
            
            return OllamaEmbeddings(
                model=config.get('embedding_model', settings.OLLAMA_EMBEDDING_MODEL),
                base_url=config.get('api_base', settings.OLLAMA_API_BASE)
            )
        except Exception as e:
            logger.error(f"Ollama嵌入模型创建失败: {e}")
            return _create_placeholder_embeddings(str(e))
    else:
        # 默认使用Ollama嵌入模型
        try:
            if not OLLAMA_EMBEDDINGS_AVAILABLE:
                raise ImportError("OllamaEmbeddings组件不可用")
            
            return OllamaEmbeddings(
                model=settings.OLLAMA_EMBEDDING_MODEL,
                base_url=settings.OLLAMA_API_BASE
            )
        except Exception as e:
            logger.error(f"默认嵌入模型创建失败: {e}")
            return _create_placeholder_embeddings(str(e))


def _create_placeholder_embeddings(error_msg: str):
    """创建占位符嵌入模型"""
    class PlaceholderEmbeddings:
        def embed_documents(self, texts):
            """嵌入文档列表"""
            return [[0.1] * 1536 for _ in texts]  # 返回默认向量
        
        def embed_query(self, text):
            """嵌入查询文本"""
            return [0.1] * 1536
    
    return PlaceholderEmbeddings()

def _create_placeholder_model(error_msg: str):
    """创建占位符模型"""
    if LANGCHAIN_CORE_AVAILABLE:
        from langchain_core.runnables import RunnableLambda
        
        def placeholder_invoke(input_data, config=None, **kwargs):
            return f"Placeholder model response (error: {error_msg})"
        
        return RunnableLambda(placeholder_invoke)
    else:
        def placeholder_model(input_data, config=None, **kwargs):
            return f"Placeholder model response (error: {error_msg})"
        
        class SimplePlaceholder:
            def __repr__(self):
                return f"PlaceholderModel(error='{error_msg}')"
            
            def invoke(self, input, config=None, **kwargs):
                return placeholder_model(input, config, **kwargs)
            
            async def ainvoke(self, input, config=None, **kwargs):
                return placeholder_model(input, config, **kwargs)
            
            def stream(self, input, config=None, **kwargs):
                yield placeholder_model(input, config, **kwargs)
        
        return SimplePlaceholder()

class DynamicModelRouter:
    """动态模型路由器，支持运行时模型切换"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._model_cache = {}
        self._embedding_cache = {}
        self._current_provider = settings.LLM_PROVIDER
    
    async def switch_model(self, provider: str, model_config: Dict[str, Any] = None) -> bool:
        """动态切换模型提供者"""
        try:
            # 验证模型配置
            if provider not in ['openai', 'ollama']:
                raise ValueError(f"不支持的模型提供者: {provider}")
            
            # 创建测试模型以验证配置
            test_model = create_chat_model(provider, model_config)
            
            # 更新当前配置
            self._current_provider = provider
            self._model_cache[provider] = test_model
            
            self.logger.info(f"成功切换到模型提供者: {provider}")
            return True
            
        except Exception as e:
            self.logger.error(f"模型切换失败: {e}")
            return False
    
    async def switch_embedding_model(self, provider: str, model_config: Dict[str, Any] = None) -> bool:
        """动态切换嵌入模型提供者"""
        try:
            # 验证模型配置
            if provider not in ['openai', 'ollama']:
                raise ValueError(f"不支持的嵌入模型提供者: {provider}")
            
            # 创建测试嵌入模型以验证配置
            test_embedding_model = create_embedding_model(provider, model_config)
            
            # 测试嵌入功能
            test_text = ["测试文本"]
            test_embedding = test_embedding_model.embed_query("测试")
            
            if test_embedding and len(test_embedding) > 0:
                # 配置有效，切换模型
                self._current_provider = provider
                self._embedding_cache[provider] = test_embedding_model
                
                self.logger.info(f"成功切换到嵌入模型提供者: {provider}")
                return True
            else:
                self.logger.error(f"嵌入模型配置无效: {provider}")
                return False
                
        except Exception as e:
            self.logger.error(f"嵌入模型切换失败: {e}")
            return False
    
    def get_current_model(self) -> Any:
        """获取当前模型实例"""
        if self._current_provider not in self._model_cache:
            self._model_cache[self._current_provider] = create_chat_model()
        
        return self._model_cache[self._current_provider]
    
    def get_current_embedding_model(self) -> Any:
        """获取当前嵌入模型实例"""
        if self._current_provider not in self._embedding_cache:
            self._embedding_cache[self._current_provider] = create_embedding_model()
        
        return self._embedding_cache[self._current_provider]
    
    def get_model_info(self) -> Dict[str, Any]:
        """获取当前模型信息"""
        return {
            "provider": self._current_provider,
            "model": getattr(settings, f"{self._current_provider.upper()}_MODEL", "unknown"),
            "embedding_model": getattr(settings, f"{self._current_provider.upper()}_EMBEDDING_MODEL", "unknown"),
            "temperature": settings.LLM_TEMPERATURE,
            "max_tokens": settings.LLM_MAX_TOKENS,
            "supported_providers": ["openai", "ollama"]
        }

class BaseLumoscribeRunnable(Runnable):
    """基础Runnable类，集成Lumoscribe核心功能（多模型支持）"""
    
    def __init__(self):
        # 正确调用父类初始化
        super().__init__()
        self.logger = logging.getLogger(__name__)
        self.trace_callback = LocalTracingCallback()
        self.model_router = DynamicModelRouter()
        # 不在初始化时获取模型，避免在LangChain不可用时出错
        self.chat_model = None
    
    def invoke(self, input: Any, config: Optional[RunnableConfig] = None, **kwargs) -> Any:
        """同步执行方法（多模型支持）"""
        try:
            # 添加本地追踪回调
            if config is None:
                config = {}
            if 'callbacks' not in config:
                config['callbacks'] = []
            config['callbacks'].append(self.trace_callback)
            
            return self._execute(input, config, **kwargs)
        except Exception as e:
            self.logger.error(f"LangChain error: {e}")
            raise LumoscribeLangChainError(f"LangChain执行错误: {e}")
    
    async def ainvoke(self, input: Any, config: Optional[RunnableConfig] = None, **kwargs) -> Any:
        """异步执行方法（多模型支持）"""
        try:
            # 添加本地追踪回调
            if config is None:
                config = {}
            if 'callbacks' not in config:
                config['callbacks'] = []
            config['callbacks'].append(self.trace_callback)
            
            return await self._aexecute(input, config, **kwargs)
        except Exception as e:
            self.logger.error(f"LangChain error: {e}")
            raise LumoscribeLangChainError(f"LangChain执行错误: {e}")
    
    def stream(self, input: Any, config: Optional[RunnableConfig] = None, **kwargs):
        """流式执行方法（LangChain 1.0新特性）"""
        try:
            # 添加本地追踪回调
            if config is None:
                config = {}
            if 'callbacks' not in config:
                config['callbacks'] = []
            config['callbacks'].append(self.trace_callback)
            
            # 获取当前模型实例
            if self.chat_model is None:
                self.chat_model = self.model_router.get_current_model()
            
            # 使用LangChain 1.0的stream方法
            if hasattr(self.chat_model, 'stream'):
                return self.chat_model.stream(input, config, **kwargs)
            else:
                # 如果模型不支持stream，返回模拟流式响应
                response = self.chat_model.invoke(input, config, **kwargs)
                for chunk in str(response).split():
                    yield chunk
        except Exception as e:
            self.logger.error(f"LangChain stream error: {e}")
            raise LumoscribeLangChainError(f"LangChain流式执行错误: {e}")
    
    def _execute(self, input: Any, config: Optional[RunnableConfig] = None, **kwargs) -> Any:
        """子类实现的具体执行逻辑"""
        # 获取当前模型实例
        if self.chat_model is None:
            self.chat_model = self.model_router.get_current_model()
        
        # 使用LangChain 1.0标准的invoke方法
        if hasattr(self.chat_model, 'invoke'):
            return self.chat_model.invoke(input, config, **kwargs)
        else:
            # 如果模型不支持invoke方法，返回简单响应
            return f"Model response for: {str(input)[:100]}..."
    
    async def _aexecute(self, input: Any, config: Optional[RunnableConfig] = None, **kwargs) -> Any:
        """子类实现的具体异步执行逻辑"""
        # 获取当前模型实例
        if self.chat_model is None:
            self.chat_model = self.model_router.get_current_model()
        
        # 使用LangChain 1.0标准的ainvoke方法
        if hasattr(self.chat_model, 'ainvoke'):
            return await self.chat_model.ainvoke(input, config, **kwargs)
        else:
            # 如果模型不支持ainvoke方法，返回简单响应
            return f"Async model response for: {str(input)[:100]}..."
    
    # LangChain 1.0 Required Methods
    def bind(self, **kwargs: Any) -> "BaseLumoscribeRunnable":
        """Bind additional kwargs to runnable."""
        # 创建新实例以符合LangChain 1.0规范
        new_instance = self.__class__()
        # 复制当前状态
        new_instance.logger = self.logger
        new_instance.trace_callback = self.trace_callback
        new_instance.model_router = self.model_router
        new_instance.chat_model = self.chat_model
        
        # 保存绑定的参数
        if not hasattr(new_instance, '_bound_kwargs'):
            new_instance._bound_kwargs = {}
        new_instance._bound_kwargs.update(kwargs)
        return new_instance
    
    def with_config(self, config: Optional[dict] = None, **kwargs: Any) -> "BaseLumoscribeRunnable":
        """Return a new runnable with a merged config."""
        # 创建新实例以符合LangChain 1.0规范
        new_instance = self.__class__()
        # 复制当前状态
        new_instance.logger = self.logger
        new_instance.trace_callback = self.trace_callback
        new_instance.model_router = self.model_router
        new_instance.chat_model = self.chat_model
        
        # 保存配置
        if config is None:
            config = {}
        new_instance._runtime_config = {**config, **kwargs}
        return new_instance
    
    def with_listeners(
        self,
        *,
        on_start: Optional[Callable[[dict], Any]] = None,
        on_end: Optional[Callable[[dict], Any]] = None,
        on_error: Optional[Callable[[dict], Any]] = None,
        **kwargs: Any
    ) -> "BaseLumoscribeRunnable":
        """Return a new runnable with listeners."""
        # 创建新实例以符合LangChain 1.0规范
        new_instance = self.__class__()
        # 复制当前状态
        new_instance.logger = self.logger
        new_instance.trace_callback = self.trace_callback
        new_instance.model_router = self.model_router
        new_instance.chat_model = self.chat_model
        
        # 保存监听器
        new_instance._listeners = {
            'on_start': on_start,
            'on_end': on_end,
            'on_error': on_error
        }
        return new_instance

def create_document_generation_chain(provider: str = None, model_config: Dict[str, Any] = None):
    """创建文档生成链（支持动态模型配置）"""
    prompt = ChatPromptTemplate.from_template(
        "Based on the following requirements, generate a structured document:\n\n{requirements}"
    )
    
    # 使用配置的模型
    model = create_chat_model(provider, model_config)
    
    # 使用with_structured_output替代StrOutputParser
    if hasattr(model, 'with_structured_output'):
        # 创建一个简单的输出模型
        from pydantic import BaseModel, Field
        
        class DocumentOutput(BaseModel):
            content: str = Field(description="生成的文档内容")
        
        model_with_structure = model.with_structured_output(DocumentOutput)
        return prompt | model_with_structure
    else:
        # 如果不支持with_structured_output，使用原始模型
        return prompt | model

def create_embedding_chain(provider: str = None, model_config: Dict[str, Any] = None):
    """创建嵌入链（支持动态模型配置）"""
    # 使用配置的嵌入模型
    embedding_model = create_embedding_model(provider, model_config)
    
    # 创建简单的嵌入链
    if LANGCHAIN_CORE_AVAILABLE:
        from langchain_core.runnables import RunnableLambda
        
        def embed_text(inputs):
            text = inputs.get('text', '') if isinstance(inputs, dict) else str(inputs)
            return embedding_model.embed_query(text)
        
        return RunnableLambda(embed_text)
    else:
        # 如果LangChain core不可用，返回简单函数
        def embed_text(inputs):
            text = inputs.get('text', '') if isinstance(inputs, dict) else str(inputs)
            return embedding_model.embed_query(text)
        
        return embed_text

def get_model_info():
    """获取当前模型信息（兼容性函数）"""
    router = DynamicModelRouter()
    return router.get_model_info()

def create_simple_chain(prompt_template: str, model=None):
    """创建简单的LangChain链，减少重复代码"""
    if model is None:
        router = DynamicModelRouter()
        model = router.get_current_model()
    
    from langchain_core.prompts import ChatPromptTemplate
    
    prompt = ChatPromptTemplate.from_template(prompt_template)
    
    # 使用with_structured_output替代StrOutputParser
    if hasattr(model, 'with_structured_output'):
        # 创建一个简单的输出模型
        from pydantic import BaseModel, Field
        
        class SimpleOutput(BaseModel):
            content: str = Field(description="模型输出内容")
        
        model_with_structure = model.with_structured_output(SimpleOutput)
        chain = prompt | model_with_structure
    else:
        # 如果不支持with_structured_output，使用原始模型
        chain = prompt | model
    
    return chain

def create_quality_check_chain(check_type: str, model=None):
    """创建质量检查链的通用函数"""
    if model is None:
        router = DynamicModelRouter()
        model = router.get_current_model()
    
    from langchain_core.prompts import ChatPromptTemplate
    
    if check_type == "format":
        prompt_template = """检查以下生成内容的格式合规性：
            模板内容：{template_content}
            生成内容：{generated_content}
           
            请检查格式是否符合模板要求。"""
    elif check_type == "content":
        prompt_template = """检查以下生成内容的准确性：
            模板内容：{template_content}
            生成内容：{generated_content}
           
            请检查内容是否准确无误。"""
    else:
        prompt_template = """全面检查以下生成内容的质量：
            模板内容：{template_content}
            生成内容：{generated_content}
           
            请检查格式合规性、内容准确性和一致性。"""
    
    # 使用with_structured_output替代StrOutputParser
    if hasattr(model, 'with_structured_output'):
        # 创建一个质量检查输出模型
        from pydantic import BaseModel, Field
        
        class QualityCheckOutput(BaseModel):
            is_compliant: bool = Field(description="是否合规")
            issues: List[str] = Field(description="发现的问题列表")
            suggestions: List[str] = Field(description="改进建议")
        
        prompt = ChatPromptTemplate.from_template(prompt_template)
        model_with_structure = model.with_structured_output(QualityCheckOutput)
        return prompt | model_with_structure
    else:
        # 如果不支持with_structured_output，使用原始模型
        return create_simple_chain(prompt_template, model)

# 初始化LangChain环境
initialize_langchain_multimodal()