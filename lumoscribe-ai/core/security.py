#!/usr/bin/env python3
"""
Lumoscribe AI - 安全性和权限控制
基于Phase 2架构设计的安全机制
"""

import logging
import jwt
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from core.config import settings
from core.exceptions import AuthenticationError, AuthorizationError

logger = logging.getLogger(__name__)

# JWT安全配置
class TokenData(BaseModel):
    """令牌数据模型"""
    user_id: str
    username: str
    roles: List[str]
    permissions: List[str]
    exp: int

class SecurityManager:
    """安全管理系统"""
    
    def __init__(self):
        self.secret_key = settings.SECRET_KEY
        self.algorithm = settings.JWT_ALGORITHM
        self.access_token_expire = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        self.refresh_token_expire = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        
        # 安全配置
        self.max_login_attempts = 5
        self.lockout_duration = timedelta(minutes=15)
        self.password_min_length = 8
        self.require_mfa = False
        
        # AI安全配置
        self.ai_hallucination_threshold = 0.8
        self.max_concurrent_ai_requests = 10
        self.ai_request_rate_limit = 100  # 每分钟
        
        # 数据安全配置
        self.encrypt_sensitive_data = True
        self.audit_log_enabled = True
        self.data_retention_days = 365
    
    def create_access_token(self, data: Dict[str, Any]) -> str:
        """创建访问令牌"""
        try:
            to_encode = data.copy()
            expire = datetime.utcnow() + self.access_token_expire
            to_encode.update({"exp": expire})
            
            encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
            logger.info(f"访问令牌创建成功: {data.get('user_id')}")
            
            return encoded_jwt
        except Exception as e:
            logger.error(f"访问令牌创建失败: {str(e)}")
            raise AuthenticationError(f"令牌创建失败: {str(e)}")
    
    def create_refresh_token(self, data: Dict[str, Any]) -> str:
        """创建刷新令牌"""
        try:
            to_encode = data.copy()
            expire = datetime.utcnow() + self.refresh_token_expire
            to_encode.update({"exp": expire})
            
            encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
            logger.info(f"刷新令牌创建成功: {data.get('user_id')}")
            
            return encoded_jwt
        except Exception as e:
            logger.error(f"刷新令牌创建失败: {str(e)}")
            raise AuthenticationError(f"令牌创建失败: {str(e)}")
    
    def verify_token(self, token: str) -> TokenData:
        """验证令牌"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            
            user_id = payload.get("user_id")
            username = payload.get("username")
            roles = payload.get("roles", [])
            permissions = payload.get("permissions", [])
            
            if not user_id or not username:
                raise AuthenticationError("令牌缺少必需的用户信息")
            
            return TokenData(
                user_id=user_id,
                username=username,
                roles=roles,
                permissions=permissions,
                exp=payload.get("exp", 0)
            )
        except jwt.ExpiredSignatureError:
            logger.warning("令牌已过期")
            raise AuthenticationError("令牌已过期")
        except jwt.InvalidTokenError as e:
            logger.error(f"无效令牌: {str(e)}")
            raise AuthenticationError(f"无效令牌: {str(e)}")
    
    def hash_password(self, password: str) -> str:
        """密码哈希"""
        try:
            # 使用salt增加安全性
            salt = secrets.token_hex(16)
            password_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
            return f"{salt}${password_hash.hex()}"
        except Exception as e:
            logger.error(f"密码哈希失败: {str(e)}")
            raise AuthenticationError(f"密码处理失败: {str(e)}")
    
    def verify_password(self, password: str, hashed_password: str) -> bool:
        """验证密码"""
        try:
            if "$" not in hashed_password:
                return False
            
            salt, stored_hash = hashed_password.split("$")
            password_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
            
            return password_hash.hex() == stored_hash
        except Exception as e:
            logger.error(f"密码验证失败: {str(e)}")
            return False
    
    def validate_password_strength(self, password: str) -> List[str]:
        """验证密码强度"""
        errors = []
        
        if len(password) < self.password_min_length:
            errors.append(f"密码长度至少需要{self.password_min_length}个字符")
        
        if not any(c.isupper() for c in password):
            errors.append("密码必须包含大写字母")
        
        if not any(c.islower() for c in password):
            errors.append("密码必须包含小写字母")
        
        if not any(c.isdigit() for c in password):
            errors.append("密码必须包含数字")
        
        if not any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password):
            errors.append("密码必须包含特殊字符")
        
        return errors
    
    def check_ai_hallucination(self, content: str, confidence_score: float) -> bool:
        """检查AI幻觉"""
        try:
            if confidence_score < self.ai_hallucination_threshold:
                logger.warning(f"AI输出置信度低于阈值: {confidence_score}")
                return False
            
            # TODO: 实现更复杂的幻觉检测算法
            # 检查内容是否包含虚构信息、矛盾信息等
            
            return True
        except Exception as e:
            logger.error(f"AI幻觉检查失败: {str(e)}")
            return False
    
    def audit_log(self, action: str, user_id: str, resource: str, status: str, details: Dict = None):
        """审计日志"""
        if not self.audit_log_enabled:
            return
        
        try:
            log_entry = {
                "timestamp": datetime.utcnow().isoformat(),
                "action": action,
                "user_id": user_id,
                "resource": resource,
                "status": status,
                "details": details or {}
            }
            
            # TODO: 将审计日志保存到安全的日志系统
            logger.info(f"审计日志: {log_entry}")
            
        except Exception as e:
            logger.error(f"审计日志记录失败: {str(e)}")
    
    def check_permission(self, token_data: TokenData, required_permission: str) -> bool:
        """检查权限"""
        try:
            if required_permission in token_data.permissions:
                return True
            
            # 检查角色权限
            if "admin" in token_data.roles:
                return True
            
            logger.warning(f"权限检查失败: 用户{token_data.user_id}缺少权限{required_permission}")
            return False
        except Exception as e:
            logger.error(f"权限检查异常: {str(e)}")
            return False
    
    def rate_limit_check(self, client_id: str, resource: str) -> bool:
        """速率限制检查"""
        try:
            # TODO: 实现基于Redis的速率限制
            # 检查客户端在特定时间窗口内的请求次数
            
            return True
        except Exception as e:
            logger.error(f"速率限制检查失败: {str(e)}")
            return False
    
    def encrypt_data(self, data: str) -> str:
        """加密敏感数据"""
        if not self.encrypt_sensitive_data:
            return data
        
        try:
            # TODO: 实现实际的加密算法
            # 这里使用简单的异或加密作为占位符
            
            key = self.secret_key[:16].encode()  # 使用secret_key的前16位作为加密密钥
            encrypted = ''.join(chr(ord(c) ^ ord(key[i % len(key)])) for i, c in enumerate(data))
            return encrypted
        except Exception as e:
            logger.error(f"数据加密失败: {str(e)}")
            raise AuthorizationError(f"数据加密失败: {str(e)}")
    
    def decrypt_data(self, encrypted_data: str) -> str:
        """解密敏感数据"""
        if not self.encrypt_sensitive_data:
            return encrypted_data
        
        try:
            # TODO: 实现实际的解密算法
            # 这里使用简单的异或解密作为占位符
            
            key = self.secret_key[:16].encode()  # 使用secret_key的前16位作为解密密钥
            decrypted = ''.join(chr(ord(c) ^ ord(key[i % len(key)])) for i, c in enumerate(encrypted_data))
            return decrypted
        except Exception as e:
            logger.error(f"数据解密失败: {str(e)}")
            raise AuthorizationError(f"数据解密失败: {str(e)}")

# FastAPI安全依赖
security = HTTPBearer()

async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> TokenData:
    """获取当前用户"""
    try:
        token = credentials.credentials
        security_manager = SecurityManager()
        token_data = security_manager.verify_token(token)
        
        # 记录访问日志
        security_manager.audit_log(
            action="api_access",
            user_id=token_data.user_id,
            resource=request.url.path,
            status="success"
        )
        
        return token_data
    except AuthenticationError as e:
        # 记录失败的访问尝试
        security_manager = SecurityManager()
        security_manager.audit_log(
            action="api_access",
            user_id="unknown",
            resource=request.url.path,
            status="failed",
            details={"error": str(e)}
        )
        
        raise HTTPException(
            status_code=401,
            detail={
                "success": False,
                "message": str(e),
                "error_code": 401
            }
        )
    except Exception as e:
        # TODO: 实现错误报告器
        error_id = "error_" + str(int(datetime.utcnow().timestamp()))
        
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "message": "服务器内部错误",
                "error_code": 500,
                "error_id": error_id
            }
        )

async def require_permission(permission: str):
    """权限检查装饰器"""
    async def permission_checker(
        request: Request,
        current_user: TokenData = Depends(get_current_user)
    ) -> TokenData:
        security_manager = SecurityManager()
        
        if not security_manager.check_permission(current_user, permission):
            security_manager.audit_log(
                action="permission_check",
                user_id=current_user.user_id,
                resource=request.url.path,
                status="failed",
                details={"required_permission": permission}
            )
            
            raise HTTPException(
                status_code=403,
                detail={
                    "success": False,
                    "message": "权限不足",
                    "error_code": 403
                }
            )
        
        return current_user
    
    return permission_checker

# 全局安全实例
security_manager = SecurityManager()