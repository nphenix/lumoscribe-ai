"""
文档处理接口
定义文档处理的标准接口
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional


class DocumentProcessingInterface(ABC):
    """文档处理接口"""
    
    @abstractmethod
    def process_document(self, file_path: str, options: Dict[str, Any] = None) -> str:
        """处理文档
        
        Args:
            file_path: 文档文件路径
            options: 处理选项
            
        Returns:
            str: 处理后的文本内容
        """
        pass
    
    @abstractmethod
    def get_supported_formats(self) -> List[str]:
        """获取支持的文件格式
        
        Returns:
            List[str]: 支持的格式列表
        """
        pass
    
    @abstractmethod
    def validate_file(self, file_path: str) -> bool:
        """验证文件是否有效
        
        Args:
            file_path: 文件路径
            
        Returns:
            bool: 文件是否有效
        """
        pass
    
    def batch_process_documents(self, file_paths: List[str], options: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """批量处理文档
        
        Args:
            file_paths: 文件路径列表
            options: 处理选项
            
        Returns:
            List[Dict]: 处理结果列表
        """
        results = []
        for file_path in file_paths:
            try:
                content = self.process_document(file_path, options)
                results.append({
                    'file_path': file_path,
                    'status': 'success',
                    'content': content
                })
            except Exception as e:
                results.append({
                    'file_path': file_path,
                    'status': 'error',
                    'error': str(e)
                })
        return results