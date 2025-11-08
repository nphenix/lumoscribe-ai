#!/usr/bin/env python3
"""
Lumoscribe AI - 错误处理工具
基于Phase 1架构设计的统一错误处理机制
"""

import functools
import asyncio
import logging
from typing import Callable, Any, Optional, Dict, List, Type
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from core.exceptions import (
    LumoscribeException, ValidationError, DatabaseError,
    AIServiceError, CacheError, NotFoundError
)

logger = logging.getLogger(__name__)

def handle_errors(
    default_error_code: int = 500,
    default_message: str = "内部服务器错误",
    reraise: bool = False,
    log_errors: bool = True
):
    """错误处理装饰器"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            try:
                return await func(*args, **kwargs)
            except LumoscribeException as e:
                if log_errors:
                    logger.error(f"LumoscribeException in {func.__name__}: {e.message}", exc_info=True)
                if reraise:
                    raise
                return JSONResponse(
                    status_code=e.code,
                    content=e.to_dict()
                )
            except SQLAlchemyError as e:
                if log_errors:
                    logger.error(f"Database error in {func.__name__}: {str(e)}", exc_info=True)
                if reraise:
                    raise
                error = DatabaseError(
                    message="数据库操作失败",
                    operation=func.__name__,
                    details={"original_error": str(e)}
                )
                return JSONResponse(
                    status_code=error.code,
                    content=error.to_dict()
                )
            except HTTPException as e:
                if log_errors:
                    logger.warning(f"HTTPException in {func.__name__}: {e.detail}")
                if reraise:
                    raise
                return JSONResponse(
                    status_code=e.status_code,
                    content={
                        "error": e.detail,
                        "code": e.status_code,
                        "timestamp": __import__('datetime').datetime.utcnow().isoformat()
                    }
                )
            except Exception as e:
                if log_errors:
                    logger.error(f"Unexpected error in {func.__name__}: {str(e)}", exc_info=True)
                if reraise:
                    raise
                error = LumoscribeException(
                    message=default_message,
                    code=default_error_code,
                    details={"original_error": str(e)}
                )
                return JSONResponse(
                    status_code=error.code,
                    content=error.to_dict()
                )
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            try:
                return func(*args, **kwargs)
            except LumoscribeException as e:
                if log_errors:
                    logger.error(f"LumoscribeException in {func.__name__}: {e.message}", exc_info=True)
                if reraise:
                    raise
                return JSONResponse(
                    status_code=e.code,
                    content=e.to_dict()
                )
            except SQLAlchemyError as e:
                if log_errors:
                    logger.error(f"Database error in {func.__name__}: {str(e)}", exc_info=True)
                if reraise:
                    raise
                error = DatabaseError(
                    message="数据库操作失败",
                    operation=func.__name__,
                    details={"original_error": str(e)}
                )
                return JSONResponse(
                    status_code=error.code,
                    content=error.to_dict()
                )
            except HTTPException as e:
                if log_errors:
                    logger.warning(f"HTTPException in {func.__name__}: {e.detail}")
                if reraise:
                    raise
                return JSONResponse(
                    status_code=e.status_code,
                    content={
                        "error": e.detail,
                        "code": e.status_code,
                        "timestamp": __import__('datetime').datetime.utcnow().isoformat()
                    }
                )
            except Exception as e:
                if log_errors:
                    logger.error(f"Unexpected error in {func.__name__}: {str(e)}", exc_info=True)
                if reraise:
                    raise
                error = LumoscribeException(
                    message=default_message,
                    code=default_error_code,
                    details={"original_error": str(e)}
                )
                return JSONResponse(
                    status_code=error.code,
                    content=error.to_dict()
                )
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    return decorator

def validate_required_fields(data: Dict[str, Any], required_fields: List[str]) -> None:
    """验证必需字段"""
    missing_fields = [field for field in required_fields if field not in data or data[field] is None]
    if missing_fields:
        raise ValidationError(
            message=f"缺少必需字段: {', '.join(missing_fields)}",
            field=missing_fields[0] if len(missing_fields) == 1 else None,
            details={"missing_fields": missing_fields}
        )

def validate_field_length(data: Dict[str, Any], field: str, min_length: int = 1, max_length: int = None) -> None:
    """验证字段长度"""
    if field not in data or data[field] is None:
        raise ValidationError(
            message=f"字段 {field} 不能为空",
            field=field
        )
    
    value = str(data[field])
    if len(value) < min_length:
        raise ValidationError(
            message=f"字段 {field} 长度不能少于 {min_length} 个字符",
            field=field,
            value=value
        )
    
    if max_length and len(value) > max_length:
        raise ValidationError(
            message=f"字段 {field} 长度不能超过 {max_length} 个字符",
            field=field,
            value=value
        )

def validate_field_choice(data: Dict[str, Any], field: str, choices: List[str]) -> None:
    """验证字段选择"""
    if field not in data or data[field] is None:
        raise ValidationError(
            message=f"字段 {field} 不能为空",
            field=field
        )
    
    value = data[field]
    if value not in choices:
        raise ValidationError(
            message=f"字段 {field} 必须是以下值之一: {', '.join(choices)}",
            field=field,
            value=value
        )

def validate_email_format(data: Dict[str, Any], field: str) -> None:
    """验证邮箱格式"""
    if field not in data or data[field] is None:
        return
    
    import re
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    value = str(data[field])
    
    if not re.match(email_pattern, value):
        raise ValidationError(
            message=f"字段 {field} 必须是有效的邮箱地址",
            field=field,
            value=value
        )

def validate_numeric_range(data: Dict[str, Any], field: str, min_value: Any = None, max_value: Any = None) -> None:
    """验证数值范围"""
    if field not in data or data[field] is None:
        return
    
    try:
        value = float(data[field])
    except (ValueError, TypeError):
        raise ValidationError(
            message=f"字段 {field} 必须是有效的数字",
            field=field,
            value=data[field]
        )
    
    if min_value is not None and value < min_value:
        raise ValidationError(
            message=f"字段 {field} 不能小于 {min_value}",
            field=field,
            value=value
        )
    
    if max_value is not None and value > max_value:
        raise ValidationError(
            message=f"字段 {field} 不能大于 {max_value}",
            field=field,
            value=value
        )

class ErrorContext:
    """错误上下文管理器"""
    
    def __init__(self, operation: str, context: Optional[Dict[str, Any]] = None):
        self.operation = operation
        self.context = context or {}
        self.error = None
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type and issubclass(exc_type, Exception):
            self.error = exc_val
            logger.error(f"Error in operation {self.operation}: {str(exc_val)}", exc_info=True)
            
            # 如果是LumoscribeException，添加上下文信息
            if isinstance(exc_val, LumoscribeException):
                exc_val.details.update(self.context)
                exc_val.operation = exc_val.operation or self.operation
        return True  # 抑制异常
    
    def get_error(self) -> Optional[Exception]:
        """获取捕获的错误"""
        return self.error