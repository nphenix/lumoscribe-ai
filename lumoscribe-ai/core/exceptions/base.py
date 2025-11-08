#!/usr/bin/env python3
"""
Lumoscribe AI - 异常处理系统
基于Phase 1架构设计的统一异常管理
"""

import traceback
from typing import Optional, Dict, Any
from datetime import datetime

class LumoscribeException(Exception):
    """基础异常类"""
    def __init__(self, message: str, code: int = 500, details: Optional[Dict[str, Any]] = None, operation: Optional[str] = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}
        self.operation = operation
        self.timestamp = datetime.utcnow().isoformat()
        self.traceback = traceback.format_exc() if code >= 500 else None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        result = {
            "error": self.message,
            "code": self.code,
            "timestamp": self.timestamp
        }
        
        if self.operation:
            result["operation"] = self.operation
            
        if self.details:
            result["details"] = self.details
            
        if self.traceback:
            result["traceback"] = self.traceback
            
        return result

class ValidationError(LumoscribeException):
    """验证错误"""
    def __init__(self, message: str, field: Optional[str] = None, value: Optional[Any] = None, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 400, details=details, operation="validation")
        self.field = field
        self.value = value
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        result = super().to_dict()
        if self.field:
            result["field"] = self.field
        if self.value is not None:
            result["value"] = str(self.value)
        return result

class DatabaseError(LumoscribeException):
    """数据库错误"""
    def __init__(self, message: str, operation: Optional[str] = None, query: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 500, details=details, operation=operation)
        self.query = query
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        result = super().to_dict()
        if self.query:
            result["query"] = self.query[:200] + "..." if len(self.query) > 200 else self.query
        return result

class AIServiceError(LumoscribeException):
    """AI服务错误"""
    def __init__(self, message: str, provider: Optional[str] = None, model: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 503, details=details, operation="ai_service")
        self.provider = provider
        self.model = model
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        result = super().to_dict()
        if self.provider:
            result["provider"] = self.provider
        if self.model:
            result["model"] = self.model
        return result

class OCRServiceError(LumoscribeException):
    """OCR服务错误"""
    def __init__(self, message: str, engine: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 503, details=details, operation="ocr_service")
        self.engine = engine
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        result = super().to_dict()
        if self.engine:
            result["engine"] = self.engine
        return result

class LangChainError(LumoscribeException):
    """LangChain服务错误（离线版本）"""
    def __init__(self, message: str, chain_type: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 503, details=details, operation="langchain")
        self.chain_type = chain_type
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        result = super().to_dict()
        if self.chain_type:
            result["chain_type"] = self.chain_type
        return result

class CacheError(LumoscribeException):
    """缓存错误"""
    def __init__(self, message: str, key: Optional[str] = None, operation: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 500, details=details, operation=operation or "cache")
        self.key = key
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        result = super().to_dict()
        if self.key:
            result["key"] = self.key
        return result

class AuthenticationError(LumoscribeException):
    """认证错误"""
    def __init__(self, message: str = "认证失败", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 401, details=details, operation="authentication")

class AuthorizationError(LumoscribeException):
    """授权错误"""
    def __init__(self, message: str = "权限不足", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 403, details=details, operation="authorization")

class NotFoundError(LumoscribeException):
    """资源未找到错误"""
    def __init__(self, message: str, resource_type: Optional[str] = None, resource_id: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 404, details=details, operation="find_resource")
        self.resource_type = resource_type
        self.resource_id = resource_id
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        result = super().to_dict()
        if self.resource_type:
            result["resource_type"] = self.resource_type
        if self.resource_id:
            result["resource_id"] = self.resource_id
        return result

class RateLimitError(LumoscribeException):
    """速率限制错误"""
    def __init__(self, message: str = "请求过于频繁", retry_after: Optional[int] = None, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 429, details=details, operation="rate_limit")
        self.retry_after = retry_after
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        result = super().to_dict()
        if self.retry_after:
            result["retry_after"] = self.retry_after
        return result