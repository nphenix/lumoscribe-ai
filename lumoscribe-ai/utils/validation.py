#!/usr/bin/env python3
"""
Lumoscribe AI - 验证工具
基于Phase 1架构设计的验证函数
"""

import re
import logging
from typing import List, Any, Dict

logger = logging.getLogger(__name__)

def validate_required_fields(data: Dict[str, Any], required_fields: List[str]) -> List[str]:
    """验证必需字段"""
    missing_fields = []
    for field in required_fields:
        if field not in data or data[field] is None:
            missing_fields.append(field)
    
    if missing_fields:
        logger.error(f"缺少必需字段: {missing_fields}")
    
    return missing_fields

def validate_file_size(file_path: str, max_size: int) -> bool:
    """验证文件大小"""
    try:
        import os
        if not os.path.exists(file_path):
            logger.error(f"文件不存在: {file_path}")
            return False
        
        file_size = os.path.getsize(file_path)
        if file_size > max_size:
            logger.error(f"文件 {file_path} 超过最大大小限制 {max_size} 字节")
            return False
        return True
    except Exception as e:
        logger.error(f"验证文件大小失败: {file_path}, 错误: {e}")
        return False

def validate_file_extension(file_path: str, allowed_extensions: List[str]) -> bool:
    """验证文件扩展名"""
    try:
        import os
        if not os.path.exists(file_path):
            logger.error(f"文件不存在: {file_path}")
            return False
        
        extension = os.path.splitext(file_path)[1].lower()
        if extension not in allowed_extensions:
            logger.error(f"文件 {file_path} 具有不允许的扩展名 {extension}")
            return False
        return True
    except Exception as e:
        logger.error(f"验证文件扩展名失败: {file_path}, 错误: {e}")
        return False

def validate_email(email: str) -> bool:
    """验证邮箱格式"""
    try:
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if re.match(pattern, email):
            return True
        else:
            logger.error(f"邮箱格式无效: {email}")
            return False
    except Exception as e:
        logger.error(f"验证邮箱格式失败: {email}, 错误: {e}")
        return False

def validate_phone(phone: str) -> bool:
    """验证电话号码格式"""
    try:
        # 支持多种电话号码格式
        patterns = [
            r'^\+?1?[-.\s]?\(?(\d{3})\)?[-.\s]?(\d{3})[-.\s]?(\d{4})$',  # US格式
            r'^\+?(\d{1,3})?[-.\s]?(\d{3,4})[-.\s]?(\d{3,4})[-.\s]?(\d{3,4})$',  # 国际格式
            r'^1[3-9]\d{9}$'  # 中国手机号格式
        ]
        
        for pattern in patterns:
            if re.match(pattern, phone):
                return True
        
        logger.error(f"电话号码格式无效: {phone}")
        return False
    except Exception as e:
        logger.error(f"验证电话号码格式失败: {phone}, 错误: {e}")
        return False

def validate_url(url: str) -> bool:
    """验证URL格式"""
    try:
        pattern = r'^https?://[^\s/$.?#].[^\s]*$'
        if re.match(pattern, url):
            return True
        else:
            logger.error(f"URL格式无效: {url}")
            return False
    except Exception as e:
        logger.error(f"验证URL格式失败: {url}, 错误: {e}")
        return False

def validate_json(json_data: str) -> bool:
    """验证JSON格式"""
    try:
        import json
        json.loads(json_data)
        return True
    except Exception as e:
        logger.error(f"JSON格式无效: {e}")
        return False

def validate_length(text: str, min_length: int = 0, max_length: int = None) -> bool:
    """验证文本长度"""
    try:
        if not isinstance(text, str):
            logger.error(f"输入必须是字符串")
            return False
        
        length = len(text)
        if length < min_length:
            logger.error(f"文本长度 {length} 小于最小长度 {min_length}")
            return False
        
        if max_length and length > max_length:
            logger.error(f"文本长度 {length} 超过最大长度 {max_length}")
            return False
        
        return True
    except Exception as e:
        logger.error(f"验证文本长度失败: {e}")
        return False

def validate_numeric(value: str, min_value: float = None, max_value: float = None) -> bool:
    """验证数值"""
    try:
        if not isinstance(value, (int, float)):
            try:
                value = float(value)
            except ValueError:
                logger.error(f"输入不是有效数值: {value}")
                return False
        
        if min_value is not None and value < min_value:
            logger.error(f"数值 {value} 小于最小值 {min_value}")
            return False
        
        if max_value is not None and value > max_value:
            logger.error(f"数值 {value} 超过最大值 {max_value}")
            return False
        
        return True
    except Exception as e:
        logger.error(f"验证数值失败: {e}")
        return False

def validate_uuid(uuid_string: str) -> bool:
    """验证UUID格式"""
    try:
        import uuid
        uuid.UUID(uuid_string)
        return True
    except Exception as e:
        logger.error(f"UUID格式无效: {uuid_string}, 错误: {e}")
        return False

def validate_date(date_string: str, format: str = "%Y-%m-%d") -> bool:
    """验证日期格式"""
    try:
        from datetime import datetime
        datetime.strptime(date_string, format)
        return True
    except Exception as e:
        logger.error(f"日期格式无效: {date_string}, 错误: {e}")
        return False

def validate_password_strength(password: str) -> dict:
    """验证密码强度"""
    try:
        result = {
            "is_valid": True,
            "score": 0,
            "feedback": []
        }
        
        if len(password) < 8:
            result["is_valid"] = False
            result["feedback"].append("密码长度至少8位")
        else:
            result["score"] += 20
        
        if re.search(r'[A-Z]', password):
            result["score"] += 20
        
        if re.search(r'[a-z]', password):
            result["score"] += 20
        
        if re.search(r'\d', password):
            result["score"] += 20
        
        if re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            result["score"] += 20
        
        if result["score"] < 60:
            result["is_valid"] = False
            result["feedback"].append("密码强度不足")
        
        return result
    except Exception as e:
        logger.error(f"验证密码强度失败: {e}")
        return {"is_valid": False, "score": 0, "feedback": ["验证失败"]}