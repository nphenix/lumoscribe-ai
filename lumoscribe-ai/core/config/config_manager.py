"""
配置管理器
负责系统配置的加载、保存和管理
"""

import os
import json
import yaml
import logging
from typing import Dict, Any, Optional, Union
from pathlib import Path

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_file: str = None):
        """初始化配置管理器
        
        Args:
            config_file: 配置文件路径
        """
        self.config_file = config_file or "config.yaml"
        self.config_data: Dict[str, Any] = {}
        self.default_config = {
            'document_processing': {
                'max_file_size': 100,  # MB
                'supported_types': ['pdf', 'docx', 'txt', 'md', 'html'],
                'ocr_enabled': True,
                'chunk_size': 1000,
                'chunk_overlap': 200
            },
            'knowledge_base': {
                'vector_dimension': 1536,
                'similarity_threshold': 0.8,
                'max_results': 10,
                'storage_path': './data/knowledge_base'
            },
            'performance': {
                'cache_enabled': True,
                'cache_ttl': 300,  # seconds
                'max_workers': 4,
                'batch_size': 32
            },
            'logging': {
                'level': 'INFO',
                'file': './logs/lumoscribe.log',
                'max_size': 10,  # MB
                'backup_count': 5
            }
        }
        
        # 加载配置
        self.load_config(self.config_file)
    
    def load_config(self, config_file: str) -> bool:
        """加载配置文件
        
        Args:
            config_file: 配置文件路径
            
        Returns:
            bool: 加载是否成功
        """
        try:
            config_path = Path(config_file)
            if not config_path.exists():
                logger.warning(f"配置文件不存在: {config_file}，使用默认配置")
                self.config_data = self.default_config.copy()
                return False
            
            with open(config_path, 'r', encoding='utf-8') as f:
                if config_path.suffix.lower() in ['.yaml', '.yml']:
                    loaded_config = yaml.safe_load(f)
                elif config_path.suffix.lower() == '.json':
                    loaded_config = json.load(f)
                else:
                    logger.error(f"不支持的配置文件格式: {config_path.suffix}")
                    return False
            
            # 合并默认配置和加载的配置
            self.config_data = self._merge_config(self.default_config, loaded_config)
            self.config_file = config_file
            
            logger.info(f"配置文件加载成功: {config_file}")
            return True
            
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            self.config_data = self.default_config.copy()
            return False
    
    def save_config(self, config_file: str = None) -> bool:
        """保存配置文件
        
        Args:
            config_file: 配置文件路径，为None时使用当前配置文件
            
        Returns:
            bool: 保存是否成功
        """
        try:
            target_file = config_file or self.config_file
            config_path = Path(target_file)
            
            # 确保目录存在
            config_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(config_path, 'w', encoding='utf-8') as f:
                if config_path.suffix.lower() in ['.yaml', '.yml']:
                    yaml.dump(self.config_data, f, default_flow_style=False, allow_unicode=True)
                elif config_path.suffix.lower() == '.json':
                    json.dump(self.config_data, f, indent=2, ensure_ascii=False)
                else:
                    logger.error(f"不支持的配置文件格式: {config_path.suffix}")
                    return False
            
            logger.info(f"配置文件保存成功: {target_file}")
            return True
            
        except Exception as e:
            logger.error(f"保存配置文件失败: {e}")
            return False
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值
        
        Args:
            key: 配置键，支持点号分隔的嵌套键，如 'document_processing.max_file_size'
            default: 默认值
            
        Returns:
            Any: 配置值
        """
        try:
            keys = key.split('.')
            value = self.config_data
            
            for k in keys:
                if isinstance(value, dict) and k in value:
                    value = value[k]
                else:
                    return default
            
            return value
            
        except Exception as e:
            logger.error(f"获取配置值失败: {key}, {e}")
            return default
    
    def set(self, key: str, value: Any) -> bool:
        """设置配置值
        
        Args:
            key: 配置键，支持点号分隔的嵌套键
            value: 配置值
            
        Returns:
            bool: 设置是否成功
        """
        try:
            keys = key.split('.')
            config = self.config_data
            
            # 导航到目标位置
            for k in keys[:-1]:
                if k not in config:
                    config[k] = {}
                config = config[k]
            
            # 设置值
            config[keys[-1]] = value
            
            logger.info(f"配置值已更新: {key} = {value}")
            return True
            
        except Exception as e:
            logger.error(f"设置配置值失败: {key}, {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """删除配置项
        
        Args:
            key: 配置键
            
        Returns:
            bool: 删除是否成功
        """
        try:
            keys = key.split('.')
            config = self.config_data
            
            # 导航到父级位置
            for k in keys[:-1]:
                if k in config:
                    config = config[k]
                else:
                    return False
            
            # 删除键
            if keys[-1] in config:
                del config[keys[-1]]
                logger.info(f"配置项已删除: {key}")
                return True
            else:
                return False
                
        except Exception as e:
            logger.error(f"删除配置项失败: {key}, {e}")
            return False
    
    def has(self, key: str) -> bool:
        """检查配置项是否存在
        
        Args:
            key: 配置键
            
        Returns:
            bool: 是否存在
        """
        return self.get(key) is not None
    
    def get_section(self, section: str) -> Dict[str, Any]:
        """获取配置节
        
        Args:
            section: 节名称
            
        Returns:
            Dict: 配置节内容
        """
        return self.get(section, {})
    
    def set_section(self, section: str, config: Dict[str, Any]) -> bool:
        """设置配置节
        
        Args:
            section: 节名称
            config: 节配置
            
        Returns:
            bool: 设置是否成功
        """
        return self.set(section, config)
    
    def reload_config(self) -> bool:
        """重新加载配置文件
        
        Returns:
            bool: 重新加载是否成功
        """
        return self.load_config(self.config_file)
    
    def reset_to_default(self) -> bool:
        """重置为默认配置
        
        Returns:
            bool: 重置是否成功
        """
        self.config_data = self.default_config.copy()
        logger.info("配置已重置为默认值")
        return True
    
    def get_all_config(self) -> Dict[str, Any]:
        """获取所有配置
        
        Returns:
            Dict: 所有配置数据
        """
        return self.config_data.copy()
    
    def validate_config(self) -> Dict[str, Any]:
        """验证配置
        
        Returns:
            Dict: 验证结果
        """
        issues = []
        warnings = []
        
        # 验证文档处理配置
        max_file_size = self.get('document_processing.max_file_size')
        if max_file_size <= 0 or max_file_size > 1000:
            issues.append("document_processing.max_file_size 应在 1-1000 MB 之间")
        
        # 验证知识库配置
        vector_dimension = self.get('knowledge_base.vector_dimension')
        if vector_dimension <= 0 or vector_dimension > 10000:
            issues.append("knowledge_base.vector_dimension 应在 1-10000 之间")
        
        # 验证性能配置
        max_workers = self.get('performance.max_workers')
        if max_workers <= 0 or max_workers > 64:
            warnings.append("performance.max_workers 建议在 1-64 之间")
        
        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'warnings': warnings
        }
    
    def _merge_config(self, default: Dict[str, Any], loaded: Dict[str, Any]) -> Dict[str, Any]:
        """合并配置
        
        Args:
            default: 默认配置
            loaded: 加载的配置
            
        Returns:
            Dict: 合并后的配置
        """
        result = default.copy()
        
        for key, value in loaded.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_config(result[key], value)
            else:
                result[key] = value
        
        return result


# 全局配置管理器实例
_config_manager = None


def get_config_manager() -> ConfigManager:
    """获取全局配置管理器实例
    
    Returns:
        ConfigManager: 配置管理器实例
    """
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
    return _config_manager


# 使用示例
if __name__ == "__main__":
    # 创建配置管理器
    config = ConfigManager()
    
    # 获取配置值
    max_file_size = config.get('document_processing.max_file_size')
    print(f"最大文件大小: {max_file_size} MB")
    
    # 设置配置值
    config.set('document_processing.max_file_size', 200)
    
    # 保存配置
    config.save_config('test_config.yaml')
    
    # 验证配置
    validation = config.validate_config()
    print(f"配置验证结果: {validation}")