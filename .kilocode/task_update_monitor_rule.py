import os
import re
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any
import logging

class TaskUpdateMonitorRule:
    """
    任务更新监控规则：确保TODO列表及时更新
    """
    
    def __init__(self):
        self.rule_name = "task_update_monitor_rule"
        self.priority = 105
        self.enabled = True
        self.warning_message = "📅 提醒：检测到TODO列表可能需要更新，请检查任务状态是否准确"
        
        # 监控的TODO文件
        self.monitored_files = [
            "docs/PROCESS_CONTROL/PROJECT_TODOS.md"
        ]
        
        # 检查频率（天）
        self.check_frequency = 1  # 每天检查
        
        # 任务状态模式
        self.task_patterns = {
            "pending": r"^\s*-\s*\[\s*\]\s*(.+)$",
            "completed": r"^\s*-\s*\[x\]\s*(.+)$",
            "in_progress": r"^\s*-\s*\[-\]\s*(.+)$"
        }
    
    def should_apply(self, file_path: str) -> bool:
        """
        判断规则是否适用于该文件
        """
        return file_path in self.monitored_files
    
    def validate_file(self, file_path: str) -> Dict[str, Any]:
        """
        验证TODO文件的状态
        """
        result = {
            "valid": True,
            "warnings": [],
            "errors": [],
            "suggestions": [],
            "statistics": {}
        }
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 分析任务状态
            stats = self._analyze_task_status(content)
            result["statistics"] = stats
            
            # 检查是否有长期未完成的任务
            pending_tasks = stats.get("pending_tasks", [])
            if pending_tasks:
                result["warnings"].append(
                    f"发现 {len(pending_tasks)} 个待完成任务，建议定期检查进度"
                )
            
            # 检查是否有进行中的任务超过预期时间
            in_progress_tasks = stats.get("in_progress_tasks", [])
            if in_progress_tasks:
                result["warnings"].append(
                    f"发现 {len(in_progress_tasks)} 个进行中任务，建议关注完成时间"
                )
            
            # 检查文件是否近期有更新
            file_modified_time = datetime.fromtimestamp(os.path.getmtime(file_path))
            time_since_update = datetime.now() - file_modified_time
            
            if time_since_update > timedelta(days=self.check_frequency):
                result["warnings"].append(
                    f"TODO列表已有 {time_since_update.days} 天未更新，建议及时维护"
                )
        
        except Exception as e:
            result["errors"].append(f"读取文件时出错: {str(e)}")
            result["valid"] = False
        
        return result
    
    def _analyze_task_status(self, content: str) -> Dict[str, Any]:
        """
        分析任务状态统计
        """
        lines = content.split('\n')
        stats = {
            "total_tasks": 0,
            "pending_tasks": [],
            "completed_tasks": [],
            "in_progress_tasks": [],
            "pending_count": 0,
            "completed_count": 0,
            "in_progress_count": 0
        }
        
        for line in lines:
            line = line.strip()
            
            # 检查待完成任务
            pending_match = re.match(self.task_patterns["pending"], line)
            if pending_match:
                stats["pending_tasks"].append(pending_match.group(1))
                stats["pending_count"] += 1
                stats["total_tasks"] += 1
                continue
            
            # 检查已完成任务
            completed_match = re.match(self.task_patterns["completed"], line)
            if completed_match:
                stats["completed_tasks"].append(completed_match.group(1))
                stats["completed_count"] += 1
                stats["total_tasks"] += 1
                continue
            
            # 检查进行中任务
            in_progress_match = re.match(self.task_patterns["in_progress"], line)
            if in_progress_match:
                stats["in_progress_tasks"].append(in_progress_match.group(1))
                stats["in_progress_count"] += 1
                stats["total_tasks"] += 1
        
        return stats
    
    def generate_suggestions(self, stats: Dict[str, Any]) -> List[str]:
        """
        根据统计信息生成建议
        """
        suggestions = []
        
        total = stats.get("total_tasks", 0)
        completed = stats.get("completed_count", 0)
        
        if total > 0:
            completion_rate = (completed / total) * 100
            suggestions.append(f"当前任务完成率: {completion_rate:.1f}%")
        
        pending_count = stats.get("pending_count", 0)
        if pending_count > 5:
            suggestions.append(f"建议优先处理 {pending_count} 个待完成任务")
        
        in_progress_count = stats.get("in_progress_count", 0)
        if in_progress_count > 0:
            suggestions.append(f"关注 {in_progress_count} 个进行中任务的进度")
        
        return suggestions
    
    def get_warning_message(self) -> str:
        """
        获取警告信息
        """
        return self.warning_message

# 全局实例
task_update_monitor_rule = TaskUpdateMonitorRule()

def validate_todo_file(file_path: str) -> Dict[str, Any]:
    """
    验证TODO文件是否需要更新
    """
    if not task_update_monitor_rule.enabled:
        return {"valid": True, "warnings": [], "errors": [], "suggestions": []}
    
    if not task_update_monitor_rule.should_apply(file_path):
        return {"valid": True, "warnings": [], "errors": [], "suggestions": []}
    
    return task_update_monitor_rule.validate_file(file_path)

def get_warning_message() -> str:
    """
    获取警告信息
    """
    return task_update_monitor_rule.get_warning_message()