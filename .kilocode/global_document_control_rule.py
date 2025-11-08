import os
import re
from pathlib import Path
from typing import List, Dict, Any
import logging

class GlobalDocumentControlRule:
    """
    全局规则：过程控制文档和测试验证代码不创建在主仓库中
    """
    
    def __init__(self):
        self.rule_name = "global_document_control_rule"
        self.priority = 110
        self.enabled = True
        self.warning_message = "⚠️ 警告：过程控制文档和测试验证代码不应放在主仓库的公开目录中，请使用专用的私有目录"
        
        # 限制的路径（不应存放过程控制和测试验证内容）
        self.restricted_paths = [
            "docs/",
            "services/",
            "lumoscribe/",
            "monitoring/",
            "pipelines/",
            "deployments/"
        ]
        
        # 允许的路径（专门用于存放过程控制和测试验证内容）
        self.allowed_paths = [
            "docs/PROCESS_CONTROL/",
            "docs/TEST_VERIFICATION/",
            "devops/process-control/",
            "devops/test-verification/"
        ]
        
        # 相关文件模式
        self.file_patterns = [
            "*.md", "*.txt", "*.py", "*.sh", "*.yml", "*.yaml"
        ]
    
    def should_apply(self, file_path: str) -> bool:
        """
        判断规则是否适用于该文件
        """
        # 检查文件是否在受限路径中
        for restricted_path in self.restricted_paths:
            if file_path.startswith(restricted_path):
                return True
        
        # 检查文件是否在允许路径中
        for allowed_path in self.allowed_paths:
            if file_path.startswith(allowed_path):
                return True
        
        return False
    
    def validate_path(self, file_path: str) -> Dict[str, Any]:
        """
        验证文件路径是否符合全局规则
        """
        result = {
            "valid": True,
            "warnings": [],
            "errors": [],
            "suggestions": []
        }
        
        # 检查是否在受限路径中
        for restricted_path in self.restricted_paths:
            if file_path.startswith(restricted_path):
                # 检查文件类型是否可能包含过程控制或测试验证内容
                if self._is_process_or_test_file(file_path):
                    result["valid"] = False
                    result["errors"].append(
                        f"文件 {file_path} 包含过程控制或测试验证内容，但位于受限路径 {restricted_path} 中"
                    )
                    result["suggestions"].append(
                        f"建议将文件移动到以下目录之一：{', '.join(self.allowed_paths)}"
                    )
        
        # 检查是否在允许路径中但内容不合适
        for allowed_path in self.allowed_paths:
            if file_path.startswith(allowed_path):
                # 允许路径中的文件通常是可以接受的
                pass
        
        return result
    
    def _is_process_or_test_file(self, file_path: str) -> bool:
        """
        判断文件是否可能包含过程控制或测试验证内容
        """
        file_name = os.path.basename(file_path).lower()
        
        # 检查文件名是否包含过程控制关键词
        process_keywords = [
            "todo", "plan", "schedule", "milestone", "progress", 
            "status", "report", "control", "process", "verification",
            "test", "validate", "quality", "review", "audit"
        ]
        
        for keyword in process_keywords:
            if keyword in file_name:
                return True
        
        # 检查文件内容（如果可读）
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read(1000)  # 只读取前1000个字符
                content_lower = content.lower()
                
                for keyword in process_keywords:
                    if keyword in content_lower:
                        return True
        except:
            pass
        
        return False
    
    def get_warning_message(self) -> str:
        """
        获取警告信息
        """
        return self.warning_message

# 全局实例
global_document_control_rule = GlobalDocumentControlRule()

def validate_file(file_path: str) -> Dict[str, Any]:
    """
    验证文件是否符合全局文档控制规则
    """
    if not global_document_control_rule.enabled:
        return {"valid": True, "warnings": [], "errors": [], "suggestions": []}
    
    if not global_document_control_rule.should_apply(file_path):
        return {"valid": True, "warnings": [], "errors": [], "suggestions": []}
    
    return global_document_control_rule.validate_path(file_path)

def get_warning_message() -> str:
    """
    获取警告信息
    """
    return global_document_control_rule.get_warning_message()