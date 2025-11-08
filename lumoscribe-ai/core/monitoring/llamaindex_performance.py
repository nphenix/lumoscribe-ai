"""
LlamaIndex性能监控模块
实现LlamaIndex推荐的性能监控和指标收集
"""

import logging
import time
import json
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict
from datetime import datetime
import threading

# LlamaIndex相关导入
try:
    from llama_index.core import Settings
    from llama_index.core.callbacks import CallbackManager, TokenCountingHandler
    from llama_index.core.evaluation import RetrieverEvaluator
    from llama_index.core.query_engine import RetrieverQueryEngine
    LLAMAINDEX_AVAILABLE = True
except ImportError:
    LLAMAINDEX_AVAILABLE = False
    Settings = None
    CallbackManager = None
    TokenCountingHandler = None
    RetrieverEvaluator = None
    RetrieverQueryEngine = None

# 导入全局配置
try:
    from ..config.llamaindex_settings import get_llamaindex_config
    LLAMAINDEX_CONFIG_AVAILABLE = True
except ImportError:
    LLAMAINDEX_CONFIG_AVAILABLE = False

logger = logging.getLogger(__name__)


@dataclass
class QueryMetrics:
    """查询指标"""
    query_id: str
    query: str
    start_time: float
    end_time: float
    duration: float
    token_usage: Dict[str, int]
    result_count: int
    cache_hit: bool
    error: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class RetrievalMetrics:
    """检索指标"""
    query_id: str
    retrieval_strategy: str
    start_time: float
    end_time: float
    duration: float
    result_count: int
    similarity_scores: List[float]
    cache_hit: bool
    error: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class SystemMetrics:
    """系统指标"""
    timestamp: str
    total_queries: int
    total_retrievals: int
    average_query_time: float
    average_retrieval_time: float
    cache_hit_rate: float
    error_rate: float
    token_usage: Dict[str, int]
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class LlamaIndexPerformanceMonitor:
    """
    LlamaIndex性能监控器
    实现LlamaIndex推荐的性能监控和指标收集
    """
    
    def __init__(self):
        """初始化性能监控器"""
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # 性能数据
        self.query_metrics: List[QueryMetrics] = []
        self.retrieval_metrics: List[RetrievalMetrics] = []
        self.system_metrics: List[SystemMetrics] = []
        
        # 线程锁
        self._lock = threading.Lock()
        
        # 初始化Token计数器
        self._init_token_counter()
        
        # 初始化系统指标
        self._init_system_metrics()
        
        self.logger.info("LlamaIndex性能监控器初始化完成")
    
    def _init_token_counter(self):
        """初始化Token计数器"""
        if not LLAMAINDEX_AVAILABLE:
            self.logger.warning("LlamaIndex不可用，跳过Token计数器初始化")
            return
        
        try:
            # 获取或创建Token计数器
            if Settings and Settings.callback_manager:
                for handler in Settings.callback_manager.handlers:
                    if isinstance(handler, TokenCountingHandler):
                        self.token_counter = handler
                        self.logger.info("找到现有Token计数器")
                        return
            
            # 创建新的Token计数器
            self.token_counter = TokenCountingHandler()
            
            # 创建回调管理器
            if Settings:
                if Settings.callback_manager:
                    Settings.callback_manager.handlers.append(self.token_counter)
                else:
                    Settings.callback_manager = CallbackManager([self.token_counter])
            
            self.logger.info("Token计数器初始化完成")
            
        except Exception as e:
            self.logger.error(f"Token计数器初始化失败: {e}")
            self.token_counter = None
    
    def _init_system_metrics(self):
        """初始化系统指标"""
        self.start_time = time.time()
        self.total_queries = 0
        self.total_retrievals = 0
        self.total_errors = 0
        self.total_cache_hits = 0
        self.total_query_time = 0.0
        self.total_retrieval_time = 0.0
    
    def start_query_monitoring(self, query_id: str, query: str) -> None:
        """开始查询监控"""
        with self._lock:
            # 记录查询开始
            query_metric = QueryMetrics(
                query_id=query_id,
                query=query,
                start_time=time.time(),
                end_time=0.0,
                duration=0.0,
                token_usage={},
                result_count=0,
                cache_hit=False
            )
            
            self.query_metrics.append(query_metric)
            self.logger.debug(f"开始监控查询: {query_id}")
    
    def end_query_monitoring(self, query_id: str, result_count: int = 0, 
                         cache_hit: bool = False, error: Optional[str] = None) -> None:
        """结束查询监控"""
        with self._lock:
            # 查找查询指标
            query_metric = None
            for i, metric in enumerate(self.query_metrics):
                if metric.query_id == query_id:
                    query_metric = metric
                    break
            
            if not query_metric:
                self.logger.warning(f"未找到查询指标: {query_id}")
                return
            
            # 更新查询指标
            query_metric.end_time = time.time()
            query_metric.duration = query_metric.end_time - query_metric.start_time
            query_metric.result_count = result_count
            query_metric.cache_hit = cache_hit
            query_metric.error = error
            
            # 获取Token使用情况
            if self.token_counter:
                query_metric.token_usage = {
                    "total_embedding_token_count": self.token_counter.total_embedding_token_count,
                    "prompt_llm_token_count": self.token_counter.prompt_llm_token_count,
                    "completion_llm_token_count": self.token_counter.completion_llm_token_count,
                    "total_llm_token_count": self.token_counter.total_llm_token_count
                }
            
            # 更新系统指标
            self.total_queries += 1
            self.total_cache_hits += 1 if cache_hit else 0
            self.total_query_time += query_metric.duration
            if error:
                self.total_errors += 1
            
            self.logger.debug(f"结束监控查询: {query_id}, 耗时: {query_metric.duration:.3f}s")
    
    def start_retrieval_monitoring(self, query_id: str, retrieval_strategy: str) -> None:
        """开始检索监控"""
        with self._lock:
            # 记录检索开始
            retrieval_metric = RetrievalMetrics(
                query_id=query_id,
                retrieval_strategy=retrieval_strategy,
                start_time=time.time(),
                end_time=0.0,
                duration=0.0,
                result_count=0,
                similarity_scores=[],
                cache_hit=False
            )
            
            self.retrieval_metrics.append(retrieval_metric)
            self.logger.debug(f"开始监控检索: {query_id}, 策略: {retrieval_strategy}")
    
    def end_retrieval_monitoring(self, query_id: str, result_count: int = 0,
                              similarity_scores: List[float] = None, 
                              cache_hit: bool = False, error: Optional[str] = None) -> None:
        """结束检索监控"""
        with self._lock:
            # 查找检索指标
            retrieval_metric = None
            for i, metric in enumerate(self.retrieval_metrics):
                if metric.query_id == query_id:
                    retrieval_metric = metric
                    break
            
            if not retrieval_metric:
                self.logger.warning(f"未找到检索指标: {query_id}")
                return
            
            # 更新检索指标
            retrieval_metric.end_time = time.time()
            retrieval_metric.duration = retrieval_metric.end_time - retrieval_metric.start_time
            retrieval_metric.result_count = result_count
            retrieval_metric.similarity_scores = similarity_scores or []
            retrieval_metric.cache_hit = cache_hit
            retrieval_metric.error = error
            
            # 更新系统指标
            self.total_retrievals += 1
            self.total_retrieval_time += retrieval_metric.duration
            if error:
                self.total_errors += 1
            
            self.logger.debug(f"结束监控检索: {query_id}, 耗时: {retrieval_metric.duration:.3f}s")
    
    def get_current_token_usage(self) -> Dict[str, int]:
        """获取当前Token使用情况"""
        if not self.token_counter:
            return {}
        
        return {
            "total_embedding_token_count": self.token_counter.total_embedding_token_count,
            "prompt_llm_token_count": self.token_counter.prompt_llm_token_count,
            "completion_llm_token_count": self.token_counter.completion_llm_token_count,
            "total_llm_token_count": self.token_counter.total_llm_token_count
        }
    
    def get_system_metrics(self) -> SystemMetrics:
        """获取系统指标"""
        with self._lock:
            # 计算平均值
            avg_query_time = self.total_query_time / max(self.total_queries, 1)
            avg_retrieval_time = self.total_retrieval_time / max(self.total_retrievals, 1)
            cache_hit_rate = self.total_cache_hits / max(self.total_queries, 1)
            error_rate = self.total_errors / max(self.total_queries, 1)
            
            # 获取Token使用情况
            token_usage = self.get_current_token_usage()
            
            # 创建系统指标
            system_metrics = SystemMetrics(
                timestamp=datetime.now().isoformat(),
                total_queries=self.total_queries,
                total_retrievals=self.total_retrievals,
                average_query_time=avg_query_time,
                average_retrieval_time=avg_retrieval_time,
                cache_hit_rate=cache_hit_rate,
                error_rate=error_rate,
                token_usage=token_usage
            )
            
            # 添加到历史记录
            self.system_metrics.append(system_metrics)
            
            return system_metrics
    
    def get_query_metrics(self, limit: int = 100) -> List[QueryMetrics]:
        """获取查询指标"""
        with self._lock:
            return self.query_metrics[-limit:] if len(self.query_metrics) > limit else self.query_metrics
    
    def get_retrieval_metrics(self, limit: int = 100) -> List[RetrievalMetrics]:
        """获取检索指标"""
        with self._lock:
            return self.retrieval_metrics[-limit:] if len(self.retrieval_metrics) > limit else self.retrieval_metrics
    
    def get_system_metrics_history(self, limit: int = 100) -> List[SystemMetrics]:
        """获取系统指标历史"""
        with self._lock:
            return self.system_metrics[-limit:] if len(self.system_metrics) > limit else self.system_metrics
    
    def reset_metrics(self) -> None:
        """重置所有指标"""
        with self._lock:
            # 重置Token计数器
            if self.token_counter:
                self.token_counter.reset_counts()
            
            # 重置性能数据
            self.query_metrics.clear()
            self.retrieval_metrics.clear()
            self.system_metrics.clear()
            
            # 重置系统指标
            self._init_system_metrics()
            
            self.logger.info("所有性能指标已重置")
    
    def export_metrics(self, file_path: str) -> bool:
        """导出指标到文件"""
        try:
            # 准备导出数据
            export_data = {
                "timestamp": datetime.now().isoformat(),
                "system_metrics": [metric.to_dict() for metric in self.system_metrics],
                "query_metrics": [metric.to_dict() for metric in self.query_metrics],
                "retrieval_metrics": [metric.to_dict() for metric in self.retrieval_metrics],
                "current_token_usage": self.get_current_token_usage()
            }
            
            # 写入文件
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"性能指标已导出到: {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"导出性能指标失败: {e}")
            return False
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """获取性能摘要"""
        with self._lock:
            # 计算运行时间
            uptime = time.time() - self.start_time
            
            # 获取最新系统指标
            if self.system_metrics:
                latest_metrics = self.system_metrics[-1]
            else:
                latest_metrics = self.get_system_metrics()
            
            # 创建摘要
            summary = {
                "uptime_seconds": uptime,
                "uptime_hours": uptime / 3600,
                "latest_metrics": latest_metrics.to_dict() if latest_metrics else {},
                "total_queries": self.total_queries,
                "total_retrievals": self.total_retrievals,
                "total_errors": self.total_errors,
                "current_token_usage": self.get_current_token_usage()
            }
            
            return summary


# 全局性能监控器实例
_global_monitor: Optional[LlamaIndexPerformanceMonitor] = None


def get_performance_monitor() -> Optional[LlamaIndexPerformanceMonitor]:
    """获取全局性能监控器"""
    return _global_monitor


def create_performance_monitor() -> LlamaIndexPerformanceMonitor:
    """创建性能监控器"""
    global _global_monitor
    _global_monitor = LlamaIndexPerformanceMonitor()
    return _global_monitor


def init_performance_monitor() -> bool:
    """初始化性能监控器"""
    try:
        # 创建性能监控器
        monitor = create_performance_monitor()
        
        # 检查全局配置
        if LLAMAINDEX_CONFIG_AVAILABLE:
            global_config = get_llamaindex_config()
            if global_config and global_config.token_counter_enabled:
                logger.info("性能监控器初始化成功")
                return True
        
        logger.warning("性能监控器未启用")
        return False
        
    except Exception as e:
        logger.error(f"性能监控器初始化失败: {e}")
        return False


# 使用示例
if __name__ == "__main__":
    import logging
    
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 初始化性能监控器
    if init_performance_monitor():
        print("性能监控器初始化成功")
        
        # 获取性能监控器
        monitor = get_performance_monitor()
        
        # 模拟查询监控
        query_id = "test_query_001"
        monitor.start_query_monitoring(query_id, "测试查询")
        
        # 模拟一些处理时间
        time.sleep(0.1)
        
        # 结束查询监控
        monitor.end_query_monitoring(query_id, result_count=5, cache_hit=True)
        
        # 获取系统指标
        metrics = monitor.get_system_metrics()
        print(f"系统指标: {metrics.to_dict()}")
        
        # 获取性能摘要
        summary = monitor.get_performance_summary()
        print(f"性能摘要: {summary}")
    else:
        print("性能监控器初始化失败")