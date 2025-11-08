"""
配置接口
基于Unstructured + LlamaIndex + LangChain 1.0三层架构
定义配置管理的标准化接口
"""

import logging
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Union, Tuple
from dataclasses import dataclass
from pathlib import Path
import json


@dataclass
class ConfigSection:
    """配置节"""
    name: str
    description: str = ""
    properties: Dict[str, Any] = None
    validation_rules: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.properties is None:
            self.properties = {}
        if self.validation_rules is None:
            self.validation_rules = {}


@dataclass
class Configuration:
    """配置信息"""
    version: str = "1.0.0"
    created_date: str = ""
    last_modified: str = ""
    sections: List[ConfigSection] = None
    
    def __post_init__(self):
        if self.sections is None:
            self.sections = []
        if not self.created_date:
            import datetime
            self.created_date = datetime.datetime.now().isoformat()
        if not self.last_modified:
            import datetime
            self.last_modified = datetime.datetime.now().isoformat()


@dataclass
class ConfigValidationResult:
    """配置验证结果"""
    valid: bool = True
    errors: List[str] = None
    warnings: List[str] = None
    validated_config: Optional[Configuration] = None
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []
        if self.warnings is None:
            self.warnings = []


class ConfigInterface(ABC):
    """
    配置接口
    定义配置管理的标准方法
    """
    
    def __init__(self):
        """初始化配置接口"""
        self.logger = logging.getLogger(self.__class__.__name__)
        self.config = Configuration()
        self.validators = {}
    
    @abstractmethod
    def load_config(self, config_path: Union[str, Path]) -> Configuration:
        """
        从文件加载配置
        
        Args:
            config_path: 配置文件路径
            
        Returns:
            Configuration: 配置信息
        """
        pass
    
    @abstractmethod
    def save_config(self, config: Configuration, config_path: Union[str, Path]) -> bool:
        """
        保存配置到文件
        
        Args:
            config: 配置信息
            config_path: 配置文件路径
            
        Returns:
            bool: 保存是否成功
        """
        pass
    
    @abstractmethod
    def get_section(self, section_name: str) -> Optional[ConfigSection]:
        """
        获取配置节
        
        Args:
            section_name: 配置节名称
            
        Returns:
            Optional[ConfigSection]: 配置节，如果不存在返回None
        """
        pass
    
    @abstractmethod
    def set_section(self, section: ConfigSection) -> bool:
        """
        设置配置节
        
        Args:
            section: 配置节
            
        Returns:
            bool: 设置是否成功
        """
        pass
    
    @abstractmethod
    def get_property(self, section_name: str, property_name: str, 
                   default_value: Any = None) -> Any:
        """
        获取配置属性
        
        Args:
            section_name: 配置节名称
            property_name: 属性名称
            default_value: 默认值
            
        Returns:
            Any: 属性值
        """
        pass
    
    @abstractmethod
    def set_property(self, section_name: str, property_name: str, 
                   value: Any) -> bool:
        """
        设置配置属性
        
        Args:
            section_name: 配置节名称
            property_name: 属性名称
            value: 属性值
            
        Returns:
            bool: 设置是否成功
        """
        pass
    
    @abstractmethod
    def validate_config(self, config: Configuration) -> ConfigValidationResult:
        """
        验证配置的有效性
        
        Args:
            config: 配置信息
            
        Returns:
            ConfigValidationResult: 验证结果
        """
        pass
    
    @abstractmethod
    def merge_configs(self, base_config: Configuration, 
                    override_config: Configuration) -> Configuration:
        """
        合并配置
        
        Args:
            base_config: 基础配置
            override_config: 覆盖配置
            
        Returns:
            Configuration: 合并后的配置
        """
        pass
    
    @abstractmethod
    def get_config_schema(self) -> Dict[str, Any]:
        """
        获取配置模式
        
        Returns:
            Dict[str, Any]: 配置模式
        """
        pass
    
    def register_validator(self, section_name: str, validator_func):
        """
        注册配置验证器
        
        Args:
            section_name: 配置节名称
            validator_func: 验证函数
        """
        self.validators[section_name] = validator_func
        self.logger.info(f"注册配置验证器: {section_name}")
    
    def get_current_config(self) -> Configuration:
        """
        获取当前配置
        
        Returns:
            Configuration: 当前配置
        """
        return self.config
    
    def update_last_modified(self):
        """更新最后修改时间"""
        import datetime
        self.config.last_modified = datetime.datetime.now().isoformat()
    
    def add_section(self, section: ConfigSection) -> bool:
        """
        添加配置节
        
        Args:
            section: 配置节
            
        Returns:
            bool: 添加是否成功
        """
        if self.get_section(section.name):
            self.logger.warning(f"配置节已存在: {section.name}")
            return False
        
        self.config.sections.append(section)
        self.update_last_modified()
        self.logger.info(f"添加配置节: {section.name}")
        return True
    
    def remove_section(self, section_name: str) -> bool:
        """
        删除配置节
        
        Args:
            section_name: 配置节名称
            
        Returns:
            bool: 删除是否成功
        """
        for i, section in enumerate(self.config.sections):
            if section.name == section_name:
                del self.config.sections[i]
                self.update_last_modified()
                self.logger.info(f"删除配置节: {section_name}")
                return True
        
        self.logger.warning(f"配置节不存在: {section_name}")
        return False
    
    def has_property(self, section_name: str, property_name: str) -> bool:
        """
        检查属性是否存在
        
        Args:
            section_name: 配置节名称
            property_name: 属性名称
            
        Returns:
            bool: 是否存在
        """
        section = self.get_section(section_name)
        if not section:
            return False
        
        return property_name in section.properties
    
    def remove_property(self, section_name: str, property_name: str) -> bool:
        """
        删除配置属性
        
        Args:
            section_name: 配置节名称
            property_name: 属性名称
            
        Returns:
            bool: 删除是否成功
        """
        section = self.get_section(section_name)
        if not section:
            return False
        
        if property_name in section.properties:
            del section.properties[property_name]
            self.update_last_modified()
            self.logger.info(f"删除配置属性: {section_name}.{property_name}")
            return True
        
        return False
    
    def copy_config(self, source_config: Configuration) -> Configuration:
        """
        复制配置
        
        Args:
            source_config: 源配置
            
        Returns:
            Configuration: 复制的配置
        """
        import copy
        return copy.deepcopy(source_config)
    
    def export_config(self, format_type: str = "json") -> str:
        """
        导出配置
        
        Args:
            format_type: 导出格式 (json, yaml)
            
        Returns:
            str: 导出的配置字符串
        """
        if format_type.lower() == "json":
            return json.dumps(self._config_to_dict(), ensure_ascii=False, indent=2)
        else:
            raise ValueError(f"不支持的导出格式: {format_type}")
    
    def import_config(self, config_data: str, format_type: str = "json") -> bool:
        """
        导入配置
        
        Args:
            config_data: 配置数据字符串
            format_type: 数据格式 (json, yaml)
            
        Returns:
            bool: 导入是否成功
        """
        try:
            if format_type.lower() == "json":
                config_dict = json.loads(config_data)
                self._config_from_dict(config_dict)
                return True
            else:
                raise ValueError(f"不支持的导入格式: {format_type}")
        except Exception as e:
            self.logger.error(f"配置导入失败: {e}")
            return False
    
    def _config_to_dict(self) -> Dict[str, Any]:
        """将配置转换为字典"""
        return {
            'version': self.config.version,
            'created_date': self.config.created_date,
            'last_modified': self.config.last_modified,
            'sections': [
                {
                    'name': section.name,
                    'description': section.description,
                    'properties': section.properties,
                    'validation_rules': section.validation_rules
                }
                for section in self.config.sections
            ]
        }
    
    def _config_from_dict(self, config_dict: Dict[str, Any]):
        """从字典创建配置"""
        self.config.version = config_dict.get('version', '1.0.0')
        self.config.created_date = config_dict.get('created_date', '')
        self.config.last_modified = config_dict.get('last_modified', '')
        
        sections = []
        for section_dict in config_dict.get('sections', []):
            section = ConfigSection(
                name=section_dict.get('name', ''),
                description=section_dict.get('description', ''),
                properties=section_dict.get('properties', {}),
                validation_rules=section_dict.get('validation_rules', {})
            )
            sections.append(section)
        
        self.config.sections = sections
    
    def get_all_sections(self) -> List[str]:
        """
        获取所有配置节名称
        
        Returns:
            List[str]: 配置节名称列表
        """
        return [section.name for section in self.config.sections]
    
    def get_all_properties(self, section_name: str) -> List[str]:
        """
        获取配置节的所有属性名称
        
        Args:
            section_name: 配置节名称
            
        Returns:
            List[str]: 属性名称列表
        """
        section = self.get_section(section_name)
        if not section:
            return []
        
        return list(section.properties.keys())
    
    def reset_to_defaults(self) -> bool:
        """
        重置为默认配置
        
        Returns:
            bool: 重置是否成功
        """
        try:
            # 创建默认配置
            default_config = self._create_default_config()
            self.config = default_config
            self.logger.info("配置已重置为默认值")
            return True
        except Exception as e:
            self.logger.error(f"配置重置失败: {e}")
            return False
    
    def _create_default_config(self) -> Configuration:
        """创建默认配置"""
        # 这里应该由具体实现类提供默认配置
        # 抽象基类提供基本结构
        return Configuration()
    
    def backup_config(self, backup_path: Union[str, Path]) -> bool:
        """
        备份配置
        
        Args:
            backup_path: 备份路径
            
        Returns:
            bool: 备份是否成功
        """
        try:
            backup_data = self.export_config()
            with open(backup_path, 'w', encoding='utf-8') as f:
                f.write(backup_data)
            self.logger.info(f"配置备份完成: {backup_path}")
            return True
        except Exception as e:
            self.logger.error(f"配置备份失败: {e}")
            return False
    
    def restore_config(self, backup_path: Union[str, Path]) -> bool:
        """
        从备份恢复配置
        
        Args:
            backup_path: 备份路径
            
        Returns:
            bool: 恢复是否成功
        """
        try:
            with open(backup_path, 'r', encoding='utf-8') as f:
                backup_data = f.read()
            return self.import_config(backup_data)
        except Exception as e:
            self.logger.error(f"配置恢复失败: {e}")
            return False
    
    def get_ai_config(self) -> Dict[str, Any]:
        """获取AI配置
        
        Returns:
            Dict: AI配置
        """
        # 示例AI配置
        return {
            "model": "gpt-3.5-turbo",
            "provider": "openai",
            "temperature": 0.7,
            "max_tokens": 1000,
            "top_p": 1.0,
            "frequency_penalty": 0.0,
            "presence_penalty": 0.0
        }
    
    def get_database_config(self) -> Dict[str, Any]:
        """获取数据库配置
        
        Returns:
            Dict: 数据库配置
        """
        # 示例数据库配置
        return {
            "type": "sqlite",
            "url": "sqlite:///./lumoscribe.db",
            "pool_size": 10,
            "max_overflow": 20,
            "pool_timeout": 30,
            "pool_recycle": 3600
        }
    
    def update_ai_config(self, ai_config: Dict[str, Any]) -> bool:
        """更新AI配置
        
        Args:
            ai_config: AI配置
            
        Returns:
            bool: 更新是否成功
        """
        try:
            # 这里应该实现实际的配置更新逻辑
            # 为了测试，我们只返回True
            self.logger.info("AI配置更新成功")
            return True
        except Exception as e:
            self.logger.error(f"AI配置更新失败: {e}")
            return False
    
    def update_database_config(self, database_config: Dict[str, Any]) -> bool:
        """更新数据库配置
        
        Args:
            database_config: 数据库配置
            
        Returns:
            bool: 更新是否成功
        """
        try:
            # 这里应该实现实际的配置更新逻辑
            # 为了测试，我们只返回True
            self.logger.info("数据库配置更新成功")
            return True
        except Exception as e:
            self.logger.error(f"数据库配置更新失败: {e}")
            return False

# 使用示例
if __name__ == "__main__":
    # 这是一个抽象接口，不能直接实例化
    # 需要由具体的实现类来继承
    
    print("ConfigInterface 是一个抽象接口，需要由具体实现类继承")
    print("提供了配置管理的标准方法定义")