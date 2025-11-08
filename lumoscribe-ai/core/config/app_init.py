"""
应用初始化脚本
在应用启动时初始化各种配置和组件
"""

import logging
import os
from typing import Dict, Any, Optional

# 导入LlamaIndex初始化
try:
    from .llamaindex_init import initialize_llamaindex, get_token_usage
    LLAMAINDEX_INIT_AVAILABLE = True
except ImportError:
    LLAMAINDEX_INIT_AVAILABLE = False

# 导入性能监控模块
try:
    from ..monitoring.llamaindex_performance import get_performance_monitor
    PERFORMANCE_MONITOR_AVAILABLE = True
except ImportError:
    PERFORMANCE_MONITOR_AVAILABLE = False

# 导入其他初始化模块
try:
    from ..cache.enhanced_manager import initialize_cache
    CACHE_INIT_AVAILABLE = True
except ImportError:
    CACHE_INIT_AVAILABLE = False

# 导入性能监控模块
try:
    from ..monitoring.llamaindex_performance import init_performance_monitor
    PERFORMANCE_MONITOR_AVAILABLE = True
except ImportError:
    PERFORMANCE_MONITOR_AVAILABLE = False

logger = logging.getLogger(__name__)


def initialize_app(config: Optional[Dict[str, Any]] = None) -> bool:
    """初始化应用"""
    logger.info("开始初始化应用...")
    
    success = True
    
    # 1. 初始化LlamaIndex配置
    if LLAMAINDEX_INIT_AVAILABLE:
        try:
            llamaindex_success = initialize_llamaindex()
            if llamaindex_success:
                logger.info("LlamaIndex配置初始化成功")
            else:
                logger.warning("LlamaIndex配置初始化失败")
                success = False
        except Exception as e:
            logger.error(f"初始化LlamaIndex配置时出错: {e}")
            success = False
    else:
        logger.warning("LlamaIndex初始化模块不可用")
    
    # 2. 初始化缓存系统
    if CACHE_INIT_AVAILABLE:
        try:
            cache_success = initialize_cache(config)
            if cache_success:
                logger.info("缓存系统初始化成功")
            else:
                logger.warning("缓存系统初始化失败")
                success = False
        except Exception as e:
            logger.error(f"初始化缓存系统时出错: {e}")
            success = False
    else:
        logger.warning("缓存初始化模块不可用")
    
    # 3. 初始化性能监控系统
    if PERFORMANCE_MONITOR_AVAILABLE:
        try:
            performance_success = init_performance_monitor()
            if performance_success:
                logger.info("性能监控系统初始化成功")
            else:
                logger.warning("性能监控系统初始化失败")
                success = False
        except Exception as e:
            logger.error(f"初始化性能监控系统时出错: {e}")
            success = False
    else:
        logger.warning("性能监控初始化模块不可用")
    
    # 4. 其他初始化步骤可以在这里添加
    
    if success:
        logger.info("应用初始化完成")
    else:
        logger.error("应用初始化失败")
    
    return success


def get_app_metrics() -> Dict[str, Any]:
    """获取应用指标"""
    metrics = {}
    
    # 获取LlamaIndex Token使用情况
    if LLAMAINDEX_INIT_AVAILABLE:
        try:
            token_usage = get_token_usage()
            if token_usage:
                metrics["llamaindex_token_usage"] = token_usage
        except Exception as e:
            logger.error(f"获取LlamaIndex Token使用情况时出错: {e}")
    
    # 其他指标可以在这里添加
    
    return metrics


# 使用示例
if __name__ == "__main__":
    import logging
    
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 初始化应用
    if initialize_app():
        print("应用初始化成功")
        
        # 获取应用指标
        metrics = get_app_metrics()
        if metrics:
            print(f"应用指标: {metrics}")
    else:
        print("应用初始化失败")