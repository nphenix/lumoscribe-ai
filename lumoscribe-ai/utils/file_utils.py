#!/usr/bin/env python3
"""
Lumoscribe AI - 文件处理工具
基于Phase 1架构设计的文件处理函数
"""

import os
import tempfile
from pathlib import Path
from typing import Optional, Dict
import logging
import shutil

logger = logging.getLogger(__name__)


class FileUtils:
    """文件处理工具类"""
    
    @staticmethod
    def get_file_info(file_path: str) -> Dict[str, any]:
        """获取文件信息"""
        try:
            if not os.path.exists(file_path):
                logger.error(f"文件不存在: {file_path}")
                return {}
            
            stat = os.stat(file_path)
            return {
                "size": stat.st_size,
                "created": stat.st_ctime,
                "modified": stat.st_mtime,
                "extension": Path(file_path).suffix.lower(),
                "name": Path(file_path).stem,
                "path": os.path.abspath(file_path)
            }
        except Exception as e:
            logger.error(f"获取文件信息失败: {file_path}, 错误: {e}")
            return {}
    
    @staticmethod
    def create_temp_file(suffix: str = None, prefix: str = "lumoscribe_") -> str:
        """创建临时文件"""
        try:
            temp_file = tempfile.NamedTemporaryFile(suffix=suffix, prefix=prefix, delete=False)
            return temp_file.name
        except Exception as e:
            logger.error(f"创建临时文件失败: {e}")
            raise
    
    @staticmethod
    def ensure_directory(path: str) -> bool:
        """确保目录存在"""
        try:
            Path(path).mkdir(parents=True, exist_ok=True)
            return True
        except Exception as e:
            logger.error(f"创建目录失败: {path}, 错误: {e}")
            return False
    
    @staticmethod
    def copy_file(source: str, destination: str) -> bool:
        """复制文件"""
        try:
            if not os.path.exists(source):
                logger.error(f"源文件不存在: {source}")
                return False
            
            shutil.copy2(source, destination)
            logger.info(f"文件复制成功: {source} -> {destination}")
            return True
        except Exception as e:
            logger.error(f"文件复制失败: {source} -> {destination}, 错误: {e}")
            return False
    
    @staticmethod
    def delete_file(file_path: str) -> bool:
        """删除文件"""
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"文件删除成功: {file_path}")
                return True
            else:
                logger.warning(f"文件不存在，无需删除: {file_path}")
                return True
        except Exception as e:
            logger.error(f"文件删除失败: {file_path}, 错误: {e}")
            return False
    
    @staticmethod
    def list_files(directory: str, recursive: bool = False, extensions: list = None) -> list:
        """列出目录中的文件"""
        try:
            if not os.path.exists(directory):
                logger.error(f"目录不存在: {directory}")
                return []
            
            files = []
            if recursive:
                for root, dirs, filenames in os.walk(directory):
                    for filename in filenames:
                        file_path = os.path.join(root, filename)
                        if extensions is None or Path(file_path).suffix.lower() in extensions:
                            files.append(file_path)
            else:
                for filename in os.listdir(directory):
                    file_path = os.path.join(directory, filename)
                    if os.path.isfile(file_path) and (extensions is None or Path(file_path).suffix.lower() in extensions):
                        files.append(file_path)
            
            return files
        except Exception as e:
            logger.error(f"列出文件失败: {directory}, 错误: {e}")
            return []
    
    @staticmethod
    def get_file_size_mb(file_path: str) -> float:
        """获取文件大小（MB）"""
        try:
            if not os.path.exists(file_path):
                return 0.0
            
            size_bytes = os.path.getsize(file_path)
            return size_bytes / (1024 * 1024)
        except Exception as e:
            logger.error(f"获取文件大小失败: {file_path}, 错误: {e}")
            return 0.0
    
    @staticmethod
    def is_file_readable(file_path: str) -> bool:
        """检查文件是否可读"""
        try:
            return os.access(file_path, os.R_OK)
        except Exception as e:
            logger.error(f"检查文件可读性失败: {file_path}, 错误: {e}")
            return False
    
    @staticmethod
    def get_file_creation_time(file_path: str) -> float:
        """获取文件创建时间"""
        try:
            if not os.path.exists(file_path):
                return 0.0
            
            return os.path.getctime(file_path)
        except Exception as e:
            logger.error(f"获取文件创建时间失败: {file_path}, 错误: {e}")
            return 0.0
    
    @staticmethod
    def get_file_modification_time(file_path: str) -> float:
        """获取文件修改时间"""
        try:
            if not os.path.exists(file_path):
                return 0.0
            
            return os.path.getmtime(file_path)
        except Exception as e:
            logger.error(f"获取文件修改时间失败: {file_path}, 错误: {e}")
            return 0.0
    
    @staticmethod
    def read_file(file_path: str, encoding: str = 'utf-8') -> str:
        """读取文件内容"""
        try:
            if not os.path.exists(file_path):
                logger.error(f"文件不存在: {file_path}")
                return ""
            
            with open(file_path, 'r', encoding=encoding) as f:
                content = f.read()
            
            logger.info(f"文件读取成功: {file_path}")
            return content
        except Exception as e:
            logger.error(f"文件读取失败: {file_path}, 错误: {e}")
            return ""
    
    @staticmethod
    def write_file(file_path: str, content: str, encoding: str = 'utf-8') -> bool:
        """写入文件内容"""
        try:
            # 确保目录存在
            directory = os.path.dirname(file_path)
            if directory and not os.path.exists(directory):
                os.makedirs(directory, exist_ok=True)
            
            with open(file_path, 'w', encoding=encoding) as f:
                f.write(content)
            
            logger.info(f"文件写入成功: {file_path}")
            return True
        except Exception as e:
            logger.error(f"文件写入失败: {file_path}, 错误: {e}")
            return False

def get_file_info(file_path: str) -> Dict[str, any]:
    """获取文件信息"""
    try:
        if not os.path.exists(file_path):
            logger.error(f"文件不存在: {file_path}")
            return {}
        
        stat = os.stat(file_path)
        return {
            "size": stat.st_size,
            "created": stat.st_ctime,
            "modified": stat.st_mtime,
            "extension": Path(file_path).suffix.lower(),
            "name": Path(file_path).stem,
            "path": os.path.abspath(file_path)
        }
    except Exception as e:
        logger.error(f"获取文件信息失败: {file_path}, 错误: {e}")
        return {}

def create_temp_file(suffix: str = None, prefix: str = "lumoscribe_") -> str:
    """创建临时文件"""
    try:
        temp_file = tempfile.NamedTemporaryFile(suffix=suffix, prefix=prefix, delete=False)
        return temp_file.name
    except Exception as e:
        logger.error(f"创建临时文件失败: {e}")
        raise

def ensure_directory(path: str) -> bool:
    """确保目录存在"""
    try:
        Path(path).mkdir(parents=True, exist_ok=True)
        return True
    except Exception as e:
        logger.error(f"创建目录失败: {path}, 错误: {e}")
        return False

def copy_file(source: str, destination: str) -> bool:
    """复制文件"""
    try:
        if not os.path.exists(source):
            logger.error(f"源文件不存在: {source}")
            return False
        
        shutil.copy2(source, destination)
        logger.info(f"文件复制成功: {source} -> {destination}")
        return True
    except Exception as e:
        logger.error(f"文件复制失败: {source} -> {destination}, 错误: {e}")
        return False

def delete_file(file_path: str) -> bool:
    """删除文件"""
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            logger.info(f"文件删除成功: {file_path}")
            return True
        else:
            logger.warning(f"文件不存在，无需删除: {file_path}")
            return True
    except Exception as e:
        logger.error(f"文件删除失败: {file_path}, 错误: {e}")
        return False

def list_files(directory: str, recursive: bool = False, extensions: list = None) -> list:
    """列出目录中的文件"""
    try:
        if not os.path.exists(directory):
            logger.error(f"目录不存在: {directory}")
            return []
        
        files = []
        if recursive:
            for root, dirs, filenames in os.walk(directory):
                for filename in filenames:
                    file_path = os.path.join(root, filename)
                    if extensions is None or Path(file_path).suffix.lower() in extensions:
                        files.append(file_path)
        else:
            for filename in os.listdir(directory):
                file_path = os.path.join(directory, filename)
                if os.path.isfile(file_path) and (extensions is None or Path(file_path).suffix.lower() in extensions):
                    files.append(file_path)
        
        return files
    except Exception as e:
        logger.error(f"列出文件失败: {directory}, 错误: {e}")
        return []

def get_file_size_mb(file_path: str) -> float:
    """获取文件大小（MB）"""
    try:
        if not os.path.exists(file_path):
            return 0.0
        
        size_bytes = os.path.getsize(file_path)
        return size_bytes / (1024 * 1024)
    except Exception as e:
        logger.error(f"获取文件大小失败: {file_path}, 错误: {e}")
        return 0.0

def is_file_readable(file_path: str) -> bool:
    """检查文件是否可读"""
    try:
        return os.access(file_path, os.R_OK)
    except Exception as e:
        logger.error(f"检查文件可读性失败: {file_path}, 错误: {e}")
        return False

def get_file_creation_time(file_path: str) -> float:
    """获取文件创建时间"""
    try:
        if not os.path.exists(file_path):
            return 0.0
        
        return os.path.getctime(file_path)
    except Exception as e:
        logger.error(f"获取文件创建时间失败: {file_path}, 错误: {e}")
        return 0.0

def get_file_modification_time(file_path: str) -> float:
    """获取文件修改时间"""
    try:
        if not os.path.exists(file_path):
            return 0.0
        
        return os.path.getmtime(file_path)
    except Exception as e:
        logger.error(f"获取文件修改时间失败: {file_path}, 错误: {e}")
        return 0.0

def read_file(file_path: str, encoding: str = 'utf-8') -> str:
    """读取文件内容"""
    try:
        if not os.path.exists(file_path):
            logger.error(f"文件不存在: {file_path}")
            return ""
        
        with open(file_path, 'r', encoding=encoding) as f:
            content = f.read()
        
        logger.info(f"文件读取成功: {file_path}")
        return content
    except Exception as e:
        logger.error(f"文件读取失败: {file_path}, 错误: {e}")
        return ""

def write_file(file_path: str, content: str, encoding: str = 'utf-8') -> bool:
    """写入文件内容"""
    try:
        # 确保目录存在
        directory = os.path.dirname(file_path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)
        
        with open(file_path, 'w', encoding=encoding) as f:
            f.write(content)
        
        logger.info(f"文件写入成功: {file_path}")
        return True
    except Exception as e:
        logger.error(f"文件写入失败: {file_path}, 错误: {e}")
        return False