#!/usr/bin/env python3
"""
Lumoscribe AI - 安全工具
基于Phase 1架构设计的安全函数
"""

import hashlib
import secrets
import logging
from typing import Optional, Dict
import jwt
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

def hash_password(password: str, salt: str = None) -> Dict[str, str]:
    """哈希密码"""
    try:
        if salt is None:
            salt = secrets.token_hex(16)
        
        # 使用SHA-256进行哈希
        password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
        
        return {
            "hash": password_hash,
            "salt": salt
        }
    except Exception as e:
        logger.error(f"密码哈希失败: {e}")
        raise

def verify_password(password: str, password_hash: str, salt: str) -> bool:
    """验证密码"""
    try:
        # 重新计算哈希值
        computed_hash = hashlib.sha256((password + salt).encode()).hexdigest()
        
        # 使用安全的比较方法
        return secrets.compare_digest(computed_hash, password_hash)
    except Exception as e:
        logger.error(f"密码验证失败: {e}")
        return False

def generate_token(user_id: str, expires_in: int = 3600) -> str:
    """生成JWT令牌"""
    try:
        from core.config import settings
        
        payload = {
            "user_id": user_id,
            "exp": datetime.utcnow() + timedelta(seconds=expires_in),
            "iat": datetime.utcnow()
        }
        
        token = jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")
        return token
    except Exception as e:
        logger.error(f"生成令牌失败: {e}")
        raise

def verify_token(token: str) -> Optional[dict]:
    """验证JWT令牌"""
    try:
        from core.config import settings
        
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        logger.error("令牌已过期")
        return None
    except jwt.InvalidTokenError:
        logger.error("无效的令牌")
        return None
    except Exception as e:
        logger.error(f"验证令牌失败: {e}")
        return None

def generate_random_string(length: int = 32) -> str:
    """生成随机字符串"""
    try:
        return secrets.token_hex(length // 2)
    except Exception as e:
        logger.error(f"生成随机字符串失败: {e}")
        raise

def generate_api_key() -> str:
    """生成API密钥"""
    try:
        # 生成32位的API密钥
        return secrets.token_urlsafe(32)
    except Exception as e:
        logger.error(f"生成API密钥失败: {e}")
        raise

def encrypt_data(data: str, key: str) -> str:
    """加密数据（简单实现）"""
    try:
        # 这里应该使用真正的加密算法，如AES
        # 当前实现仅用于演示
        import base64
        encoded = base64.b64encode(data.encode()).decode()
        return encoded
    except Exception as e:
        logger.error(f"数据加密失败: {e}")
        raise

def decrypt_data(encrypted_data: str, key: str) -> str:
    """解密数据（简单实现）"""
    try:
        # 这里应该使用真正的解密算法
        # 当前实现仅用于演示
        import base64
        decoded = base64.b64decode(encrypted_data).decode()
        return decoded
    except Exception as e:
        logger.error(f"数据解密失败: {e}")
        raise

def sanitize_input(input_string: str) -> str:
    """清理用户输入"""
    try:
        import re
        if not isinstance(input_string, str):
            return ""
        
        # 移除潜在的危险字符
        sanitized = re.sub(r'[<>&\'"]', '', input_string)
        
        # 移除SQL注入相关的关键词
        sql_keywords = ['select', 'insert', 'update', 'delete', 'drop', 'create', 'alter', 'union']
        for keyword in sql_keywords:
            sanitized = re.sub(rf'\b{keyword}\b', '', sanitized, flags=re.IGNORECASE)
        
        return sanitized.strip()
    except Exception as e:
        logger.error(f"输入清理失败: {e}")
        return input_string

def validate_input(input_string: str, max_length: int = 1000, allowed_chars: str = None) -> bool:
    """验证输入"""
    try:
        import re
        if not isinstance(input_string, str):
            return False
        
        if len(input_string) > max_length:
            return False
        
        if allowed_chars and not re.match(f'^[{re.escape(allowed_chars)}]+$', input_string):
            return False
        
        # 检查是否包含潜在的危险模式
        dangerous_patterns = [
            r'<script.*?>.*?</script>',  # XSS
            r'javascript:',              # JavaScript协议
            r'data:',                    # Data URI
            r'file:',                    # File协议
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, input_string, re.IGNORECASE):
                return False
        
        return True
    except Exception as e:
        logger.error(f"输入验证失败: {e}")
        return False

def generate_nonce() -> str:
    """生成一次性随机数"""
    try:
        return secrets.token_hex(16)
    except Exception as e:
        logger.error(f"生成随机数失败: {e}")
        raise

def rate_limit_key(user_id: str, endpoint: str) -> str:
    """生成速率限制键"""
    try:
        return f"rate_limit:{user_id}:{endpoint}"
    except Exception as e:
        logger.error(f"生成速率限制键失败: {e}")
        raise

def is_valid_uuid(uuid_string: str) -> bool:
    """验证UUID格式"""
    try:
        import uuid
        uuid.UUID(uuid_string)
        return True
    except Exception as e:
        logger.error(f"UUID验证失败: {e}")
        return False

def mask_sensitive_data(data: str, visible_chars: int = 4) -> str:
    """遮蔽敏感数据"""
    try:
        if not isinstance(data, str):
            return ""
        
        if len(data) <= visible_chars:
            return data
        
        masked = "*" * (len(data) - visible_chars) + data[-visible_chars:]
        return masked
    except Exception as e:
        logger.error(f"数据遮蔽失败: {e}")
        return data

def calculate_file_hash(file_path: str) -> str:
    """计算文件哈希值"""
    try:
        import os
        if not os.path.exists(file_path):
            logger.error(f"文件不存在: {file_path}")
            return ""
        
        hash_sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_sha256.update(chunk)
        
        return hash_sha256.hexdigest()
    except Exception as e:
        logger.error(f"计算文件哈希失败: {e}")
        return ""

def validate_ssl_certificate(hostname: str) -> bool:
    """验证SSL证书（简化实现）"""
    try:
        import ssl
        import socket
        
        context = ssl.create_default_context()
        with socket.create_connection((hostname, 443)) as sock:
            with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
                return cert is not None
    except Exception as e:
        logger.error(f"SSL证书验证失败: {e}")
        return False

def encrypt(data: str, key: str = None) -> str:
    """加密数据"""
    try:
        if key is None:
            from core.config import settings
            key = settings.SECRET_KEY[:16]  # 使用前16位作为密钥
        
        # 简单的XOR加密（仅用于演示，实际应用应使用更强的加密算法）
        encrypted = ''.join(chr(ord(c) ^ ord(key[i % len(key)])) for i, c in enumerate(data))
        return encrypted
    except Exception as e:
        logger.error(f"数据加密失败: {e}")
        raise

def decrypt(encrypted_data: str, key: str = None) -> str:
    """解密数据"""
    try:
        if key is None:
            from core.config import settings
            key = settings.SECRET_KEY[:16]  # 使用前16位作为密钥
        
        # 简单的XOR解密（仅用于演示，实际应用应使用更强的解密算法）
        decrypted = ''.join(chr(ord(c) ^ ord(key[i % len(key)])) for i, c in enumerate(encrypted_data))
        return decrypted
    except Exception as e:
        logger.error(f"数据解密失败: {e}")
        raise