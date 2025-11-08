#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Kilo Code 插件规则：作者信息自动替换规则
用于将文档中的作者信息从"kilo code"自动替换为"于海"
"""

import re
import os
import subprocess
from typing import List, Dict, Any

class AuthorReplacementRule:
    """作者信息替换规则类"""
    
    def __init__(self):
        self.rule_name = "author_replacement"
        self.description = "自动将文档中的'kilo code'替换为'于海'，优先使用PowerShell友好命令"
        self.priority = 100  # 优先级，数值越大优先级越高
        self.enabled = True
        self.file_patterns = ["*.md", "*.txt", "*.rst"]  # 适用的文件类型
        
        # 正则表达式模式
        self.patterns = {
            "kilo_code_full": re.compile(r'Kilo Code', re.IGNORECASE),
            "kilo_code_lower": re.compile(r'kilo code', re.IGNORECASE),
        }
        
        # 替换映射
        self.replacement_map = {
            "Kilo Code": "于海",
            "kilo code": "于海",
        }
    
    def should_apply(self, file_path: str) -> bool:
        """判断是否应该应用此规则"""
        if not self.enabled:
            return False
            
        # 检查文件类型
        file_ext = os.path.splitext(file_path)[1].lower()
        if file_ext not in [pattern.replace('*', '') for pattern in self.file_patterns]:
            return False
            
        # 检查是否在docs目录下且不在排除目录中
        if not file_path.startswith('docs/'):
            return False
            
        # 排除特定目录
        excluded_paths = ['docs/ARCHIVE/', 'docs/导航文件/']
        if any(file_path.startswith(path) for path in excluded_paths):
            return False
            
        return True
    
    def check_content(self, content: str) -> List[Dict[str, Any]]:
        """检查内容中是否包含需要替换的文本"""
        issues = []
        
        for pattern_name, pattern in self.patterns.items():
            matches = pattern.finditer(content)
            
            for match in matches:
                issues.append({
                    'rule': self.rule_name,
                    'severity': 'warning',  # 可以是 error, warning, info
                    'message': f'发现作者信息 "{match.group()}"，建议替换为 "于海"',
                    'line': content.count('\n', 0, match.start()) + 1,
                    'column': match.start() - content.rfind('\n', 0, match.start()),
                    'length': len(match.group()),
                    'original_text': match.group(),
                    'suggested_replacement': self.replacement_map.get(match.group(), "于海"),
                    'pattern': pattern_name,
                    'powerShellFriendly': True  # 标记为PowerShell友好
                })
        
        return issues
    
    def fix_content(self, content: str) -> str:
        """自动修复内容"""
        if not self.enabled:
            return content
            
        fixed_content = content
        
        # 按优先级顺序进行替换
        for original, replacement in self.replacement_map.items():
            pattern = self.patterns.get(f"{original.lower().replace(' ', '_')}_lower",
                                      re.compile(re.escape(original), re.IGNORECASE))
            fixed_content = pattern.sub(replacement, fixed_content)
        
        return fixed_content
    
    def get_rule_info(self) -> Dict[str, Any]:
        """获取规则信息"""
        return {
            'name': self.rule_name,
            'description': self.description,
            'priority': self.priority,
            'enabled': self.enabled,
            'file_patterns': self.file_patterns,
            'patterns': list(self.patterns.keys()),
            'powerShellFriendly': True,  # 支持PowerShell友好命令
            'recommendedCommands': [
                "Get-Content *.md | ForEach-Object { $_ -replace 'Kilo Code', '于海' } | Set-Content *.md",
                "Get-ChildItem docs/*.md | ForEach-Object { (Get-Content $_.FullName) -replace 'kilo code', '于海' | Set-Content $_.FullName }"
            ]
        }
    
    def execute_powershell_command(self, command: str) -> Dict[str, Any]:
        """执行PowerShell命令"""
        try:
            result = subprocess.run(
                ["powershell", "-Command", command],
                capture_output=True,
                text=True,
                encoding='utf-8',
                shell=True
            )
            
            return {
                'success': result.returncode == 0,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'returncode': result.returncode
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'stdout': '',
                'stderr': '执行PowerShell命令时发生错误'
            }

# 全局规则实例
author_replacement_rule = AuthorReplacementRule()

def get_rules():
    """返回所有规则"""
    return [author_replacement_rule]

def process_file(file_path: str, content: str) -> Dict[str, Any]:
    """处理单个文件"""
    if not author_replacement_rule.should_apply(file_path):
        return {'applied': False, 'issues': [], 'fixed_content': content}
    
    issues = author_replacement_rule.check_content(content)
    fixed_content = author_replacement_rule.fix_content(content)
    
    return {
        'applied': True,
        'issues': issues,
        'fixed_content': fixed_content,
        'rule_info': author_replacement_rule.get_rule_info()
    }

def get_powershell_commands():
    """获取推荐的PowerShell命令"""
    return author_replacement_rule.get_rule_info().get('recommendedCommands', [])

if __name__ == "__main__":
    # 测试代码
    test_content = """# 测试文档
    
    本文档由 Kilo Code 编写。
    
    更多信息请联系 kilo code。
    """
    
    result = process_file("docs/test.md", test_content)
    print("规则信息:", result['rule_info'])
    print("发现的问题:", result['issues'])
    print("修复后的内容:")
    print(result['fixed_content'])
    
    # 测试PowerShell命令
    print("\n测试PowerShell命令:")
    powershell_demo = get_powershell_commands()
    for cmd in powershell_demo:
        print(f"  {cmd}")
    print("\n推荐的PowerShell命令:")
    for cmd in get_powershell_commands():
        print(f"  {cmd}")