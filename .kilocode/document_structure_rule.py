#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Kilo Code 插件规则：文档结构管理规则
用于管理和维护项目文档结构，确保文档组织的合理性和一致性
"""

import os
import re
from typing import List, Dict, Any

class DocumentStructureRule:
    """文档结构管理规则类"""
    
    def __init__(self):
        self.rule_name = "document_structure"
        self.description = "管理项目文档结构，确保文档组织的合理性和一致性"
        self.priority = 90  # 优先级，数值越大优先级越高
        self.enabled = True
        
        # 文档分类规则
        self.document_patterns = {
            "core_documents": [
                r"SRS_.*\.md$",  # 需求规格说明书
                r"HLD_.*\.md$",  # 概要设计文档
                r"FDD_.*\.md$"   # 功能设计文档
            ],
            "detailed_design": [
                r"DDS_.*\.md$"    # 详细设计系列
            ],
            "development": [
                r"ci-cd-manual\.md$",
                r"development.*\.md$",
                r"api.*\.md$"
            ],
            "archive": [
                r"ARCHIVE/.*\.md$"
            ],
            "navigation": [
                r"README\.md$",
                r".*导航.*\.md$"
            ]
        }
        
        # 推荐的文档结构
        self.recommended_structure = {
            "docs/": {
                "核心文档体系": ["SRS_*.md", "HLD_*.md", "FDD_*.md"],
                "详细设计文档体系": ["DDS_*.md"],
                "开发与运维": ["ci-cd-manual.md"],
                "ARCHIVE": ["ARCHIVE/*.md"],
                "导航文件": ["README.md", "文档拆分说明.md"]
            }
        }
    
    def should_apply(self, file_path: str) -> bool:
        """判断是否应该应用此规则"""
        if not self.enabled:
            return False
            
        # 检查是否在docs目录下
        if not file_path.startswith('docs/'):
            return False
            
        # 检查是否在排除的目录中
        excluded_paths = ['docs/ARCHIVE/', 'docs/导航文件/']
        if any(file_path.startswith(path) for path in excluded_paths):
            return False
            
        return True
    
    def check_structure(self, docs_path: str = "docs") -> List[Dict[str, Any]]:
        """检查文档结构是否合理"""
        issues = []
        
        try:
            # 检查核心文档体系目录
            core_docs_path = os.path.join(docs_path, "核心文档体系")
            if os.path.exists(core_docs_path):
                core_files = os.listdir(core_docs_path)
                core_docs = [f for f in core_files if f.startswith(('SRS_', 'HLD_', 'FDD_'))]
                if len(core_docs) < 3:
                    issues.append({
                        'rule': self.rule_name,
                        'severity': 'warning',
                        'message': f'核心文档体系不完整，建议包含SRS、HLD、FDD三类文档，当前有{len(core_docs)}个',
                        'file_path': core_docs_path,
                        'missing_docs': ['SRS_*.md', 'HLD_*.md', 'FDD_*.md']
                    })
                else:
                    issues.append({
                        'rule': self.rule_name,
                        'severity': 'info',
                        'message': f'核心文档体系包含{len(core_docs)}个文档，结构完整',
                        'file_path': core_docs_path,
                        'status': 'good'
                    })
            
            # 检查详细设计文档体系目录
            detailed_design_path = os.path.join(docs_path, "详细设计文档体系")
            if os.path.exists(detailed_design_path):
                detailed_files = os.listdir(detailed_design_path)
                dds_docs = [f for f in detailed_files if f.startswith('DDS_')]
                issues.append({
                    'rule': self.rule_name,
                    'severity': 'info',
                    'message': f'详细设计文档体系包含{len(dds_docs)}个DDS文档，结构良好',
                    'file_path': detailed_design_path,
                    'status': 'good'
                })
            
            # 检查开发与运维目录
            dev_ops_path = os.path.join(docs_path, "开发与运维")
            if os.path.exists(dev_ops_path):
                dev_files = os.listdir(dev_ops_path)
                issues.append({
                    'rule': self.rule_name,
                    'severity': 'info',
                    'message': f'开发与运维目录包含{len(dev_files)}个文档，结构合理',
                    'file_path': dev_ops_path,
                    'status': 'good'
                })
            
            # 检查ARCHIVE目录
            archive_path = os.path.join(docs_path, "ARCHIVE")
            if os.path.exists(archive_path):
                archive_files = os.listdir(archive_path)
                if not archive_files:
                    issues.append({
                        'rule': self.rule_name,
                        'severity': 'info',
                        'message': 'ARCHIVE目录存在但为空，建议将不再使用的文档移入此目录',
                        'file_path': archive_path,
                        'recommended_action': '将过时或重复的文档移动到ARCHIVE目录'
                    })
                else:
                    issues.append({
                        'rule': self.rule_name,
                        'severity': 'info',
                        'message': f'ARCHIVE目录包含{len(archive_files)}个归档文档，结构良好',
                        'file_path': archive_path,
                        'status': 'good'
                    })
            
            # 检查导航文件目录
            navigation_path = os.path.join(docs_path, "导航文件")
            if os.path.exists(navigation_path):
                nav_files = os.listdir(navigation_path)
                issues.append({
                    'rule': self.rule_name,
                    'severity': 'info',
                    'message': f'导航文件目录包含{len(nav_files)}个导航文档，结构合理',
                    'file_path': navigation_path,
                    'status': 'good'
                })
            
            # 检查根目录的README文件
            readme_path = os.path.join(docs_path, 'README.md')
            if os.path.exists(readme_path):
                issues.append({
                    'rule': self.rule_name,
                    'severity': 'info',
                    'message': 'docs/README.md导航文件存在，提供良好的文档导航',
                    'file_path': readme_path,
                    'status': 'good'
                })
            
            # 检查各个子目录中的大文档（超过5000行）
            subdirectories = ['核心文档体系', '详细设计文档体系', '开发与运维']
            for subdir in subdirectories:
                subdir_path = os.path.join(docs_path, subdir)
                if os.path.exists(subdir_path):
                    self._check_large_files(subdir_path, issues)
            
        except Exception as e:
            issues.append({
                'rule': self.rule_name,
                'severity': 'error',
                'message': f'检查文档结构时发生错误: {str(e)}',
                'file_path': docs_path
            })
        
        return issues
    
    def _check_large_files(self, directory_path: str, issues: List[Dict]) -> None:
        """检查目录中的大文件"""
        try:
            files = os.listdir(directory_path)
            for file in files:
                if file.endswith('.md'):
                    file_path = os.path.join(directory_path, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            lines = f.readlines()
                            if len(lines) > 5000:
                                issues.append({
                                    'rule': self.rule_name,
                                    'severity': 'warning',
                                    'message': f'文档 {file} 过长({len(lines)}行)，建议拆分为更小的文档',
                                    'file_path': file_path,
                                    'line_count': len(lines),
                                    'recommended_action': '考虑将大文档按功能模块拆分'
                                })
                    except Exception as e:
                        issues.append({
                            'rule': self.rule_name,
                            'severity': 'error',
                            'message': f'无法读取文档 {file}: {str(e)}',
                            'file_path': file_path
                        })
        except Exception as e:
            issues.append({
                'rule': self.rule_name,
                'severity': 'error',
                'message': f'检查目录 {directory_path} 时发生错误: {str(e)}',
                'file_path': directory_path
            })
    
    def get_structure_suggestions(self) -> List[str]:
        """获取文档结构优化建议"""
        suggestions = [
            "1. 将过时或重复的文档移入ARCHIVE目录",
            "2. 确保docs/README.md导航文件存在并保持更新",
            "3. 将过长的文档（>5000行）按功能模块拆分",
            "4. 确保核心文档体系完整（SRS、HLD、FDD）",
            "5. 使用统一的命名规范（SRS_、HLD_、FDD_、DDS_）",
            "6. 定期检查文档间的引用关系",
            "7. 建立文档版本管理机制",
            "8. 保持各子目录结构的清晰和一致性"
        ]
        return suggestions
    
    def get_rule_info(self) -> Dict[str, Any]:
        """获取规则信息"""
        return {
            'name': self.rule_name,
            'description': self.description,
            'priority': self.priority,
            'enabled': self.enabled,
            'document_patterns': self.document_patterns,
            'recommended_structure': self.recommended_structure,
            'suggestions': self.get_structure_suggestions()
        }

# 全局规则实例
document_structure_rule = DocumentStructureRule()

def get_structure_rules():
    """返回文档结构管理规则"""
    return [document_structure_rule]

def analyze_structure(docs_path: str = "docs") -> Dict[str, Any]:
    """分析文档结构"""
    if not document_structure_rule.should_apply(f"{docs_path}/"):
        return {'applied': False, 'issues': [], 'suggestions': []}
    
    issues = document_structure_rule.check_structure(docs_path)
    suggestions = document_structure_rule.get_structure_suggestions()
    
    return {
        'applied': True,
        'issues': issues,
        'suggestions': suggestions,
        'rule_info': document_structure_rule.get_rule_info()
    }

if __name__ == "__main__":
    # 测试代码
    result = analyze_structure("docs")
    print("文档结构分析结果:")
    print(f"规则信息: {result['rule_info']['name']}")
    print(f"发现的问题: {len(result['issues'])} 个")
    for issue in result['issues']:
        print(f"  - {issue['severity'].upper()}: {issue['message']}")
    
    print(f"\n优化建议 ({len(result['suggestions'])} 条):")
    for i, suggestion in enumerate(result['suggestions'], 1):
        print(f"  {suggestion}")