"""
接口注册机制
基于Unstructured + LlamaIndex + LangChain 1.0三层架构
实现服务接口的注册、发现和管理
"""

from .interface_registry import InterfaceRegistry
from .service_discovery import ServiceDiscovery
from .plugin_manager import PluginManager

__all__ = [
    'InterfaceRegistry',
    'ServiceDiscovery',
    'PluginManager'
]