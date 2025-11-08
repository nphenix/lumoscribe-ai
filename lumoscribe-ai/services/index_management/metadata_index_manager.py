"""
简化版元数据索引管理器
基于Unstructured + LlamaIndex + LangChain 1.0三层架构
实现元数据的索引、查询和管理
"""

import logging
import json
import sqlite3
from typing import List, Dict, Any, Optional, Union, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path
from datetime import datetime

# 可选依赖导入
try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False
    try:
        print("⚠️  Pandas库不可用，部分功能将受限")
    except UnicodeEncodeError:
        print("[WARNING] Pandas库不可用，部分功能将受限")

try:
    import sqlalchemy
    from sqlalchemy import create_engine, Column, String, Integer, DateTime, Text, Index
    from sqlalchemy.ext.declarative import declarative_base
    from sqlalchemy.orm import sessionmaker
    SQLALCHEMY_AVAILABLE = True
except ImportError:
    SQLALCHEMY_AVAILABLE = False
    try:
        print("⚠️  SQLAlchemy库不可用，将使用原生SQLite")
    except UnicodeEncodeError:
        print("[WARNING] SQLAlchemy库不可用，将使用原生SQLite")


@dataclass
class MetadataIndexConfig:
    """元数据索引配置"""
    # 索引基本信息
    index_name: str = "metadata_index"
    storage_type: str = "sqlite"  # sqlite, postgresql, mysql
    
    # 存储配置
    storage_path: str = "./data/metadata_index"
    database_name: str = "metadata.db"
    connection_string: str = ""
    
    # 表配置
    main_table_name: str = "documents"
    metadata_table_name: str = "document_metadata"
    tags_table_name: str = "document_tags"
    
    # 索引配置
    enable_fulltext_search: bool = True
    enable_tag_search: bool = True
    enable_date_range_search: bool = True
    
    # 缓存配置
    cache_enabled: bool = True
    cache_ttl: int = 3600  # 秒


@dataclass
class MetadataIndexStats:
    """元数据索引统计信息"""
    total_documents: int = 0
    total_metadata_records: int = 0
    total_tags: int = 0
    index_size_mb: float = 0.0
    average_metadata_fields: float = 0.0
    last_updated: str = ""
    query_performance: Dict[str, float] = None
    
    def __post_init__(self):
        if self.query_performance is None:
            self.query_performance = {
                "avg_query_time_ms": 0.0,
                "queries_per_second": 0.0,
                "error_rate": 0.0
            }
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class MetadataQuery:
    """元数据查询"""
    filters: Dict[str, Any] = None
    search_text: str = ""
    tags: List[str] = None
    date_range: Tuple[str, str] = None
    limit: int = 100
    offset: int = 0
    order_by: str = "created_date"
    order_desc: bool = True
    
    def __post_init__(self):
        if self.filters is None:
            self.filters = {}
        if self.tags is None:
            self.tags = []


@dataclass
class MetadataResult:
    """元数据查询结果"""
    doc_id: str
    title: str = ""
    file_path: str = ""
    file_type: str = ""
    file_size: int = 0
    created_date: str = ""
    updated_date: str = ""
    tags: List[str] = None
    metadata: Dict[str, Any] = None
    relevance_score: float = 0.0
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []
        if self.metadata is None:
            self.metadata = {}
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class SimplifiedMetadataIndexManager:
    """
    简化版元数据索引管理器
    实现元数据的存储、查询和管理功能
    """
    
    def __init__(self, config: MetadataIndexConfig = None):
        """初始化元数据索引管理器"""
        self.config = config or MetadataIndexConfig()
        self.logger = logging.getLogger(__name__)
        
        self.logger.info(f"初始化SimplifiedMetadataIndexManager，配置: {self.config}")
        
        # 初始化数据库连接
        self._init_database()
        
        # 初始化表结构
        self._init_tables()
        
        # 初始化缓存
        self._init_cache()
    
    def _init_database(self):
        """初始化数据库连接"""
        try:
            if self.config.storage_type == "sqlite":
                self._init_sqlite_connection()
            elif self.config.storage_type in ["postgresql", "mysql"] and SQLALCHEMY_AVAILABLE:
                self._init_sqlalchemy_connection()
            else:
                self._init_sqlite_connection()  # 降级到SQLite
                
            self.logger.info(f"数据库连接初始化完成: {self.config.storage_type}")
            
        except Exception as e:
            self.logger.error(f"数据库连接初始化失败: {e}")
            self._init_sqlite_connection()  # 降级到SQLite
    
    def _init_sqlite_connection(self):
        """初始化SQLite连接"""
        storage_path = Path(self.config.storage_path)
        storage_path.mkdir(parents=True, exist_ok=True)
        
        self.db_path = storage_path / self.config.database_name
        self.connection = sqlite3.connect(self.db_path)
        self.connection.row_factory = sqlite3.Row  # 启用字典式访问
        
        self.logger.info(f"SQLite连接初始化: {self.db_path}")
    
    def _init_sqlalchemy_connection(self):
        """初始化SQLAlchemy连接"""
        if not SQLALCHEMY_AVAILABLE:
            raise ImportError("SQLAlchemy库不可用")
            
        # 构建连接字符串
        if not self.config.connection_string:
            if self.config.storage_type == "postgresql":
                self.config.connection_string = f"postgresql://user:password@localhost/{self.config.index_name}"
            elif self.config.storage_type == "mysql":
                self.config.connection_string = f"mysql://user:password@localhost/{self.config.index_name}"
        
        self.engine = create_engine(self.config.connection_string)
        self.Session = sessionmaker(bind=self.engine)
        
        self.logger.info(f"SQLAlchemy连接初始化: {self.config.storage_type}")
    
    def _init_tables(self):
        """初始化表结构"""
        if self.config.storage_type == "sqlite":
            self._create_sqlite_tables()
        elif SQLALCHEMY_AVAILABLE:
            self._create_sqlalchemy_tables()
    
    def _create_sqlite_tables(self):
        """创建SQLite表"""
        cursor = self.connection.cursor()
        
        # 创建主文档表
        cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {self.config.main_table_name} (
                id TEXT PRIMARY KEY,
                title TEXT,
                file_path TEXT,
                file_type TEXT,
                file_size INTEGER,
                content_hash TEXT,
                chunk_count INTEGER DEFAULT 1,
                vector_count INTEGER DEFAULT 0,
                created_date TEXT,
                updated_date TEXT,
                tags TEXT,
                source TEXT,
                metadata_json TEXT,
                fulltext_content TEXT
            )
        """)
        
        # 创建元数据表
        cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {self.config.metadata_table_name} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id TEXT,
                key TEXT,
                value TEXT,
                value_type TEXT DEFAULT 'string',
                created_date TEXT,
                FOREIGN KEY (document_id) REFERENCES {self.config.main_table_name} (id)
            )
        """)
        
        # 创建标签表
        cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {self.config.tags_table_name} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id TEXT,
                tag TEXT,
                tag_type TEXT DEFAULT 'general',
                created_date TEXT,
                FOREIGN KEY (document_id) REFERENCES {self.config.main_table_name} (id)
            )
        """)
        
        # 创建全文搜索虚拟表
        if self.config.enable_fulltext_search:
            cursor.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS documents_fts 
                USING fts5(
                    title,
                    content,
                    tags,
                    content_id UNINDEXED
                )
            """)
        
        # 创建索引
        cursor.execute(f"CREATE INDEX IF NOT EXISTS idx_{self.config.main_table_name}_file_type ON {self.config.main_table_name}(file_type)")
        cursor.execute(f"CREATE INDEX IF NOT EXISTS idx_{self.config.main_table_name}_created_date ON {self.config.main_table_name}(created_date)")
        cursor.execute(f"CREATE INDEX IF NOT EXISTS idx_{self.config.main_table_name}_tags ON {self.config.main_table_name}(tags)")
        
        self.connection.commit()
        self.logger.info("SQLite表结构创建完成")
    
    def _create_sqlalchemy_tables(self):
        """创建SQLAlchemy表"""
        if not SQLALCHEMY_AVAILABLE:
            return
            
        Base = declarative_base()
        
        # 定义表结构
        class Document(Base):
            __tablename__ = self.config.main_table_name
            __table_args__ = {'extend_existing': True}
            
            id = Column(String, primary_key=True)
            title = Column(String)
            file_path = Column(String)
            file_type = Column(String)
            file_size = Column(Integer)
            content_hash = Column(String)
            chunk_count = Column(Integer, default=1)
            vector_count = Column(Integer, default=0)
            created_date = Column(DateTime)
            updated_date = Column(DateTime)
            tags = Column(String)
            source = Column(String)
            metadata_json = Column(Text)
            fulltext_content = Column(Text)
        
        class Metadata(Base):
            __tablename__ = self.config.metadata_table_name
            __table_args__ = {'extend_existing': True}
            
            id = Column(Integer, primary_key=True)
            document_id = Column(String)
            key = Column(String)
            value = Column(Text)
            value_type = Column(String, default='string')
            created_date = Column(DateTime)
        
        class Tag(Base):
            __tablename__ = self.config.tags_table_name
            __table_args__ = {'extend_existing': True}
            
            id = Column(Integer, primary_key=True)
            document_id = Column(String)
            tag = Column(String)
            tag_type = Column(String, default='general')
            created_date = Column(DateTime)
        
        # 创建表
        Base.metadata.create_all(self.engine)
        self.logger.info("SQLAlchemy表结构创建完成")
    
    def _init_cache(self):
        """初始化缓存"""
        if not self.config.cache_enabled:
            self.cache = None
            return
            
        try:
            import diskcache as dc
            self.cache = dc.Cache("./data/metadata_cache")
            self.logger.info("元数据缓存初始化完成")
            
        except ImportError:
            self.logger.warning("缓存库不可用，禁用元数据缓存")
            self.cache = None
    
    def add_document_metadata(self, doc_id: str, metadata: Dict[str, Any], 
                           title: str = "", file_path: str = "", 
                           file_type: str = "", file_size: int = 0) -> bool:
        """添加文档元数据"""
        try:
            if self.config.storage_type == "sqlite":
                return self._add_document_metadata_sqlite(doc_id, metadata, title, file_path, file_type, file_size)
            elif SQLALCHEMY_AVAILABLE:
                return self._add_document_metadata_sqlalchemy(doc_id, metadata, title, file_path, file_type, file_size)
            else:
                return False
                
        except Exception as e:
            self.logger.error(f"添加文档元数据失败: {e}")
            return False
    
    def _add_document_metadata_sqlite(self, doc_id: str, metadata: Dict[str, Any], 
                                   title: str, file_path: str, file_type: str, file_size: int) -> bool:
        """添加文档元数据到SQLite"""
        cursor = self.connection.cursor()
        
        try:
            # 插入或更新主文档记录
            cursor.execute(f"""
                INSERT OR REPLACE INTO {self.config.main_table_name} 
                (id, title, file_path, file_type, file_size, created_date, updated_date, metadata_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                doc_id,
                title,
                file_path,
                file_type,
                file_size,
                datetime.now().isoformat(),
                datetime.now().isoformat(),
                json.dumps(metadata, ensure_ascii=False)
            ))
            
            # 插入元数据记录
            for key, value in metadata.items():
                if isinstance(value, (list, dict)):
                    value_str = json.dumps(value, ensure_ascii=False)
                    value_type = 'json'
                else:
                    value_str = str(value)
                    value_type = 'string'
                
                cursor.execute(f"""
                    INSERT INTO {self.config.metadata_table_name} 
                    (document_id, key, value, value_type, created_date)
                    VALUES (?, ?, ?, ?, ?)
                """, (doc_id, key, value_str, value_type, datetime.now().isoformat()))
            
            # 处理标签
            if 'tags' in metadata and isinstance(metadata['tags'], list):
                for tag in metadata['tags']:
                    cursor.execute(f"""
                        INSERT INTO {self.config.tags_table_name} 
                        (document_id, tag, created_date)
                        VALUES (?, ?, ?)
                    """, (doc_id, tag, datetime.now().isoformat()))
            
            self.connection.commit()
            return True
            
        except Exception as e:
            self.logger.error(f"SQLite元数据添加失败: {e}")
            return False
    
    def _add_document_metadata_sqlalchemy(self, doc_id: str, metadata: Dict[str, Any], 
                                       title: str, file_path: str, file_type: str, file_size: int) -> bool:
        """添加文档元数据到SQLAlchemy"""
        if not SQLALCHEMY_AVAILABLE:
            return False
            
        try:
            session = self.Session()
            
            # 这里需要根据实际的SQLAlchemy模型实现
            # 由于版本兼容性问题，这里提供占位符实现
            
            session.commit()
            session.close()
            return True
            
        except Exception as e:
            self.logger.error(f"SQLAlchemy元数据添加失败: {e}")
            return False
    
    def search_metadata(self, query: MetadataQuery) -> List[MetadataResult]:
        """搜索元数据"""
        # 生成缓存键
        cache_key = self._get_cache_key(query)
        cached_result = self._check_cache(cache_key)
        if cached_result:
            return cached_result
        
        try:
            if self.config.storage_type == "sqlite":
                results = self._search_metadata_sqlite(query)
            elif SQLALCHEMY_AVAILABLE:
                results = self._search_metadata_sqlalchemy(query)
            else:
                results = []
            
            # 缓存结果
            self._store_cache(cache_key, results)
            
            return results
            
        except Exception as e:
            self.logger.error(f"元数据搜索失败: {e}")
            return []
    
    def _search_metadata_sqlite(self, query: MetadataQuery) -> List[MetadataResult]:
        """SQLite元数据搜索实现"""
        cursor = self.connection.cursor()
        
        # 构建查询条件
        conditions = []
        params = []
        
        # 文本搜索
        if query.search_text:
            conditions.append("title LIKE ? OR file_path LIKE ? OR tags LIKE ?")
            search_pattern = f"%{query.search_text}%"
            params.extend([search_pattern, search_pattern, search_pattern])
        
        # 标签过滤
        if query.tags:
            tag_conditions = " OR ".join(["tags LIKE ?" for _ in query.tags])
            conditions.append(f"({tag_conditions})")
            params.extend([f"%{tag}%" for tag in query.tags])
        
        # 其他过滤条件
        for key, value in query.filters.items():
            if isinstance(value, str):
                conditions.append(f"metadata_json LIKE ?")
                params.append(f"%{value}%")
            else:
                conditions.append(f"metadata_json LIKE ?")
                params.append(f"%{json.dumps(value)}%")
        
        # 日期范围过滤
        if query.date_range:
            start_date, end_date = query.date_range
            if start_date:
                conditions.append("created_date >= ?")
                params.append(start_date)
            if end_date:
                conditions.append("created_date <= ?")
                params.append(end_date)
        
        # 构建完整查询
        where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""
        order_clause = f" ORDER BY {query.order_by} {'DESC' if query.order_desc else 'ASC'}"
        limit_clause = f" LIMIT {query.limit} OFFSET {query.offset}"
        
        sql_query = f"""
            SELECT * FROM {self.config.main_table_name}
            {where_clause}
            {order_clause}
            {limit_clause}
        """
        
        try:
            cursor.execute(sql_query, params)
            rows = cursor.fetchall()
            
            results = []
            for row in rows:
                # 获取标签
                tag_cursor = self.connection.cursor()
                tag_cursor.execute(f"SELECT tag FROM {self.config.tags_table_name} WHERE document_id = ?", (row['id'],))
                tags = [tag_row['tag'] for tag_row in tag_cursor.fetchall()]
                
                # 解析元数据
                metadata = json.loads(row['metadata_json']) if row['metadata_json'] else {}
                
                result = MetadataResult(
                    doc_id=row['id'],
                    title=row['title'] or "",
                    file_path=row['file_path'] or "",
                    file_type=row['file_type'] or "",
                    file_size=row['file_size'] or 0,
                    created_date=row['created_date'] or "",
                    updated_date=row['updated_date'] or "",
                    tags=tags,
                    metadata=metadata,
                    relevance_score=1.0  # 简单的相关性分数
                )
                results.append(result)
            
            return results
            
        except Exception as e:
            self.logger.error(f"SQLite元数据搜索失败: {e}")
            return []
    
    def _search_metadata_sqlalchemy(self, query: MetadataQuery) -> List[MetadataResult]:
        """SQLAlchemy元数据搜索实现"""
        if not SQLALCHEMY_AVAILABLE:
            return []
            
        try:
            # 这里需要根据实际的SQLAlchemy模型实现搜索
            # 由于版本兼容性问题，这里提供占位符实现
            
            return []
            
        except Exception as e:
            self.logger.error(f"SQLAlchemy元数据搜索失败: {e}")
            return []
    
    def get_document_metadata(self, doc_id: str) -> Optional[MetadataResult]:
        """获取单个文档的元数据"""
        try:
            if self.config.storage_type == "sqlite":
                return self._get_document_metadata_sqlite(doc_id)
            elif SQLALCHEMY_AVAILABLE:
                return self._get_document_metadata_sqlalchemy(doc_id)
            else:
                return None
                
        except Exception as e:
            self.logger.error(f"获取文档元数据失败: {e}")
            return None
    
    def _get_document_metadata_sqlite(self, doc_id: str) -> Optional[MetadataResult]:
        """从SQLite获取文档元数据"""
        cursor = self.connection.cursor()
        
        # 获取主文档信息
        cursor.execute(f"SELECT * FROM {self.config.main_table_name} WHERE id = ?", (doc_id,))
        row = cursor.fetchone()
        
        if not row:
            return None
        
        # 获取标签
        tag_cursor = self.connection.cursor()
        tag_cursor.execute(f"SELECT tag FROM {self.config.tags_table_name} WHERE document_id = ?", (doc_id,))
        tags = [tag_row['tag'] for tag_row in tag_cursor.fetchall()]
        
        # 解析元数据
        metadata = json.loads(row['metadata_json']) if row['metadata_json'] else {}
        
        return MetadataResult(
            doc_id=row['id'],
            title=row['title'] or "",
            file_path=row['file_path'] or "",
            file_type=row['file_type'] or "",
            file_size=row['file_size'] or 0,
            created_date=row['created_date'] or "",
            updated_date=row['updated_date'] or "",
            tags=tags,
            metadata=metadata,
            relevance_score=1.0
        )
    
    def _get_document_metadata_sqlalchemy(self, doc_id: str) -> Optional[MetadataResult]:
        """从SQLAlchemy获取文档元数据"""
        if not SQLALCHEMY_AVAILABLE:
            return None
            
        try:
            # 这里需要根据实际的SQLAlchemy模型实现
            # 由于版本兼容性问题，这里提供占位符实现
            
            return None
            
        except Exception as e:
            self.logger.error(f"SQLAlchemy获取文档元数据失败: {e}")
            return None
    
    def update_document_metadata(self, doc_id: str, metadata: Dict[str, Any]) -> bool:
        """更新文档元数据"""
        try:
            if self.config.storage_type == "sqlite":
                return self._update_document_metadata_sqlite(doc_id, metadata)
            elif SQLALCHEMY_AVAILABLE:
                return self._update_document_metadata_sqlalchemy(doc_id, metadata)
            else:
                return False
                
        except Exception as e:
            self.logger.error(f"更新文档元数据失败: {e}")
            return False
    
    def _update_document_metadata_sqlite(self, doc_id: str, metadata: Dict[str, Any]) -> bool:
        """更新SQLite中的文档元数据"""
        cursor = self.connection.cursor()
        
        try:
            # 更新主文档记录
            cursor.execute(f"""
                UPDATE {self.config.main_table_name}
                SET metadata_json = ?, updated_date = ?
                WHERE id = ?
            """, (
                json.dumps(metadata, ensure_ascii=False),
                datetime.now().isoformat(),
                doc_id
            ))
            
            # 删除旧的元数据记录
            cursor.execute(f"DELETE FROM {self.config.metadata_table_name} WHERE document_id = ?", (doc_id,))
            
            # 插入新的元数据记录
            for key, value in metadata.items():
                if isinstance(value, (list, dict)):
                    value_str = json.dumps(value, ensure_ascii=False)
                    value_type = 'json'
                else:
                    value_str = str(value)
                    value_type = 'string'
                
                cursor.execute(f"""
                    INSERT INTO {self.config.metadata_table_name} 
                    (document_id, key, value, value_type, created_date)
                    VALUES (?, ?, ?, ?, ?)
                """, (doc_id, key, value_str, value_type, datetime.now().isoformat()))
            
            self.connection.commit()
            return True
            
        except Exception as e:
            self.logger.error(f"SQLite元数据更新失败: {e}")
            return False
    
    def delete_document_metadata(self, doc_id: str) -> bool:
        """删除文档元数据"""
        try:
            if self.config.storage_type == "sqlite":
                return self._delete_document_metadata_sqlite(doc_id)
            elif SQLALCHEMY_AVAILABLE:
                return self._delete_document_metadata_sqlalchemy(doc_id)
            else:
                return False
                
        except Exception as e:
            self.logger.error(f"删除文档元数据失败: {e}")
            return False
    
    def _delete_document_metadata_sqlite(self, doc_id: str) -> bool:
        """删除SQLite中的文档元数据"""
        cursor = self.connection.cursor()
        
        try:
            # 删除相关记录
            cursor.execute(f"DELETE FROM {self.config.tags_table_name} WHERE document_id = ?", (doc_id,))
            cursor.execute(f"DELETE FROM {self.config.metadata_table_name} WHERE document_id = ?", (doc_id,))
            cursor.execute(f"DELETE FROM {self.config.main_table_name} WHERE id = ?", (doc_id,))
            
            self.connection.commit()
            return True
            
        except Exception as e:
            self.logger.error(f"SQLite元数据删除失败: {e}")
            return False
    
    def get_index_stats(self) -> MetadataIndexStats:
        """获取索引统计信息"""
        try:
            stats = MetadataIndexStats()
            
            if self.config.storage_type == "sqlite":
                cursor = self.connection.cursor()
                
                # 获取文档数量
                cursor.execute(f"SELECT COUNT(*) FROM {self.config.main_table_name}")
                stats.total_documents = cursor.fetchone()[0]
                
                # 获取元数据记录数量
                cursor.execute(f"SELECT COUNT(*) FROM {self.config.metadata_table_name}")
                stats.total_metadata_records = cursor.fetchone()[0]
                
                # 获取标签数量
                cursor.execute(f"SELECT COUNT(*) FROM {self.config.tags_table_name}")
                stats.total_tags = cursor.fetchone()[0]
                
                # 计算平均元数据字段数
                cursor.execute(f"""
                    SELECT AVG(metadata_count) FROM (
                        SELECT document_id, COUNT(*) as metadata_count 
                        FROM {self.config.metadata_table_name} 
                        GROUP BY document_id
                    )
                """)
                avg_fields = cursor.fetchone()[0]
                stats.average_metadata_fields = avg_fields or 0.0
                
                # 获取最后更新时间
                cursor.execute(f"SELECT MAX(updated_date) FROM {self.config.main_table_name}")
                last_updated = cursor.fetchone()[0]
                stats.last_updated = last_updated or ""
                
                # 计算索引大小
                import os
                stats.index_size_mb = os.path.getsize(self.db_path) / (1024 * 1024)
            
            return stats
            
        except Exception as e:
            self.logger.warning(f"获取索引统计失败: {e}")
            return MetadataIndexStats()
    
    def _get_cache_key(self, query: MetadataQuery) -> str:
        """生成缓存键"""
        if not self.cache:
            return None
            
        import hashlib
        cache_data = {
            'filters': query.filters,
            'search_text': query.search_text,
            'tags': query.tags,
            'date_range': query.date_range,
            'limit': query.limit
        }
        cache_str = json.dumps(cache_data, sort_keys=True)
        return hashlib.md5(cache_str.encode()).hexdigest()
    
    def _check_cache(self, cache_key: str) -> Optional[List[MetadataResult]]:
        """检查缓存"""
        if not self.cache or not cache_key:
            return None
            
        try:
            cached_results = self.cache.get(cache_key)
            if cached_results:
                return [MetadataResult(**result) for result in cached_results]
        except Exception as e:
            self.logger.warning(f"缓存读取失败: {e}")
        
        return None
    
    def _store_cache(self, cache_key: str, results: List[MetadataResult]):
        """存储缓存"""
        if not self.cache or not cache_key:
            return
            
        try:
            cache_data = [result.to_dict() for result in results]
            self.cache.set(cache_key, cache_data, expire=self.config.cache_ttl)
        except Exception as e:
            self.logger.warning(f"缓存存储失败: {e}")
    
    def backup_index(self, backup_path: str) -> bool:
        """备份元数据索引"""
        import shutil
        
        try:
            backup_path = Path(backup_path)
            backup_path.mkdir(parents=True, exist_ok=True)
            
            if self.config.storage_type == "sqlite":
                # 备份SQLite数据库
                shutil.copy2(self.db_path, backup_path / self.config.database_name)
            
            # 创建备份信息
            backup_info = {
                'backup_time': datetime.now().isoformat(),
                'config': asdict(self.config),
                'stats': self.get_index_stats().to_dict()
            }
            
            with open(backup_path / "backup_info.json", 'w', encoding='utf-8') as f:
                json.dump(backup_info, f, ensure_ascii=False, indent=2)
            
            self.logger.info(f"元数据索引备份完成: {backup_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"元数据索引备份失败: {e}")
            return False
    
    def close(self):
        """关闭元数据索引管理器"""
        try:
            if hasattr(self, 'connection'):
                self.connection.close()
                
            if hasattr(self, 'cache') and self.cache:
                self.cache.close()
                
            self.logger.info("元数据索引管理器已关闭")
            
        except Exception as e:
            self.logger.warning(f"关闭元数据索引管理器时出错: {e}")


# 使用示例
if __name__ == "__main__":
    import logging
    
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建配置
    config = MetadataIndexConfig(
        index_name="test_metadata",
        storage_type="sqlite",
        storage_path="./data/test_metadata_index"
    )
    
    # 创建元数据索引管理器
    metadata_manager = SimplifiedMetadataIndexManager(config)
    
    print("SimplifiedMetadataIndexManager 初始化完成")
    print(f"配置: index={config.index_name}, storage={config.storage_type}")


# 向后兼容的别名
MetadataIndexManager = SimplifiedMetadataIndexManager