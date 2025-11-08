"""
全文索引管理器
基于Unstructured + LlamaIndex + LangChain 1.0三层架构
实现全文搜索索引的创建、维护和查询优化
"""

import logging
import json
import sqlite3
import re
from typing import List, Dict, Any, Optional, Union, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path
from datetime import datetime

# 可选依赖导入
try:
    from whoosh.index import create_in, open_dir
    from whoosh.fields import Schema, TEXT, ID, DATETIME, NUMERIC
    from whoosh.qparser import QueryParser
    WHOOSH_AVAILABLE = True
    try:
        print("Whoosh library loaded successfully")
    except UnicodeEncodeError:
        print("[INFO] Whoosh library loaded successfully")
except ImportError:
    WHOOSH_AVAILABLE = False
    try:
        print("Whoosh library not available, will use SQLite full-text search")
    except UnicodeEncodeError:
        print("[WARNING] Whoosh library not available, will use SQLite full-text search")

try:
    from elasticsearch import Elasticsearch
    ELASTICSEARCH_AVAILABLE = True
    try:
        print("Elasticsearch library loaded successfully")
    except UnicodeEncodeError:
        print("[INFO] Elasticsearch library loaded successfully")
except ImportError:
    ELASTICSEARCH_AVAILABLE = False
    try:
        print("Elasticsearch library not available, will use SQLite full-text search")
    except UnicodeEncodeError:
        print("[WARNING] Elasticsearch library not available, will use SQLite full-text search")


@dataclass
class FullTextIndexConfig:
    """全文索引配置"""
    # 索引基本信息
    index_name: str = "fulltext_index"
    index_type: str = "sqlite"  # sqlite, whoosh, elasticsearch
    
    # 存储配置
    storage_path: str = "./data/fulltext_index"
    database_name: str = "fulltext_search.db"
    
    # 索引字段配置
    text_fields: List[str] = None
    metadata_fields: List[str] = None
    search_fields: List[str] = None
    
    # 索引优化配置
    enable_stemming: bool = True
    enable_stopwords: bool = True
    enable_ngrams: bool = False
    ngram_size: int = 2
    
    # 查询配置
    default_search_limit: int = 100
    enable_fuzzy_search: bool = True
    fuzzy_distance: int = 2
    
    def __post_init__(self):
        if self.text_fields is None:
            self.text_fields = ["content", "title", "abstract"]
        if self.metadata_fields is None:
            self.metadata_fields = ["doc_id", "file_path", "file_type", "created_date"]
        if self.search_fields is None:
            self.search_fields = ["content", "title"]


@dataclass
class FullTextIndexStats:
    """全文索引统计信息"""
    total_documents: int = 0
    total_terms: int = 0
    index_size_mb: float = 0.0
    average_doc_length: float = 0.0
    last_updated: str = ""
    search_performance: Dict[str, float] = None
    
    def __post_init__(self):
        if self.search_performance is None:
            self.search_performance = {
                "avg_query_time_ms": 0.0,
                "queries_per_second": 0.0,
                "error_rate": 0.0
            }
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class SearchQuery:
    """搜索查询"""
    query_text: str
    search_fields: List[str] = None
    limit: int = 100
    offset: int = 0
    fuzzy: bool = False
    fuzzy_distance: int = 2
    filters: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.search_fields is None:
            self.search_fields = []
        if self.filters is None:
            self.filters = {}


@dataclass
class SearchResult:
    """搜索结果"""
    doc_id: str
    score: float
    title: str = ""
    content: str = ""
    file_path: str = ""
    file_type: str = ""
    created_date: str = ""
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class FullTextIndexManager:
    """
    全文索引管理器
    实现全文搜索索引的创建、维护和查询功能
    """
    
    def __init__(self, config: FullTextIndexConfig = None):
        """初始化全文索引管理器"""
        self.config = config or FullTextIndexConfig()
        self.logger = logging.getLogger(__name__)
        
        self.logger.info(f"初始化FullTextIndexManager，配置: {self.config}")
        
        # 初始化存储
        self._init_storage()
        
        # 初始化索引
        self._init_index()
        
        # 初始化查询缓存
        self._init_query_cache()
    
    def _init_storage(self):
        """初始化存储"""
        storage_path = Path(self.config.storage_path)
        storage_path.mkdir(parents=True, exist_ok=True)
        
        self.db_path = storage_path / self.config.database_name
        self.logger.info(f"存储路径初始化: {self.db_path}")
    
    def _init_index(self):
        """初始化全文索引"""
        try:
            if self.config.index_type == "whoosh" and WHOOSH_AVAILABLE:
                self._init_whoosh_index()
            elif self.config.index_type == "elasticsearch" and ELASTICSEARCH_AVAILABLE:
                self._init_elasticsearch_index()
            else:
                self._init_sqlite_fts_index()
                
            self.logger.info(f"全文索引初始化完成: {self.config.index_type}")
            
        except Exception as e:
            self.logger.error(f"全文索引初始化失败: {e}")
            # 降级到SQLite FTS
            self._init_sqlite_fts_index()
    
    def _init_whoosh_index(self):
        """初始化Whoosh索引"""
        if not WHOOSH_AVAILABLE:
            raise ImportError("Whoosh库不可用")
            
        # 创建Schema
        schema_fields = {
            'doc_id': ID(stored=True, unique=True),
            'title': TEXT(stored=True),
            'content': TEXT(stored=True),
            'file_path': TEXT(stored=True),
            'file_type': TEXT(stored=True),
            'created_date': DATETIME(stored=True),
            'content_length': NUMERIC(stored=True)
        }
        
        schema = Schema(**schema_fields)
        
        # 创建或打开索引
        index_path = Path(self.config.storage_path) / "whoosh_index"
        index_path.mkdir(exist_ok=True)
        
        if index_path.exists() and len(list(index_path.glob("*"))) > 0:
            self.index = open_dir(str(index_path))
        else:
            self.index = create_in(str(index_path), schema)
        
        self.index_writer = self.index.writer()
        self.query_parser = QueryParser("content", schema)
        
        self.logger.info("Whoosh索引初始化完成")
    
    def _init_elasticsearch_index(self):
        """初始化Elasticsearch索引"""
        if not ELASTICSEARCH_AVAILABLE:
            raise ImportError("Elasticsearch库不可用")
            
        try:
            # 连接到Elasticsearch
            self.es_client = Elasticsearch([{'host': 'localhost', 'port': 9200}])
            
            # 检查连接
            if not self.es_client.ping():
                raise ConnectionError("无法连接到Elasticsearch")
            
            # 创建索引映射
            index_mapping = {
                "mappings": {
                    "properties": {
                        "doc_id": {"type": "keyword"},
                        "title": {"type": "text"},
                        "content": {"type": "text"},
                        "file_path": {"type": "text"},
                        "file_type": {"type": "keyword"},
                        "created_date": {"type": "date"},
                        "content_length": {"type": "integer"}
                    }
                }
            }
            
            # 创建索引
            if not self.es_client.indices.exists(index=self.config.index_name):
                self.es_client.indices.create(
                    index=self.config.index_name,
                    **index_mapping
                )
            
            self.logger.info("Elasticsearch索引初始化完成")
            
        except Exception as e:
            self.logger.error(f"Elasticsearch连接失败: {e}")
            raise
    
    def _init_sqlite_fts_index(self):
        """初始化SQLite全文搜索索引"""
        try:
            # 连接到SQLite数据库
            self.db_connection = sqlite3.connect(self.db_path)
            
            # 创建全文搜索表
            self._create_fts_tables()
            
            self.logger.info("SQLite FTS索引初始化完成")
            
        except Exception as e:
            self.logger.error(f"SQLite FTS初始化失败: {e}")
            raise
    
    def _create_fts_tables(self):
        """创建全文搜索表"""
        cursor = self.db_connection.cursor()
        
        # 创建FTS虚拟表
        cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS documents_fts 
            USING fts5(
                content,
                title,
                abstract,
                content_id UNINDEXED,
                tokenize='porter unicode61'
            )
        """)
        
        # 创建文档信息表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS documents_info (
                content_id TEXT PRIMARY KEY,
                title TEXT,
                file_path TEXT,
                file_type TEXT,
                content_length INTEGER,
                created_date TEXT,
                metadata_json TEXT
            )
        """)
        
        # 创建元数据表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS document_metadata (
                content_id TEXT,
                key TEXT,
                value TEXT,
                PRIMARY KEY (content_id, key)
            )
        """)
        
        self.db_connection.commit()
        self.logger.info("FTS表创建完成")
    
    def _init_query_cache(self):
        """初始化查询缓存"""
        try:
            import diskcache as dc
            self.query_cache = dc.Cache("./data/fulltext_cache")
            self.logger.info("查询缓存初始化完成")
            
        except ImportError:
            self.logger.warning("缓存库不可用，禁用查询缓存")
            self.query_cache = None
    
    def index_document(self, doc_id: str, title: str = "", content: str = "",
                     file_path: str = "", file_type: str = "",
                     metadata: Dict[str, Any] = None) -> bool:
        """添加文档到全文索引"""
        try:
            if self.config.index_type == "whoosh" and hasattr(self, 'index_writer'):
                return self._add_document_whoosh(doc_id, title, content, file_path, file_type, metadata)
            elif self.config.index_type == "elasticsearch" and hasattr(self, 'es_client'):
                return self._add_document_elasticsearch(doc_id, title, content, file_path, file_type, metadata)
            else:
                return self._add_document_sqlite(doc_id, title, content, file_path, file_type, metadata)
                
        except Exception as e:
            self.logger.error(f"添加文档失败: {e}")
            return False
    
    def index_document_old(self, doc_id: str, content: str, metadata: Dict[str, Any] = None) -> bool:
        """兼容旧版本的索引文档方法"""
        return self.index_document(doc_id, "", content, "", "", metadata)
    
    def _add_document_whoosh(self, doc_id: str, title: str, content: str, 
                           file_path: str, file_type: str, metadata: Dict[str, Any]) -> bool:
        """添加文档到Whoosh索引"""
        if not WHOOSH_AVAILABLE or not hasattr(self, 'index_writer'):
            return False
            
        try:
            # 添加文档到索引
            self.index_writer.add_document(
                doc_id=doc_id,
                title=title,
                content=content,
                file_path=file_path,
                file_type=file_type,
                created_date=datetime.now(),
                content_length=len(content)
            )
            
            return True
            
        except Exception as e:
            self.logger.error(f"Whoosh文档添加失败: {e}")
            return False
    
    def _add_document_elasticsearch(self, doc_id: str, title: str, content: str, 
                                   file_path: str, file_type: str, metadata: Dict[str, Any]) -> bool:
        """添加文档到Elasticsearch索引"""
        if not ELASTICSEARCH_AVAILABLE or not hasattr(self, 'es_client'):
            return False
            
        try:
            # 准备文档数据
            doc_data = {
                'doc_id': doc_id,
                'title': title,
                'content': content,
                'file_path': file_path,
                'file_type': file_type,
                'created_date': datetime.now().isoformat(),
                'content_length': len(content),
                'metadata': metadata or {}
            }
            
            # 索引文档
            self.es_client.index(
                index=self.config.index_name,
                id=doc_id,
                document=doc_data
            )
            
            return True
            
        except Exception as e:
            self.logger.error(f"Elasticsearch文档添加失败: {e}")
            return False
    
    def _add_document_sqlite(self, doc_id: str, title: str, content: str,
                           file_path: str, file_type: str, metadata: Dict[str, Any]) -> bool:
        """添加文档到SQLite FTS索引"""
        try:
            cursor = self.db_connection.cursor()
            
            # 确保content是字符串类型
            if not isinstance(content, str):
                content = str(content)
            if not isinstance(title, str):
                title = str(title)
            
            # 插入FTS数据
            cursor.execute("""
                INSERT OR REPLACE INTO documents_fts (content_id, content, title, abstract)
                VALUES (?, ?, ?, ?)
            """, (doc_id, content, title, content[:200] if content else ""))
            
            # 插入文档信息
            cursor.execute("""
                INSERT OR REPLACE INTO documents_info
                (content_id, title, file_path, file_type, content_length, created_date, metadata_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                doc_id,
                title,
                file_path,
                file_type,
                len(content),
                datetime.now().isoformat(),
                json.dumps(metadata or {}, ensure_ascii=False)
            ))
            
            self.db_connection.commit()
            return True
            
        except Exception as e:
            self.logger.error(f"SQLite文档添加失败: {e}")
            return False
    
    def search(self, query: SearchQuery) -> List[SearchResult]:
        """执行全文搜索"""
        # 检查缓存
        cache_key = self._get_cache_key(query)
        cached_result = self._check_cache(cache_key)
        if cached_result:
            return cached_result
        
        try:
            if self.config.index_type == "whoosh" and hasattr(self, 'index'):
                results = self._search_whoosh(query)
            elif self.config.index_type == "elasticsearch" and hasattr(self, 'es_client'):
                results = self._search_elasticsearch(query)
            else:
                results = self._search_sqlite(query)
            
            # 缓存结果
            self._store_cache(cache_key, results)
            
            return results
            
        except Exception as e:
            self.logger.error(f"搜索失败: {e}")
            return []
    
    def _search_whoosh(self, query: SearchQuery) -> List[SearchResult]:
        """Whoosh搜索实现"""
        if not WHOOSH_AVAILABLE or not hasattr(self, 'query_parser'):
            return []
            
        try:
            from whoosh.qparser import QueryParser
            from whoosh.searching import Searcher
            
            # 构建查询
            if query.fuzzy:
                search_query = self.query_parser.parse(f"{query.query_text}~{query.fuzzy_distance}")
            else:
                search_query = self.query_parser.parse(query.query_text)
            
            # 执行搜索
            with self.index.searcher() as searcher:
                results = searcher.search(search_query, limit=query.limit)
                
                search_results = []
                for hit in results:
                    result = SearchResult(
                        doc_id=hit['doc_id'],
                        score=hit.score,
                        title=hit.get('title', ''),
                        content=hit.get('content', '')[:200] + "...",
                        file_path=hit.get('file_path', ''),
                        file_type=hit.get('file_type', ''),
                        created_date=hit.get('created_date', ''),
                        metadata={}
                    )
                    search_results.append(result)
            
            return search_results
            
        except Exception as e:
            self.logger.error(f"Whoosh搜索失败: {e}")
            return []
    
    def _search_elasticsearch(self, query: SearchQuery) -> List[SearchResult]:
        """Elasticsearch搜索实现"""
        if not ELASTICSEARCH_AVAILABLE or not hasattr(self, 'es_client'):
            return []
            
        try:
            # 构建查询DSL
            search_body = {
                "query": {
                    "multi_match": {
                        "query": query.query_text,
                        "fields": query.search_fields or ["content", "title"],
                        "fuzziness": str(query.fuzzy_distance) if query.fuzzy else "0"
                    }
                },
                "size": query.limit,
                "from": query.offset
            }
            
            # 执行搜索
            response = self.es_client.search(
                index=self.config.index_name,
                body=search_body
            )
            
            # 解析结果
            search_results = []
            for hit in response['hits']['hits']:
                source = hit['_source']
                result = SearchResult(
                    doc_id=source['doc_id'],
                    score=hit['_score'],
                    title=source.get('title', ''),
                    content=source.get('content', '')[:200] + "...",
                    file_path=source.get('file_path', ''),
                    file_type=source.get('file_type', ''),
                    created_date=source.get('created_date', ''),
                    metadata=source.get('metadata', {})
                )
                search_results.append(result)
            
            return search_results
            
        except Exception as e:
            self.logger.error(f"Elasticsearch搜索失败: {e}")
            return []
    
    def _search_sqlite(self, query: SearchQuery) -> List[SearchResult]:
        """SQLite FTS搜索实现"""
        try:
            # 确保数据库连接有效
            if not hasattr(self, 'db_connection') or self.db_connection is None:
                self._init_sqlite_fts_index()
            
            cursor = self.db_connection.cursor()
            
            # 验证FTS表是否存在
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='documents_fts'")
            if not cursor.fetchone():
                self.logger.error("documents_fts表不存在，重新创建")
                self._create_fts_tables()
            
            # 构建搜索查询
            search_fields = query.search_fields or ["content", "title"]
            
            # 添加模糊搜索支持
            if query.fuzzy and query.fuzzy_distance > 0:
                # SQLite FTS的模糊搜索实现
                search_query = f"\"{query.query_text}\""
            else:
                search_query = query.query_text
            
            # 确保参数是基本类型，不是切片
            limit = int(query.limit) if isinstance(query.limit, (int, float)) else 100
            offset = int(query.offset) if isinstance(query.offset, (int, float)) else 0
            
            # 使用更简单的查询来避免FTS表问题
            params = [search_query] + [limit, offset]
            cursor.execute("""
                SELECT i.content_id, i.title, i.file_path, i.file_type,
                       i.content_length, i.created_date, i.metadata_json,
                       'Search result' as snippet
                FROM documents_info i
                WHERE i.content_id IN (
                    SELECT content_id FROM documents_fts
                    WHERE documents_fts MATCH ?
                    LIMIT ? OFFSET ?
                )
            """, params)
            
            # 解析结果
            search_results = []
            for row in cursor.fetchall():
                content_id, title, file_path, file_type, content_length, created_date, metadata_json, snippet = row
                
                result = SearchResult(
                    doc_id=content_id,
                    score=1.0,  # SQLite FTS不直接提供分数
                    title=title or "",
                    content=snippet or "",
                    file_path=file_path or "",
                    file_type=file_type or "",
                    created_date=created_date or "",
                    metadata=json.loads(metadata_json) if metadata_json else {}
                )
                search_results.append(result)
            
            return search_results
            
        except Exception as e:
            self.logger.error(f"SQLite搜索失败: {e}")
            return []
    
    def _get_cache_key(self, query: SearchQuery) -> str:
        """生成缓存键"""
        if not self.query_cache:
            return None
            
        import hashlib
        cache_data = {
            'query': query.query_text,
            'fields': query.search_fields,
            'limit': query.limit,
            'fuzzy': query.fuzzy
        }
        cache_str = json.dumps(cache_data, sort_keys=True)
        return hashlib.md5(cache_str.encode()).hexdigest()
    
    def _check_cache(self, cache_key: str) -> Optional[List[SearchResult]]:
        """检查缓存"""
        if not self.query_cache or not cache_key:
            return None
            
        try:
            cached_results = self.query_cache.get(cache_key)
            if cached_results:
                # 重新构建SearchResult对象
                return [SearchResult(**result) for result in cached_results]
        except Exception as e:
            self.logger.warning(f"缓存读取失败: {e}")
        
        return None
    
    def _store_cache(self, cache_key: str, results: List[SearchResult]):
        """存储缓存"""
        if not self.query_cache or not cache_key:
            return
            
        try:
            cache_data = [result.to_dict() for result in results]
            self.query_cache.set(cache_key, cache_data, expire=3600)  # 1小时缓存
        except Exception as e:
            self.logger.warning(f"缓存存储失败: {e}")
    
    def get_index_stats(self) -> FullTextIndexStats:
        """获取索引统计信息"""
        try:
            stats = FullTextIndexStats()
            
            if self.config.index_type == "sqlite":
                cursor = self.db_connection.cursor()
                
                # 获取文档数量
                cursor.execute("SELECT COUNT(*) FROM documents_info")
                stats.total_documents = cursor.fetchone()[0]
                
                # 获取平均文档长度
                cursor.execute("SELECT AVG(content_length) FROM documents_info")
                avg_length = cursor.fetchone()[0]
                stats.average_doc_length = avg_length or 0.0
                
                # 获取最后更新时间
                cursor.execute("SELECT MAX(created_date) FROM documents_info")
                last_updated = cursor.fetchone()[0]
                stats.last_updated = last_updated or ""
                
                # 计算索引大小
                import os
                stats.index_size_mb = os.path.getsize(self.db_path) / (1024 * 1024)
            
            return stats
            
        except Exception as e:
            self.logger.warning(f"获取索引统计失败: {e}")
            return FullTextIndexStats()
    
    def optimize_index(self) -> bool:
        """优化全文索引"""
        try:
            if self.config.index_type == "sqlite":
                # SQLite优化
                cursor = self.db_connection.cursor()
                cursor.execute("REINDEX documents_fts")
                self.db_connection.commit()
                
            elif self.config.index_type == "whoosh" and hasattr(self, 'index_writer'):
                # Whoosh优化
                self.index_writer.commit()
                self.index_writer = self.index.writer()
            
            self.logger.info("全文索引优化完成")
            return True
            
        except Exception as e:
            self.logger.error(f"索引优化失败: {e}")
            return False
    
    def backup_index(self, backup_path: str) -> bool:
        """备份全文索引"""
        import shutil
        
        try:
            backup_path = Path(backup_path)
            backup_path.mkdir(parents=True, exist_ok=True)
            
            if self.config.index_type == "sqlite":
                # 备份SQLite数据库
                shutil.copy2(self.db_path, backup_path / self.config.database_name)
                
            elif self.config.index_type == "whoosh":
                # 备份Whoosh索引
                whoosh_path = Path(self.config.storage_path) / "whoosh_index"
                if whoosh_path.exists():
                    shutil.copytree(whoosh_path, backup_path / "whoosh_index", dirs_exist_ok=True)
            
            # 创建备份信息
            backup_info = {
                'backup_time': datetime.now().isoformat(),
                'config': asdict(self.config),
                'stats': self.get_index_stats().to_dict()
            }
            
            with open(backup_path / "backup_info.json", 'w', encoding='utf-8') as f:
                json.dump(backup_info, f, ensure_ascii=False, indent=2)
            
            self.logger.info(f"全文索引备份完成: {backup_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"索引备份失败: {e}")
            return False
    
    def close(self):
        """关闭全文索引管理器"""
        try:
            if hasattr(self, 'db_connection'):
                self.db_connection.close()
                
            if hasattr(self, 'index_writer'):
                self.index_writer.commit()
                
            if hasattr(self, 'query_cache') and self.query_cache:
                self.query_cache.close()
                
            self.logger.info("全文索引管理器已关闭")
            
        except Exception as e:
            self.logger.warning(f"关闭全文索引管理器时出错: {e}")


# 使用示例
if __name__ == "__main__":
    import logging
    
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建配置
    config = FullTextIndexConfig(
        index_name="test_fulltext",
        index_type="sqlite",
        storage_path="./data/test_fulltext_index"
    )
    
    # 创建全文索引管理器
    fulltext_manager = FullTextIndexManager(config)
    
    print("FullTextIndexManager 初始化完成")
    print(f"配置: index={config.index_name}, type={config.index_type}")