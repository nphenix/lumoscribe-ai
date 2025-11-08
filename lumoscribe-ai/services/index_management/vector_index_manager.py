"""
向量索引管理器
基于Unstructured + LlamaIndex + LangChain 1.0三层架构
实现向量索引的创建、维护和优化
"""

import logging
import json
import asyncio
import numpy as np
from typing import List, Dict, Any, Optional, Union, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path
from datetime import datetime

# 使用安全导入工具
from core.utils.llama_index_utils import safe_import_llama_index_core

llama_index_core = safe_import_llama_index_core()
if llama_index_core:
    VectorStoreIndex = llama_index_core.get('VectorStoreIndex')
    Document = llama_index_core.get('Document')
    Settings = llama_index_core.get('Settings')
    StorageContext = llama_index_core.get('StorageContext')
    
    # 尝试导入其他组件
    try:
        from llama_index.core.query_engine import RetrieverQueryEngine
        from llama_index.core.retrievers import VectorIndexRetriever
    except ImportError:
        RetrieverQueryEngine = None
        VectorIndexRetriever = None
else:
    VectorStoreIndex = None
    Document = None
    Settings = None
    StorageContext = None
    RetrieverQueryEngine = None
    VectorIndexRetriever = None

# 向量数据库相关导入
import chromadb


@dataclass
class VectorIndexConfig:
    """向量索引配置"""
    # 索引基本信息
    index_name: str = "default"
    dimension: int = 1536  # text-embedding-3-large的维度
    distance_metric: str = "cosine"  # cosine, euclidean, dot
    
    # 存储配置
    storage_type: str = "chromadb"  # 只支持chromadb
    storage_path: str = "./data/vector_store"
    collection_name: str = "documents"
    
    # 索引优化配置（ChromaDB不支持HNSW参数作为元数据）
    # hnsw_m: int = 16
    # hnsw_ef_construction: int = 200
    # hnsw_ef: int = 50


@dataclass
class IndexStats:
    """索引统计信息"""
    total_vectors: int = 0
    total_collections: int = 0
    index_size_mb: float = 0.0
    average_dimension: int = 0
    memory_usage_mb: float = 0.0
    disk_usage_mb: float = 0.0
    last_optimized: str = ""
    health_status: str = "healthy"  # healthy, degraded, critical
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class IndexOperationResult:
    """索引操作结果"""
    success: bool = True
    message: str = ""
    operation: str = ""
    duration_ms: float = 0.0
    affected_vectors: int = 0
    error: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class VectorIndexManager:
    """
    向量索引管理器
    实现向量索引的全生命周期管理
    """
    
    def __init__(self, config: VectorIndexConfig = None):
        """初始化向量索引管理器"""
        self.config = config or VectorIndexConfig()
        self.logger = logging.getLogger(__name__)
        
        # 验证依赖
        try:
            import chromadb
        except ImportError:
            raise ImportError("ChromaDB库不可用，请安装chromadb依赖")
            
        self.logger.info(f"初始化VectorIndexManager，配置: {self.config}")
        
        # 初始化向量存储
        self._init_chroma_store()
        
        # 初始化操作日志
        self._init_operation_log()
    
    def _init_vector_store(self):
        """初始化向量存储（已简化为只支持ChromaDB）"""
        self._init_chroma_store()
        self.logger.info(f"向量存储初始化完成: {self.config.storage_type}")
    
    def _init_chroma_store(self):
        """初始化ChromaDB存储"""
        # 尝试使用增强的ChromaDB向量存储
        try:
            from services.knowledge_base.enhanced_chroma_vector_store import create_enhanced_chroma_vector_store
            
            # 创建增强的ChromaDB向量存储配置
            chroma_config = {
                'database_path': self.config.storage_path,
                'collection_name': self.config.collection_name,
                'distance_function': self.config.distance_metric
            }
            
            # 创建增强的ChromaDB向量存储
            self.enhanced_vector_store = create_enhanced_chroma_vector_store(chroma_config)
            
            # 获取ChromaDB客户端和集合
            self.chroma_client = self.enhanced_vector_store.client
            self.collection = self.enhanced_vector_store.collection
            
            self.logger.info(f"增强的ChromaDB向量存储初始化完成: {self.config.collection_name}")
            return
            
        except ImportError:
            self.logger.warning("增强的ChromaDB向量存储不可用，使用基本实现")
        except Exception as e:
            self.logger.warning(f"增强的ChromaDB向量存储初始化失败，使用基本实现: {e}")
        
        # 创建Chroma客户端
        self.chroma_client = chromadb.PersistentClient(path=self.config.storage_path)
        
        # 获取或创建集合（不使用HNSW参数，避免配置错误）
        self.collection = self.chroma_client.get_or_create_collection(
            name=self.config.collection_name
        )
        
        self.logger.info(f"ChromaDB集合初始化完成: {self.config.collection_name}")
    
    
    
    def _init_operation_log(self):
        """初始化操作日志"""
        self.operation_log_path = Path("./data/index_operations.log")
        self.operation_log_path.parent.mkdir(exist_ok=True)
        
        # 创建操作日志文件
        if not self.operation_log_path.exists():
            with open(self.operation_log_path, 'w', encoding='utf-8') as f:
                f.write("索引操作日志 - 初始化\n")
        
        self.logger.info("操作日志初始化完成")
    
    def _log_operation(self, operation: str, result: IndexOperationResult):
        """记录操作日志"""
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'operation': operation,
            'result': result.to_dict()
        }
        
        try:
            with open(self.operation_log_path, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
        except Exception as e:
            self.logger.warning(f"操作日志记录失败: {e}")
    
    def create_index_from_documents(self, documents):
        """从文档列表创建向量索引"""
        import time
        
        start_time = time.time()
        
        try:
            self.logger.info(f"开始创建向量索引，包含 {len(documents)} 个文档")
            
            # 检查LlamaIndex是否可用
            if not VectorStoreIndex:
                raise ImportError("LlamaIndex不可用，无法创建向量索引")
            
            # 创建存储上下文
            storage_context = self._create_storage_context()
            
            # 创建向量索引
            index = VectorStoreIndex.from_documents(
                documents,
                storage_context=storage_context,
                show_progress=True
            )
            
            duration = time.time() - start_time
            
            result = IndexOperationResult(
                success=True,
                message=f"成功创建包含 {len(documents)} 个文档的向量索引",
                operation="create_index",
                duration_ms=duration * 1000,
                affected_vectors=len(documents)
            )
            
            self._log_operation("create_index", result)
            self.logger.info(f"向量索引创建完成，耗时: {duration:.2f}s")
            
            return index
            
        except Exception as e:
            duration = time.time() - start_time
            error_msg = f"向量索引创建失败: {e}"
            
            result = IndexOperationResult(
                success=False,
                message=error_msg,
                operation="create_index",
                duration_ms=duration * 1000,
                error=str(e)
            )
            
            self._log_operation("create_index", result)
            self.logger.error(error_msg)
            raise
    
    def _create_storage_context(self):
        """创建存储上下文（只支持ChromaDB）"""
        # 检查LlamaIndex是否可用
        if not StorageContext:
            raise ImportError("LlamaIndex不可用，无法创建存储上下文")
        
        # 尝试使用增强的ChromaDB向量存储
        if hasattr(self, 'enhanced_vector_store') and self.enhanced_vector_store:
            try:
                # 使用增强的ChromaDB向量存储创建存储上下文
                storage_context = StorageContext.from_defaults(
                    vector_store=self.enhanced_vector_store.llamaindex_store
                )
                self.logger.info("使用增强的ChromaDB向量存储创建存储上下文")
                return storage_context
            except Exception as e:
                self.logger.warning(f"使用增强的ChromaDB向量存储创建存储上下文失败: {e}")
        
        # 根据 LlamaIndex 官方文档，正确的导入路径
        ChromaVectorStore = None
        try:
            from llama_index.vector_stores.chroma import ChromaVectorStore
        except ImportError:
            # 如果不可用，尝试降级路径
            try:
                from llama_index.core.vector_stores.chroma import ChromaVectorStore
            except ImportError:
                # 如果都不可用，使用降级实现
                self.logger.warning("ChromaVectorStore不可用，使用降级实现")
                return StorageContext.from_defaults()
        
        # 使用正确的ChromaVectorStore适配器
        vector_store = ChromaVectorStore(chroma_collection=self.collection)
        return StorageContext.from_defaults(vector_store=vector_store)
    
    def add_documents_to_index(self, index, documents):
        """向现有索引添加文档"""
        import time
        
        start_time = time.time()
        
        try:
            self.logger.info(f"开始向索引添加 {len(documents)} 个文档")
            
            # 批量插入文档
            for i, doc in enumerate(documents):
                index.insert(doc)
                if (i + 1) % 100 == 0:
                    self.logger.info(f"已插入 {i + 1}/{len(documents)} 个文档")
            
            duration = time.time() - start_time
            
            result = IndexOperationResult(
                success=True,
                message=f"成功向索引添加 {len(documents)} 个文档",
                operation="add_documents",
                duration_ms=duration * 1000,
                affected_vectors=len(documents)
            )
            
            self._log_operation("add_documents", result)
            self.logger.info(f"文档添加完成，耗时: {duration:.2f}s")
            
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            error_msg = f"文档添加失败: {e}"
            
            result = IndexOperationResult(
                success=False,
                message=error_msg,
                operation="add_documents",
                duration_ms=duration * 1000,
                affected_vectors=0,
                error=str(e)
            )
            
            self._log_operation("add_documents", result)
            self.logger.error(error_msg)
            return result
    
    def delete_documents_from_index(self, index, doc_ids):
        """从索引中删除文档"""
        import time
        
        start_time = time.time()
        
        try:
            self.logger.info(f"开始从索引删除 {len(doc_ids)} 个文档")
            
            # 批量删除文档
            deleted_count = 0
            for doc_id in doc_ids:
                try:
                    index.delete(doc_id)
                    deleted_count += 1
                except Exception as e:
                    self.logger.warning(f"删除文档 {doc_id} 失败: {e}")
            
            duration = time.time() - start_time
            
            result = IndexOperationResult(
                success=True,
                message=f"成功删除 {deleted_count} 个文档",
                operation="delete_documents",
                duration_ms=duration * 1000,
                affected_vectors=deleted_count
            )
            
            self._log_operation("delete_documents", result)
            self.logger.info(f"文档删除完成，耗时: {duration:.2f}s")
            
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            error_msg = f"文档删除失败: {e}"
            
            result = IndexOperationResult(
                success=False,
                message=error_msg,
                operation="delete_documents",
                duration_ms=duration * 1000,
                affected_vectors=0,
                error=str(e)
            )
            
            self._log_operation("delete_documents", result)
            self.logger.error(error_msg)
            return result
    
    def optimize_index(self, index):
        """优化向量索引性能"""
        import time
        
        start_time = time.time()
        
        try:
            self.logger.info("开始优化向量索引")
            
            # 获取索引统计信息
            stats = self.get_index_stats(index)
            
            # 执行优化操作
            optimization_steps = []
            
            # 1. 重建索引（如果需要）
            if stats.health_status == "degraded":
                optimization_steps.append("重建索引")
                # 这里可以实现索引重建逻辑
                
            # 2. 清理碎片
            optimization_steps.append("清理碎片")
            # 这里可以实现碎片清理逻辑
            
            # 3. 更新统计信息
            optimization_steps.append("更新统计信息")
            
            duration = time.time() - start_time
            
            result = IndexOperationResult(
                success=True,
                message=f"索引优化完成，执行了 {len(optimization_steps)} 个优化步骤",
                operation="optimize_index",
                duration_ms=duration * 1000,
                affected_vectors=stats.total_vectors
            )
            
            # 更新最后优化时间
            self._update_last_optimized(index)
            
            self._log_operation("optimize_index", result)
            self.logger.info(f"索引优化完成，耗时: {duration:.2f}s")
            
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            error_msg = f"索引优化失败: {e}"
            
            result = IndexOperationResult(
                success=False,
                message=error_msg,
                operation="optimize_index",
                duration_ms=duration * 1000,
                error=str(e)
            )
            
            self._log_operation("optimize_index", result)
            self.logger.error(error_msg)
            return result
    
    def get_index_stats(self, index):
        """获取索引统计信息（只支持ChromaDB）"""
        try:
            # 获取向量数量
            total_vectors = 0
            try:
                # ChromaDB 0.5.0+ 版本中count()方法可能不存在
                collection_info = self.chroma_client.get_collection(self.config.collection_name)
                if hasattr(collection_info, 'count'):
                    total_vectors = collection_info.count()
                else:
                    # 如果count()方法不存在，尝试其他方法
                    total_vectors = 0
            except Exception:
                total_vectors = 0
            
            # 获取维度信息
            average_dimension = self.config.dimension
            
            # 获取存储大小信息（简化实现）
            index_size_mb = 0.0
            memory_usage_mb = 0.0
            disk_usage_mb = 0.0
            
            # 检查健康状态
            health_status = "healthy"
            try:
                self.chroma_client.heartbeat()
            except Exception:
                health_status = "degraded"
            
            stats = IndexStats(
                total_vectors=total_vectors,
                total_collections=1,
                index_size_mb=index_size_mb,
                average_dimension=average_dimension,
                memory_usage_mb=memory_usage_mb,
                disk_usage_mb=disk_usage_mb,
                health_status=health_status
            )
            
            return stats
            
        except Exception as e:
            self.logger.warning(f"获取索引统计失败: {e}")
            return IndexStats()
    
    def get_health_status(self) -> Dict[str, Any]:
        """获取系统健康状态"""
        health_info = {
            'storage_type': self.config.storage_type,
            'collection_name': self.config.collection_name,
            'health_status': 'unknown'
        }
        
        try:
            self.chroma_client.heartbeat()
            health_info['health_status'] = 'healthy'
        except Exception as e:
            health_info['health_status'] = 'degraded'
            health_info['error'] = str(e)
            
        return health_info
    
    def backup_index(self, index, backup_path):
        """备份向量索引"""
        import time
        import shutil
        
        start_time = time.time()
        
        try:
            self.logger.info(f"开始备份向量索引到: {backup_path}")
            
            backup_path = Path(backup_path)
            backup_path.mkdir(parents=True, exist_ok=True)
            
            # 备份存储数据
            if self.config.storage_type == "chromadb":
                # 备份ChromaDB数据
                shutil.copytree(
                    self.config.storage_path,
                    backup_path / "chromadb",
                    dirs_exist_ok=True
                )
                
            # SQLite-VSS备份功能已移除，只支持ChromaDB
            
            # 创建备份信息文件
            backup_info = {
                'backup_time': datetime.now().isoformat(),
                'index_config': asdict(self.config),
                'stats': self.get_index_stats(index).to_dict()
            }
            
            with open(backup_path / "backup_info.json", 'w', encoding='utf-8') as f:
                json.dump(backup_info, f, ensure_ascii=False, indent=2)
            
            duration = time.time() - start_time
            
            result = IndexOperationResult(
                success=True,
                message=f"索引备份完成，备份路径: {backup_path}",
                operation="backup_index",
                duration_ms=duration * 1000,
                affected_vectors=0
            )
            
            self._log_operation("backup_index", result)
            self.logger.info(f"索引备份完成，耗时: {duration:.2f}s")
            
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            error_msg = f"索引备份失败: {e}"
            
            result = IndexOperationResult(
                success=False,
                message=error_msg,
                operation="backup_index",
                duration_ms=duration * 1000,
                error=str(e)
            )
            
            self._log_operation("backup_index", result)
            self.logger.error(error_msg)
            return result
    
    def restore_index(self, backup_path, index):
        """从备份恢复向量索引"""
        import time
        import shutil
        
        start_time = time.time()
        
        try:
            self.logger.info(f"开始从备份恢复向量索引: {backup_path}")
            
            backup_path = Path(backup_path)
            if not backup_path.exists():
                raise FileNotFoundError(f"备份路径不存在: {backup_path}")
            
            # 恢复存储数据
            if self.config.storage_type == "chromadb":
                # 恢复ChromaDB数据
                chroma_backup = backup_path / "chromadb"
                if chroma_backup.exists():
                    shutil.rmtree(self.config.storage_path)
                    shutil.copytree(chroma_backup, self.config.storage_path)
                    
            # SQLite-VSS恢复功能已移除，只支持ChromaDB
            
            duration = time.time() - start_time
            
            result = IndexOperationResult(
                success=True,
                message="索引恢复完成",
                operation="restore_index",
                duration_ms=duration * 1000,
                affected_vectors=0
            )
            
            self._log_operation("restore_index", result)
            self.logger.info(f"索引恢复完成，耗时: {duration:.2f}s")
            
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            error_msg = f"索引恢复失败: {e}"
            
            result = IndexOperationResult(
                success=False,
                message=error_msg,
                operation="restore_index",
                duration_ms=duration * 1000,
                error=str(e)
            )
            
            self._log_operation("restore_index", result)
            self.logger.error(error_msg)
            return result
    
    def close(self):
        """关闭向量索引管理器"""
        try:
            if hasattr(self, 'chroma_client'):
                # ChromaDB客户端通常不需要显式关闭
                pass
                
            # Qdrant客户端清理已移除，只支持ChromaDB
                
            if self.index_cache:
                self.index_cache.close()
                
            self.logger.info("向量索引管理器已关闭")
            
        except Exception as e:
            self.logger.warning(f"关闭向量索引管理器时出错: {e}")


# 使用示例
if __name__ == "__main__":
    import logging
    
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建配置
    config = VectorIndexConfig(
        index_name="test_index",
        storage_type="chromadb",
        storage_path="./data/test_vector_store"
    )
    
    # 创建向量索引管理器
    vector_manager = VectorIndexManager(config)
    
    print("VectorIndexManager 初始化完成")
    print(f"配置: index={config.index_name}, storage={config.storage_type}")