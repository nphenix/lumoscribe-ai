"""
简化版知识库存储路由器
基于Unstructured + LlamaIndex + LangChain 1.0三层架构
实现智能存储路由和管理
"""

import logging
import json
import sqlite3
from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass, asdict
from pathlib import Path
from datetime import datetime

# LlamaIndex相关导入
Document = None  # 设置默认值
VectorStoreIndex = None  # 设置默认值
StorageContext = None  # 设置默认值
VectorStore = None  # 设置默认值

# 使用统一的导入工具
try:
    from core.utils.llama_index_utils import (
        safe_import_llama_index_core,
        safe_import_chroma_vector_store,
        get_llama_index_import_status
    )
    
    # 导入核心组件
    llama_index_core = safe_import_llama_index_core()
    if llama_index_core:
        VectorStoreIndex = llama_index_core.get('VectorStoreIndex')
        Document = llama_index_core.get('Document')
        Settings = llama_index_core.get('Settings')
        StorageContext = llama_index_core.get('StorageContext')
    
    # 导入ChromaVectorStore
    ChromaVectorStore = safe_import_chroma_vector_store()
    
    # 检查导入状态
    import_status = get_llama_index_import_status()
    LLAMA_INDEX_AVAILABLE = import_status['llama_index_available']
    
    if not LLAMA_INDEX_AVAILABLE:
        print("[ERROR] LlamaIndex库不可用，请安装llama-index依赖")
        
except ImportError as e:
    LLAMA_INDEX_AVAILABLE = False
    print(f"[ERROR] 导入LlamaIndex工具失败: {e}")

# LangChain相关导入（当前版本不需要）
LANGCHAIN_AVAILABLE = False


@dataclass
class StorageConfig:
    """存储配置"""
    # 向量数据库配置
    vector_db_type: str = "chromadb"  # 只支持chromadb
    vector_db_path: str = "./data/vector_store"
    
    # 元数据存储配置
    metadata_db_path: str = "./data/knowledge_base.db"
    metadata_table: str = "documents"
    
    # 文本索引配置
    text_index_path: str = "./data/text_index"
    use_full_text_search: bool = True
    
    # 缓存配置
    cache_enabled: bool = True
    cache_path: str = "./data/cache"
    cache_ttl: int = 3600  # 秒
    
    # 备份配置
    backup_enabled: bool = True
    backup_path: str = "./backups"
    backup_interval: int = 86400  # 秒


@dataclass
class StorageStats:
    """存储统计信息"""
    total_documents: int = 0
    total_vectors: int = 0
    total_metadata_records: int = 0
    total_text_index_size: int = 0
    storage_usage_mb: float = 0.0
    last_updated: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class SimplifiedKnowledgeBaseStorageRouter:
    """
    简化版知识库存储路由器
    实现多层存储架构的统一管理
    """
    
    def __init__(self, config: StorageConfig = None):
        """初始化存储路由器"""
        self.config = config or StorageConfig()
        self.logger = logging.getLogger(__name__)
        
        # 验证依赖
        if not LLAMA_INDEX_AVAILABLE:
            raise ImportError("LlamaIndex库不可用，请安装llama-index依赖")
        
        # 检查是否已经初始化，避免重复初始化
        if hasattr(self, '_initialized') and self._initialized:
            self.logger.debug("存储路由器已初始化，跳过重复初始化")
            return
            
        self.logger.info(f"初始化SimplifiedKnowledgeBaseStorageRouter，配置: {self.config}")
        
        # 初始化存储组件
        self._init_storage_components()
        
        # 初始化元数据数据库
        self._init_metadata_db()
        
        # 初始化缓存
        self._init_cache()
        
        # 标记为已初始化
        self._initialized = True
    
    def _init_storage_components(self):
        """初始化存储组件"""
        self.logger.info("初始化存储组件...")
        
        # 创建必要的目录
        directories = [
            self.config.vector_db_path,
            # 注意：metadata_db_path是文件路径，不是目录，所以这里不创建
            self.config.text_index_path,
            self.config.cache_path,
            self.config.backup_path
        ]
        
        for directory in directories:
            Path(directory).mkdir(parents=True, exist_ok=True)
        
        # 确保元数据数据库目录存在
        metadata_db_path = Path(self.config.metadata_db_path)
        if metadata_db_path.suffix:  # 如果是文件路径
            metadata_db_dir = metadata_db_path.parent
            metadata_db_dir.mkdir(parents=True, exist_ok=True)
        
        # 初始化向量数据库
        self._init_vector_store()
        
        # 初始化增强向量存储
        self._init_enhanced_vector_store()
        
        # 初始化文本索引
        if self.config.use_full_text_search:
            self._init_text_index()
        
        self.logger.info("存储组件初始化完成")
    
    def _init_vector_store(self):
        """初始化向量数据库"""
        try:
            if self.config.vector_db_type == "chromadb":
                # 使用统一的导入工具
                if ChromaVectorStore is None:
                    self.logger.error("ChromaVectorStore 导入失败，无法初始化向量数据库")
                    raise ImportError("ChromaVectorStore 不可用")
                
                import chromadb
                # 创建Chroma客户端
                chroma_client = chromadb.PersistentClient(path=self.config.vector_db_path)
                vector_store = ChromaVectorStore(chroma_collection=chroma_client.get_or_create_collection("documents"))
            else:
                raise ValueError(f"不支持的向量数据库类型: {self.config.vector_db_type}")
            
            self.vector_store = vector_store
            self.logger.info(f"向量数据库初始化完成: {self.config.vector_db_type}")
            
        except ImportError as e:
            self.logger.error(f"向量数据库初始化失败: {e}")
            raise
    
    def _init_enhanced_vector_store(self):
        """初始化增强向量存储"""
        try:
            # 导入增强向量存储
            from services.knowledge_base.enhanced_vector_store import (
                create_enhanced_vector_store,
                create_hybrid_vector_store_config
            )
            
            # 创建增强向量存储配置
            enhanced_config = create_hybrid_vector_store_config(
                database_path=self.config.vector_db_path,
                collection_name='documents',
                embedding_dim=1536,
                hybrid_search_enabled=True,
                mmr_enabled=True,
                sparse_search_enabled=True
            )
            
            # 创建增强向量存储
            self.enhanced_vector_store = create_enhanced_vector_store(enhanced_config)
            
            # 如果增强向量存储成功创建，更新向量存储引用
            if self.enhanced_vector_store:
                # 检查是否有llamaindex_store属性
                if hasattr(self.enhanced_vector_store, 'vector_store'):
                    self.vector_store = self.enhanced_vector_store.vector_store
                elif hasattr(self.enhanced_vector_store, 'llamaindex_store'):
                    self.vector_store = self.enhanced_vector_store.llamaindex_store
                else:
                    # 直接使用增强向量存储作为向量存储
                    self.vector_store = self.enhanced_vector_store
            
            self.logger.info("增强向量存储初始化完成")
            
        except ImportError:
            self.logger.warning("增强向量存储不可用，跳过初始化")
            self.enhanced_vector_store = None
        except Exception as e:
            self.logger.error(f"增强向量存储初始化失败: {e}")
            self.enhanced_vector_store = None
    
    def _init_text_index(self):
        """初始化文本索引"""
        try:
            # 使用SQLite全文搜索作为文本索引
            self.text_index_db = sqlite3.connect(
                f"{self.config.text_index_path}/text_index.db"
            )
            self._create_text_index_tables()
            self.logger.info("文本索引初始化完成")
            
        except Exception as e:
            self.logger.warning(f"文本索引初始化失败: {e}")
            self.text_index_db = None
    
    def _create_text_index_tables(self):
        """创建文本索引表"""
        if not self.text_index_db:
            return
            
        cursor = self.text_index_db.cursor()
        
        # 创建全文搜索表
        cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS documents_fts 
            USING fts5(
                content,
                title,
                metadata,
                content_id UNINDEXED
            )
        """)
        
        # 创建文档信息表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS documents_info (
                content_id TEXT PRIMARY KEY,
                title TEXT,
                filepath TEXT,
                file_type TEXT,
                created_date TEXT,
                updated_date TEXT,
                vector_id TEXT
            )
        """)
        
        self.text_index_db.commit()
    
    def _init_metadata_db(self):
        """初始化元数据数据库"""
        try:
            # 确保数据库目录存在
            db_path = Path(self.config.metadata_db_path)
            
            # 如果metadata_db_path是文件路径而不是目录，获取父目录
            if db_path.suffix:
                # 这是一个文件路径，获取父目录
                db_dir = db_path.parent
                db_file = db_path
            else:
                # 这是一个目录路径，创建文件名
                db_dir = db_path
                db_file = db_path / "knowledge_base.db"
            
            # 确保目录存在
            db_dir.mkdir(parents=True, exist_ok=True)
            
            # 检查路径是否可写
            if not db_dir.exists() or not db_dir.is_dir():
                self.logger.warning(f"数据库目录不存在，尝试创建: {db_dir}")
                try:
                    db_dir.mkdir(parents=True, exist_ok=False)
                except Exception as e:
                    self.logger.error(f"创建数据库目录失败: {e}")
                    raise ValueError(f"无法创建数据库目录: {db_dir}")
            
            # 检查是否是目录而不是文件
            if db_file.exists() and db_file.is_dir():
                self.logger.warning(f"数据库路径是一个目录，使用目录内的knowledge_base.db: {db_file}")
                db_file = db_file / "knowledge_base.db"
            
            # 尝试测试文件写入权限
            try:
                test_file = db_dir / "test_write_permission.tmp"
                with open(test_file, 'w', encoding='utf-8') as f:
                    f.write("test")
                test_file.unlink()
            except Exception as e:
                self.logger.error(f"数据库目录无写入权限: {e}")
                raise ValueError(f"数据库目录无写入权限: {db_dir}")
            
            # 创建SQLite元数据数据库
            self.metadata_db = sqlite3.connect(str(db_file))
            self._create_metadata_tables()
            self.logger.info("元数据数据库初始化完成")
            
        except Exception as e:
            self.logger.error(f"元数据数据库初始化失败: {e}")
            # 如果数据库文件路径有问题，尝试使用内存数据库
            try:
                self.metadata_db = sqlite3.connect(":memory:")
                self._create_metadata_tables()
                self.logger.warning("使用内存数据库作为元数据存储")
            except Exception as fallback_e:
                self.logger.error(f"内存数据库初始化也失败: {fallback_e}")
                raise
    
    def _create_metadata_tables(self):
        """创建元数据表"""
        cursor = self.metadata_db.cursor()
        
        # 创建文档元数据表
        cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {self.config.metadata_table} (
                id TEXT PRIMARY KEY,
                title TEXT,
                filename TEXT,
                filepath TEXT,
                file_type TEXT,
                file_size INTEGER,
                content_hash TEXT,
                chunk_count INTEGER DEFAULT 1,
                vector_count INTEGER DEFAULT 0,
                created_date TEXT,
                updated_date TEXT,
                tags TEXT,
                source TEXT,
                metadata_json TEXT
            )
        """)
        
        # 创建向量元数据表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS vector_metadata (
                vector_id TEXT PRIMARY KEY,
                document_id TEXT,
                chunk_index INTEGER,
                content_hash TEXT,
                embedding_model TEXT,
                created_date TEXT,
                FOREIGN KEY (document_id) REFERENCES documents (id)
            )
        """)
        
        self.metadata_db.commit()
    
    def _init_cache(self):
        """初始化缓存"""
        if not self.config.cache_enabled:
            self.cache = None
            return
            
        try:
            import diskcache as dc
            self.cache = dc.Cache(self.config.cache_path)
            self.logger.info("缓存初始化完成")
            
        except ImportError:
            self.logger.warning("缓存库不可用，禁用缓存功能")
            self.cache = None
    
    def store_document(self, document: Document, metadata: Dict[str, Any] = None) -> str:
        """存储单个文档"""
        try:
            # 生成文档ID
            doc_id = document.doc_id or self._generate_doc_id(document.text)
            
            # 存储元数据
            self._store_document_metadata(doc_id, document, metadata)
            
            # 存储到向量数据库
            vector_id = self._store_to_vector_db(document, doc_id)
            
            # 存储到文本索引
            if self.config.use_full_text_search:
                self._store_to_text_index(document, doc_id, vector_id)
            
            # 更新缓存
            if self.cache:
                self._update_cache(doc_id, document)
            
            self.logger.info(f"文档存储完成: {doc_id}")
            return doc_id
            
        except Exception as e:
            self.logger.error(f"文档存储失败: {e}")
            raise
    
    def store_documents_batch(self, documents: List[Document], metadata_list: List[Dict[str, Any]] = None) -> List[str]:
        """批量存储文档"""
        if metadata_list and len(metadata_list) != len(documents):
            raise ValueError("元数据列表长度必须与文档列表一致")
            
        stored_ids = []
        
        for i, document in enumerate(documents):
            try:
                metadata = metadata_list[i] if metadata_list else None
                doc_id = self.store_document(document, metadata)
                stored_ids.append(doc_id)
                
            except Exception as e:
                self.logger.warning(f"跳过文档 {i}: {e}")
                continue
        
        self.logger.info(f"批量存储完成: {len(stored_ids)}/{len(documents)} 个文档")
        return stored_ids
    
    def _generate_doc_id(self, content: str) -> str:
        """生成文档ID"""
        import hashlib
        content_hash = hashlib.md5(content.encode()).hexdigest()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"doc_{timestamp}_{content_hash[:8]}"
    
    def _store_document_metadata(self, doc_id: str, document: Document, metadata: Dict[str, Any]):
        """存储文档元数据"""
        cursor = self.metadata_db.cursor()
        
        # 合并文档元数据和传入的元数据
        doc_metadata = {
            **document.metadata,
            **(metadata or {})
        }
        
        # 计算内容哈希
        import hashlib
        content_hash = hashlib.md5(document.text.encode()).hexdigest()
        
        # 插入元数据
        cursor.execute(f"""
            INSERT OR REPLACE INTO {self.config.metadata_table} 
            (id, title, filename, filepath, file_type, file_size, content_hash, 
             chunk_count, vector_count, created_date, updated_date, tags, source, metadata_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            doc_id,
            doc_metadata.get('title', ''),
            doc_metadata.get('filename', ''),
            doc_metadata.get('filepath', ''),
            doc_metadata.get('file_type', ''),
            doc_metadata.get('file_size', 0),
            content_hash,
            doc_metadata.get('chunk_count', 1),
            doc_metadata.get('vector_count', 0),
            datetime.now().isoformat(),
            datetime.now().isoformat(),
            doc_metadata.get('tags', ''),
            doc_metadata.get('source', ''),
            json.dumps(doc_metadata, ensure_ascii=False)
        ))
        
        self.metadata_db.commit()
    
    def _store_to_vector_db(self, document: Document, doc_id: str) -> str:
        """存储到向量数据库"""
        try:
            # 确保LlamaIndex设置正确（只检查一次，不重复初始化）
            from core.utils.llama_index_utils import get_llama_index_import_status
            import_status = get_llama_index_import_status()
            
            if import_status['llama_index_available']:
                # 使用已导入的Settings，不重复初始化
                local_settings = Settings  # 使用模块级别的Settings变量
                if local_settings is None:
                    self.logger.warning("Settings未正确导入，尝试重新导入")
                    from core.utils.llama_index_utils import safe_import_llama_index_core
                    llama_index_core = safe_import_llama_index_core()
                    if llama_index_core:
                        # 更新模块级别的Settings变量
                        import sys
                        current_module = sys.modules[__name__]
                        current_module.Settings = llama_index_core.get('Settings')
                        local_settings = current_module.Settings
                
                # 检查嵌入模型是否正确设置（只检查不重复设置）
                if local_settings.embed_model is None:
                    self.logger.warning("嵌入模型未设置，尝试使用默认设置")
                    from core.config.llamaindex_settings import get_llamaindex_config
                    config = get_llamaindex_config()
                    if config:
                        config.apply_settings()
                
                # 确保嵌入模型使用正确的API端点（只修正一次）
                if hasattr(local_settings.embed_model, 'base_url'):
                    base_url = local_settings.embed_model.base_url
                    if base_url and base_url.endswith('/v1'):
                        # 修正Ollama API端点
                        local_settings.embed_model.base_url = base_url[:-3]  # 移除 /v1
                        self.logger.info(f"修正嵌入模型API端点: {local_settings.embed_model.base_url}")
            
            # 创建向量索引并存储文档
            storage_context = StorageContext.from_defaults(vector_store=self.vector_store)
            index = VectorStoreIndex.from_documents([document], storage_context=storage_context)
            
            # 更新元数据中的向量计数
            cursor = self.metadata_db.cursor()
            cursor.execute(f"""
                UPDATE {self.config.metadata_table}
                SET vector_count = vector_count + 1
                WHERE id = ?
            """, (doc_id,))
            self.metadata_db.commit()
            
            # 生成vector_id
            import hashlib
            vector_id = f"vec_{hashlib.md5(doc_id.encode()).hexdigest()[:16]}"
            
            return vector_id
            
        except Exception as e:
            self.logger.error(f"向量存储失败: {e}")
            raise
    
    def _store_to_text_index(self, document: Document, doc_id: str, vector_id: str):
        """存储到文本索引"""
        if not self.text_index_db:
            return
            
        try:
            cursor = self.text_index_db.cursor()
            
            # 插入全文搜索数据
            cursor.execute("""
                INSERT OR REPLACE INTO documents_fts 
                (content_id, content, title, metadata)
                VALUES (?, ?, ?, ?)
            """, (
                doc_id,
                document.text,
                document.metadata.get('title', ''),
                json.dumps(document.metadata, ensure_ascii=False)
            ))
            
            # 插入文档信息
            cursor.execute("""
                INSERT OR REPLACE INTO documents_info 
                (content_id, title, filepath, file_type, created_date, updated_date, vector_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                doc_id,
                document.metadata.get('title', ''),
                document.metadata.get('filepath', ''),
                document.metadata.get('file_type', ''),
                datetime.now().isoformat(),
                datetime.now().isoformat(),
                vector_id
            ))
            
            self.text_index_db.commit()
            
        except Exception as e:
            self.logger.warning(f"文本索引存储失败: {e}")
    
    def _update_cache(self, doc_id: str, document: Document):
        """更新缓存"""
        if not self.cache:
            return
            
        try:
            cache_key = f"document_{doc_id}"
            cache_data = {
                'text': document.text,
                'metadata': document.metadata,
                'stored_at': datetime.now().isoformat()
            }
            self.cache.set(cache_key, cache_data, expire=self.config.cache_ttl)
            
        except Exception as e:
            self.logger.warning(f"缓存更新失败: {e}")
    
    def get_storage_stats(self) -> StorageStats:
        """获取存储统计信息"""
        stats = StorageStats()
        
        try:
            # 获取文档数量
            cursor = self.metadata_db.cursor()
            cursor.execute(f"SELECT COUNT(*) FROM {self.config.metadata_table}")
            stats.total_documents = cursor.fetchone()[0]
            
            # 获取向量数量
            cursor.execute(f"SELECT SUM(vector_count) FROM {self.config.metadata_table}")
            result = cursor.fetchone()[0]
            stats.total_vectors = result or 0

            # 获取元数据记录数量
            cursor.execute("SELECT COUNT(*) FROM vector_metadata")
            stats.total_metadata_records = cursor.fetchone()[0]
            
            # 获取最后更新时间
            cursor.execute(f"SELECT MAX(updated_date) FROM {self.config.metadata_table}")
            last_updated = cursor.fetchone()[0]
            stats.last_updated = last_updated or ""
            
            # 计算存储使用量
            import os
            total_size = 0
            for directory in [self.config.vector_db_path, self.config.metadata_db_path]:
                if Path(directory).exists():
                    total_size += sum(
                        f.stat().st_size for f in Path(directory).rglob('*') if f.is_file()
                    )
            stats.storage_usage_mb = total_size / (1024 * 1024)
            
        except Exception as e:
            self.logger.warning(f"获取存储统计失败: {e}")
        
        return stats
    
    def get_storage_context(self):
        """获取存储上下文"""
        try:
            # 优先使用增强向量存储
            if hasattr(self, 'enhanced_vector_store') and self.enhanced_vector_store:
                if hasattr(self.enhanced_vector_store, 'storage_context'):
                    return self.enhanced_vector_store.storage_context
            
            # 降级到原有向量存储
            if StorageContext and self.vector_store:
                return StorageContext.from_defaults(vector_store=self.vector_store)
            else:
                self.logger.warning("无法创建存储上下文：StorageContext或vector_store不可用")
                return None
        except Exception as e:
            self.logger.error(f"创建存储上下文失败: {e}")
            return None
    
    def backup_storage(self, backup_name: str = None) -> str:
        """备份存储"""
        if not self.config.backup_enabled:
            raise ValueError("备份功能已禁用")
            
        backup_name = backup_name or f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        backup_path = Path(self.config.backup_path) / backup_name
        backup_path.mkdir(parents=True, exist_ok=True)
        
        try:
            # 备份元数据数据库
            import shutil
            shutil.copy2(
                self.config.metadata_db_path,
                backup_path / "knowledge_base.db"
            )
            
            # 备份向量数据库
            if Path(self.config.vector_db_path).exists():
                shutil.copytree(
                    self.config.vector_db_path,
                    backup_path / "vector_store",
                    dirs_exist_ok=True
                )
            
            # 备份文本索引
            if self.config.use_full_text_search and Path(self.config.text_index_path).exists():
                shutil.copytree(
                    self.config.text_index_path,
                    backup_path / "text_index",
                    dirs_exist_ok=True
                )
            
            # 创建备份信息文件
            backup_info = {
                'backup_name': backup_name,
                'created_at': datetime.now().isoformat(),
                'storage_stats': self.get_storage_stats().to_dict()
            }
            
            with open(backup_path / "backup_info.json", 'w', encoding='utf-8') as f:
                json.dump(backup_info, f, ensure_ascii=False, indent=2)
            
            self.logger.info(f"备份完成: {backup_path}")
            return str(backup_path)
            
        except Exception as e:
            self.logger.error(f"备份失败: {e}")
            raise
    
    def close(self):
        """关闭存储连接"""
        try:
            # 关闭增强向量存储
            if hasattr(self, 'enhanced_vector_store') and self.enhanced_vector_store:
                self.enhanced_vector_store.close()
                self.logger.debug("增强向量存储连接已关闭")
            
            # 关闭元数据数据库
            if hasattr(self, 'metadata_db') and self.metadata_db:
                self.metadata_db.close()
                self.logger.debug("元数据数据库连接已关闭")
            
            # 关闭文本索引数据库
            if hasattr(self, 'text_index_db') and self.text_index_db:
                self.text_index_db.close()
                self.logger.debug("文本索引数据库连接已关闭")
            
            # 关闭缓存
            if self.cache:
                self.cache.close()
                self.logger.debug("缓存连接已关闭")
            
            # 关闭向量存储连接
            if hasattr(self, 'vector_store') and self.vector_store:
                try:
                    # 如果是Chroma向量存储，需要特殊处理
                    if hasattr(self.vector_store, 'client') and self.vector_store.client:
                        # Chroma client通常不需要显式关闭，但我们可以尝试
                        self.logger.debug("向量存储客户端连接已释放")
                except Exception as e:
                    self.logger.warning(f"关闭向量存储连接时出错: {e}")
            
            self.logger.info("所有存储连接已成功关闭")
            
        except Exception as e:
            self.logger.warning(f"关闭存储连接时出错: {e}")


# 使用示例
if __name__ == "__main__":
    import logging
    
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建配置
    config = StorageConfig(
        vector_db_type="chromadb",
        vector_db_path="./data/vector_store",
        metadata_db_path="./data/knowledge_base.db"
    )
    
    # 创建存储路由器
    storage_router = SimplifiedKnowledgeBaseStorageRouter(config)
    
    print("SimplifiedKnowledgeBaseStorageRouter 初始化完成")
    print(f"配置: vector_db={config.vector_db_type}, metadata_db={config.metadata_db_path}")