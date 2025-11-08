"""
插件管理器
负责插件的注册、加载、卸载和生命周期管理
支持动态插件发现和热加载
"""

import os
import sys
import importlib
import inspect
import logging
from typing import Dict, List, Any, Optional, Type, Callable
from dataclasses import dataclass
from pathlib import Path
from abc import ABC, abstractmethod

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class PluginInfo:
    """插件信息数据类"""
    name: str
    version: str
    description: str
    author: str
    module_path: str
    class_name: str
    enabled: bool = True
    dependencies: List[str] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.dependencies is None:
            self.dependencies = []
        if self.metadata is None:
            self.metadata = {}


class BasePlugin(ABC):
    """插件基类"""
    
    def __init__(self):
        self.name = self.__class__.__name__
        self.version = "1.0.0"
        self.description = "Base plugin"
        self.author = "Unknown"
        self.enabled = True
        self._initialized = False
    
    @abstractmethod
    def initialize(self, config: Dict[str, Any] = None) -> bool:
        """初始化插件
        
        Args:
            config: 插件配置
            
        Returns:
            bool: 初始化是否成功
        """
        pass
    
    @abstractmethod
    def cleanup(self) -> bool:
        """清理插件资源
        
        Returns:
            bool: 清理是否成功
        """
        pass
    
    def get_info(self) -> PluginInfo:
        """获取插件信息
        
        Returns:
            PluginInfo: 插件信息
        """
        return PluginInfo(
            name=self.name,
            version=self.version,
            description=self.description,
            author=self.author,
            module_path=self.__class__.__module__,
            class_name=self.__class__.__name__,
            enabled=self.enabled
        )
    
    def is_initialized(self) -> bool:
        """检查插件是否已初始化
        
        Returns:
            bool: 是否已初始化
        """
        return self._initialized
    
    def enable(self):
        """启用插件"""
        self.enabled = True
        logger.info(f"插件 {self.name} 已启用")
    
    def disable(self):
        """禁用插件"""
        self.enabled = False
        logger.info(f"插件 {self.name} 已禁用")


class PluginManager:
    """插件管理器"""
    
    def __init__(self, plugin_dirs: List[str] = None):
        """初始化插件管理器
        
        Args:
            plugin_dirs: 插件目录列表
        """
        self.plugins: Dict[str, BasePlugin] = {}
        self.plugin_info: Dict[str, PluginInfo] = {}
        self.plugin_dirs = plugin_dirs or ["plugins"]
        self.plugin_dir = self.plugin_dirs[0] if self.plugin_dirs else "plugins"  # 添加 plugin_dir 属性
        self.config = {}  # 添加 config 属性
        self.hooks: Dict[str, List[Callable]] = {}
        
        # 确保插件目录存在
        for plugin_dir in self.plugin_dirs:
            Path(plugin_dir).mkdir(exist_ok=True)
        
        logger.info(f"插件管理器初始化完成，插件目录: {self.plugin_dirs}")
    
    def discover_plugins(self) -> List[PluginInfo]:
        """发现插件
        
        Returns:
            List[PluginInfo]: 发现的插件信息列表
        """
        discovered_plugins = []
        
        for plugin_dir in self.plugin_dirs:
            plugin_path = Path(plugin_dir)
            if not plugin_path.exists():
                continue
            
            # 扫描Python文件
            for py_file in plugin_path.glob("*.py"):
                if py_file.name.startswith("__"):
                    continue
                
                try:
                    plugin_info = self._load_plugin_from_file(py_file)
                    if plugin_info:
                        discovered_plugins.append(plugin_info)
                except Exception as e:
                    logger.error(f"加载插件文件 {py_file} 失败: {e}")
            
            # 扫描插件包
            for plugin_package in plugin_path.iterdir():
                if plugin_package.is_dir() and not plugin_package.name.startswith("__"):
                    init_file = plugin_package / "__init__.py"
                    if init_file.exists():
                        try:
                            plugin_info = self._load_plugin_from_package(plugin_package)
                            if plugin_info:
                                discovered_plugins.append(plugin_info)
                        except Exception as e:
                            logger.error(f"加载插件包 {plugin_package} 失败: {e}")
        
        logger.info(f"发现 {len(discovered_plugins)} 个插件")
        return discovered_plugins
    
    def _load_plugin_from_file(self, plugin_file: Path) -> Optional[PluginInfo]:
        """从文件加载插件
        
        Args:
            plugin_file: 插件文件路径
            
        Returns:
            PluginInfo: 插件信息，加载失败返回None
        """
        module_name = plugin_file.stem
        spec = importlib.util.spec_from_file_location(module_name, plugin_file)
        
        if spec is None or spec.loader is None:
            return None
        
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        
        # 查找插件类
        for name, obj in inspect.getmembers(module, inspect.isclass):
            if issubclass(obj, BasePlugin) and obj != BasePlugin:
                plugin_info = PluginInfo(
                    name=name,
                    version="1.0.0",
                    description=f"Plugin from {plugin_file.name}",
                    author="Unknown",
                    module_path=module.__name__,
                    class_name=name
                )
                self.plugin_info[name] = plugin_info
                return plugin_info
        
        return None
    
    def _load_plugin_from_package(self, plugin_package: Path) -> Optional[PluginInfo]:
        """从包加载插件
        
        Args:
            plugin_package: 插件包路径
            
        Returns:
            PluginInfo: 插件信息，加载失败返回None
        """
        module_name = plugin_package.name
        spec = importlib.util.spec_from_file_location(
            module_name, 
            plugin_package / "__init__.py"
        )
        
        if spec is None or spec.loader is None:
            return None
        
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        
        # 查找插件类
        for name, obj in inspect.getmembers(module, inspect.isclass):
            if issubclass(obj, BasePlugin) and obj != BasePlugin:
                plugin_info = PluginInfo(
                    name=name,
                    version="1.0.0",
                    description=f"Plugin from {plugin_package.name}",
                    author="Unknown",
                    module_path=module.__name__,
                    class_name=name
                )
                self.plugin_info[name] = plugin_info
                return plugin_info
        
        return None
    
    def load_plugin(self, plugin_name: str, config: Dict[str, Any] = None) -> bool:
        """加载插件
        
        Args:
            plugin_name: 插件名称
            config: 插件配置
            
        Returns:
            bool: 加载是否成功
        """
        if plugin_name in self.plugins:
            logger.warning(f"插件 {plugin_name} 已加载")
            return True
        
        if plugin_name not in self.plugin_info:
            logger.error(f"未找到插件: {plugin_name}")
            return False
        
        plugin_info = self.plugin_info[plugin_name]
        
        try:
            # 导入插件模块
            module = importlib.import_module(plugin_info.module_path)
            plugin_class = getattr(module, plugin_info.class_name)
            
            # 创建插件实例
            plugin_instance = plugin_class()
            
            # 初始化插件
            if plugin_instance.initialize(config):
                self.plugins[plugin_name] = plugin_instance
                logger.info(f"插件 {plugin_name} 加载成功")
                return True
            else:
                logger.error(f"插件 {plugin_name} 初始化失败")
                return False
                
        except Exception as e:
            logger.error(f"加载插件 {plugin_name} 失败: {e}")
            return False
    
    def unload_plugin(self, plugin_name: str) -> bool:
        """卸载插件
        
        Args:
            plugin_name: 插件名称
            
        Returns:
            bool: 卸载是否成功
        """
        if plugin_name not in self.plugins:
            logger.warning(f"插件 {plugin_name} 未加载")
            return False
        
        try:
            plugin = self.plugins[plugin_name]
            
            # 清理插件资源
            if plugin.cleanup():
                del self.plugins[plugin_name]
                logger.info(f"插件 {plugin_name} 卸载成功")
                return True
            else:
                logger.error(f"插件 {plugin_name} 清理失败")
                return False
                
        except Exception as e:
            logger.error(f"卸载插件 {plugin_name} 失败: {e}")
            return False
    
    def enable_plugin(self, plugin_name: str) -> bool:
        """启用插件
        
        Args:
            plugin_name: 插件名称
            
        Returns:
            bool: 启用是否成功
        """
        if plugin_name in self.plugins:
            self.plugins[plugin_name].enable()
            return True
        return False
    
    def disable_plugin(self, plugin_name: str) -> bool:
        """禁用插件
        
        Args:
            plugin_name: 插件名称
            
        Returns:
            bool: 禁用是否成功
        """
        if plugin_name in self.plugins:
            self.plugins[plugin_name].disable()
            return True
        return False
    
    def get_plugin(self, plugin_name: str) -> Optional[BasePlugin]:
        """获取插件实例
        
        Args:
            plugin_name: 插件名称
            
        Returns:
            BasePlugin: 插件实例，不存在返回None
        """
        return self.plugins.get(plugin_name)
    
    def get_loaded_plugins(self) -> List[str]:
        """获取已加载的插件列表
        
        Returns:
            List[str]: 插件名称列表
        """
        return list(self.plugins.keys())
    
    def get_available_plugins(self) -> List[PluginInfo]:
        """获取可用插件列表
        
        Returns:
            List[PluginInfo]: 插件信息列表
        """
        return list(self.plugin_info.values())
    
    def reload_plugin(self, plugin_name: str, config: Dict[str, Any] = None) -> bool:
        """重新加载插件
        
        Args:
            plugin_name: 插件名称
            config: 插件配置
            
        Returns:
            bool: 重新加载是否成功
        """
        if plugin_name in self.plugins:
            if not self.unload_plugin(plugin_name):
                return False
        
        return self.load_plugin(plugin_name, config)
    
    def register_hook(self, hook_name: str, callback: Callable) -> bool:
        """注册钩子
        
        Args:
            hook_name: 钩子名称
            callback: 回调函数
            
        Returns:
            bool: 注册是否成功
        """
        if hook_name not in self.hooks:
            self.hooks[hook_name] = []
        
        self.hooks[hook_name].append(callback)
        logger.info(f"钩子 {hook_name} 注册成功")
        return True
    
    def execute_hook(self, hook_name: str, *args, **kwargs) -> List[Any]:
        """执行钩子
        
        Args:
            hook_name: 钩子名称
            *args: 位置参数
            **kwargs: 关键字参数
            
        Returns:
            List[Any]: 钩子执行结果列表
        """
        results = []
        
        if hook_name in self.hooks:
            for callback in self.hooks[hook_name]:
                try:
                    result = callback(*args, **kwargs)
                    results.append(result)
                except Exception as e:
                    logger.error(f"执行钩子 {hook_name} 失败: {e}")
        
        return results
    
    def get_plugin_status(self, plugin_name: str) -> Dict[str, Any]:
        """获取插件状态
        
        Args:
            plugin_name: 插件名称
            
        Returns:
            Dict[str, Any]: 插件状态信息
        """
        if plugin_name not in self.plugins:
            return {"status": "not_loaded"}
        
        plugin = self.plugins[plugin_name]
        return {
            "status": "loaded",
            "enabled": plugin.enabled,
            "initialized": plugin.is_initialized(),
            "info": plugin.get_info().__dict__
        }
    
    def get_all_plugin_status(self) -> Dict[str, Dict[str, Any]]:
        """获取所有插件状态
        
        Returns:
            Dict[str, Dict[str, Any]]: 所有插件状态信息
        """
        status = {}
        
        for plugin_name in self.plugin_info:
            status[plugin_name] = self.get_plugin_status(plugin_name)
        
        return status
    
    def cleanup_all(self):
        """清理所有插件"""
        for plugin_name in list(self.plugins.keys()):
            self.unload_plugin(plugin_name)
        
        logger.info("所有插件已清理")
    
    def load_plugin(self, plugin: Any) -> bool:
        """加载插件（兼容测试方法）
        
        Args:
            plugin: 插件实例或插件名称
            
        Returns:
            bool: 加载是否成功
        """
        # 如果是插件实例
        if hasattr(plugin, 'name') and hasattr(plugin, 'initialize'):
            plugin_name = plugin.name
            self.plugins[plugin_name] = plugin
            
            # 初始化插件
            if hasattr(plugin, 'initialize') and callable(plugin.initialize):
                plugin.initialize()
            
            logger.info(f"插件 {plugin_name} 加载成功")
            return True
        
        # 如果是插件名称，使用原有方法
        elif isinstance(plugin, str):
            return self.load_plugin(plugin)
        
        return False
    
    def execute_plugin(self, plugin_name: str, input_data: Dict[str, Any]) -> Any:
        """执行插件
        
        Args:
            plugin_name: 插件名称
            input_data: 输入数据
            
        Returns:
            Any: 插件执行结果
        """
        if plugin_name not in self.plugins:
            logger.error(f"未找到插件: {plugin_name}")
            raise ValueError(f"未找到插件: {plugin_name}")
        
        plugin = self.plugins[plugin_name]
        
        if hasattr(plugin, 'execute') and callable(plugin.execute):
            return plugin.execute(input_data)
        else:
            logger.error(f"插件 {plugin_name} 没有执行方法")
            raise AttributeError(f"插件 {plugin_name} 没有执行方法")


# 全局插件管理器实例
_plugin_manager = None


def get_plugin_manager() -> PluginManager:
    """获取全局插件管理器实例
    
    Returns:
        PluginManager: 插件管理器实例
    """
    global _plugin_manager
    if _plugin_manager is None:
        _plugin_manager = PluginManager()
    return _plugin_manager


# 使用示例
if __name__ == "__main__":
    # 创建示例插件
    class ExamplePlugin(BasePlugin):
        def __init__(self):
            super().__init__()
            self.name = "ExamplePlugin"
            self.version = "1.0.0"
            self.description = "示例插件"
            self.author = "Lumoscribe AI"
        
        def initialize(self, config: Dict[str, Any] = None) -> bool:
            logger.info(f"初始化 {self.name} 插件")
            self._initialized = True
            return True
        
        def cleanup(self) -> bool:
            logger.info(f"清理 {self.name} 插件")
            self._initialized = False
            return True
    
    # 测试插件管理器
    manager = PluginManager()
    
    # 手动注册插件信息
    example_info = PluginInfo(
        name="ExamplePlugin",
        version="1.0.0",
        description="示例插件",
        author="Lumoscribe AI",
        module_path="__main__",
        class_name="ExamplePlugin"
    )
    manager.plugin_info["ExamplePlugin"] = example_info
    
    # 加载插件
    if manager.load_plugin("ExamplePlugin"):
        print("插件加载成功")
        
        # 获取插件状态
        status = manager.get_plugin_status("ExamplePlugin")
        print(f"插件状态: {status}")
        
        # 卸载插件
        if manager.unload_plugin("ExamplePlugin"):
            print("插件卸载成功")
    else:
        print("插件加载失败")