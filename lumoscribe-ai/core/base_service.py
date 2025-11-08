"""
核心服务基类 - 深度集成Phase 1基础设施 + LangChain 1.0 LCEL
提供统一的服务基础架构、错误处理、缓存管理和AI增强功能
"""

from typing import Any, Dict, Optional, List
from abc import ABC, abstractmethod
import logging
import json
from datetime import datetime

# Phase 1基础设施集成
from core.config import settings
from core.logger import get_logger
from core.exceptions import LumoscribeException
from core.cache.manager import AsyncCacheManager
from core.integrations.langchain import DynamicModelRouter

# LangChain 1.0 LCEL集成
from langchain_core.runnables import Runnable, RunnableParallel
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda, RunnablePassthrough


class BaseService(ABC):
    """基础服务类 - 深度集成Phase 1基础设施 + LangChain 1.0 LCEL"""
    
    def __init__(self):
        # 直接复用Phase 1的配置系统
        self.settings = settings
        
        # 直接复用Phase 1的缓存系统
        self.cache_manager = AsyncCacheManager(settings.REDIS_URL)
        
        # 直接复用Phase 1的动态模型路由
        self.model_router = DynamicModelRouter()
        
        # 初始化服务日志
        self.logger = get_logger(self.__class__.__name__)
        self.logger.info(f"服务 {self.__class__.__name__} 初始化完成")
        
        # 初始化请求ID
        self.request_id = "unknown"
    
    async def _validate_required_fields(self, data: Dict[str, Any], required_fields: List[str]) -> None:
        """验证必需字段（复用Phase 1验证工具）"""
        from utils.validation import validate_required_fields
        missing_fields = validate_required_fields(data, required_fields)
        if missing_fields:
            raise LumoscribeException(f"缺少必需字段: {missing_fields}")
    
    def _standardize_response(self, data: Any, status: str = "success") -> Dict[str, Any]:
        """标准化响应格式"""
        return {
            "success": status == "success",
            "data": data,
            "error": None if status == "success" else {"code": 500, "message": str(data)},
            "request_id": getattr(self, 'request_id', 'unknown'),
            "service_version": "1.0.0",
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
    
    async def _handle_service_error(self, error: Exception, context: str = "") -> Dict[str, Any]:
        """统一错误处理（集成Phase 1错误处理）"""
        error_msg = f"{context} 错误: {str(error)}"
        self.logger.error(error_msg)
        return self._standardize_response(str(error), status="error")
    
    # LangChain 1.0 LCEL集成方法
    def create_llm_chain(self, prompt_template: str, model_name: str = None):
        """创建LCEL链（LangChain 1.0特性）"""
        # 使用Phase 1的DynamicModelRouter获取模型
        model = self.model_router.get_current_model()
        
        # 创建提示模板
        prompt = ChatPromptTemplate.from_template(prompt_template)
        
        # 使用LCEL管道操作符创建链
        chain = prompt | model
        
        return chain
    
    async def invoke_chain_async(self, chain, input_data: Dict[str, Any]):
        """异步调用LCEL链（LangChain 1.0特性）"""
        return await chain.ainvoke(input_data)
    
    def create_parallel_chain(self, chains: Dict[str, Any]):
        """创建并行执行链（LangChain 1.0特性）"""
        # 支持并行执行多个链
        parallel_chain = RunnableParallel(chains)
        return parallel_chain
    
    def create_lambda_chain(self, func):
        """创建Lambda链（LangChain 1.0特性）"""
        return RunnableLambda(func)
    
    def create_passthrough_chain(self, assignments: Dict[str, Any]):
        """创建Passthrough链（LangChain 1.0特性）"""
        return RunnablePassthrough.assign(**assignments)
    
    # 新增LangChain 1.0流式处理方法
    async def stream_chain_async(self, chain, input_data: Dict[str, Any]):
        """异步流式调用LCEL链（LangChain 1.0特性）"""
        try:
            async for chunk in chain.astream(input_data):
                yield chunk
        except Exception as e:
            self.logger.error(f"流式调用失败: {e}")
            raise
    
    def create_streaming_chain(self, prompt_template: str, model_name: str = None):
        """创建支持流式的LCEL链（LangChain 1.0特性）"""
        model = self.model_router.get_current_model()
        prompt = ChatPromptTemplate.from_template(prompt_template)
        chain = prompt | model
        return chain
    
    # 新增LangChain 1.0批量处理方法
    async def batch_invoke_chain(self, chain, inputs: List[Dict[str, Any]]):
        """批量调用LCEL链（LangChain 1.0特性）"""
        try:
            # 使用LangChain 1.0的batch方法
            if hasattr(chain, 'abatch'):
                results = await chain.abatch(inputs)
            else:
                # 如果不支持abatch，使用并发调用
                import asyncio
                tasks = [chain.ainvoke(input_data) for input_data in inputs]
                results = await asyncio.gather(*tasks, return_exceptions=True)
            return results
        except Exception as e:
            self.logger.error(f"批量调用失败: {e}")
            raise
    
    # 新增LangChain 1.0配置管理方法
    def create_chain_with_config(self, prompt_template: str, config: Dict[str, Any] = None):
        """创建带配置的LCEL链（LangChain 1.0特性）"""
        model = self.model_router.get_current_model()
        prompt = ChatPromptTemplate.from_template(prompt_template)
        chain = prompt | model
        
        # 应用配置
        if config:
            chain = chain.with_config(config)
        
        return chain
    
    # 新增LangChain 1.0工具绑定方法
    def bind_tools_to_chain(self, chain, tools: List[Any]):
        """为LCEL链绑定工具（LangChain 1.0特性）"""
        try:
            if hasattr(chain, 'bind'):
                return chain.bind(tools=tools)
            else:
                self.logger.warning("链不支持工具绑定")
                return chain
        except Exception as e:
            self.logger.error(f"工具绑定失败: {e}")
            raise
    
    # 新增LangChain 1.0错误处理方法
    async def invoke_chain_with_fallback(self, chain, input_data: Dict[str, Any], fallback_chain=None):
        """带回退机制的链调用（LangChain 1.0特性）"""
        try:
            return await chain.ainvoke(input_data)
        except Exception as e:
            self.logger.warning(f"主链调用失败，使用回退链: {e}")
            if fallback_chain:
                try:
                    return await fallback_chain.ainvoke(input_data)
                except Exception as fallback_error:
                    self.logger.error(f"回退链也失败: {fallback_error}")
                    raise
            else:
                raise
    
    # 缓存管理方法
    async def get_cached_result(self, cache_key: str) -> Optional[Any]:
        """获取缓存结果"""
        try:
            result = await self.cache_manager.get(cache_key)
            if result:
                self.logger.debug(f"缓存命中: {cache_key}")
                return result
            else:
                self.logger.debug(f"缓存未命中: {cache_key}")
                return None
        except Exception as e:
            self.logger.warning(f"缓存获取失败: {cache_key}, 错误: {e}")
            return None
    
    async def set_cached_result(self, cache_key: str, result: Any, ttl: int = 3600):
        """设置缓存结果"""
        try:
            await self.cache_manager.set(cache_key, result, ttl=ttl)
            self.logger.debug(f"缓存设置成功: {cache_key}")
        except Exception as e:
            self.logger.warning(f"缓存设置失败: {cache_key}, 错误: {e}")
    
    # 模型管理方法
    async def switch_model(self, model_name: str) -> bool:
        """切换模型"""
        return await self.model_router.switch_model(model_name)
    
    def get_model_info(self) -> Dict[str, Any]:
        """获取当前模型信息"""
        return self.model_router.get_model_info()
    
    # 服务健康检查
    async def health_check(self) -> Dict[str, Any]:
        """服务健康检查"""
        try:
            # 检查缓存连接
            cache_healthy = await self.cache_manager.ping()
            
            # 检查模型路由
            model_info = self.get_model_info()
            
            return {
                "service": self.__class__.__name__,
                "status": "healthy",
                "cache_healthy": cache_healthy,
                "model": model_info,
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        except Exception as e:
            self.logger.error(f"健康检查失败: {e}")
            return {
                "service": self.__class__.__name__,
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
    
    # 抽象方法，子类必须实现
    @abstractmethod
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理核心业务逻辑"""
        pass
    
    # 服务调用接口
    def invoke(self, input: Dict[str, Any], config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """同步调用接口"""
        import asyncio
        return asyncio.run(self.ainvoke(input, config))
    
    async def ainvoke(self, input: Dict[str, Any], config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """异步调用接口"""
        try:
            # 设置请求ID
            self.request_id = input.get('request_id', 'unknown')
            
            # 执行业务逻辑
            result = await self.process(input)
            
            return self._standardize_response(result)
        except Exception as e:
            return await self._handle_service_error(e, self.__class__.__name__)
    
    def batch(self, inputs: List[Dict[str, Any]], config: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """批量处理接口"""
        import asyncio
        return asyncio.run(self.abatch(inputs, config))
    
    async def abatch(self, inputs: List[Dict[str, Any]], config: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """异步批量处理接口"""
        results = []
        for input_data in inputs:
            result = await self.ainvoke(input_data, config)
            results.append(result)
        return results
    
    def to_runnable(self):
        """转换为 LangChain Runnable"""
        from langchain_core.runnables import RunnableLambda
        return RunnableLambda(self.ainvoke)


class ServiceResult:
    """服务结果包装器"""
    
    def __init__(self, success: bool, data: Any = None, error: str = None, metadata: Dict[str, Any] = None):
        self.success = success
        self.data = data
        self.error = error
        self.metadata = metadata or {}
        self.timestamp = datetime.utcnow().isoformat() + "Z"
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "success": self.success,
            "data": self.data,
            "error": self.error,
            "metadata": self.metadata,
            "timestamp": self.timestamp
        }