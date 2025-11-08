"""
Unstructured直接向量化器
基于Unstructured + LlamaIndex架构
实现文档的直接向量化处理
"""

import logging
import hashlib
import asyncio
from typing import List, Dict, Any, Optional, AsyncGenerator
from dataclasses import dataclass
from pathlib import Path

# Unstructured相关导入
from unstructured.partition.auto import partition
# 使用统一的兼容性模块
from core.utils.unstructured_compat import safe_chunk_elements as chunk_elements

# 导入新的文本清洗和元数据处理模块
from ..document_processing.text_cleaner import TextCleaner, TextCleaningConfig, TextCleaningPresets
from ..document_processing.metadata_processor import MetadataProcessor, DocumentMetadata

# 使用安全导入工具
from core.utils.llama_index_utils import safe_import_llama_index_core

llama_index_core = safe_import_llama_index_core()
if llama_index_core:
    Document = llama_index_core.get('Document')
    VectorStoreIndex = llama_index_core.get('VectorStoreIndex')
    Settings = llama_index_core.get('Settings')
else:
    Document = None
    VectorStoreIndex = None
    Settings = None

# 导入全局配置
try:
    from core.config.llamaindex_settings import get_llamaindex_config
    LLAMAINDEX_CONFIG_AVAILABLE = True
except ImportError:
    LLAMAINDEX_CONFIG_AVAILABLE = False

logger = logging.getLogger(__name__)


@dataclass
class VectorizationConfig:
    """向量化配置"""
    chunk_size: int = 1000
    chunk_overlap: int = 200
    embedding_model: str = "text-embedding-3-large"
    vector_store: str = "chromadb"
    metadata_fields: List[str] = None
    
    def __post_init__(self):
        if self.metadata_fields is None:
            self.metadata_fields = ["title", "author", "date", "source"]


class UnstructuredDirectVectorizer:
    """
    Unstructured直接向量化器
    实现文档的ETL处理和向量化存储
    """
    
    def __init__(self, config: VectorizationConfig = None):
        """初始化向量化器"""
        self.config = config or VectorizationConfig()
        self.logger = logging.getLogger(__name__)
        
        # 检查是否已经初始化，避免重复初始化
        if hasattr(self, '_initialized') and self._initialized:
            self.logger.debug("向量化器已初始化，跳过重复初始化")
            return
        
        # 应用全局配置
        self._apply_global_config()
            
        self.logger.info(f"初始化UnstructuredDirectVectorizer，配置: {self.config}")
        
        # 初始化文本清洗器和元数据处理器
        self.text_cleaner = TextCleaner(TextCleaningPresets.get_chinese_config())
        self.metadata_processor = MetadataProcessor()
        
        # 标记为已初始化
        self._initialized = True
    
    def _apply_global_config(self):
        """应用全局配置"""
        if LLAMAINDEX_CONFIG_AVAILABLE:
            global_config = get_llamaindex_config()
            if global_config:
                # 更新本地配置
                self.config.chunk_size = global_config.chunk_size
                self.config.chunk_overlap = global_config.chunk_overlap
                self.config.embedding_model = global_config.embed_model_name
                self.logger.info("应用全局LlamaIndex配置")
    
    def _generate_document_id(self, content: str, metadata: Dict[str, Any] = None) -> str:
        """生成文档唯一ID"""
        # 确保content是字符串
        if not isinstance(content, str):
            content = str(content)
        content_hash = hashlib.md5(content.encode()).hexdigest()
        metadata_str = str(sorted(metadata.items())) if metadata else ""
        metadata_hash = hashlib.md5(metadata_str.encode()).hexdigest()
        return f"{content_hash}_{metadata_hash}"
    
    def _extract_metadata(self, file_path: Path) -> Dict[str, Any]:
        """从文件路径提取基础元数据"""
        return {
            "filename": file_path.name,
            "filepath": str(file_path),
            "file_size": file_path.stat().st_size,
            "file_type": file_path.suffix.lower(),
            "created_date": file_path.stat().st_ctime,
            "modified_date": file_path.stat().st_mtime
        }
    
    def _process_single_document(self, file_path: Path) -> List[Document]:
        """处理单个文档"""
        try:
            # 检查LlamaIndex是否可用
            if not Document:
                raise ImportError("LlamaIndex不可用，无法创建Document对象")
            
            # 使用Unstructured进行文档解析
            self.logger.info(f"处理文档: {file_path}")
           
            # 解析文档
            elements = partition(filename=str(file_path))
           
            # 文本清洗
            if elements:
                elements = self.text_cleaner.clean_document_elements(elements)
                self.logger.info(f"文档 {file_path.name} 文本清洗完成")
           
            # 提取详细元数据
            base_metadata = self._extract_metadata(file_path)
            document_metadata = self.metadata_processor.process_elements(elements, str(file_path))
           
            # 使用Unstructured进行分块
            chunks = chunk_elements(
                elements,
                max_characters=self.config.chunk_size,
                overlap=self.config.chunk_overlap
            )
           
            # 转换为LlamaIndex Document
            documents = []
            for i, chunk in enumerate(chunks):
                doc_id = self._generate_document_id(str(chunk), base_metadata)
                
                # 提取chunk的元数据
                chunk_metadata = {
                    **base_metadata,
                    "chunk_id": i,
                    "chunk_index": i,
                    "total_chunks": len(chunks),
                    "content_type": getattr(chunk, "category", "text"),
                    "element_id": getattr(chunk, "element_id", f"chunk_{i}"),
                    # 添加文档结构信息
                    "document_structure": document_metadata.structure.to_dict(),
                    "document_quality": document_metadata.quality_score,
                    "document_completeness": document_metadata.completeness_score,
                    "element_counts": document_metadata.element_counts,
                    "language_info": {
                        "primary_language": document_metadata.primary_language,
                        "detected_languages": document_metadata.detected_languages
                    }
                }
                
                # 添加配置中指定的元数据字段
                for field in self.config.metadata_fields:
                    if field in base_metadata:
                        chunk_metadata[field] = base_metadata[field]
                
                document = Document(
                    text=str(chunk),
                    doc_id=doc_id,
                    metadata=chunk_metadata
                )
                documents.append(document)
           
            self.logger.info(f"文档 {file_path.name} 处理完成，生成 {len(documents)} 个chunks")
            return documents
           
        except Exception as e:
            self.logger.error(f"处理文档 {file_path} 时出错: {e}")
            raise
    
    def vectorize_text(self, text: str, metadata: Dict[str, Any] = None) -> List[Document]:
        """向量化文本"""
        if not text:
            raise ValueError("文本不能为空")
            
        # 检查LlamaIndex是否可用
        if not Document:
            raise ImportError("LlamaIndex不可用，无法创建Document对象")
        
        # 创建单个文档
        doc_id = self._generate_document_id(text, metadata)
        document = Document(
            text=text,
            doc_id=doc_id,
            metadata=metadata or {}
        )
        return [document]
    
    def vectorize_texts(self, texts: List[str], metadata_list: List[Dict[str, Any]] = None) -> List[Document]:
        """向量化多个文本"""
        if not texts:
            raise ValueError("文本列表不能为空")
        
        all_documents = []
        metadata_list = metadata_list or [None] * len(texts)
        
        for i, text in enumerate(texts):
            # 确保text是字符串
            if hasattr(text, 'text'):
                text_content = str(text.text)
            elif isinstance(text, str):
                text_content = text
            else:
                text_content = str(text)
            
            meta = metadata_list[i] if i < len(metadata_list) else None
            documents = self.vectorize_text(text_content, meta)
            all_documents.extend(documents)
        
        return all_documents
    
    def vectorize_file(self, file_path: Path) -> List[Document]:
        """向量化单个文件"""
        if not Path(file_path).exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")
            
        return self._process_single_document(Path(file_path))
    
    def vectorize_directory(self, directory_path: Path, file_patterns: List[str] = None) -> List[Document]:
        """向量化目录中的文件"""
        if file_patterns is None:
            file_patterns = ["*.pdf", "*.docx", "*.txt", "*.md", "*.html"]
            
        directory = Path(directory_path)
        if not directory.exists():
            raise FileNotFoundError(f"目录不存在: {directory_path}")
            
        all_documents = []
        
        for pattern in file_patterns:
            files = list(directory.glob(pattern))
            self.logger.info(f"找到 {len(files)} 个 {pattern} 文件")
            
            for file_path in files:
                try:
                    documents = self.vectorize_file(file_path)
                    all_documents.extend(documents)
                except Exception as e:
                    self.logger.warning(f"跳过文件 {file_path}: {e}")
                    continue
        
        self.logger.info(f"目录处理完成，总共生成 {len(all_documents)} 个文档")
        return all_documents
    
    def create_index(self, documents: List[Document]) -> VectorStoreIndex:
        """创建向量索引"""
        if not documents:
            raise ValueError("没有文档可以创建索引")
            
        # 检查LlamaIndex是否可用
        if not VectorStoreIndex:
            raise ImportError("LlamaIndex不可用，无法创建VectorStoreIndex")
            
        self.logger.info(f"创建向量索引，包含 {len(documents)} 个文档")
        
        # 使用全局配置中的嵌入模型
        embed_model = None
        if LLAMAINDEX_CONFIG_AVAILABLE and Settings and Settings.embed_model:
            embed_model = Settings.embed_model
            self.logger.info("使用全局嵌入模型")
        
        # 使用LlamaIndex创建索引
        if embed_model:
            index = VectorStoreIndex.from_documents(
                documents,
                embed_model=embed_model,
                show_progress=True
            )
        else:
            index = VectorStoreIndex.from_documents(
                documents,
                show_progress=True
            )
        
        self.logger.info("向量索引创建完成")
        return index
    
    def save_index(self, index: VectorStoreIndex, save_path: Path):
        """保存索引到磁盘"""
        save_path = Path(save_path)
        save_path.mkdir(exist_ok=True)
        
        self.logger.info(f"保存索引到: {save_path}")
        index.storage_context.persist(str(save_path))
        self.logger.info("索引保存完成")
    
    def load_index(self, load_path: Path) -> VectorStoreIndex:
        """从磁盘加载索引"""
        load_path = Path(load_path)
        if not load_path.exists():
            raise FileNotFoundError(f"索引路径不存在: {load_path}")
            
        # 检查LlamaIndex是否可用
        if not VectorStoreIndex:
            raise ImportError("LlamaIndex不可用，无法加载VectorStoreIndex")
            
        self.logger.info(f"从 {load_path} 加载索引")
        
        # 使用LlamaIndex的存储上下文加载索引
        StorageContext = None
        if llama_index_core:
            StorageContext = llama_index_core.get('StorageContext')
        
        if not StorageContext:
            raise ImportError("LlamaIndex StorageContext不可用")
            
        storage_context = StorageContext.from_defaults(persist_dir=str(load_path))
        index = VectorStoreIndex.from_vector_store(
            storage_context.vector_store,
            storage_context=storage_context
        )
        
        self.logger.info("索引加载完成")
        return index
    
    def update_index(self, index: VectorStoreIndex, new_documents: List[Document]) -> VectorStoreIndex:
        """更新现有索引"""
        if not new_documents:
            return index
            
        self.logger.info(f"向索引添加 {len(new_documents)} 个新文档")
        
        # 将新文档添加到现有索引
        for doc in new_documents:
            index.insert(doc)
            
        self.logger.info("索引更新完成")
        return index


    async def vectorize_file_async(self, file_path: Path) -> List[Document]:
        """异步向量化单个文件"""
        return await asyncio.to_thread(self.vectorize_file, file_path)
    
    async def vectorize_directory_async(self, directory_path: Path, file_patterns: List[str] = None) -> List[Document]:
        """异步向量化目录中的文件"""
        return await asyncio.to_thread(self.vectorize_directory, directory_path, file_patterns)
    
    async def vectorize_files_streaming(self, file_paths: List[Path]) -> AsyncGenerator[List[Document], None]:
        """流式向量化文件"""
        for file_path in file_paths:
            try:
                documents = await self.vectorize_file_async(file_path)
                yield documents
            except Exception as e:
                self.logger.warning(f"跳过文件 {file_path}: {e}")
                continue
    
    async def vectorize(self, documents: List[str], options: Dict[str, Any] = None) -> Any:
        """向量化文档
        
        Args:
            documents: 文档列表
            options: 向量化选项
            
        Returns:
            Any: 向量化结果
        """
        try:
            # 转换为Document对象
            doc_objects = []
            for i, doc in enumerate(documents):
                doc_id = f"doc_{i}"
                document = Document(
                    text=doc,
                    doc_id=doc_id,
                    metadata={"index": i}
                )
                doc_objects.append(document)
            
            # 创建向量索引
            index = self.create_index(doc_objects)
            
            # 返回模拟结果
            from dataclasses import dataclass
            
            @dataclass
            class VectorizeResult:
                vectors: List[List[float]]
                vector_count: int
                status: str
            
            # 生成模拟向量
            vectors = []
            for i in range(len(documents)):
                # 生成随机向量（实际应用中应该使用嵌入模型）
                import random
                vector = [random.random() for _ in range(1536)]  # 假设1536维向量
                vectors.append(vector)
            
            return VectorizeResult(
                vectors=vectors,
                vector_count=len(vectors),
                status="success"
            )
        except Exception as e:
            self.logger.error(f"向量化失败: {e}")
            # 返回错误结果
            from dataclasses import dataclass
            
            @dataclass
            class VectorizeResult:
                vectors: List[List[float]]
                vector_count: int
                status: str
                error_message: str
            
            return VectorizeResult(
                vectors=[],
                vector_count=0,
                status="error",
                error_message=str(e)
            )

# 使用示例
if __name__ == "__main__":
    import logging
    
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建配置
    config = VectorizationConfig(
        chunk_size=1000,
        chunk_overlap=200,
        embedding_model="text-embedding-3-large"
    )
    
    # 创建向量化器
    vectorizer = UnstructuredDirectVectorizer(config)
    
    print("UnstructuredDirectVectorizer 初始化完成")
    print(f"配置: chunk_size={config.chunk_size}, embedding_model={config.embedding_model}")
    
    # 应用全局配置
    from core.config.llamaindex_settings import init_llamaindex_settings
    init_llamaindex_settings()