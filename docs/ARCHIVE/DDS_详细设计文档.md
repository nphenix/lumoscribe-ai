# 详细设计文档 (Detailed Design Specification)

## 修订记录

| 版本 | 日期 | 作者 | 描述 |
|------|------|------|------|
| 1.0 | 2025-10-29 | 于海 | 初始版本 |

---

## 1. 引言

### 1.1 项目概述

**项目名称**: Lumoscribe AI - 智能文档自动化生成平台  
**项目目标**: 为第三方软件开发公司、政府项目承包商和内部文档编写人员提供行业文档的完全自动化生成解决方案

### 1.2 设计目标

- 实现多格式模板的深度解析和智能文档生成
- 构建本地知识库系统，支持用户上传的业务知识、技术知识和互联网知识管理
- 提供严格的格式控制和质量保证机制
- 支持批量文档生成和工作流管理
- 确保系统的安全性、可扩展性和易维护性

---

## 2. 系统架构详细设计

### 2.1 MVP版本系统架构

```mermaid
graph TB
    subgraph 用户接口层
        A[命令行工具 CLI]
        B[RESTful API接口]
        C[MCP协议接口]
    end
    
    subgraph 项目信息层
        D[项目信息管理]
        E[项目信息验证]
        F[上下文构建]
    end
    
    subgraph 核心处理层
        subgraph OCR服务层
            G[OCR服务管理器]
            H[PaddleOCR-VL]
            I[PP-StructureV3]
            J[PP-ChatOCRv4]
        end
        
        subgraph 模板管理
            K[模板解析器]
            L[格式规则提取]
        end
        
        subgraph 文档生成
            M[内容生成引擎]
            N[格式应用器]
        end
        
        subgraph 质量控制
            O[格式检查器]
            P[基本修复建议]
        end
        
        subgraph 知识库管理
            Q[文档上传处理]
            R[文本清洗和切分]
            S[向量化服务]
            T[语义搜索]
        end
    end
    
    subgraph 数据存储层
        U[SQLite数据库]
        V[本地文件系统]
        W[Redis缓存]
        X[向量数据库 sqlite-vss]
    end
    
    A --> D
    B --> D
    C --> D
    
    A --> Q
    B --> Q
    C --> Q
    
    A --> G
    B --> G
    C --> G
    
    D --> E
    E --> F
    F --> K
    
    G --> H
    G --> I
    G --> J
    
    H --> K
    I --> K
    J --> K
    
    K --> L
    L --> M
    M --> N
    N --> O
    
    L --> S
    M --> S
    O --> S
    
    Q --> R
    R --> S
    S --> T
    T --> X
    
    K --> T
    M --> T
    O --> T
    Q --> T
    
    G --> Q
    H --> Q
    I --> Q
    J --> Q
```

#### 2.1.1 架构说明

MVP版本系统架构采用分层设计，各层职责明确：

- **用户接口层**：提供多种访问方式，包括命令行工具(CLI)、RESTful API和MCP协议接口。用户接口层可以直接访问知识库管理模块和OCR服务层，实现独立的知识查询和文档处理功能，无需提供项目信息。

- **项目信息层**：负责项目信息的管理、验证和上下文构建，为文档生成提供项目相关的上下文信息。

- **核心处理层**：包含OCR服务层、模板管理、文档生成、质量控制和知识库管理等核心功能模块。
  - **OCR服务层**：统一管理PaddleOCR各组件，包括PaddleOCR-VL、PP-StructureV3和PP-ChatOCRv4，提供文档解析、文本提取和智能信息提取功能。
  - **模板管理**：利用OCR服务层增强模板解析能力，自动提取格式规则和占位符。
  - **知识库管理**：集成OCR服务处理上传的文档，提取结构化内容用于知识库构建。

- **数据存储层**：使用SQLite数据库、本地文件系统、Redis缓存和向量数据库(sqlite-vss)提供数据持久化服务。

#### 2.1.2 知识库独立访问设计

用户接口层可以直接访问知识库管理模块和OCR服务层，支持以下场景：
1. 独立知识查询：用户可以直接查询知识库，无需关联具体项目
2. 知识文档管理：用户可以上传、更新、删除知识库中的文档，OCR服务层自动处理上传的文档
3. 文档智能处理：用户可以直接使用OCR服务层处理文档，提取文本、结构和关键信息
4. 知识统计分析：用户可以获取知识库的统计信息和概览数据

这种设计使得知识库和OCR服务成为独立的服务模块，既可以与项目信息结合使用，也可以作为独立的知识服务和文档处理服务提供给用户。OCR服务层的集成大大增强了知识库的文档处理能力，支持多种格式的文档自动解析和内容提取。

### 2.2 完整版本系统架构

```mermaid
graph TB
    subgraph 用户接口层
        A[Web前端 React/Vue.js]
        B[移动应用 React Native]
        C[桌面应用 Electron]
        D[CLI工具增强版]
        E[RESTful API]
        F[MCP协议接口]
    end
    
    subgraph API网关层
        G[API Gateway]
        H[认证授权]
        I[负载均衡]
        J[限流熔断]
    end
    
    subgraph 微服务层
        subgraph 模板服务集群
            K[模板解析服务]
            L[格式规则服务]
            M[样式管理服务]
        end
        
        subgraph 智能生成服务集群
            N[内容生成引擎]
            O[RAG检索服务]
            P[Agent工作流服务]
            Q[多源整合服务]
        end
        
        subgraph 质量控制服务集群
            R[格式检查服务]
            S[合规性评估服务]
            T[质量报告服务]
        end
        
        subgraph 工作流服务集群
            U[任务调度服务]
            V[批量处理服务]
            W[进度监控服务]
        end
        
        subgraph 知识库服务集群
            X[文档向量化服务]
            Y[语义搜索服务]
            Z[知识管理服务]
            AA[互联网知识采集服务]
        end
    end
    
    subgraph 数据层
        BB[PostgreSQL集群]
        CC[Redis集群]
        DD[MinIO对象存储]
        EE[Milvus向量数据库]
        FF[Elasticsearch集群]
    end
    
    subgraph 基础设施层
        GG[Kubernetes集群]
        HH[服务网格Istio]
        II[监控Prometheus+Grafana]
        JJ[日志ELK Stack]
    end
    
    A --> G
    B --> G
    C --> G
    D --> G
    E --> G
    F --> G
    G --> K
    G --> N
    G --> U
    G --> X
    
    K --> EE
    N --> EE
    U --> EE
    K --> DD
    U --> DD
    R --> DD
    X --> EE
    Z --> EE
    FF --> JJ
    GG --> HH
    HH --> II
    HH --> JJ
```

---

## 3. 本地知识库详细设计

### 3.1 知识库系统架构

```mermaid
graph TB
    subgraph 知识输入层
        A[业务知识文档]
        B[技术知识文档]
        C[互联网知识采集]
        D[代码仓库分析]
    end
    
    subgraph 知识处理层
        F[文档解析引擎]
        G[文本清洗服务]
        H[内容切分器]
        I[向量化服务]
        J[元数据提取]
    end
    
    subgraph 知识存储层
        K[向量数据库]
        L[文档存储]
        M[元数据存储]
        N[索引服务]
    end
    
    subgraph 知识应用层
        O[语义搜索]
        P[相似性检索]
        Q[知识推荐]
        R[RAG增强]
    end
    
    A --> F
    B --> F
    C --> F
    D --> F
    
    F --> G
    G --> H
    H --> I
    I --> K
    J --> M
    K --> N
    L --> N
    
    N --> O
    N --> P
    N --> Q
    O --> R
```

### 3.2 知识库数据模型

#### 3.2.1 知识文档数据结构

```sql
-- 知识文档表
CREATE TABLE knowledge_documents (
    id TEXT PRIMARY KEY,                    -- 文档ID (UUID)
    title TEXT NOT NULL,                     -- 文档标题
    content_type TEXT NOT NULL,              -- 内容类型
    category TEXT NOT NULL,                  -- 分类 (business, technical, internet)
    source_type TEXT NOT NULL,               -- 来源类型 (upload, crawl, extract)
    source_info TEXT,                        -- 来源信息 (文件路径、URL等)
    content TEXT NOT NULL,                   -- 文档内容
    summary TEXT,                           -- 内容摘要
    keywords TEXT,                          -- 关键词 (JSON数组)
    tags TEXT,                              -- 标签 (JSON数组)
    vector_embedding TEXT,                   -- 向量嵌入 (JSON)
    metadata TEXT,                          -- 元数据 (JSON)
    upload_by TEXT,                          -- 上传者
    upload_date DATETIME DEFAULT CURRENT_TIMESTAMP,  -- 上传时间
    verified_date DATETIME,                  -- 验证时间
    is_verified BOOLEAN DEFAULT 0,           -- 是否已验证
    verification_status TEXT DEFAULT 'pending', -- 验证状态
    related_documents TEXT,                  -- 相关文档 (JSON数组)
    access_level TEXT DEFAULT 'public',      -- 访问级别
    file_size INTEGER,                       -- 文件大小
    page_count INTEGER,                      -- 页数
    language TEXT DEFAULT 'zh-CN',           -- 语言
    version INTEGER DEFAULT 1,               -- 版本号
    is_active BOOLEAN DEFAULT 1              -- 是否激活
);

-- 知识片段表
CREATE TABLE knowledge_segments (
    id TEXT PRIMARY KEY,                    -- 片段ID (UUID)
    document_id TEXT NOT NULL,               -- 关联文档ID
    segment_order INTEGER NOT NULL,          -- 片段顺序
    content TEXT NOT NULL,                   -- 片段内容
    vector_embedding TEXT NOT NULL,          -- 向量嵌入
    metadata TEXT,                          -- 元数据
    similarity_score REAL,                   -- 相似度评分
    FOREIGN KEY (document_id) REFERENCES knowledge_documents(id)
);

-- 知识关系表
CREATE TABLE knowledge_relations (
    id TEXT PRIMARY KEY,                    -- 关系ID (UUID)
    source_document_id TEXT NOT NULL,        -- 源文档ID
    target_document_id TEXT NOT NULL,        -- 目标文档ID
    relation_type TEXT NOT NULL,             -- 关系类型
    similarity_score REAL NOT NULL,          -- 相似度
    relation_weight REAL DEFAULT 1.0,        -- 关系权重
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (source_document_id) REFERENCES knowledge_documents(id),
    FOREIGN KEY (target_document_id) REFERENCES knowledge_documents(id)
);
```

#### 3.2.2 知识分类体系

```python
class KnowledgeClassification:
    """知识分类体系"""
    
    def __init__(self):
        self.categories = {
            'business': {
                'name': '业务知识',
                'subcategories': {
                    'project_management': '项目管理',
                    'requirements_engineering': '需求工程',
                    'quality_assurance': '质量保证',
                    'risk_management': '风险管理',
                    'user_uploaded': '用户上传文档'
                }
            },
            'technical': {
                'name': '技术知识',
                'subcategories': {
                    'software_architecture': '软件架构',
                    'database_design': '数据库设计',
                    'security_practices': '安全实践',
                    'testing_methods': '测试方法',
                    'devops_practices': 'DevOps实践',
                    'user_uploaded': '用户上传文档'
                }
            },
            'internet': {
                'name': '互联网知识',
                'subcategories': {
                    'industry_trends': '行业趋势',
                    'best_practices': '最佳实践',
                    'technology_updates': '技术更新',
                    'case_studies': '案例研究'
                }
            },
            'standards': {
                'name': '标准规范',
                'subcategories': {
                    'gjb438c': 'GJB438C标准',
                    'iso_standards': 'ISO标准',
                    'ieee_standards': 'IEEE标准'
                }
            }
        }
```

### 3.3 知识处理流程

#### 3.3.1 文档上传和处理流程

```mermaid
sequenceDiagram
    participant User
    participant API
    participant OCRService
    participant DocumentProcessor
    participant TextCleaner
    participant ContentSplitter
    participant Vectorizer
    participant VectorDB
    participant Indexer
    
    User->>API: 上传知识文档
    API->>OCRService: OCR文档处理
    OCRService->>DocumentProcessor: 解析文档格式
    DocumentProcessor-->>OCRService: 返回结构化内容
    OCRService-->>API: 返回OCR处理结果
    API->>TextCleaner: 清洗文本
    TextCleaner-->>API: 返回清洗后文本
    API->>ContentSplitter: 切分内容
    ContentSplitter-->>API: 返回文本片段
    API->>Vectorizer: 生成向量
    Vectorizer-->>API: 返回向量数据
    API->>VectorDB: 存储向量
    VectorDB-->>API: 存储确认
    API->>Indexer: 建立索引
    Indexer-->>API: 索引完成
    API-->>User: 处理完成通知
```

#### 3.3.2 文档处理核心模块

```python
class DocumentProcessor:
    """文档处理器 - 集成OCR能力"""
    
    def __init__(self, ocr_service=None):
        self.ocr_service = ocr_service
        self.supported_formats = {
            'pdf': self._process_pdf,
            'docx': self._process_docx,
            'txt': self._process_txt,
            'md': self._process_md,
            'html': self._process_html,
            'jpg': self._process_image,
            'jpeg': self._process_image,
            'png': self._process_image,
            'bmp': self._process_image
        }
    
    def process_document(self, file_path: str, content_type: str, use_ocr: bool = True) -> dict:
        """处理文档"""
        # 1. 格式识别
        file_format = self._identify_format(file_path)
        
        # 2. 内容提取
        if file_format in ['jpg', 'jpeg', 'png', 'bmp'] or (file_format == 'pdf' and use_ocr):
            # 使用OCR处理图像或PDF
            raw_content = self._process_with_ocr(file_path, file_format)
        else:
            # 使用传统方法处理
            raw_content = self.supported_formats[file_format](file_path)
        
        # 3. 元数据提取
        metadata = self._extract_metadata(file_path, content_type)
        
        # 4. 返回处理结果
        return {
            'content': raw_content,
            'metadata': metadata,
            'format': file_format,
            'processed_at': datetime.now().isoformat(),
            'processing_method': 'ocr' if use_ocr and file_format in ['pdf', 'jpg', 'jpeg', 'png', 'bmp'] else 'traditional'
        }
    
    def _process_with_ocr(self, file_path: str, file_format: str) -> dict:
        """使用OCR处理文档"""
        if not self.ocr_service:
            raise ValueError("OCR服务未初始化")
        
        # 根据文件类型选择合适的OCR处理方式
        if file_format in ['jpg', 'jpeg', 'png', 'bmp']:
            # 图像文件使用基础OCR
            result = self.ocr_service.extract_text_from_image(file_path)
            return {
                'text': '\n'.join([item['text'] for item in result]),
                'ocr_result': result,
                'structure': None
            }
        elif file_format == 'pdf':
            # PDF文件使用结构化解析
            result = self.ocr_service.parse_document_structure(file_path)
            return {
                'text': self._extract_text_from_structure(result),
                'ocr_result': result,
                'structure': result
            }
    
    def _extract_text_from_structure(self, structure_data: dict) -> str:
        """从结构化数据中提取文本"""
        text_parts = []
        
        # 从文本块中提取文本
        for text_block in structure_data.get('text_blocks', []):
            content = text_block.get('content', {})
            if isinstance(content, dict):
                text_parts.append(content.get('text', ''))
            else:
                text_parts.append(str(content))
        
        # 从表格中提取文本
        for table in structure_data.get('tables', []):
            content = table.get('content', {})
            if isinstance(content, dict):
                # 处理表格内容
                for row in content.get('rows', []):
                    for cell in row:
                        text_parts.append(str(cell))
        
        return '\n'.join(text_parts)
    
    def _process_pdf(self, file_path: str) -> str:
        """处理PDF文件"""
        with open(file_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            content = ""
            for page in reader.pages:
                content += page.extract_text()
        return content
    
    def _process_docx(self, file_path: str) -> str:
        """处理Word文档"""
        doc = docx.Document(file_path)
        content = ""
        for paragraph in doc.paragraphs:
            content += paragraph.text + "\n"
        return content
    
    def _process_image(self, file_path: str) -> str:
        """处理图像文件（需要OCR）"""
        if not self.ocr_service:
            raise ValueError("处理图像文件需要OCR服务")
        
        result = self.ocr_service.extract_text_from_image(file_path)
        return '\n'.join([item['text'] for item in result])

class TextCleaner:
    """文本清洗器"""
    
    def clean_text(self, text: str) -> str:
        """清洗文本"""
        # 1. 去除HTML标签
        text = re.sub(r'<[^>]+>', '', text)
        
        # 2. 去除特殊字符
        text = re.sub(r'[^\w\s\u4e00-\u9fff]', ' ', text)
        
        # 3. 标准化空白字符
        text = re.sub(r'\s+', ' ', text).strip()
        
        # 4. 去除重复段落
        paragraphs = text.split('\n')
        unique_paragraphs = []
        for p in paragraphs:
            if p.strip() and p not in unique_paragraphs:
                unique_paragraphs.append(p)
        
        return '\n'.join(unique_paragraphs)

class ContentSplitter:
    """内容切分器"""
    
    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    def split_content(self, content: str, method: str = 'sentence') -> list:
        """切分内容"""
        if method == 'sentence':
            return self._split_by_sentence(content)
        elif method == 'semantic':
            return self._split_by_semantic(content)
        else:
            return self._split_by_fixed_size(content)
    
    def _split_by_sentence(self, content: str) -> list:
        """按句子切分"""
        sentences = re.split(r'[。！？;]', content)
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            if len(current_chunk) + len(sentence) > self.chunk_size:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence
            else:
                current_chunk += sentence + "。"
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks

class Vectorizer:
    """向量化服务"""
    
    def __init__(self, model_name: str = 'text-embedding-3-large'):
        self.model_name = model_name
        self.client = OpenAI()
    
    def vectorize_text(self, text: str) -> list:
        """向量化文本"""
        response = self.client.embeddings.create(
            model=self.model_name,
            input=text
        )
        return response.data[0].embedding
    
    def vectorize_batch(self, texts: list) -> list:
        """批量向量化"""
        vectors = []
        for text in texts:
            vector = self.vectorize_text(text)
            vectors.append(vector)
        return vectors
```

### 3.4 知识检索和应用

#### 3.4.1 LangChain 1.0增强的语义搜索服务

```python
from langchain_v1.retrievers import BaseRetriever
from langchain_v1.schema import Document
from langchain_v1.chains import RetrievalQA
from langchain_v1.embeddings import OpenAIEmbeddings

class LangChainEnhancedSemanticSearchService(BaseRetriever):
    """LangChain 1.0增强的语义搜索服务"""
    
    def __init__(self, vector_db, tool_manager=None):
        super().__init__()
        self.vector_db = vector_db
        self.tool_manager = tool_manager
        self.vectorizer = Vectorizer()
        self.reranker = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')
        self.embeddings = OpenAIEmbeddings()
        
        # LangChain组件
        self.retrieval_chain = RetrievalQA.from_chain_type(
            llm=ChatOpenAI(temperature=0),
            chain_type="stuff",
            retriever=self,
            return_source_documents=True
        )
        
        self.logger = logging.getLogger(__name__)
    
    def _get_relevant_documents(self, query: str, **kwargs) -> list[Document]:
        """LangChain检索器接口实现"""
        # 1. 向量化查询
        query_vector = self.vectorizer.vectorize_text(query)
        
        # 2. 向量搜索
        raw_results = self.vector_db.search(
            query_vector=query_vector,
            filters=kwargs.get('filters', {}),
            top_k=kwargs.get('top_k', 10) * 2  # 多返回一些用于重排序
        )
        
        # 3. 相关性重排序
        reranked_results = self._rerank_results(query, raw_results)
        
        # 4. 转换为LangChain Document格式
        documents = []
        for result in reranked_results[:kwargs.get('top_k', 10)]:
            doc = Document(
                page_content=result['content'],
                metadata={
                    'document_id': result.get('document_id'),
                    'title': result.get('title'),
                    'category': result.get('category'),
                    'source_type': result.get('source_type'),
                    'relevance_score': result.get('relevance_score', 0.0)
                }
            )
            documents.append(doc)
        
        return documents
    
    def search_knowledge(self, query: str, filters: dict = None, top_k: int = 10) -> list:
        """搜索知识"""
        # 使用LangChain检索器
        documents = self._get_relevant_documents(query, filters=filters, top_k=top_k)
        
        # 转换回原始格式
        results = []
        for doc in documents:
            results.append({
                'content': doc.page_content,
                'document_id': doc.metadata.get('document_id'),
                'title': doc.metadata.get('title'),
                'category': doc.metadata.get('category'),
                'source_type': doc.metadata.get('source_type'),
                'relevance_score': doc.metadata.get('relevance_score', 0.0)
            })
        
        return results
    
    def search_with_chain(self, query: str, **kwargs) -> dict:
        """使用LangChain链进行搜索和问答"""
        try:
            # 使用检索QA链
            result = self.retrieval_chain.run(query)
            
            # 提取源文档
            source_docs = result.get('source_documents', [])
            
            return {
                'answer': result.get('result', ''),
                'source_documents': [
                    {
                        'content': doc.page_content,
                        'metadata': doc.metadata
                    }
                    for doc in source_docs
                ],
                'query': query,
                'search_time': datetime.now().isoformat()
            }
        
        except Exception as e:
            self.logger.error(f"LangChain搜索链执行失败: {str(e)}")
            return {
                'answer': '',
                'error': str(e),
                'query': query
            }
    
    def _rerank_results(self, query: str, results: list) -> list:
        """重排序结果"""
        # 使用Cross-Encoder进行相关性评分
        pairs = [(query, result['content']) for result in results]
        scores = self.reranker.predict(pairs)
        
        # 按分数排序
        for i, result in enumerate(results):
            result['relevance_score'] = float(scores[i])
        
        return sorted(results, key=lambda x: x['relevance_score'], reverse=True)
    
    def get_similar_documents(self, document_id: str, top_k: int = 5) -> list:
        """获取相似文档"""
        # 基于文档向量查找相似文档
        pass

class LangChainEnhancedKnowledgeRetrievalAgent:
    """LangChain 1.0增强的知识检索Agent"""
    
    def __init__(self, search_service: LangChainEnhancedSemanticSearchService,
                 tool_manager=None, state_manager=None):
        self.search_service = search_service
        self.tool_manager = tool_manager
        self.state_manager = state_manager
        self.context_builder = ContextBuilder()
        
        # LangChain组件
        self.memory = ConversationBufferMemory()
        self.agent_executor = self._create_retrieval_agent()
        
        self.logger = logging.getLogger(__name__)
    
    def _create_retrieval_agent(self):
        """创建检索Agent"""
        from langchain_v1.agents import initialize_agent, AgentType, Tool
        
        # 定义检索工具
        tools = [
            Tool(
                name="knowledge_search",
                description="在知识库中搜索相关内容",
                func=self._agent_knowledge_search
            ),
            Tool(
                name="semantic_search",
                description="执行语义搜索并返回相关文档",
                func=self._agent_semantic_search
            )
        ]
        
        # 如果有工具管理器，添加注册的工具
        if self.tool_manager:
            for tool in self.tool_manager.registered_tools.values():
                tools.append(Tool(
                    name=tool.name,
                    description=tool.description,
                    func=tool.func
                ))
        
        return initialize_agent(
            tools=tools,
            llm=ChatOpenAI(temperature=0),
            agent=AgentType.CONVERSATIONAL_REACT_DESCRIPTION,
            memory=self.memory,
            verbose=True
        )
    
    def retrieve_knowledge_for_document(self, template_data: dict, project_info: dict,
                                     state_id: str = None) -> dict:
        """为文档生成检索相关知识"""
        # 1. 创建检索状态
        if state_id and self.state_manager:
            self.state_manager.update_state(
                state_id,
                processing_status='retrieving_knowledge'
            )
        
        # 2. 使用LangChain Agent执行检索
        agent_input = {
            'template_data': template_data,
            'project_info': project_info,
            'task': '为文档生成检索相关知识'
        }
        
        try:
            agent_result = self.agent_executor.run(
                f"为项目 {project_info.get('project_name')} 和模板 {template_data.get('metadata', {}).get('name')} 检索相关知识"
            )
            
            # 3. 解析Agent结果
            retrieval_results = self._parse_agent_result(agent_result)
            
            # 4. 结果去重和融合
            unique_results = self._deduplicate_results(retrieval_results)
            
            # 5. 构建上下文
            context = self.context_builder.build_context_from_knowledge(unique_results)
            
            # 6. 更新状态
            if state_id and self.state_manager:
                self.state_manager.update_state(
                    state_id,
                    processing_status='knowledge_retrieved',
                    knowledge_results=unique_results
                )
            
            return {
                'knowledge_results': unique_results,
                'context': context,
                'agent_result': agent_result,
                'retrieval_time': datetime.now().isoformat(),
                'langchain_enhanced': True
            }
        
        except Exception as e:
            self.logger.error(f"LangChain Agent知识检索失败: {str(e)}")
            
            # 回退到传统方法
            return self._fallback_retrieval(template_data, project_info)
    
    def retrieve_knowledge_independent(self, query: str, filters: dict = None,
                                   top_k: int = 10) -> dict:
        """独立知识检索，无需项目信息"""
        # 使用LangChain搜索链
        chain_result = self.search_service.search_with_chain(query, filters=filters, top_k=top_k)
        
        # 构建独立上下文
        context = self.context_builder.build_context_from_knowledge(
            chain_result.get('source_documents', [])
        )
        
        return {
            'knowledge_results': chain_result.get('source_documents', []),
            'context': context,
            'answer': chain_result.get('answer', ''),
            'query': query,
            'retrieval_time': chain_result.get('search_time'),
            'independent_mode': True,
            'langchain_enhanced': True
        }
    
    def _agent_knowledge_search(self, query: str) -> str:
        """Agent知识搜索工具"""
        results = self.search_service.search_knowledge(query, top_k=5)
        
        if not results:
            return "未找到相关知识"
        
        # 格式化结果
        formatted_results = []
        for i, result in enumerate(results[:3], 1):
            formatted_results.append(
                f"{i}. {result.get('title', '无标题')}\n"
                f"   内容: {result.get('content', '')[:200]}...\n"
                f"   相关性: {result.get('relevance_score', 0.0):.2f}"
            )
        
        return "\n\n".join(formatted_results)
    
    def _agent_semantic_search(self, query: str) -> str:
        """Agent语义搜索工具"""
        chain_result = self.search_service.search_with_chain(query)
        
        if not chain_result.get('answer'):
            return "语义搜索未返回结果"
        
        return f"搜索答案: {chain_result.get('answer')}\n\n" \
               f"参考文档数量: {len(chain_result.get('source_documents', []))}"
    
    def _parse_agent_result(self, agent_result: str) -> list:
        """解析Agent结果"""
        # 简化版本，实际应用中需要更复杂的解析逻辑
        # 这里假设Agent返回的是格式化的文本
        
        results = []
        
        # 尝试从Agent结果中提取结构化信息
        lines = agent_result.split('\n')
        for line in lines:
            if '内容:' in line:
                content = line.split('内容:')[1].strip()
                if content and len(content) > 20:
                    results.append({
                        'content': content,
                        'source': 'agent_retrieval',
                        'relevance_score': 0.8  # 默认分数
                    })
        
        return results
    
    def _fallback_retrieval(self, template_data: dict, project_info: dict) -> dict:
        """回退到传统检索方法"""
        # 1. 从模板中提取检索关键词
        search_queries = self._generate_search_queries(template_data, project_info)
        
        # 2. 并行检索
        retrieval_results = []
        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = []
            for query in search_queries:
                future = executor.submit(
                    self.search_service.search_knowledge,
                    query['text'],
                    query.get('filters', {}),
                    query.get('top_k', 5)
                )
                futures.append(future)
            
            for future in futures:
                try:
                    results = future.result(timeout=10)
                    retrieval_results.extend(results)
                except Exception as e:
                    print(f"检索失败: {e}")
        
        # 3. 结果去重和融合
        unique_results = self._deduplicate_results(retrieval_results)
        
        # 4. 构建上下文
        context = self.context_builder.build_context_from_knowledge(unique_results)
        
        return {
            'knowledge_results': unique_results,
            'context': context,
            'query_count': len(search_queries),
            'retrieval_time': datetime.now().isoformat(),
            'fallback_mode': True
        }
    
    def _generate_search_queries(self, template_data: dict, project_info: dict) -> list:
        """生成搜索查询"""
        # 基于模板结构和项目信息生成多个搜索查询
        queries = []
        
        # 1. 基于模板章节的查询
        for section in template_data.get('structure', {}).get('headings', []):
            queries.append({
                'text': f"{section['title']} 相关的最佳实践和示例",
                'filters': {'category': ['technical', 'business']},
                'top_k': 3
            })
        
        # 2. 基于项目信息的查询
        if project_info.get('domain'):
            queries.append({
                'text': f"{project_info['domain']} 领域的 {template_data['metadata']['name']} 编写指南",
                'filters': {'category': ['technical']},
                'top_k': 5
            })
        
        return queries
    
    def _deduplicate_results(self, results: list) -> list:
        """去重结果"""
        seen = set()
        unique_results = []
        
        for result in results:
            content = result.get('content', '')
            if content and content not in seen:
                seen.add(content)
                unique_results.append(result)
        
        return unique_results
```

---

## 4. OCR集成详细设计

### 4.1 PaddleOCR技术概述

PaddleOCR 3.0是一个业界领先的、生产就绪的OCR和文档AI引擎，提供从文本提取到智能文档理解的端到端解决方案。对于Lumoscribe AI项目，我们将集成以下核心组件：

#### 4.1.1 核心组件选择

1. **PaddleOCR-VL (0.9B VLM)** - 轻量级视觉语言模型
   - 支持109种语言的文档解析
   - 识别复杂元素（文本、表格、公式、图表）
   - 资源消耗最小，适合MVP阶段部署

2. **PP-StructureV3** - 复杂文档解析
   - 将PDF和文档图像转换为保留原始结构的Markdown和JSON
   - 在公共基准测试中优于众多商业解决方案
   - 完美维护文档布局和层次结构

3. **PP-ChatOCRv4** - 智能信息提取
   - 原生集成ERNIE 4.5，精确提取关键信息
   - 比上一代准确率提升15%
   - 使文档能够"理解"问题并提供准确答案

### 4.2 OCR集成架构设计

```mermaid
graph TB
    subgraph 用户接口层
        A[CLI工具]
        B[RESTful API]
        C[MCP协议接口]
    end
    
    subgraph OCR服务层
        D[OCR服务管理器]
        E[PaddleOCR-VL]
        F[PP-StructureV3]
        G[PP-ChatOCRv4]
    end
    
    subgraph 核心处理层
        H[文档处理器]
        I[模板解析器]
        J[知识库管理]
        K[内容生成引擎]
    end
    
    subgraph 数据存储层
        L[SQLite数据库]
        M[本地文件系统]
        N[向量数据库]
    end
    
    A --> D
    B --> D
    C --> D
    
    D --> E
    D --> F
    D --> G
    
    E --> H
    F --> H
    G --> H
    
    H --> I
    H --> J
    I --> K
    J --> K
    
    I --> L
    J --> M
    K --> N
```

### 4.3 OCR服务管理器实现

```python
import os
import json
import logging
from typing import Dict, List, Optional, Union
from pathlib import Path
from paddleocr import PaddleOCR, PPStructureV3, PPChatOCRv4Doc, PaddleOCRVL

class OCRServiceManager:
    """OCR服务管理器 - 统一管理PaddleOCR各组件"""
    
    def __init__(self, config: Dict = None):
        """
        初始化OCR服务管理器
        
        Args:
            config: OCR配置参数
        """
        self.config = config or self._get_default_config()
        self.logger = logging.getLogger(__name__)
        
        # 初始化OCR组件
        self._initialize_components()
    
    def _get_default_config(self) -> Dict:
        """获取默认配置"""
        return {
            "paddleocr": {
                "use_doc_orientation_classify": False,
                "use_doc_unwarping": False,
                "use_textline_orientation": False,
                "lang": "ch"  # 中文
            },
            "pp_structurev3": {
                "use_doc_orientation_classify": False,
                "use_doc_unwarping": False,
                "output_format": "json"  # json, markdown
            },
            "pp_chatocrv4": {
                "use_doc_orientation_classify": False,
                "use_doc_unwarping": False,
                "use_common_ocr": True,
                "use_seal_recognition": True,
                "use_table_recognition": True
            },
            "paddleocr_vl": {
                "output_format": "json"  # json, markdown
            }
        }
    
    def _initialize_components(self):
        """初始化OCR组件"""
        try:
            # 基础OCR组件
            self.paddleocr = PaddleOCR(**self.config["paddleocr"])
            
            # 文档结构解析组件
            self.pp_structurev3 = PPStructureV3(**self.config["pp_structurev3"])
            
            # 智能信息提取组件
            self.pp_chatocrv4 = PPChatOCRv4Doc(**self.config["pp_chatocrv4"])
            
            # 视觉语言模型组件
            self.paddleocr_vl = PaddleOCRVL(**self.config["paddleocr_vl"])
            
            self.logger.info("OCR组件初始化成功")
        except Exception as e:
            self.logger.error(f"OCR组件初始化失败: {str(e)}")
            raise
    
    def extract_text_from_image(self, image_path: str) -> List[Dict]:
        """
        从图像中提取文本
        
        Args:
            image_path: 图像文件路径
            
        Returns:
            提取的文本结果列表
        """
        try:
            result = self.paddleocr.predict(input=image_path)
            return self._format_ocr_result(result)
        except Exception as e:
            self.logger.error(f"文本提取失败: {str(e)}")
            return []
    
    def parse_document_structure(self, document_path: str) -> Dict:
        """
        解析文档结构
        
        Args:
            document_path: 文档文件路径
            
        Returns:
            文档结构解析结果
        """
        try:
            result = self.pp_structurev3.predict(input=document_path)
            return self._format_structure_result(result)
        except Exception as e:
            self.logger.error(f"文档结构解析失败: {str(e)}")
            return {}
    
    def extract_key_information(self, document_path: str, key_list: List[str]) -> Dict:
        """
        提取关键信息
        
        Args:
            document_path: 文档文件路径
            key_list: 需要提取的关键信息列表
            
        Returns:
            关键信息提取结果
        """
        try:
            # 视觉预测
            visual_predict_res = self.pp_chatocrv4.visual_predict(
                input=document_path,
                **self.config["pp_chatocrv4"]
            )
            
            # 构建向量信息（需要配置retriever_config）
            visual_info_list = [res["visual_info"] for res in visual_predict_res]
            
            # 这里需要根据实际配置的retriever_config和chat_bot_config进行调整
            # 简化版本，直接返回视觉预测结果
            return self._format_key_info_result(visual_predict_res, key_list)
        except Exception as e:
            self.logger.error(f"关键信息提取失败: {str(e)}")
            return {}
    
    def parse_document_with_vl(self, document_path: str) -> Dict:
        """
        使用视觉语言模型解析文档
        
        Args:
            document_path: 文档文件路径
            
        Returns:
            文档解析结果
        """
        try:
            result = self.paddleocr_vl.predict(input=document_path)
            return self._format_vl_result(result)
        except Exception as e:
            self.logger.error(f"视觉语言模型解析失败: {str(e)}")
            return {}
    
    def _format_ocr_result(self, result: List) -> List[Dict]:
        """格式化OCR结果"""
        formatted_results = []
        for res in result:
            formatted_results.append({
                "text": res.ocr_text,
                "confidence": res.ocr_confidence,
                "bbox": res.ocr_bbox,
                "type": "text"
            })
        return formatted_results
    
    def _format_structure_result(self, result: List) -> Dict:
        """格式化结构解析结果"""
        formatted_result = {
            "layout_elements": [],
            "tables": [],
            "formulas": [],
            "images": [],
            "text_blocks": []
        }
        
        for res in result:
            element_type = res.get("type", "unknown")
            element_data = {
                "bbox": res.get("bbox", []),
                "confidence": res.get("confidence", 0.0),
                "content": res.get("res", {}),
                "type": element_type
            }
            
            if element_type == "table":
                formatted_result["tables"].append(element_data)
            elif element_type == "formula":
                formatted_result["formulas"].append(element_data)
            elif element_type == "image":
                formatted_result["images"].append(element_data)
            elif element_type == "text":
                formatted_result["text_blocks"].append(element_data)
            
            formatted_result["layout_elements"].append(element_data)
        
        return formatted_result
    
    def _format_key_info_result(self, visual_predict_res: List, key_list: List[str]) -> Dict:
        """格式化关键信息提取结果"""
        formatted_result = {
            "extracted_info": {},
            "visual_elements": [],
            "confidence_scores": {}
        }
        
        for res in visual_predict_res:
            layout_result = res.get("layout_parsing_result", [])
            visual_info = res.get("visual_info", {})
            
            # 提取关键信息（简化版本，实际需要使用chat方法）
            for key in key_list:
                # 这里应该使用chat方法进行智能提取
                # 简化版本，直接从布局结果中查找
                for element in layout_result:
                    if key.lower() in str(element.get("res", "")).lower():
                        formatted_result["extracted_info"][key] = element.get("res", "")
                        formatted_result["confidence_scores"][key] = element.get("confidence", 0.0)
            
            formatted_result["visual_elements"].append(visual_info)
        
        return formatted_result
    
    def _format_vl_result(self, result: List) -> Dict:
        """格式化视觉语言模型结果"""
        formatted_result = {
            "document_content": "",
            "structure_elements": [],
            "metadata": {}
        }
        
        for res in result:
            # 提取文档内容
            if hasattr(res, 'res'):
                content = res.res
                if isinstance(content, dict):
                    formatted_result["structure_elements"].append(content)
                else:
                    formatted_result["document_content"] += str(content) + "\n"
            
            # 提取元数据
            if hasattr(res, 'bbox'):
                formatted_result["metadata"]["bbox"] = res.bbox
            if hasattr(res, 'confidence'):
                formatted_result["metadata"]["confidence"] = res.confidence
        
        return formatted_result
    
    def process_document_for_template(self, document_path: str, processing_type: str = "auto") -> Dict:
        """
        为模板处理文档
        
        Args:
            document_path: 文档路径
            processing_type: 处理类型 (auto, text_only, structure, key_info, vl)
            
        Returns:
            处理结果
        """
        if processing_type == "auto":
            # 自动选择最佳处理方式
            file_ext = Path(document_path).suffix.lower()
            if file_ext in ['.jpg', '.jpeg', '.png', '.bmp']:
                processing_type = "text_only"
            elif file_ext == '.pdf':
                processing_type = "structure"
            else:
                processing_type = "text_only"
        
        result = {
            "document_path": document_path,
            "processing_type": processing_type,
            "success": False,
            "data": {},
            "error": None
        }
        
        try:
            if processing_type == "text_only":
                result["data"] = self.extract_text_from_image(document_path)
            elif processing_type == "structure":
                result["data"] = self.parse_document_structure(document_path)
            elif processing_type == "key_info":
                # 默认提取常见关键信息
                key_list = ["标题", "日期", "版本", "作者", "审批人"]
                result["data"] = self.extract_key_information(document_path, key_list)
            elif processing_type == "vl":
                result["data"] = self.parse_document_with_vl(document_path)
            
            result["success"] = True
        except Exception as e:
            result["error"] = str(e)
            self.logger.error(f"文档处理失败: {str(e)}")
        
        return result

class OCRIntegrationService:
    """OCR集成服务 - 与Lumoscribe AI其他模块集成"""
    
    def __init__(self, ocr_manager: OCRServiceManager):
        self.ocr_manager = ocr_manager
        self.logger = logging.getLogger(__name__)
    
    def enhance_template_parsing(self, template_file: str) -> Dict:
        """
        增强模板解析能力
        
        Args:
            template_file: 模板文件路径
            
        Returns:
            增强后的模板解析结果
        """
        # 使用OCR解析模板文件
        ocr_result = self.ocr_manager.process_document_for_template(
            template_file,
            processing_type="structure"
        )
        
        if not ocr_result["success"]:
            return {"success": False, "error": ocr_result["error"]}
        
        # 提取结构信息
        structure_data = ocr_result["data"]
        
        # 构建增强的模板数据
        enhanced_template = {
            "original_file": template_file,
            "ocr_structure": structure_data,
            "extracted_placeholders": self._extract_placeholders_from_structure(structure_data),
            "formatting_rules": self._extract_formatting_rules(structure_data),
            "layout_info": self._extract_layout_info(structure_data)
        }
        
        return {"success": True, "template_data": enhanced_template}
    
    def process_reference_documents(self, document_paths: List[str]) -> List[Dict]:
        """
        处理参考文档，提取知识库内容
        
        Args:
            document_paths: 文档路径列表
            
        Returns:
            处理结果列表
        """
        results = []
        
        for doc_path in document_paths:
            # 使用视觉语言模型处理文档
            ocr_result = self.ocr_manager.process_document_for_template(
                doc_path,
                processing_type="vl"
            )
            
            if ocr_result["success"]:
                # 构建知识库条目
                knowledge_entry = {
                    "source_path": doc_path,
                    "content": ocr_result["data"].get("document_content", ""),
                    "structure": ocr_result["data"].get("structure_elements", []),
                    "metadata": ocr_result["data"].get("metadata", {}),
                    "processed_at": datetime.now().isoformat()
                }
                results.append(knowledge_entry)
            else:
                self.logger.warning(f"文档处理失败: {doc_path}, 错误: {ocr_result['error']}")
        
        return results
    
    def extract_project_info_from_documents(self, document_paths: List[str]) -> Dict:
        """
        从文档中提取项目信息
        
        Args:
            document_paths: 文档路径列表
            
        Returns:
            提取的项目信息
        """
        project_info = {
            "project_name": None,
            "project_code": None,
            "industry_standard": None,
            "domain": None,
            "version": None,
            "client": None,
            "deadline": None,
            "team_members": [],
            "technical_stack": [],
            "special_requirements": None
        }
        
        # 需要提取的关键信息
        key_list = ["项目名称", "项目代号", "标准", "领域", "版本", "客户", "截止日期", "团队成员", "技术栈", "特殊要求"]
        
        for doc_path in document_paths:
            # 使用关键信息提取
            ocr_result = self.ocr_manager.extract_key_information(doc_path, key_list)
            
            if ocr_result:
                extracted_info = ocr_result.get("extracted_info", {})
                
                # 更新项目信息
                for key, value in extracted_info.items():
                    if key in key_list and value:
                        # 映射到项目信息字段
                        mapped_key = self._map_key_to_project_field(key)
                        if mapped_key:
                            if isinstance(project_info[mapped_key], list):
                                project_info[mapped_key].append(value)
                            elif project_info[mapped_key] is None:
                                project_info[mapped_key] = value
        
        return project_info
    
    def _extract_placeholders_from_structure(self, structure_data: Dict) -> List[Dict]:
        """从结构数据中提取占位符"""
        placeholders = []
        
        # 从文本块中识别可能的占位符
        for text_block in structure_data.get("text_blocks", []):
            content = text_block.get("content", {})
            if isinstance(content, dict):
                text = content.get("text", "")
            else:
                text = str(content)
            
            # 识别占位符模式（如 [项目名称]、{版本} 等）
            import re
            placeholder_patterns = [
                r'\[([^\]]+)\]',  # [项目名称]
                r'\{([^}]+)\}',   # {版本}
                r'<([^>]+)>',     # <客户>
                r'（([^）]+）',   # （截止日期）
                r'\(([^)]+)\)'    # (项目代号)
            ]
            
            for pattern in placeholder_patterns:
                matches = re.findall(pattern, text)
                for match in matches:
                    placeholders.append({
                        "name": match,
                        "type": "text",
                        "bbox": text_block.get("bbox", []),
                        "context": text
                    })
        
        return placeholders
    
    def _extract_formatting_rules(self, structure_data: Dict) -> Dict:
        """从结构数据中提取格式规则"""
        formatting_rules = {
            "title_styles": [],
            "heading_styles": [],
            "paragraph_styles": [],
            "table_styles": [],
            "list_styles": []
        }
        
        # 分析布局元素以提取格式规则
        for element in structure_data.get("layout_elements", []):
            element_type = element.get("type", "")
            bbox = element.get("bbox", [])
            confidence = element.get("confidence", 0.0)
            
            if element_type == "title" or element_type == "heading":
                formatting_rules["heading_styles"].append({
                    "level": self._infer_heading_level(element),
                    "bbox": bbox,
                    "confidence": confidence
                })
            elif element_type == "paragraph":
                formatting_rules["paragraph_styles"].append({
                    "bbox": bbox,
                    "confidence": confidence
                })
            elif element_type == "table":
                formatting_rules["table_styles"].append({
                    "bbox": bbox,
                    "confidence": confidence
                })
        
        return formatting_rules
    
    def _extract_layout_info(self, structure_data: Dict) -> Dict:
        """从结构数据中提取布局信息"""
        layout_info = {
            "page_structure": {},
            "element_positions": [],
            "reading_order": []
        }
        
        # 提取元素位置信息
        for element in structure_data.get("layout_elements", []):
            layout_info["element_positions"].append({
                "type": element.get("type", ""),
                "bbox": element.get("bbox", []),
                "confidence": element.get("confidence", 0.0)
            })
        
        # 简化的阅读顺序（基于Y坐标）
        sorted_elements = sorted(
            layout_info["element_positions"],
            key=lambda x: x["bbox"][1] if len(x["bbox"]) >= 2 else 0
        )
        layout_info["reading_order"] = [elem["type"] for elem in sorted_elements]
        
        return layout_info
    
    def _infer_heading_level(self, element: Dict) -> int:
        """推断标题级别"""
        # 简化版本，基于元素大小和位置推断
        bbox = element.get("bbox", [])
        if len(bbox) < 4:
            return 1
        
        width = bbox[2] - bbox[0]
        height = bbox[3] - bbox[1]
        
        # 基于宽度推断标题级别（简化逻辑）
        if width > 500:
            return 1  # 一级标题
        elif width > 400:
            return 2  # 二级标题
        elif width > 300:
            return 3  # 三级标题
        else:
            return 4  # 四级标题
    
    def _map_key_to_project_field(self, key: str) -> Optional[str]:
        """将提取的关键映射到项目信息字段"""
        key_mapping = {
            "项目名称": "project_name",
            "项目代号": "project_code",
            "标准": "industry_standard",
            "领域": "domain",
            "版本": "version",
            "客户": "client",
            "截止日期": "deadline",
            "团队成员": "team_members",
            "技术栈": "technical_stack",
            "特殊要求": "special_requirements"
        }
        return key_mapping.get(key)
```

### 4.4 OCR集成API接口

```http
POST /api/v1/ocr/extract-text
Content-Type: multipart/form-data

file: [图像文件]
processing_type: text_only

响应格式:
{
  "success": true,
  "document_path": "/path/to/document",
  "processing_type": "text_only",
  "data": [
    {
      "text": "提取的文本内容",
      "confidence": 0.95,
      "bbox": [x1, y1, x2, y2],
      "type": "text"
    }
  ],
  "processing_time": 1.23
}

POST /api/v1/ocr/parse-structure
Content-Type: multipart/form-data

file: [文档文件]
processing_type: structure

响应格式:
{
  "success": true,
  "document_path": "/path/to/document",
  "processing_type": "structure",
  "data": {
    "layout_elements": [...],
    "tables": [...],
    "formulas": [...],
    "images": [...],
    "text_blocks": [...]
  },
  "processing_time": 3.45
}

POST /api/v1/ocr/extract-key-info
Content-Type: multipart/form-data

file: [文档文件]
key_list: ["项目名称", "版本", "客户"]

响应格式:
{
  "success": true,
  "document_path": "/path/to/document",
  "processing_type": "key_info",
  "data": {
    "extracted_info": {
      "项目名称": "智能文档生成系统",
      "版本": "1.0",
      "客户": "某军工研究院"
    },
    "visual_elements": [...],
    "confidence_scores": {
      "项目名称": 0.92,
      "版本": 0.88,
      "客户": 0.95
    }
  },
  "processing_time": 2.67
}

POST /api/v1/ocr/enhance-template
Content-Type: multipart/form-data

template_file: [模板文件]

响应格式:
{
  "success": true,
  "template_data": {
    "original_file": "/path/to/template",
    "ocr_structure": {...},
    "extracted_placeholders": [...],
    "formatting_rules": {...},
    "layout_info": {...}
  },
  "processing_time": 4.12
}

POST /api/v1/ocr/process-reference-docs
Content-Type: application/json

{
  "document_paths": [
    "/path/to/doc1",
    "/path/to/doc2"
  ],
  "processing_type": "vl"
}

响应格式:
{
  "success": true,
  "results": [
    {
      "source_path": "/path/to/doc1",
      "content": "文档内容...",
      "structure": [...],
      "metadata": {...},
      "processed_at": "2025-10-29T13:56:20.427Z"
    }
  ],
  "total_processed": 2,
  "processing_time": 8.34
}
```

### 4.5 OCR集成配置

```python
# ocr_config.py
OCR_CONFIG = {
    "paddleocr": {
        "use_doc_orientation_classify": False,
        "use_doc_unwarping": False,
        "use_textline_orientation": False,
        "lang": "ch",
        "show_log": False,
        "use_gpu": False,  # MVP阶段使用CPU
        "gpu_mem": 8000,
        "det_db_thresh": 0.3,
        "det_db_box_thresh": 0.5,
        "rec_batch_num": 6
    },
    "pp_structurev3": {
        "use_doc_orientation_classify": False,
        "use_doc_unwarping": False,
        "output_format": "json",
        "show_log": False,
        "use_gpu": False
    },
    "pp_chatocrv4": {
        "use_doc_orientation_classify": False,
        "use_doc_unwarping": False,
        "use_common_ocr": True,
        "use_seal_recognition": True,
        "use_table_recognition": True,
        "show_log": False,
        "use_gpu": False
    },
    "paddleocr_vl": {
        "output_format": "json",
        "show_log": False,
        "use_gpu": False
    }
}

# 性能优化配置
PERFORMANCE_CONFIG = {
    "max_concurrent_requests": 3,
    "request_timeout": 30,
    "max_file_size_mb": 50,
    "supported_formats": [".jpg", ".jpeg", ".png", ".bmp", ".pdf", ".docx"],
    "cache_enabled": True,
    "cache_ttl": 3600  # 1小时
}
```

### 4.6 OCR集成部署要求

#### 4.6.1 依赖包更新

```bash
# 更新requirements.txt，添加PaddleOCR相关依赖
paddleocr>=3.3.0
paddlepaddle>=3.1.0
# 可选依赖
# paddleocr[all]  # 包含所有功能
# paddleocr[doc-parser]  # 文档解析功能
# paddleocr[ie]  # 信息提取功能
# paddleocr[trans]  # 文档翻译功能
```

#### 4.6.2 系统资源要求

- **CPU**: 4核心以上，推荐8核心
- **内存**: 8GB以上，推荐16GB
- **存储**: 至少5GB可用空间用于模型文件
- **Python**: 3.8-3.12

#### 4.6.3 模型文件管理

```python
# model_manager.py
class OCRModelManager:
    """OCR模型管理器"""
    
    def __init__(self, model_dir: str = "./models/ocr"):
        self.model_dir = Path(model_dir)
        self.model_dir.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger(__name__)
    
    def ensure_models_downloaded(self):
        """确保模型文件已下载"""
        required_models = [
            "PP-OCRv5",
            "PP-StructureV3",
            "PP-ChatOCRv4",
            "PaddleOCR-VL"
        ]
        
        for model in required_models:
            if not self._is_model_available(model):
                self.logger.info(f"下载模型: {model}")
                self._download_model(model)
    
    def _is_model_available(self, model_name: str) -> bool:
        """检查模型是否可用"""
        # 简化版本，检查模型目录是否存在
        model_path = self.model_dir / model_name
        return model_path.exists() and any(model_path.iterdir())
    
    def _download_model(self, model_name: str):
        """下载模型"""
        # PaddleOCR会自动下载模型，这里只是记录
        self.logger.info(f"模型 {model_name} 将在首次使用时自动下载")
```

---

## 5. 模板解析服务详细设计

### 5.1 增强的模板解析流程

```mermaid
graph LR
    A[文件上传] --> B[格式识别]
    B --> C{是否需要OCR?}
    C -->|是| D[OCR文档解析]
    C -->|否| E[传统文档转换]
    D --> F[结构分析]
    E --> F
    F --> G[格式提取]
    G --> H[占位符识别]
    H --> I[JSON生成]
    I --> J[数据存储]
    
    subgraph OCR服务
        D --> D1[PaddleOCR-VL]
        D --> D2[PP-StructureV3]
        D --> D3[PP-ChatOCRv4]
    end
```

### 5.2 OCR增强的模板解析实现

```python
class EnhancedTemplateParserService:
    """OCR增强的模板解析服务"""
    
    def __init__(self, ocr_manager: OCRServiceManager = None):
        self.ocr_manager = ocr_manager or OCRServiceManager()
        self.document_converter = DocumentConverter()
        self.structure_analyzer = StructureAnalyzer()
        self.format_extractor = FormatExtractor()
        self.placeholder_detector = PlaceholderDetector()
        self.logger = logging.getLogger(__name__)
    
    def parse_template(self, file_path: str, industry_standard: str = "GJB438C",
                      use_ocr: bool = None) -> dict:
        """
        解析模板文件，支持OCR增强
        
        Args:
            file_path: 模板文件路径
            industry_standard: 行业标准
            use_ocr: 是否使用OCR，None表示自动判断
            
        Returns:
            解析后的模板数据
        """
        # 1. 自动判断是否需要OCR
        if use_ocr is None:
            use_ocr = self._should_use_ocr(file_path)
        
        # 2. 文档处理
        if use_ocr:
            # 使用OCR处理
            ocr_result = self.ocr_manager.process_document_for_template(
                file_path,
                processing_type="structure"
            )
            
            if not ocr_result["success"]:
                self.logger.error(f"OCR处理失败: {ocr_result['error']}")
                # 回退到传统处理方式
                return self._parse_with_traditional_method(file_path, industry_standard)
            
            # 从OCR结果中提取结构信息
            structure_info = self._extract_structure_from_ocr(ocr_result["data"])
            format_rules = self._extract_formatting_from_ocr(ocr_result["data"])
            placeholders = self._extract_placeholders_from_ocr(ocr_result["data"])
            
            processing_method = "ocr"
        else:
            # 使用传统处理方式
            return self._parse_with_traditional_method(file_path, industry_standard)
        
        # 3. 构建模板数据
        template_data = self._build_template_data(
            file_path, industry_standard, structure_info, format_rules, placeholders, processing_method
        )
        
        return template_data
    
    def _should_use_ocr(self, file_path: str) -> bool:
        """判断是否应该使用OCR处理"""
        file_ext = Path(file_path).suffix.lower()
        
        # 图像文件必须使用OCR
        if file_ext in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']:
            return True
        
        # PDF文件根据大小和复杂度决定
        if file_ext == '.pdf':
            file_size = os.path.getsize(file_path)
            # 大于10MB的PDF可能包含扫描图像
            if file_size > 10 * 1024 * 1024:
                return True
        
        # 其他格式使用传统方法
        return False
    
    def _parse_with_traditional_method(self, file_path: str, industry_standard: str) -> dict:
        """使用传统方法解析模板"""
        # 1. 文件格式识别和转换
        converted_file = self.document_converter.convert_to_pdf(file_path)
        
        # 2. 结构分析
        structure_info = self.structure_analyzer.analyze_structure(converted_file)
        
        # 3. 格式规则提取
        format_rules = self.format_extractor.extract_formatting(converted_file)
        
        # 4. 占位符识别
        placeholders = self.placeholder_detector.detect_placeholders(structure_info)
        
        # 5. 构建模板数据
        return self._build_template_data(
            file_path, industry_standard, structure_info, format_rules, placeholders, "traditional"
        )
    
    def _extract_structure_from_ocr(self, ocr_data: dict) -> dict:
        """从OCR数据中提取结构信息"""
        structure_info = {
            "headings": [],
            "sections": [],
            "tables": [],
            "images": [],
            "layout_elements": []
        }
        
        # 从布局元素中提取标题和章节
        for element in ocr_data.get("layout_elements", []):
            element_type = element.get("type", "")
            content = element.get("content", {})
            
            if element_type in ["title", "heading"]:
                heading_info = {
                    "title": content.get("text", ""),
                    "level": self._infer_heading_level(element),
                    "bbox": element.get("bbox", []),
                    "confidence": element.get("confidence", 0.0)
                }
                structure_info["headings"].append(heading_info)
                structure_info["sections"].append({
                    "title": content.get("text", ""),
                    "level": self._infer_heading_level(element),
                    "content": ""
                })
            elif element_type == "table":
                structure_info["tables"].append({
                    "bbox": element.get("bbox", []),
                    "content": content,
                    "confidence": element.get("confidence", 0.0)
                })
            elif element_type == "image":
                structure_info["images"].append({
                    "bbox": element.get("bbox", []),
                    "content": content,
                    "confidence": element.get("confidence", 0.0)
                })
            
            structure_info["layout_elements"].append(element)
        
        return structure_info
    
    def _extract_formatting_from_ocr(self, ocr_data: dict) -> dict:
        """从OCR数据中提取格式规则"""
        formatting_rules = {
            "title_styles": [],
            "heading_styles": [],
            "paragraph_styles": [],
            "table_styles": [],
            "list_styles": []
        }
        
        # 分析布局元素以提取格式规则
        for element in ocr_data.get("layout_elements", []):
            element_type = element.get("type", "")
            bbox = element.get("bbox", [])
            confidence = element.get("confidence", 0.0)
            
            if element_type == "title" or element_type == "heading":
                formatting_rules["heading_styles"].append({
                    "level": self._infer_heading_level(element),
                    "bbox": bbox,
                    "confidence": confidence
                })
            elif element_type == "paragraph":
                formatting_rules["paragraph_styles"].append({
                    "bbox": bbox,
                    "confidence": confidence
                })
            elif element_type == "table":
                formatting_rules["table_styles"].append({
                    "bbox": bbox,
                    "confidence": confidence
                })
        
        return formatting_rules
    
    def _extract_placeholders_from_ocr(self, ocr_data: dict) -> list:
        """从OCR数据中提取占位符"""
        placeholders = []
        
        # 从文本块中识别可能的占位符
        for text_block in ocr_data.get("text_blocks", []):
            content = text_block.get("content", {})
            if isinstance(content, dict):
                text = content.get("text", "")
            else:
                text = str(content)
            
            # 识别占位符模式
            import re
            placeholder_patterns = [
                r'\[([^\]]+)\]',  # [项目名称]
                r'\{([^}]+)\}',   # {版本}
                r'<([^>]+)>',     # <客户>
                r'（([^）]+）',   # （截止日期）
                r'\(([^)]+)\)'    # (项目代号)
            ]
            
            for pattern in placeholder_patterns:
                matches = re.findall(pattern, text)
                for match in matches:
                    placeholders.append({
                        "name": match,
                        "type": "text",
                        "bbox": text_block.get("bbox", []),
                        "context": text,
                        "confidence": text_block.get("confidence", 0.0)
                    })
        
        return placeholders
    
    def _infer_heading_level(self, element: dict) -> int:
        """推断标题级别"""
        bbox = element.get("bbox", [])
        if len(bbox) < 4:
            return 1
        
        width = bbox[2] - bbox[0]
        height = bbox[3] - bbox[1]
        
        # 基于宽度和位置推断标题级别
        if width > 500:
            return 1  # 一级标题
        elif width > 400:
            return 2  # 二级标题
        elif width > 300:
            return 3  # 三级标题
        else:
            return 4  # 四级标题
    
    def _build_template_data(self, original_file: str, standard: str, structure: dict,
                           format_rules: dict, placeholders: list, processing_method: str) -> dict:
        """构建模板数据"""
        return {
            "template_id": str(uuid.uuid4()),
            "metadata": {
                "name": os.path.basename(original_file),
                "industry_standard": standard,
                "category": self._infer_category(structure),
                "original_format": self._get_file_format(original_file),
                "file_size": os.path.getsize(original_file),
                "upload_date": datetime.now().isoformat(),
                "version": "1.0",
                "processing_method": processing_method
            },
            "structure": structure,
            "formatting": format_rules,
            "placeholders": placeholders,
            "processing_info": {
                "processed_at": datetime.now().isoformat(),
                "processing_version": "1.0",
                "ocr_enhanced": processing_method == "ocr"
            }
        }
    
    def _infer_category(self, structure: dict) -> str:
        """推断模板类别"""
        # 基于标题和内容推断模板类别
        headings = [h.get("title", "") for h in structure.get("headings", [])]
        headings_text = " ".join(headings).lower()
        
        if any(keyword in headings_text for keyword in ["需求", "requirement", "规格"]):
            return "requirements"
        elif any(keyword in headings_text for keyword in ["设计", "design", "架构"]):
            return "design"
        elif any(keyword in headings_text for keyword in ["测试", "test", "验证"]):
            return "test"
        elif any(keyword in headings_text for keyword in ["用户", "user", "手册"]):
            return "user_manual"
        else:
            return "general"
    
    def _get_file_format(self, file_path: str) -> str:
        """获取文件格式"""
        return Path(file_path).suffix.lower().lstrip('.')
```

### 5.3 模板解析API接口

```http
POST /api/v1/templates/parse
Content-Type: multipart/form-data

file: [模板文件]
industry_standard: GJB438C
use_ocr: auto  # auto, true, false

响应格式:
{
  "success": true,
  "template_id": "gjb438c-software-requirements-v1.0",
  "analysis": {
    "metadata": {
      "name": "软件需求规格说明书模板.docx",
      "industry_standard": "GJB438C",
      "category": "requirements",
      "original_format": "docx",
      "processing_method": "ocr",
      "ocr_enhanced": true
    },
    "structure": {
      "headings": [
        {
          "title": "1. 范围",
          "level": 1,
          "bbox": [100, 200, 500, 230],
          "confidence": 0.95
        }
      ],
      "sections": [...],
      "tables": [...],
      "images": [...]
    },
    "formatting": {
      "heading_styles": [...],
      "paragraph_styles": [...],
      "table_styles": [...]
    },
    "placeholders": [
      {
        "name": "项目名称",
        "type": "text",
        "bbox": [150, 250, 350, 270],
        "context": "项目名称：[项目名称]",
        "confidence": 0.92
      }
    ]
  },
  "processing_time": 15.2
}
```

### 5.4 OCR增强的模板解析优势

1. **多格式支持**：支持图像、PDF、Word等多种格式的模板文件
2. **结构化解析**：准确识别文档结构、标题层级、表格和图像
3. **智能占位符识别**：自动识别各种格式的占位符
4. **格式规则提取**：自动提取格式规则，保持文档风格一致性
5. **高精度处理**：利用PaddleOCR的高精度识别能力，提高解析准确性
6. **回退机制**：OCR处理失败时自动回退到传统处理方式

---

## 5. 项目信息管理详细设计

### 5.1 项目信息入口和管理

```mermaid
graph TB
    subgraph 项目信息输入层
        A[CLI命令行参数]
        B[API JSON请求体]
        C[MCP协议方法调用]
        D[配置文件导入]
        E[知识库自动提取]
    end
    
    subgraph 项目信息处理层
        F[项目信息验证器]
        G[信息标准化器]
        H[上下文构建器]
    end
    
    subgraph 项目信息存储层
        I[SQLite项目表]
        J[内存缓存]
    end
    
    A --> F
    B --> F
    C --> F
    D --> F
    E --> H
    
    A --> P
    B --> P
    C --> P
    
    F --> G
    G --> H
    H --> I
    H --> J
```

### 5.2 项目信息数据模型

```python
class ProjectInfoManager:
    """项目信息管理器"""
    
    def __init__(self):
        self.required_fields = {
            'project_name': '项目名称',
            'project_code': '项目代号',
            'industry_standard': '行业标准',
            'domain': '应用领域',
            'version': '文档版本'
        }
        
        self.optional_fields = {
            'client': '客户信息',
            'deadline': '截止日期',
            'team_members': '团队成员',
            'technical_stack': '技术栈',
            'references': '参考文档',
            'special_requirements': '特殊要求'
        }
    
    def validate_project_info(self, project_data: dict) -> dict:
        """验证项目信息"""
        # 1. 必填字段检查
        missing_fields = []
        for field, description in self.required_fields.items():
            if field not in project_data or not project_data[field]:
                missing_fields.append(description)
        
        if missing_fields:
            raise ValueError(f"缺少必填字段: {', '.join(missing_fields)}")
        
        # 2. 数据格式验证
        validation_results = {}
        for field, value in project_data.items():
            validation_results[field] = self._validate_field(field, value)
        
        return {
            'is_valid': True,
            'validation_results': validation_results,
            'missing_fields': missing_fields
        }
    
    def _validate_field(self, field: str, value: any) -> dict:
        """验证单个字段"""
        validators = {
            'project_code': self._validate_project_code,
            'industry_standard': self._validate_standard,
            'version': self._validate_version,
            'deadline': self._validate_date
        }
        
        validator = validators.get(field, self._validate_generic)
        return validator(value)
    
    def extract_project_info_from_knowledge(self, knowledge_results: list) -> dict:
        """从知识库中提取项目信息"""
        # 基于检索到的知识文档自动提取项目相关信息
        extracted_info = {}
        
        for doc in knowledge_results:
            # 提取项目名称、标准、领域等信息
            if 'project' in doc['content'].lower():
                extracted_info['project_name'] = self._extract_project_name(doc['content'])
            if 'standard' in doc['content'].lower() or '标准' in doc['content']:
                extracted_info['industry_standard'] = self._extract_standard(doc['content'])
        
        return extracted_info

class ProjectInfoAPI:
    """项目信息API接口"""
    
    def __init__(self):
        self.manager = ProjectInfoManager()
    
    def create_project(self, project_data: dict) -> dict:
        """创建项目信息"""
        # 1. 验证项目信息
        validation = self.manager.validate_project_info(project_data)
        
        if not validation['is_valid']:
            return {
                'success': False,
                'error': '项目信息验证失败',
                'missing_fields': validation['missing_fields']
            }
        
        # 2. 标准化项目信息
        standardized_data = self.manager.standardize_project_info(project_data)
        
        # 3. 保存到数据库
        project_id = self._save_project_to_db(standardized_data)
        
        return {
            'success': True,
            'project_id': project_id,
            'project_info': standardized_data,
            'validation': validation
        }
    
    def get_project_context(self, project_id: str) -> dict:
        """获取项目上下文信息"""
        # 从数据库和缓存中获取项目信息
        # 构建用于文档生成的上下文
        pass

### 5.3 项目信息API接口

```http
POST /api/v1/projects
Content-Type: application/json

{
  "project_name": "智能文档生成系统",
  "project_code": "IDGS-2025-001",
  "industry_standard": "GJB438C",
  "domain": "军用软件",
  "version": "1.0",
  "client": "某军工研究院",
  "deadline": "2025-12-31",
  "team_members": ["张三", "李四", "王五"],
  "technical_stack": ["Python", "React", "PostgreSQL"],
  "special_requirements": "需要符合军用软件文档标准"
}

响应格式:
{
  "success": true,
  "project_id": "proj-123456",
  "validation": {
    "is_valid": true,
    "missing_fields": []
  }
}

GET /api/v1/projects/{project_id}
响应格式:
{
  "project_id": "proj-123456",
  "project_name": "智能文档生成系统",
  "project_code": "IDGS-2025-001",
  "industry_standard": "GJB438C",
  "domain": "军用软件",
  "version": "1.0",
  "created_at": "2025-10-29T12:00:00Z",
  "updated_at": "2025-10-29T12:00:00Z"
}
```

## 6. 智能文档生成引擎详细设计

### 6.1 LangChain 1.0增强的生成引擎架构

```mermaid
graph TB
    A[模板数据] --> B[LangChain中间件管理器]
    C[知识库检索] --> B
    D[项目信息] --> B
    E[OCR参考文档] --> B
    B --> F[上下文构建]
    F --> G[LangChain结构化输出]
    G --> H[大模型调用]
    H --> I[LangChain工具调用]
    I --> J[内容结构化]
    J --> K[格式应用]
    K --> L[LangChain人机交互]
    L --> M[质量检查]
    M --> N[最终输出]
    
    C --> O[独立知识查询]
    O --> P[知识应用]
    
    subgraph LangChain 1.0集成层
        Q[中间件系统]
        R[结构化输出处理器]
        S[人机交互管理器]
        T[工具调用管理器]
        U[状态管理器]
    end
    
    B --> Q
    G --> R
    L --> S
    I --> T
    F --> U
    
    subgraph OCR服务层
        V[OCR服务管理器]
        W[PaddleOCR-VL]
        X[PP-StructureV3]
        Y[PP-ChatOCRv4]
    end
    
    E --> V
    V --> W
    V --> X
    V --> Y
    
    subgraph 独立知识访问
        Z[用户接口层直接访问]
        AA[无需项目信息]
        AB[独立知识查询]
    end
    
    Z --> AA
    AA --> AB
    AB --> O
```

### 6.2 LangChain 1.0增强的核心算法实现

```python
from langchain_v1.agents import AgentExecutor
from langchain_v1.chains import LLMChain
from langchain_v1.memory import ConversationBufferMemory
from langchain_v1.models import ChatOpenAI

class LangChainEnhancedContentGenerator:
    """LangChain 1.0增强的内容生成器"""
    
    def __init__(self, ocr_manager: OCRServiceManager = None):
        self.ocr_manager = ocr_manager or OCRServiceManager()
        
        # LangChain 1.0组件
        self.middleware_manager = LumoscribeMiddlewareManager()
        self.structured_output_handler = LumoscribeStructuredOutputHandler()
        self.hil_manager = LumoscribeHumanInTheLoopManager()
        self.tool_manager = LumoscribeToolManager()
        self.state_manager = LumoscribeStateManager()
        
        # 传统组件
        self.prompt_engineer = PromptEngineer()
        self.context_builder = ContextBuilder()
        self.model_router = ModelRouter()
        self.rag_retriever = RAGRetriever()
        self.quality_checker = QualityChecker()
        
        # LangChain组件
        self.llm = ChatOpenAI(model="gpt-4", temperature=0.7)
        self.memory = ConversationBufferMemory()
        self.agent_executor = AgentExecutor.from_agent_and_tools(
            agent=self._create_agent(),
            tools=self.tool_manager.registered_tools.values(),
            memory=self.memory,
            verbose=True
        )
        
        self.logger = logging.getLogger(__name__)
    
    def generate_document_advanced(self, template_data: dict, project_info: dict,
                                generation_params: dict = None) -> dict:
        """LangChain 1.0增强的高级文档生成"""
        if generation_params is None:
            generation_params = {}
        
        # 1. 创建生成状态
        task_id = generation_params.get('task_id', str(uuid.uuid4()))
        state_id = self.state_manager.create_state(
            task_id=task_id,
            template_id=template_data.get('template_id', ''),
            project_info=project_info
        )
        
        try:
            # 2. 处理OCR参考文档（使用LangChain工具）
            ocr_context = self._process_ocr_references_with_tools(
                generation_params.get('reference_documents', [])
            )
            
            # 3. 构建LangChain增强上下文（应用中间件）
            context = self._build_langchain_enhanced_context(
                template_data, project_info, ocr_context, state_id
            )
            
            # 4. 使用LangChain Agent生成内容
            generation_result = self._generate_with_langchain_agent(
                template_data, context, generation_params, state_id
            )
            
            # 5. 使用LangChain结构化输出处理
            structured_result = self._process_with_structured_output(
                generation_result, template_data, project_info
            )
            
            # 6. 人机交互检查（如果需要）
            final_result = self._check_human_approval(
                structured_result, template_data, project_info
            )
            
            # 7. 更新最终状态
            self.state_manager.update_state(
                state_id,
                processing_status='completed',
                generated_content=final_result
            )
            
            return {
                'content': final_result,
                'metadata': {
                    'generated_at': datetime.now().isoformat(),
                    'task_id': task_id,
                    'state_id': state_id,
                    'langchain_enhanced': True,
                    'middleware_applied': list(self.middleware_manager.registered_middlewares.keys()),
                    'tools_used': self._get_used_tools(context),
                    'structured_output': True,
                    'human_in_the_loop': final_result.get('human_approved', False),
                    'ocr_enhanced': len(ocr_context) > 0,
                    'ocr_documents_processed': len(ocr_context)
                }
            }
        
        except Exception as e:
            # 更新错误状态
            self.state_manager.update_state(
                state_id,
                processing_status='failed',
                error_message=str(e)
            )
            self.logger.error(f"LangChain增强文档生成失败: {str(e)}")
            raise
    
    def _process_ocr_references_with_tools(self, reference_documents: list) -> dict:
        """使用LangChain工具处理OCR参考文档"""
        ocr_context = {
            'documents': [],
            'extracted_info': {},
            'structure_elements': [],
            'key_insights': []
        }
        
        if not reference_documents:
            return ocr_context
        
        # 准备工具调用
        tool_calls = []
        for doc_path in reference_documents:
            tool_calls.append({
                'tool_name': 'ocr_extract_text',
                'parameters': {
                    'file_path': doc_path,
                    'processing_type': 'vl'
                }
            })
        
        # 并行调用OCR工具
        ocr_results = self.tool_manager.call_tools_parallel(tool_calls)
        
        # 处理结果
        for i, result in enumerate(ocr_results):
            if result['success']:
                doc_path = reference_documents[i]
                ocr_data = result['result']
                
                doc_data = {
                    'path': doc_path,
                    'content': ocr_data.get('text', ''),
                    'structure': ocr_data.get('structure', []),
                    'metadata': ocr_data.get('metadata', {}),
                    'processed_at': result['called_at']
                }
                ocr_context['documents'].append(doc_data)
                
                # 提取关键信息
                key_info = self._extract_key_insights(doc_data)
                ocr_context['key_insights'].extend(key_info)
                
                # 收集结构元素
                ocr_context['structure_elements'].extend(doc_data['structure'])
            else:
                self.logger.warning(f"OCR工具调用失败: {reference_documents[i]}, 错误: {result['error']}")
        
        return ocr_context
    
    def _build_langchain_enhanced_context(self, template_data: dict, project_info: dict,
                                        ocr_context: dict, state_id: str) -> dict:
        """构建LangChain增强上下文（应用中间件）"""
        # 基础上下文
        base_context = {
            'template_data': template_data,
            'project_info': project_info,
            'ocr_results': ocr_context,
            'state_id': state_id
        }
        
        # 应用中间件
        enhanced_context = self.middleware_manager.middleware_manager.apply_middlewares(
            context=base_context,
            hook=MiddlewareHook.BEFORE_MODEL
        )
        
        # 添加知识库检索结果
        knowledge_results = self._retrieve_knowledge_with_tools(template_data, project_info)
        enhanced_context['knowledge_results'] = knowledge_results
        
        return enhanced_context
    
    def _retrieve_knowledge_with_tools(self, template_data: dict, project_info: dict) -> dict:
        """使用LangChain工具检索知识库"""
        # 生成搜索查询
        search_queries = self._generate_search_queries(template_data, project_info)
        
        # 并行执行知识搜索
        tool_calls = []
        for query in search_queries:
            tool_calls.append({
                'tool_name': 'knowledge_search',
                'parameters': {
                    'query': query['text'],
                    'top_k': query.get('top_k', 5)
                }
            })
        
        # 执行工具调用
        search_results = self.tool_manager.call_tools_parallel(tool_calls)
        
        # 合并结果
        all_results = []
        for result in search_results:
            if result['success']:
                all_results.extend(result['result'].get('results', []))
        
        return {
            'queries': search_queries,
            'results': all_results,
            'total_found': len(all_results)
        }
    
    def _generate_with_langchain_agent(self, template_data: dict, context: dict,
                                     generation_params: dict, state_id: str) -> dict:
        """使用LangChain Agent生成内容"""
        # 构建Agent输入
        agent_input = {
            'template_data': template_data,
            'context': context,
            'generation_params': generation_params,
            'state_id': state_id
        }
        
        # 执行Agent
        agent_result = self.agent_executor.invoke(agent_input)
        
        # 更新状态
        self.state_manager.update_state(
            state_id,
            processing_status='generating',
            current_section=context.get('current_section', 0)
        )
        
        return agent_result
    
    def _process_with_structured_output(self, generation_result: dict,
                                     template_data: dict, project_info: dict) -> dict:
        """使用LangChain结构化输出处理"""
        # 获取生成内容
        raw_content = generation_result.get('output', '')
        
        # 确定文档标准
        standard = template_data.get('metadata', {}).get('industry_standard', 'general')
        
        # 处理结构化输出
        structured_result = self.structured_output_handler.process_output(
            content=raw_content,
            standard=standard,
            project_info=project_info
        )
        
        if structured_result['success']:
            return structured_result['result']
        else:
            # 使用回退结果
            self.logger.warning(f"结构化输出处理失败，使用回退结果: {structured_result['error']}")
            return structured_result['fallback_result']
    
    def _check_human_approval(self, content: dict, template_data: dict,
                           project_info: dict) -> dict:
        """检查人机交互审批"""
        # 检查是否需要人工审批
        if self._requires_human_approval(content, template_data, project_info):
            # 请求人工决策
            decision_id = self.hil_manager.request_decision(
                decision_type='document_approval',
                context={
                    'document_content': content,
                    'project_info': project_info,
                    'template_data': template_data
                },
                timeout=3600
            )
            
            # 等待决策（简化版本，实际应用中应该异步处理）
            # 这里假设决策已经做出
            content['human_approved'] = True
            content['decision_id'] = decision_id
        else:
            content['human_approved'] = False
        
        return content
    
    def _requires_human_approval(self, content: dict, template_data: dict,
                               project_info: dict) -> bool:
        """判断是否需要人工审批"""
        # 军用标准文档需要审批
        standard = template_data.get('metadata', {}).get('industry_standard', '')
        if 'gjb' in standard.lower():
            return True
        
        # 质量分数过低需要审批
        quality_score = content.get('quality_score', 1.0)
        if quality_score < 0.8:
            return True
        
        return False
    
    def _create_agent(self):
        """创建LangChain Agent"""
        from langchain_v1.agents import initialize_agent, AgentType
        
        return initialize_agent(
            tools=list(self.tool_manager.registered_tools.values()),
            llm=self.llm,
            agent=AgentType.STRUCTURED_CHAT_ZERO_SHOT_REACT_DESCRIPTION,
            memory=self.memory,
            verbose=True
        )
    
    def _get_used_tools(self, context: dict) -> list:
        """获取使用的工具列表"""
        return context.get('used_tools', [])
    
    def _extract_key_insights(self, doc_data: dict) -> list:
        """从文档数据中提取关键见解"""
        insights = []
        content = doc_data.get('content', '')
        
        # 简化的关键见解提取（实际应用中可以使用更复杂的NLP技术）
        if '最佳实践' in content or 'best practice' in content.lower():
            insights.append({
                'type': 'best_practice',
                'content': self._extract_best_practices(content),
                'source': doc_data['path']
            })
        
        if '注意事项' in content or 'note' in content.lower():
            insights.append({
                'type': 'important_note',
                'content': self._extract_important_notes(content),
                'source': doc_data['path']
            })
        
        if '示例' in content or 'example' in content.lower():
            insights.append({
                'type': 'example',
                'content': self._extract_examples(content),
                'source': doc_data['path']
            })
        
        return insights
    
    def _extract_best_practices(self, content: str) -> str:
        """提取最佳实践内容"""
        # 简化版本，实际应用中可以使用更精确的文本提取
        lines = content.split('\n')
        best_practices = []
        capture = False
        
        for line in lines:
            if '最佳实践' in line or 'best practice' in line.lower():
                capture = True
                continue
            elif capture and line.strip() and not line.startswith(' '):
                break
            elif capture and line.strip():
                best_practices.append(line.strip())
        
        return '\n'.join(best_practices)
    
    def _extract_important_notes(self, content: str) -> str:
        """提取重要注意事项"""
        # 简化版本，实际应用中可以使用更精确的文本提取
        lines = content.split('\n')
        notes = []
        capture = False
        
        for line in lines:
            if '注意事项' in line or 'important note' in line.lower():
                capture = True
                continue
            elif capture and line.strip() and not line.startswith(' '):
                break
            elif capture and line.strip():
                notes.append(line.strip())
        
        return '\n'.join(notes)
    
    def _extract_examples(self, content: str) -> str:
        """提取示例内容"""
        # 简化版本，实际应用中可以使用更精确的文本提取
        lines = content.split('\n')
        examples = []
        capture = False
        
        for line in lines:
            if '示例' in line or 'example' in line.lower():
                capture = True
                continue
            elif capture and line.strip() and not line.startswith(' '):
                break
            elif capture and line.strip():
                examples.append(line.strip())
        
        return '\n'.join(examples)
    
    def _structure_content(self, raw_content: str, template_data: dict) -> dict:
        """结构化内容"""
        # 将生成的原始内容按照模板结构进行组织
        structured_content = {
            'title': '',
            'sections': [],
            'tables': [],
            'images': [],
            'metadata': {}
        }
        
        # 根据模板结构组织内容
        structure = template_data.get('structure', {})
        headings = structure.get('headings', [])
        
        # 简化的内容结构化（实际应用中需要更复杂的逻辑）
        current_section = None
        lines = raw_content.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # 检查是否是标题
            is_heading = False
            for heading in headings:
                if heading['title'] in line:
                    current_section = {
                        'title': heading['title'],
                        'level': heading['level'],
                        'content': []
                    }
                    structured_content['sections'].append(current_section)
                    is_heading = True
                    break
            
            if not is_heading and current_section:
                current_section['content'].append(line)
            elif not is_heading and not current_section:
                # 如果没有找到匹配的章节，创建默认章节
                if not structured_content['sections']:
                    current_section = {
                        'title': '引言',
                        'level': 1,
                        'content': []
                    }
                    structured_content['sections'].append(current_section)
                current_section['content'].append(line)
        
        return structured_content

class EnhancedPromptEngineer:
    """增强的提示词工程师"""
    
    def __init__(self):
        self.base_templates = self._load_base_templates()
        self.ocr_templates = self._load_ocr_templates()
    
    def build_enhanced_prompt(self, template_data: dict, context: dict,
                            generation_params: dict, ocr_context: dict) -> str:
        """构建增强的提示词"""
        # 1. 基础提示词
        base_prompt = self._build_base_prompt(template_data, context, generation_params)
        
        # 2. OCR增强内容
        ocr_enhancement = self._build_ocr_enhancement(ocr_context)
        
        # 3. 组合最终提示词
        final_prompt = f"""
{base_prompt}

## 参考文档增强信息
{ocr_enhancement}

请基于以上模板结构、项目上下文和参考文档信息，生成符合{template_data['metadata']['industry_standard']}标准的文档内容。
"""
        
        return final_prompt
    
    def _build_ocr_enhancement(self, ocr_context: dict) -> str:
        """构建OCR增强内容"""
        if not ocr_context.get('documents'):
            return "无参考文档"
        
        enhancement_parts = []
        
        # 添加关键见解
        if ocr_context.get('key_insights'):
            enhancement_parts.append("### 关键见解")
            for insight in ocr_context['key_insights']:
                enhancement_parts.append(f"**{insight['type']}**: {insight['content']}")
                enhancement_parts.append(f"来源: {insight['source']}")
                enhancement_parts.append("")
        
        # 添加结构化信息
        if ocr_context.get('structure_elements'):
            enhancement_parts.append("### 文档结构参考")
            for element in ocr_context['structure_elements'][:5]:  # 限制数量
                if isinstance(element, dict) and element.get('type'):
                    enhancement_parts.append(f"- {element['type']}: {str(element.get('content', ''))[:100]}...")
        
        return "\n".join(enhancement_parts)
    
    def _build_base_prompt(self, template_data: dict, context: dict, generation_params: dict) -> str:
        """构建基础提示词"""
        # 基础提示词构建逻辑
        return f"""
请根据以下模板结构和项目信息生成文档：

## 模板信息
- 标准: {template_data['metadata']['industry_standard']}
- 类别: {template_data['metadata']['category']}

## 项目信息
{self._format_project_info(context.get('project_info', {}))}

## 模板结构
{self._format_template_structure(template_data.get('structure', {}))}
"""
    
    def _format_project_info(self, project_info: dict) -> str:
        """格式化项目信息"""
        formatted = []
        for key, value in project_info.items():
            if value:
                formatted.append(f"- {key}: {value}")
        return "\n".join(formatted)
    
    def _format_template_structure(self, structure: dict) -> str:
        """格式化模板结构"""
        formatted = []
        for heading in structure.get('headings', []):
            formatted.append(f"- {heading['title']} (级别: {heading['level']})")
        return "\n".join(formatted)
    
    def _load_base_templates(self) -> dict:
        """加载基础模板"""
        return {
            'gjb438c': "GJB438C标准模板",
            'iso': "ISO标准模板",
            'general': "通用模板"
        }
    
    def _load_ocr_templates(self) -> dict:
        """加载OCR模板"""
        return {
            'technical_doc': "技术文档OCR增强模板",
            'requirement_doc': "需求文档OCR增强模板",
            'design_doc': "设计文档OCR增强模板"
        }
```

### 6.3 OCR增强的文档生成优势

1. **多源信息融合**：结合知识库、项目信息和OCR处理的参考文档
2. **智能内容提取**：从参考文档中自动提取最佳实践、注意事项和示例
3. **结构化参考**：利用OCR解析的文档结构作为生成参考
4. **上下文增强**：提供更丰富的上下文信息，提高生成质量
5. **自适应处理**：根据参考文档类型自动调整生成策略
6. **质量提升**：通过多源信息融合，显著提高文档质量和准确性

---

## 7. 质量控制详细设计

### 7.1 LangChain 1.0增强的质量检查流程

```mermaid
graph TB
    A[生成文档] --> B[LangChain中间件预处理]
    B --> C[OCR验证检查]
    C --> D[结构检查]
    D --> E[格式检查]
    E --> F[内容检查]
    F --> G[LangChain结构化输出验证]
    G --> H[质量评分]
    H --> I[LangChain人机交互审批]
    I --> J[问题修复]
    J --> K[最终验证]
    K --> L[质量报告]
    
    subgraph LangChain 1.0增强层
        M[中间件系统]
        N[结构化输出处理器]
        O[人机交互管理器]
        P[工具调用管理器]
        Q[状态管理器]
    end
    
    subgraph OCR增强检查
        R[OCR一致性验证]
        S[参考文档对比]
        T[结构完整性验证]
    end
    
    B --> M
    M --> C
    C --> R
    R --> S
    S --> T
    T --> D
    G --> N
    I --> O
    J --> P
    A --> Q
```

### 7.2 LangChain 1.0增强的质量检查实现

```python
from langchain_v1.middleware import MiddlewareManager, MiddlewareHook
from langchain_v1.structured_output import StructuredOutputHandler
from langchain_v1.human_in_the_loop import HumanInTheLoopManager, DecisionType
from langchain_v1.tools import Tool
from langchain_v1.state_management import StateManager
from typing import Dict, List, Any, Optional
import logging
from datetime import datetime

class LangChainEnhancedQualityControlSystem:
    """LangChain 1.0增强的质量控制系统"""
    
    def __init__(self, ocr_manager: OCRServiceManager = None):
        self.ocr_manager = ocr_manager or OCRServiceManager()
        
        # LangChain 1.0组件
        self.middleware_manager = LumoscribeMiddlewareManager()
        self.structured_output_handler = LumoscribeStructuredOutputHandler()
        self.hil_manager = LumoscribeHumanInTheLoopManager()
        self.tool_manager = LumoscribeToolManager()
        self.state_manager = LumoscribeStateManager()
        
        # 传统组件
        self.structure_checker = StructureChecker()
        self.format_checker = FormatChecker()
        self.content_checker = ContentChecker()
        self.ocr_consistency_checker = OCRConsistencyChecker()
        self.scoring_engine = ScoringEngine()
        
        # 注册质量检查专用中间件
        self._register_quality_middlewares()
        
        self.logger = logging.getLogger(__name__)
    
    def _register_quality_middlewares(self):
        """注册质量检查专用中间件"""
        # 质量检查预处理中间件
        self.middleware_manager.register_middleware(
            "quality_preprocessing",
            MiddlewareHook.BEFORE_MODEL,
            self._quality_preprocessing_middleware,
            priority=5
        )
        
        # 质量评分中间件
        self.middleware_manager.register_middleware(
            "quality_scoring",
            MiddlewareHook.AFTER_MODEL,
            self._quality_scoring_middleware,
            priority=15
        )
        
        # 质量报告生成中间件
        self.middleware_manager.register_middleware(
            "quality_report_generation",
            MiddlewareHook.WRAP_MODEL_CALL,
            self._quality_report_middleware,
            priority=25
        )
    
    def perform_quality_check(self, document: object, template_data: dict,
                           reference_documents: list = None,
                           require_human_approval: bool = False) -> dict:
        """执行LangChain 1.0增强的质量检查"""
        # 1. 创建质量检查状态
        task_id = f"quality_check_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        state_id = self.state_manager.create_state(
            task_id=task_id,
            template_id=template_data.get('template_id', ''),
            project_info=template_data.get('project_info', {})
        )
        
        try:
            # 2. 应用中间件预处理
            context = {
                'document': document,
                'template_data': template_data,
                'reference_documents': reference_documents,
                'state_id': state_id
            }
            
            enhanced_context = self.middleware_manager.middleware_manager.apply_middlewares(
                context=context,
                hook=MiddlewareHook.BEFORE_MODEL
            )
            
            # 3. 执行传统质量检查
            quality_results = self._execute_traditional_quality_checks(
                document, template_data, reference_documents
            )
            
            # 4. 使用LangChain结构化输出处理质量结果
            structured_result = self._process_quality_results_with_structured_output(
                quality_results, template_data
            )
            
            # 5. 计算总体评分
            overall_score = self.scoring_engine.calculate_overall_score(
                quality_results['structure'],
                quality_results['format'],
                quality_results['content'],
                quality_results.get('ocr_consistency', {})
            )
            
            # 6. 人机交互审批（如果需要）
            human_approval_result = None
            if require_human_approval or overall_score < 0.8:
                human_approval_result = self._request_human_approval(
                    document, template_data, quality_results, overall_score
                )
            
            # 7. 生成质量报告
            quality_report = self._generate_quality_report(
                structured_result, overall_score, human_approval_result
            )
            
            # 8. 更新状态
            self.state_manager.update_state(
                state_id,
                processing_status='completed',
                quality_score=overall_score,
                quality_report=quality_report
            )
            
            return {
                'overall_score': overall_score,
                'structure_score': quality_results['structure']['score'],
                'format_score': quality_results['format']['score'],
                'content_score': quality_results['content']['score'],
                'ocr_consistency_score': quality_results.get('ocr_consistency', {}).get('score', 0.0),
                'violations': self._collect_all_violations(quality_results),
                'recommendations': self._generate_recommendations(quality_results),
                'structured_result': structured_result,
                'human_approval': human_approval_result,
                'quality_report': quality_report,
                'langchain_enhanced': True,
                'state_id': state_id,
                'check_timestamp': datetime.now().isoformat()
            }
        
        except Exception as e:
            # 更新错误状态
            self.state_manager.update_state(
                state_id,
                processing_status='failed',
                error_message=str(e)
            )
            self.logger.error(f"LangChain增强质量检查失败: {str(e)}")
            raise
    
    def _execute_traditional_quality_checks(self, document: object, template_data: dict,
                                         reference_documents: list = None) -> dict:
        """执行传统质量检查"""
        results = {}
        
        # 1. OCR一致性检查
        ocr_consistency_result = {}
        if reference_documents:
            ocr_consistency_result = self.ocr_consistency_checker.check_consistency(
                document, reference_documents, self.ocr_manager
            )
        results['ocr_consistency'] = ocr_consistency_result
        
        # 2. 结构完整性检查
        results['structure'] = self.structure_checker.check_structure(document, template_data)
        
        # 3. 格式合规性检查
        results['format'] = self.format_checker.check_formatting(document, template_data)
        
        # 4. 内容质量检查
        results['content'] = self.content_checker.check_content(document, template_data)
        
        return results
    
    def _process_quality_results_with_structured_output(self, quality_results: dict,
                                                    template_data: dict) -> dict:
        """使用LangChain结构化输出处理质量结果"""
        # 确定文档标准
        standard = template_data.get('metadata', {}).get('industry_standard', 'general')
        
        # 构建质量结果内容
        quality_content = self._build_quality_content(quality_results)
        
        # 使用结构化输出处理器
        structured_result = self.structured_output_handler.process_output(
            content=quality_content,
            standard=standard,
            output_type='quality_report'
        )
        
        if structured_result['success']:
            return structured_result['result']
        else:
            # 使用回退结果
            self.logger.warning(f"质量结果结构化输出处理失败: {structured_result['error']}")
            return structured_result['fallback_result']
    
    def _request_human_approval(self, document: object, template_data: dict,
                             quality_results: dict, overall_score: float) -> dict:
        """请求人工审批"""
        # 构建审批上下文
        approval_context = {
            'document_content': self._extract_document_summary(document),
            'template_data': template_data,
            'quality_results': quality_results,
            'overall_score': overall_score,
            'approval_reason': 'low_score' if overall_score < 0.8 else 'required_approval'
        }
        
        # 请求审批决策
        decision_id = self.hil_manager.request_decision(
            decision_type='quality_approval',
            context=approval_context,
            timeout=3600
        )
        
        return {
            'decision_id': decision_id,
            'requested_at': datetime.now().isoformat(),
            'status': 'pending',
            'overall_score': overall_score
        }
    
    def _generate_quality_report(self, structured_result: dict, overall_score: float,
                              human_approval: dict = None) -> dict:
        """生成质量报告"""
        report = {
            'report_id': f"qr_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            'overall_score': overall_score,
            'quality_level': self._determine_quality_level(overall_score),
            'structured_analysis': structured_result,
            'generated_at': datetime.now().isoformat()
        }
        
        # 添加人工审批信息
        if human_approval:
            report['human_approval'] = human_approval
        
        return report
    
    def _quality_preprocessing_middleware(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """质量检查预处理中间件"""
        try:
            # 添加质量检查元数据
            context['quality_check_metadata'] = {
                'check_id': f"qc_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                'check_version': '1.0',
                'langchain_enhanced': True
            }
            
            # 预处理文档内容
            document = context.get('document')
            if document:
                context['processed_document'] = self._preprocess_document(document)
            
            self.logger.debug("质量检查预处理中间件已执行")
            return context
        
        except Exception as e:
            self.logger.error(f"质量检查预处理中间件执行失败: {str(e)}")
            return context
    
    def _quality_scoring_middleware(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """质量评分中间件"""
        try:
            # 获取模型输出
            model_output = context.get('output', '')
            
            if model_output:
                # 执行增强质量评分
                enhanced_score = self._calculate_enhanced_quality_score(
                    model_output, context
                )
                
                # 将评分添加到上下文
                context['enhanced_quality_score'] = enhanced_score
                context['quality_metrics'] = self._calculate_quality_metrics(model_output)
                
                self.logger.debug(f"质量评分中间件已执行，评分: {enhanced_score}")
            
            return context
        
        except Exception as e:
            self.logger.error(f"质量评分中间件执行失败: {str(e)}")
            return context
    
    def _quality_report_middleware(self, context: Dict[str, Any]) -> Any:
        """质量报告生成中间件"""
        def wrapped_model_call(*args, **kwargs):
            try:
                # 执行原始模型调用
                result = context['original_model_call'](*args, **kwargs)
                
                # 生成质量报告
                quality_report = self._generate_interim_quality_report(result, context)
                
                # 将报告添加到结果
                if isinstance(result, dict):
                    result['quality_report'] = quality_report
                else:
                    # 如果结果不是字典，包装结果
                    result = {
                        'original_result': result,
                        'quality_report': quality_report
                    }
                
                return result
            
            except Exception as e:
                self.logger.error(f"质量报告生成中间件执行失败: {str(e)}")
                # 出错时返回原始结果
                return context['original_model_call'](*args, **kwargs)
        
        return wrapped_model_call
    
    def _build_quality_content(self, quality_results: dict) -> str:
        """构建质量结果内容"""
        content_parts = []
        
        # 结构质量
        if 'structure' in quality_results:
            structure = quality_results['structure']
            content_parts.append(f"## 结构质量评分: {structure['score']:.2f}")
            for violation in structure.get('violations', []):
                content_parts.append(f"- {violation.get('description', '')}")
        
        # 格式质量
        if 'format' in quality_results:
            format_result = quality_results['format']
            content_parts.append(f"## 格式质量评分: {format_result['score']:.2f}")
            for violation in format_result.get('violations', []):
                content_parts.append(f"- {violation.get('description', '')}")
        
        # 内容质量
        if 'content' in quality_results:
            content = quality_results['content']
            content_parts.append(f"## 内容质量评分: {content['score']:.2f}")
            for violation in content.get('violations', []):
                content_parts.append(f"- {violation.get('description', '')}")
        
        # OCR一致性
        if 'ocr_consistency' in quality_results:
            ocr_consistency = quality_results['ocr_consistency']
            content_parts.append(f"## OCR一致性评分: {ocr_consistency['score']:.2f}")
            for violation in ocr_consistency.get('violations', []):
                content_parts.append(f"- {violation.get('description', '')}")
        
        return "\n\n".join(content_parts)
    
    def _extract_document_summary(self, document: object) -> str:
        """提取文档摘要"""
        # 简化版本，实际应用中需要更复杂的摘要提取逻辑
        if hasattr(document, 'content'):
            content = document.content
        elif isinstance(document, dict):
            content = document.get('content', str(document))
        else:
            content = str(document)
        
        # 返回前500个字符作为摘要
        return content[:500] + "..." if len(content) > 500 else content
    
    def _determine_quality_level(self, score: float) -> str:
        """确定质量等级"""
        if score >= 0.9:
            return "excellent"
        elif score >= 0.8:
            return "good"
        elif score >= 0.6:
            return "acceptable"
        else:
            return "poor"
    
    def _preprocess_document(self, document: object) -> object:
        """预处理文档"""
        # 文档预处理逻辑
        return document
    
    def _calculate_enhanced_quality_score(self, output: str, context: Dict[str, Any]) -> float:
        """计算增强质量评分"""
        # 增强质量评分逻辑
        base_score = 0.7  # 基础分数
        
        # 长度评分
        if len(output) > 100:
            base_score += 0.1
        
        # 结构评分
        if any(marker in output for marker in ['##', '###', '1.', '2.']):
            base_score += 0.1
        
        # 格式评分
        if '\n' in output and output.strip():
            base_score += 0.1
        
        return min(base_score, 1.0)
    
    def _calculate_quality_metrics(self, output: str) -> Dict[str, Any]:
        """计算质量指标"""
        return {
            'length': len(output),
            'paragraph_count': len(output.split('\n\n')),
            'sentence_count': len(output.split('.')),
            'has_structure': any(marker in output for marker in ['##', '###', '1.', '2.'])
        }
    
    def _generate_interim_quality_report(self, result: Any, context: Dict[str, Any]) -> Dict[str, Any]:
        """生成临时质量报告"""
        return {
            'report_type': 'interim',
            'generated_at': datetime.now().isoformat(),
            'context_info': {
                'check_id': context.get('quality_check_metadata', {}).get('check_id'),
                'langchain_enhanced': True
            }
        }
    
    def _collect_all_violations(self, quality_results: dict) -> list:
        """收集所有违规项"""
        violations = []
        
        for check_type, result in quality_results.items():
            if isinstance(result, dict) and 'violations' in result:
                for violation in result['violations']:
                    violation['check_type'] = check_type
                    violations.append(violation)
        
        return violations
    
    def _generate_recommendations(self, quality_results: dict) -> list:
        """生成修复建议"""
        recommendations = []
        
        for check_type, result in quality_results.items():
            if isinstance(result, dict) and 'violations' in result:
                for violation in result['violations']:
                    if 'suggestion' in violation:
                        recommendations.append({
                            'type': check_type,
                            'severity': violation.get('severity', 'medium'),
                            'description': violation.get('description', ''),
                            'suggestion': violation.get('suggestion', '')
                        })
        
        return recommendations
    
    def _generate_recommendations(self, structure_result: dict, format_result: dict,
                               content_result: dict, ocr_consistency_result: dict) -> list:
        """生成修复建议"""
        recommendations = []
        
        # 结构建议
        for violation in structure_result.get('violations', []):
            recommendations.append({
                'type': 'structure',
                'severity': violation.get('severity', 'medium'),
                'description': violation.get('description', ''),
                'suggestion': violation.get('suggestion', '')
            })
        
        # 格式建议
        for violation in format_result.get('violations', []):
            recommendations.append({
                'type': 'format',
                'severity': violation.get('severity', 'medium'),
                'description': violation.get('description', ''),
                'suggestion': violation.get('suggestion', '')
            })
        
        # 内容建议
        for violation in content_result.get('violations', []):
            recommendations.append({
                'type': 'content',
                'severity': violation.get('severity', 'medium'),
                'description': violation.get('description', ''),
                'suggestion': violation.get('suggestion', '')
            })
        
        # OCR一致性建议
        for violation in ocr_consistency_result.get('violations', []):
            recommendations.append({
                'type': 'ocr_consistency',
                'severity': violation.get('severity', 'medium'),
                'description': violation.get('description', ''),
                'suggestion': violation.get('suggestion', '')
            })
        
        return recommendations

class OCRConsistencyChecker:
    """OCR一致性检查器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def check_consistency(self, document: object, reference_documents: list,
                        ocr_manager: OCRServiceManager) -> dict:
        """检查文档与OCR参考文档的一致性"""
        consistency_result = {
            'score': 0.0,
            'violations': [],
            'consistency_metrics': {}
        }
        
        if not reference_documents:
            return consistency_result
        
        try:
            # 1. 处理参考文档
            reference_data = []
            for ref_doc in reference_documents:
                ocr_result = ocr_manager.process_document_for_template(
                    ref_doc, processing_type="vl"
                )
                if ocr_result["success"]:
                    reference_data.append(ocr_result["data"])
            
            if not reference_data:
                return consistency_result
            
            # 2. 结构一致性检查
            structure_consistency = self._check_structure_consistency(
                document, reference_data
            )
            consistency_result['consistency_metrics']['structure'] = structure_consistency
            
            # 3. 内容一致性检查
            content_consistency = self._check_content_consistency(
                document, reference_data
            )
            consistency_result['consistency_metrics']['content'] = content_consistency
            
            # 4. 格式一致性检查
            format_consistency = self._check_format_consistency(
                document, reference_data
            )
            consistency_result['consistency_metrics']['format'] = format_consistency
            
            # 5. 计算总体一致性分数
            consistency_result['score'] = self._calculate_consistency_score(
                structure_consistency, content_consistency, format_consistency
            )
            
            # 6. 生成违规项
            consistency_result['violations'] = self._generate_consistency_violations(
                structure_consistency, content_consistency, format_consistency
            )
            
        except Exception as e:
            self.logger.error(f"OCR一致性检查失败: {str(e)}")
            consistency_result['violations'].append({
                'type': 'ocr_consistency_error',
                'severity': 'high',
                'description': f"OCR一致性检查过程中发生错误: {str(e)}",
                'suggestion': '请检查参考文档格式和内容'
            })
        
        return consistency_result
    
    def _check_structure_consistency(self, document: object, reference_data: list) -> dict:
        """检查结构一致性"""
        # 简化版本，实际应用中需要更复杂的结构比较逻辑
        structure_score = 0.8  # 示例分数
        violations = []
        
        # 检查标题层级一致性
        # 检查章节完整性
        # 检查表格结构一致性
        
        return {
            'score': structure_score,
            'violations': violations
        }
    
    def _check_content_consistency(self, document: object, reference_data: list) -> dict:
        """检查内容一致性"""
        # 简化版本，实际应用中需要更复杂的内容比较逻辑
        content_score = 0.7  # 示例分数
        violations = []
        
        # 检查关键术语一致性
        # 检查技术描述一致性
        # 检查数据一致性
        
        return {
            'score': content_score,
            'violations': violations
        }
    
    def _check_format_consistency(self, document: object, reference_data: list) -> dict:
        """检查格式一致性"""
        # 简化版本，实际应用中需要更复杂的格式比较逻辑
        format_score = 0.9  # 示例分数
        violations = []
        
        # 检查字体一致性
        # 检查段落格式一致性
        # 检查表格格式一致性
        
        return {
            'score': format_score,
            'violations': violations
        }
    
    def _calculate_consistency_score(self, structure_consistency: dict,
                                 content_consistency: dict, format_consistency: dict) -> float:
        """计算总体一致性分数"""
        structure_weight = 0.3
        content_weight = 0.4
        format_weight = 0.3
        
        overall_score = (
            structure_consistency['score'] * structure_weight +
            content_consistency['score'] * content_weight +
            format_consistency['score'] * format_weight
        )
        
        return round(overall_score, 2)
    
    def _generate_consistency_violations(self, structure_consistency: dict,
                                     content_consistency: dict, format_consistency: dict) -> list:
        """生成一致性违规项"""
        violations = []
        
        # 合并所有违规项
        violations.extend(structure_consistency.get('violations', []))
        violations.extend(content_consistency.get('violations', []))
        violations.extend(format_consistency.get('violations', []))
        
        return violations
```

### 7.3 OCR增强的质量控制优势

1. **多维度质量检查**：结合结构、格式、内容和OCR一致性四个维度进行全面检查
2. **参考文档对比**：利用OCR处理的参考文档进行一致性验证
3. **智能违规检测**：自动识别与参考文档不一致的内容和格式
4. **量化评分系统**：提供客观的质量评分和改进建议
5. **上下文感知**：基于参考文档提供针对性的质量改进建议
6. **持续学习**：通过质量检查结果不断优化OCR处理和文档生成策略

---

## 7. 数据库Schema详细设计

### 7.1 项目信息表设计

```sql
-- 项目信息表
CREATE TABLE projects (
    id TEXT PRIMARY KEY,
    project_name TEXT NOT NULL,
    project_code TEXT UNIQUE NOT NULL,
    industry_standard TEXT NOT NULL,
    domain TEXT NOT NULL,
    version TEXT NOT NULL,
    client TEXT,
    deadline DATETIME,
    technical_stack TEXT, -- JSON数组
    special_requirements TEXT,
    team_members TEXT, -- JSON数组
    status TEXT DEFAULT 'active',
    created_by TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT 1
);

-- 项目知识关联表
CREATE TABLE project_knowledge (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    document_id TEXT NOT NULL,
    relation_type TEXT NOT NULL, -- 'reference', 'template', 'requirement'
    relevance_score REAL DEFAULT 0.0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects(id),
    FOREIGN KEY (document_id) REFERENCES knowledge_documents(id)
);
```

### 7.2 MVP版本数据库Schema

```sql
-- 模板表
CREATE TABLE templates (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    industry_standard TEXT NOT NULL,
    category TEXT,
    file_path TEXT NOT NULL,
    file_size INTEGER,
    upload_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    version INTEGER DEFAULT 1,
    is_active BOOLEAN DEFAULT 1,
    created_by TEXT,
    metadata TEXT,
    structure TEXT,
    formatting TEXT,
    placeholders TEXT
);

-- 生成任务表
CREATE TABLE generation_tasks (
    id TEXT PRIMARY KEY,
    task_name TEXT NOT NULL,
    template_id TEXT NOT NULL,
    generation_mode TEXT NOT NULL,
    status TEXT DEFAULT 'pending',
    progress INTEGER DEFAULT 0,
    created_by TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    started_at DATETIME,
    completed_at DATETIME,
    input_sources TEXT,
    output_format TEXT DEFAULT 'docx',
    result_file_path TEXT,
    quality_score REAL,
    error_message TEXT,
    FOREIGN KEY (template_id) REFERENCES templates(id)
);

-- 知识文档表
CREATE TABLE knowledge_documents (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    content_type TEXT NOT NULL,
    category TEXT NOT NULL,
    source_type TEXT NOT NULL,
    source_info TEXT,
    content TEXT NOT NULL,
    summary TEXT,
    keywords TEXT,
    tags TEXT,
    vector_embedding TEXT,
    metadata TEXT,
    upload_by TEXT,
    upload_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    verified_date DATETIME,
    is_verified BOOLEAN DEFAULT 0,
    verification_status TEXT DEFAULT 'pending',
    related_documents TEXT,
    access_level TEXT DEFAULT 'public',
    file_size INTEGER,
    page_count INTEGER,
    language TEXT DEFAULT 'zh-CN',
    version INTEGER DEFAULT 1,
    is_active BOOLEAN DEFAULT 1
);
```

### 7.3 LangChain 1.0增强数据库Schema

```sql
-- LangChain中间件配置表
CREATE TABLE langchain_middlewares (
    id TEXT PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    hook TEXT NOT NULL, -- 'before_model', 'after_model', 'wrap_model_call', 'wrap_tool_call'
    priority INTEGER DEFAULT 0,
    enabled BOOLEAN DEFAULT 1,
    config TEXT, -- JSON配置
    description TEXT,
    created_by TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- LangChain工具注册表
CREATE TABLE langchain_tools (
    id TEXT PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    description TEXT,
    parameters TEXT, -- JSON参数定义
    enabled BOOLEAN DEFAULT 1,
    registered_by TEXT,
    registered_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_used DATETIME,
    usage_count INTEGER DEFAULT 0
);

-- LangChain状态管理表
CREATE TABLE langchain_states (
    id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    template_id TEXT,
    project_info TEXT, -- JSON
    current_section INTEGER DEFAULT 0,
    total_sections INTEGER DEFAULT 0,
    generated_content TEXT, -- JSON
    quality_scores TEXT, -- JSON
    processing_status TEXT DEFAULT 'initialized',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME
);

-- LangChain状态检查点表
CREATE TABLE langchain_state_checkpoints (
    id TEXT PRIMARY KEY,
    state_id TEXT NOT NULL,
    checkpoint_name TEXT NOT NULL,
    checkpoint_data TEXT, -- JSON
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (state_id) REFERENCES langchain_states(id) ON DELETE CASCADE
);

-- LangChain人机交互决策表
CREATE TABLE langchain_hil_decisions (
    id TEXT PRIMARY KEY,
    decision_type TEXT NOT NULL,
    context TEXT, -- JSON
    options TEXT, -- JSON
    decision TEXT,
    comment TEXT,
    status TEXT DEFAULT 'pending', -- 'pending', 'approved', 'rejected', 'expired'
    requested_by TEXT,
    processed_by TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    processed_at DATETIME,
    timeout_at DATETIME
);

-- LangChain结构化输出配置表
CREATE TABLE langchain_structured_outputs (
    id TEXT PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    standard TEXT NOT NULL,
    output_schema TEXT, -- JSON Schema
    strategy TEXT DEFAULT 'auto', -- 'auto', 'tool', 'provider'
    strict_mode BOOLEAN DEFAULT 1,
    retry_attempts INTEGER DEFAULT 3,
    validation_rules TEXT, -- JSON
    created_by TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- LangChain工具调用历史表
CREATE TABLE langchain_tool_calls (
    id TEXT PRIMARY KEY,
    tool_name TEXT NOT NULL,
    parameters TEXT, -- JSON
    result TEXT, -- JSON
    success BOOLEAN DEFAULT 1,
    error_message TEXT,
    execution_time REAL,
    called_by TEXT,
    called_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    task_id TEXT,
    state_id TEXT
);

-- LangChain中间件执行历史表
CREATE TABLE langchain_middleware_executions (
    id TEXT PRIMARY KEY,
    middleware_name TEXT NOT NULL,
    hook TEXT NOT NULL,
    input_context TEXT, -- JSON
    output_context TEXT, -- JSON
    execution_time REAL,
    success BOOLEAN DEFAULT 1,
    error_message TEXT,
    executed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    task_id TEXT,
    state_id TEXT
);

-- 创建索引
CREATE INDEX idx_langchain_states_task_id ON langchain_states(task_id);
CREATE INDEX idx_langchain_states_status ON langchain_states(processing_status);
CREATE INDEX idx_langchain_states_updated_at ON langchain_states(updated_at);
CREATE INDEX idx_langchain_checkpoints_state_id ON langchain_state_checkpoints(state_id);
CREATE INDEX idx_langchain_decisions_status ON langchain_hil_decisions(status);
CREATE INDEX idx_langchain_decisions_type ON langchain_hil_decisions(decision_type);
CREATE INDEX idx_langchain_tool_calls_tool_name ON langchain_tool_calls(tool_name);
CREATE INDEX idx_langchain_tool_calls_task_id ON langchain_tool_calls(task_id);
CREATE INDEX idx_langchain_middleware_executions_middleware ON langchain_middleware_executions(middleware_name);
CREATE INDEX idx_langchain_middleware_executions_task_id ON langchain_middleware_executions(task_id);
```

### 7.4 完整版本数据库演进

```sql
-- 用户表
CREATE TABLE users (
    id TEXT PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    email TEXT,
    role TEXT DEFAULT 'user',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_login DATETIME,
    is_active BOOLEAN DEFAULT 1,
    api_key TEXT UNIQUE
);

-- 系统配置表
CREATE TABLE system_config (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    description TEXT,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_by TEXT,
    FOREIGN KEY (updated_by) REFERENCES users(id)
);

-- LangChain系统配置表
CREATE TABLE langchain_system_config (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    description TEXT,
    category TEXT, -- 'middleware', 'structured_output', 'hil', 'tool_calling', 'state_management'
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_by TEXT,
    FOREIGN KEY (updated_by) REFERENCES users(id)
);
```

---

## 8. API接口详细规范

### 8.1 项目信息API

```http
POST /api/v1/projects
Content-Type: application/json

{
  "project_name": "智能文档生成系统",
  "project_code": "IDGS-2025-001",
  "industry_standard": "GJB438C",
  "domain": "军用软件",
  "version": "1.0",
  "client": "某军工研究院",
  "deadline": "2025-12-31",
  "team_members": ["张三", "李四", "王五"],
  "technical_stack": ["Python", "React", "PostgreSQL"],
  "special_requirements": "需要符合军用软件文档标准"
}

响应格式:
{
  "success": true,
  "project_id": "proj-123456",
  "validation": {
    "is_valid": true,
    "missing_fields": []
  }
}

GET /api/v1/projects/{project_id}
响应格式:
{
  "project_id": "proj-123456",
  "project_name": "智能文档生成系统",
  "project_code": "IDGS-2025-001",
  "industry_standard": "GJB438C",
  "domain": "军用软件",
  "version": "1.0",
  "created_at": "2025-10-29T12:00:00Z",
  "updated_at": "2025-10-29T12:00:00Z"
}
```

### 8.2 RESTful API设计

#### 8.2.1 LangChain 1.0增强的API接口

```http
POST /api/v1/templates/parse
Content-Type: multipart/form-data

file: [模板文件]
industry_standard: GJB438C
category: requirements
use_langchain: true
middleware_config: {
  "ocr_enhancement": {"enabled": true},
  "quality_control": {"strict_mode": true}
}

响应格式:
{
  "success": true,
  "template_id": "gjb438c-software-requirements-v1.0",
  "analysis": {
    "metadata": {...},
    "structure": {...},
    "formatting": {...},
    "placeholders": [...]
  },
  "langchain_enhanced": true,
  "applied_middlewares": ["ocr_enhancement", "quality_control"],
  "processing_time": 15.2
}

POST /api/v1/documents/generate
Content-Type: application/json

{
  "template_id": "gjb438c-software-requirements-v1.0",
  "project_info": {
    "project_name": "智能文档生成系统",
    "project_code": "IDGS-2025-001",
    "industry_standard": "GJB438C",
    "domain": "军用软件",
    "version": "1.0"
  },
  "generation_params": {
    "use_langchain": true,
    "structured_output": {
      "enabled": true,
      "standard": "gjb438c",
      "strict_mode": true
    },
    "human_in_the_loop": {
      "enabled": true,
      "decision_types": ["document_approval", "quality_dispute"]
    },
    "tool_calling": {
      "parallel_execution": true,
      "max_workers": 4
    },
    "state_management": {
      "enabled": true,
      "auto_checkpoint": true
    }
  },
  "reference_documents": ["/path/to/ref1", "/path/to/ref2"]
}

响应格式:
{
  "success": true,
  "task_id": "doc-gen-task-123456",
  "state_id": "state-123456",
  "status": "processing",
  "langchain_enhanced": true,
  "estimated_time": 300,
  "processing_steps": [
    "中间件预处理",
    "知识库检索",
    "内容生成",
    "结构化输出处理",
    "质量检查",
    "人机交互审批"
  ]
}

GET /api/v1/documents/generate/{task_id}
响应格式:
{
  "success": true,
  "task_id": "doc-gen-task-123456",
  "state_id": "state-123456",
  "status": "completed",
  "progress": 100,
  "current_step": "人机交互审批",
  "document": {
    "structure": {...},
    "metadata": {...}
  },
  "langchain_metadata": {
    "applied_middlewares": ["ocr_enhancement", "quality_control"],
    "structured_output_used": true,
    "human_decisions_requested": 1,
    "tools_used": ["ocr_extract_text", "knowledge_search"],
    "state_checkpoints": 3
  },
  "processing_time": 285,
  "quality_score": 0.92
}

POST /api/v1/langchain/middleware/register
Content-Type: application/json

{
  "name": "custom_middleware",
  "hook": "before_model",
  "priority": 10,
  "config": {
    "enabled": true,
    "parameters": {}
  }
}

响应格式:
{
  "success": true,
  "middleware_id": "middleware-123456",
  "registered_at": "2025-10-29T14:30:00Z"
}

GET /api/v1/langchain/middleware
响应格式:
{
  "success": true,
  "middlewares": [
    {
      "name": "ocr_enhancement",
      "hook": "before_model",
      "priority": 10,
      "enabled": true,
      "description": "OCR增强中间件"
    },
    {
      "name": "quality_control",
      "hook": "after_model",
      "priority": 20,
      "enabled": true,
      "description": "质量控制中间件"
    }
  ]
}

POST /api/v1/langchain/structured-output/process
Content-Type: application/json

{
  "content": "生成的文档内容...",
  "standard": "gjb438c",
  "strict_mode": true,
  "retry_attempts": 3
}

响应格式:
{
  "success": true,
  "result": {
    "document_id": "doc-123456",
    "title": "软件需求规格说明书",
    "sections": [...],
    "metadata": {...}
  },
  "standard": "gjb438c",
  "processed_at": "2025-10-29T14:30:00Z"
}

POST /api/v1/langchain/hil/request-decision
Content-Type: application/json

{
  "decision_type": "document_approval",
  "context": {
    "document_content": "文档内容...",
    "project_info": {
      "project_name": "智能文档生成系统",
      "industry_standard": "GJB438C"
    }
  },
  "timeout": 3600
}

响应格式:
{
  "success": true,
  "decision_id": "decision-123456",
  "description": "请审批以下文档内容是否符合要求...",
  "options": [
    {"value": "approve", "label": "批准"},
    {"value": "reject", "label": "拒绝"},
    {"value": "request_changes", "label": "要求修改"}
  ],
  "created_at": "2025-10-29T14:30:00Z"
}

GET /api/v1/langchain/hil/decisions
响应格式:
{
  "success": true,
  "pending_decisions": [
    {
      "decision_id": "decision-123456",
      "type": "document_approval",
      "description": "请审批以下文档内容是否符合要求...",
      "created_at": "2025-10-29T14:30:00Z",
      "timeout": 3600
    }
  ]
}

POST /api/v1/langchain/hil/submit-decision
Content-Type: application/json

{
  "decision_id": "decision-123456",
  "decision": "approve",
  "comment": "文档内容符合要求，批准通过"
}

响应格式:
{
  "success": true,
  "decision_id": "decision-123456",
  "result": {
    "approved": true,
    "processed_by": "user-123",
    "processed_at": "2025-10-29T14:35:00Z"
  }
}

POST /api/v1/langchain/tools/call
Content-Type: application/json

{
  "tool_name": "ocr_extract_text",
  "parameters": {
    "file_path": "/path/to/document.pdf",
    "processing_type": "auto"
  }
}

响应格式:
{
  "success": true,
  "result": {
    "text": "提取的文本内容...",
    "processing_type": "auto",
    "confidence": 0.95
  },
  "tool_name": "ocr_extract_text",
  "called_at": "2025-10-29T14:30:00Z"
}

POST /api/v1/langchain/tools/call-parallel
Content-Type: application/json

{
  "tool_calls": [
    {
      "tool_name": "ocr_extract_text",
      "parameters": {
        "file_path": "/path/to/doc1.pdf"
      }
    },
    {
      "tool_name": "knowledge_search",
      "parameters": {
        "query": "GJB438C标准要求",
        "top_k": 5
      }
    }
  ]
}

响应格式:
{
  "success": true,
  "results": [
    {
      "success": true,
      "result": {
        "text": "提取的文本内容..."
      },
      "tool_name": "ocr_extract_text"
    },
    {
      "success": true,
      "result": {
        "query": "GJB438C标准要求",
        "results": [...]
      },
      "tool_name": "knowledge_search"
    }
  ]
}

GET /api/v1/langchain/tools
响应格式:
{
  "success": true,
  "tools": [
    {
      "name": "ocr_extract_text",
      "description": "从图像或PDF中提取文本",
      "parameters": {
        "file_path": {"type": "string", "description": "文件路径"},
        "processing_type": {"type": "string", "description": "处理类型", "default": "auto"}
      }
    },
    {
      "name": "knowledge_search",
      "description": "在知识库中搜索相关内容",
      "parameters": {
        "query": {"type": "string", "description": "搜索查询"},
        "top_k": {"type": "integer", "description": "返回结果数量", "default": 5}
      }
    }
  ]
}

POST /api/v1/langchain/state/create
Content-Type: application/json

{
  "task_id": "task-123456",
  "template_id": "gjb438c-software-requirements",
  "project_info": {
    "project_name": "智能文档生成系统",
    "project_code": "IDGS-2025-001",
    "industry_standard": "GJB438C"
  }
}

响应格式:
{
  "success": true,
  "state_id": "state-123456",
  "created_at": "2025-10-29T14:30:00Z"
}

GET /api/v1/langchain/state/{state_id}
响应格式:
{
  "success": true,
  "state": {
    "task_id": "task-123456",
    "template_id": "gjb438c-software-requirements",
    "current_section": 3,
    "total_sections": 10,
    "processing_status": "generating",
    "created_at": "2025-10-29T14:30:00Z",
    "updated_at": "2025-10-29T14:35:00Z"
  }
}

PUT /api/v1/langchain/state/{state_id}
Content-Type: application/json

{
  "current_section": 4,
  "processing_status": "generating",
  "generated_content": {
    "section_3": "第三章内容..."
  }
}

响应格式:
{
  "success": true,
  "updated_at": "2025-10-29T14:36:00Z"
}

POST /api/v1/langchain/state/{state_id}/checkpoint
Content-Type: application/json

{
  "checkpoint_name": "before_quality_check"
}

响应格式:
{
  "success": true,
  "checkpoint_name": "before_quality_check",
  "created_at": "2025-10-29T14:37:00Z"
}

GET /api/v1/langchain/state/{state_id}/checkpoints
响应格式:
{
  "success": true,
  "checkpoints": [
    {
      "checkpoint_name": "before_quality_check",
      "created_at": "2025-10-29T14:37:00Z"
    },
    {
      "checkpoint_name": "after_section_5",
      "created_at": "2025-10-29T14:32:00Z"
    }
  ]
}
```

#### 8.2.2 传统API接口（LangChain 1.0增强版）

```http
POST /api/v1/templates/parse
Content-Type: multipart/form-data

file: [模板文件]
industry_standard: GJB438C
category: requirements

响应格式:
{
  "success": true,
  "template_id": "gjb438c-software-requirements-v1.0",
  "analysis": {
    "metadata": {...},
    "structure": {...},
    "formatting": {...},
    "placeholders": [...]
  },
  "processing_time": 15.2
}

POST /api/v1/knowledge/upload
Content-Type: multipart/form-data

file: [知识文档]
category: technical
title: 软件架构设计指南
tags: ["architecture", "design", "best-practices"]
description: 软件架构设计最佳实践指南
access_level: public

响应格式:
{
  "success": true,
  "document_id": "doc-123456",
  "processing_status": "queued",
  "estimated_processing_time": 30,
  "processing_steps": [
    "文件解析",
    "文本清洗",
    "内容切分",
    "向量化",
    "索引建立"
  ]
}

POST /api/v1/knowledge/search
Content-Type: application/json

{
  "query": "GJB438C 软件需求规格说明编写要求",
  "filters": {
    "categories": ["technical", "business"],
    "date_range": {
      "start": "2024-01-01",
      "end": "2025-12-31"
    },
    "access_level": ["public", "private"],
    "source_type": ["upload", "crawl", "extract"]
  },
  "top_k": 10,
  "include_metadata": true,
  "include_content": false
}

响应格式:
{
  "results": [
    {
      "document_id": "doc-123",
      "title": "GJB438C标准解读",
      "similarity": 0.85,
      "metadata": {
        "category": "technical",
        "source_type": "upload",
        "upload_date": "2025-01-15",
        "access_level": "public"
      },
      "content_preview": "GJB438C是中国国家军用标准..."
    }
  ],
  "total_results": 15,
  "search_time": 0.234
}

### 知识库管理API

知识库支持独立访问，用户可以直接查询知识而无需提供项目信息。这与2.1节中用户接口层直接连接知识库的设计保持一致，确保知识库可以作为独立服务提供给用户。

GET /api/v1/knowledge/documents
查询参数:
category: technical
source_type: upload
access_level: public
limit: 50
offset: 0
sort_by: upload_date
sort_order: desc

响应格式:
{
  "documents": [
    {
      "document_id": "doc-123",
      "title": "GJB438C标准解读",
      "category": "technical",
      "source_type": "upload",
      "upload_date": "2025-01-15T10:30:00Z",
      "access_level": "public",
      "tags": ["gjb438c", "requirements", "military"],
      "summary": "GJB438C标准的详细解读..."
    }
  ],
  "total": 100,
  "limit": 50,
  "offset": 0
}

GET /api/v1/knowledge/documents/{document_id}
响应格式:
{
  "document_id": "doc-123",
  "title": "GJB438C标准解读",
  "content": "完整文档内容...",
  "metadata": {
    "category": "technical",
    "source_type": "upload",
    "upload_date": "2025-01-15T10:30:00Z",
    "access_level": "public",
    "tags": ["gjb438c", "requirements", "military"],
    "summary": "GJB438C标准的详细解读...",
    "keywords": ["军用软件", "文档标准", "需求规格"],
    "file_size": 102400,
    "page_count": 50,
    "language": "zh-CN"
  },
  "relations": {
    "similar_documents": ["doc-456", "doc-789"],
    "related_tags": ["gjb438c", "software-requirements"]
  }
}

PUT /api/v1/knowledge/documents/{document_id}
Content-Type: application/json

{
  "title": "更新后的标题",
  "content": "更新后的文档内容",
  "category": "technical",
  "tags": ["new-tag1", "new-tag2"],
  "access_level": "private",
  "description": "文档更新说明"
}

响应格式:
{
  "success": true,
  "document_id": "doc-123",
  "updated_at": "2025-10-29T12:00:00Z",
  "version": 2
}

DELETE /api/v1/knowledge/documents/{document_id}
响应格式:
{
  "success": true,
  "document_id": "doc-123",
  "deleted_at": "2025-10-29T12:00:00Z"
}

### 知识库统计API

GET /api/v1/knowledge/stats
响应格式:
{
  "total_documents": 1250,
  "by_category": {
    "business": 300,
    "technical": 700,
    "internet": 150,
    "standards": 100
  },
  "by_source_type": {
    "upload": 1000,
    "crawl": 150,
    "extract": 100
  },
  "storage_usage": {
    "total_size_mb": 2560,
    "used_size_mb": 1800,
    "free_size_mb": 760
  },
  "recent_activity": {
    "documents_uploaded_last_7_days": 25,
    "searches_last_24_hours": 150
  }
}
```

### 8.2 MCP协议集成

#### 8.2.1 概述

MCP（Model Context Protocol）协议是Lumoscribe AI平台与外部AI系统（如Claude Desktop、Cursor等）进行深度集成的标准协议。通过MCP协议，AI系统可以直接调用平台的核心功能，实现智能化的文档自动化生成。

#### 8.2.2 技术选型

**FastMCP框架选择**：
- **框架优势**：提供完整的TypeScript类型支持，内置会话管理、认证、流式响应等高级功能
- **开发效率**：简化的工具和资源定义API，减少开发复杂度
- **协议兼容**：完全兼容MCP 1.0规范，支持所有核心功能
- **部署灵活**：支持HTTP Stream、SSE、stdio等多种传输方式

**技术栈配置**：
```json
{
  "框架版本": "FastMCP 1.0.0",
  "运行时": "Node.js 22+",
  "传输协议": ["HTTP Streaming", "SSE", "stdio"],
  "认证方式": ["API Key", "OAuth 2.0"]
}
```

#### 8.2.3 系统架构

**MCP服务架构图**：
```mermaid
graph TB
    subgraph AI客户端
        A[Claude Desktop]
        B[Cursor]
        C[其他MCP客户端]
    end
    
    subgraph MCP网关
        D[FastMCP Server]
        E[认证中间件]
        F[会话管理器]
    end
    
    subgraph 核心服务
        G[模板解析服务]
        H[文档生成服务]
        I[质量检查服务]
        J[知识库服务]
    end
    
    A --> D
    B --> D
    C --> D
    
    D --> E
    E --> F
    F --> G
    F --> H
    F --> I
    F --> J
```

**服务分层设计**：
- **协议层**：FastMCP框架处理MCP协议通信和会话管理
- **适配层**：将MCP调用转换为内部Python服务调用
- **业务层**：复用现有的模板管理、文档生成等核心服务
- **数据层**：访问SQLite、向量数据库等数据存储

#### 8.2.4 工具（Tools）设计

**核心工具列表**：

1. **模板解析工具**
   - `template.parse`: 解析上传的模板文件，提取结构和格式规则
   - `template.extractRules`: 从解析的模板中提取格式规则

2. **文档生成工具**
   - `document.generate`: 基于模板和输入源生成文档
   - `document.validate`: 验证文档格式是否符合行业标准

3. **知识库工具**
   - `knowledge.search`: 在知识库中检索相关信息
   - `knowledge.vectorize`: 将文档内容转换为向量并存储

**工具实现示例**：
```typescript
// 模板文件解析工具
server.addTool({
  name: "template.parse",
  description: "解析上传的模板文件，提取结构和格式规则",
  parameters: z.object({
    filePath: z.string().describe("模板文件路径"),
    fileType: z.enum(["docx", "xlsx", "pptx", "pdf", "md"]).describe("文件类型")
  }),
  annotations: {
    title: "模板解析服务",
    readOnlyHint: true,
    openWorldHint: true
  },
  execute: async (args, { log, reportProgress }) => {
    log.info("开始解析模板文件", { filePath: args.filePath });
    await reportProgress({ progress: 0, total: 100 });
    
    // 调用内部模板解析服务（通过HTTP API）
    const result = await parseTemplateFile(args.filePath, args.fileType);
    
    await reportProgress({ progress: 100, total: 100 });
    return {
      content: [
        {
          type: "text",
          text: JSON.stringify(result, null, 2)
        }
      ]
    };
  }
});
```

#### 8.2.5 资源（Resources）设计

**核心资源列表**：

1. **模板资源**
   - `template://default/software-requirements`: 默认软件需求规格说明书模板
   - `template://custom/{templateId}`: 自定义模板资源模板

2. **配置资源**
   - `config://industry-standards`: 行业标准配置信息

**资源实现示例**：
```typescript
// 模板文件资源
server.addResource({
  uri: "template://default/software-requirements",
  name: "软件需求规格说明书模板",
  mimeType: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  async load() {
    const template = await loadDefaultTemplate("software-requirements");
    return {
      blob: template.buffer.toString('base64')
    };
  }
});
```

#### 8.2.6 提示词（Prompts）设计

**核心提示词**：
- `document.generation`: 生成技术文档的提示词模板
- `code.documentation`: 为代码生成文档的提示词

**提示词实现示例**：
```typescript
server.addPrompt({
  name: "document.generation",
  description: "生成技术文档的提示词模板",
  arguments: [
    {
      name: "documentType",
      description: "文档类型",
      required: true,
      enum: ["需求规格", "设计文档", "测试计划", "用户手册"]
    },
    {
      name: "industryStandard",
      description: "行业标准",
      required: false,
      enum: ["GJB438C", "ISO", "IEEE"]
    }
  ],
  load: async ({ documentType, industryStandard = "GJB438C" }) => {
    return `请根据${industryStandard}标准，生成一份${documentType}。要求结构清晰，内容完整，符合行业规范。`;
  }
});
```

#### 8.2.7 认证与授权

**API Key认证实现**：
```typescript
const server = new FastMCP({
  name: "Lumoscribe AI",
  version: "1.0.0",
  authenticate: (request) => {
    const apiKey = request.headers["x-api-key"];
    
    if (!apiKey || !isValidApiKey(apiKey)) {
      throw new Response(null, {
        status: 401,
        statusText: "Invalid API Key"
      });
    }
    
    return {
      userId: getUserIdFromApiKey(apiKey),
      role: getUserRoleFromApiKey(apiKey)
    };
  }
});
```

**工具访问控制**：
```typescript
// 管理员专用工具
server.addTool({
  name: "admin.dashboard",
  description: "管理员控制面板",
  canAccess: (auth) => auth?.role === "admin",
  execute: async () => {
    return "欢迎访问管理员面板";
  }
});
```

#### 8.2.8 会话与状态管理

**会话状态存储**：
```typescript
// 会话状态管理
const sessionState = new Map<string, any>();

server.addTool({
  name: "session.getState",
  description: "获取会话状态",
  execute: async (args, { sessionId }) => {
    if (!sessionId) {
      return "会话ID不可用";
    }
    
    const state = sessionState.get(sessionId) || {};
    return JSON.stringify(state, null, 2);
  }
});
```

#### 8.2.9 流式响应

**流式文档生成**：
```typescript
server.addTool({
  name: "document.generateStream",
  description: "流式生成文档内容",
  parameters: z.object({
    templateId: z.string(),
    contentPrompt: z.string()
  }),
  annotations: {
    streamingHint: true
  },
  execute: async (args, { streamContent, reportProgress }) => {
    await reportProgress({ progress: 0, total: 100 });
    
    // 流式生成文档
    const generator = generateDocumentStream(args);
    
    for await (const chunk of generator) {
      await streamContent({
        type: "text",
        text: chunk
      });
      await reportProgress({
        progress: chunk.progress || 50,
        total: 100
      });
    }
    
    return "文档生成完成";
  }
});
```

#### 8.2.10 部署配置

**HTTP Stream模式启动**：
```typescript
server.start({
  transportType: "httpStream",
  httpStream: {
    port: 8080,
    endpoint: "/mcp",
    stateless: false // 启用会话状态
  },
  health: {
    enabled: true,
    message: "Lumoscribe AI MCP Server is healthy",
    path: "/health"
  }
});
```

**Docker部署配置**：
```dockerfile
FROM node:22-alpine

WORKDIR /app

COPY package*.json ./
RUN npm ci --production

COPY . .

EXPOSE 8080

CMD ["npx", "fastmcp", "dev", "src/mcp-server.ts"]
```

#### 8.2.11 测试与调试

**开发测试**：
```bash
# 启动开发服务器
npx fastmcp dev src/mcp-server.ts

# 使用MCP CLI测试
npx mcp-cli connect http://localhost:8080/mcp

# 使用MCP Inspector进行Web界面调试
npx fastmcp inspect src/mcp-server.ts
```

**核心测试用例**：
```typescript
const testCases = [
  {
    name: "模板解析测试",
    tool: "template.parse",
    args: {
      filePath: "/templates/sample.docx",
      fileType: "docx"
    }
  },
  {
    name: "文档生成测试",
    tool: "document.generate",
    args: {
      templateId: "software-requirements",
      generationMode: "template_fill",
      inputSources: [
        {
          type: "customer_document",
          content: "客户需求文档内容"
        }
      ],
      outputFormat: "docx"
    }
  }
];
```

#### 8.2.12 性能优化

**连接池管理**：
```typescript
server.start({
  transportType: "httpStream",
  httpStream: {
    port: 8080,
    keepAlive: true,
    maxConnections: 100
  }
});
```

**工具结果缓存**：
```typescript
// 带缓存的模板解析
server.addTool({
  name: "template.parseCached",
  description: "带缓存的模板解析",
  parameters: z.object({
    filePath: z.string(),
    cacheTTL: z.number().default(300000) // 5分钟缓存
  }),
  execute: async (args) => {
    const cacheKey = `template:${args.filePath}`;
    const cached = toolCache.get(cacheKey);
    
    if (cached && Date.now() - cached.timestamp < args.cacheTTL) {
      return cached.result;
    }
    
    const result = await parseTemplateFile(args.filePath);
    toolCache.set(cacheKey, {
      result,
      timestamp: Date.now()
    });
    
    return result;
  }
});
```

#### 8.2.13 安全考虑

**输入验证**：
```typescript
server.addTool({
  name: "document.generate",
  parameters: z.object({
    templateId: z.string().min(1).max(100),
    generationMode: z.enum(["template_fill", "content_first"]),
    inputSources: z.array(z.object({
      type: z.string().min(1),
      content: z.string().optional(),
      url: z.string().url().optional()
    })).max(10),
    outputFormat: z.enum(["docx", "pdf", "md"])
  })
});
```

**错误处理**：
```typescript
import { UserError } from "fastmcp";

server.addTool({
  name: "document.generate",
  execute: async (args) => {
    if (!args.templateId) {
      throw new UserError("模板ID不能为空");
    }
    
    if (!await templateExists(args.templateId)) {
      throw new UserError(`模板 ${args.templateId} 不存在`);
    }
    
    return await generateDocument(args);
  }
});
```

#### 8.2.14 集成优势

通过FastMCP框架实现的MCP集成方案为Lumoscribe AI提供了：

1. **标准化接口**：符合MCP协议规范的标准化服务接口
2. **丰富功能**：支持工具、资源、提示词等多种MCP功能
3. **高性能**：流式响应、会话管理、缓存优化
4. **安全性**：完善的认证授权和错误处理机制
5. **易用性**：简化的开发API和丰富的调试工具
6. **扩展性**：插件化架构和动态工具注册

该方案能够有效支持Lumoscribe AI与各种AI开发工具的深度集成，提升用户体验和开发效率。

#### 8.2.15 核心实现代码

**服务器初始化和认证**：
```typescript
import { FastMCP } from "fastmcp";
import { z } from "zod";

// 服务器配置
const server = new FastMCP({
  name: "Lumoscribe AI",
  version: "1.0.0",
  authenticate: (request) => {
    const apiKey = request.headers["x-api-key"];
    
    if (!apiKey || !isValidApiKey(apiKey)) {
      throw new Response(null, {
        status: 401,
        statusText: "Invalid API Key"
      });
    }
    
    return {
      userId: getUserIdFromApiKey(apiKey),
      role: getUserRoleFromApiKey(apiKey)
    };
  },
  health: {
    enabled: true,
    message: "Lumoscribe AI MCP Server is healthy",
    path: "/health"
  }
});
```

**模板解析工具实现**：
```typescript
// 模板文件解析工具
server.addTool({
  name: "template.parse",
  description: "解析上传的模板文件，提取结构和格式规则",
  parameters: z.object({
    filePath: z.string().describe("模板文件路径"),
    fileType: z.enum(["docx", "xlsx", "pptx", "pdf", "md"]).describe("文件类型")
  }),
  annotations: {
    title: "模板解析服务",
    readOnlyHint: true,
    openWorldHint: true
  },
  execute: async (args, { log, reportProgress }) => {
    log.info("开始解析模板文件", { filePath: args.filePath });
    await reportProgress({ progress: 0, total: 100 });
    
    try {
      // 调用内部模板解析服务（通过HTTP API）
      const templateServiceUrl = process.env.TEMPLATE_SERVICE_URL || "http://localhost:5000";
      const response = await fetch(`${templateServiceUrl}/api/v1/templates/parse`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${process.env.INTERNAL_API_KEY}`
        },
        body: JSON.stringify({
          file_path: args.filePath,
          file_type: args.fileType
        })
      });
      
      if (!response.ok) {
        throw new Error(`模板解析服务错误: ${response.statusText}`);
      }
      
      const result = await response.json();
      await reportProgress({ progress: 100, total: 100 });
      
      return {
        content: [
          {
            type: "text",
            text: JSON.stringify(result.template_info, null, 2)
          }
        ]
      };
    } catch (error) {
      throw new UserError(`模板解析失败: ${error.message}`);
    }
  }
});
```

**文档生成工具实现**：
```typescript
// 文档生成工具
server.addTool({
  name: "document.generate",
  description: "基于模板和输入源生成文档",
  parameters: z.object({
    templateId: z.string().describe("模板ID"),
    generationMode: z.enum(["template_fill", "content_first"]).describe("生成模式"),
    inputSources: z.array(z.object({
      type: z.string().describe("输入源类型"),
      content: z.string().optional().describe("输入内容"),
      url: z.string().url().optional().describe("输入URL")
    })).describe("输入源列表"),
    outputFormat: z.enum(["docx", "pdf", "md"]).describe("输出格式")
  }),
  annotations: {
    title: "文档生成服务",
    readOnlyHint: false,
    openWorldHint: true,
    streamingHint: true
  },
  execute: async (args, { streamContent, reportProgress }) => {
    try {
      await reportProgress({ progress: 0, total: 100 });
      
      const documentServiceUrl = process.env.DOCUMENT_SERVICE_URL || "http://localhost:5001";
      const response = await fetch(`${documentServiceUrl}/api/v1/documents/generate`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${process.env.INTERNAL_API_KEY}`
        },
        body: JSON.stringify(args)
      });
      
      if (!response.ok) {
        throw new Error(`文档生成服务错误: ${response.statusText}`);
      }
      
      // 处理流式响应
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop();
        
        for (const line of lines) {
          if (line.trim()) {
            try {
              const chunk = JSON.parse(line);
              if (chunk.type === "progress") {
                await reportProgress({
                  progress: chunk.progress,
                  total: chunk.total,
                  message: chunk.message
                });
              } else if (chunk.type === "content") {
                await streamContent({
                  type: "text",
                  text: chunk.text
                });
              }
            } catch (parseError) {
              // 非JSON内容直接作为文本流
              await streamContent({
                type: "text",
                text: line + '\n'
              });
            }
          }
        }
      }
      
      // 处理剩余缓冲区
      if (buffer.trim()) {
        await streamContent({
          type: "text",
          text: buffer + '\n'
        });
      }
      
      await reportProgress({ progress: 100, total: 100 });
      return "文档生成完成";
    } catch (error) {
      throw new UserError(`文档生成失败: ${error.message}`);
    }
  }
});
```

**资源定义实现**：
```typescript
// 默认模板资源
server.addResource({
  uri: "template://default/software-requirements",
  name: "软件需求规格说明书模板",
  mimeType: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  async load() {
    try {
      const templateServiceUrl = process.env.TEMPLATE_SERVICE_URL || "http://localhost:5000";
      const response = await fetch(`${templateServiceUrl}/api/v1/templates/default/software-requirements`, {
        headers: {
          "Authorization": `Bearer ${process.env.INTERNAL_API_KEY}`
        }
      });
      
      if (!response.ok) {
        throw new Error(`默认模板获取错误: ${response.statusText}`);
      }
      
      const template = await response.json();
      return {
        blob: template.file_content
      };
    } catch (error) {
      throw new UserError(`获取默认模板失败: ${error.message}`);
    }
  }
});
```

**提示词定义实现**：
```typescript
// 文档生成提示词
server.addPrompt({
  name: "document.generation",
  description: "生成技术文档的提示词模板",
  arguments: [
    {
      name: "documentType",
      description: "文档类型",
      required: true,
      enum: ["需求规格", "设计文档", "测试计划", "用户手册"]
    },
    {
      name: "industryStandard",
      description: "行业标准",
      required: false,
      enum: ["GJB438C", "ISO", "IEEE"]
    }
  ],
  load: async ({ documentType, industryStandard = "GJB438C" }) => {
    return `请根据${industryStandard}标准，生成一份${documentType}。要求结构清晰，内容完整，符合行业规范。`;
  }
});
```

**会话状态管理**：
```typescript
// 会话状态存储（使用Redis或内存存储）
const sessionState = new Map<string, any>();

// 获取会话状态
server.addTool({
  name: "session.getState",
  description: "获取会话状态",
  execute: async (args, { sessionId }) => {
    if (!sessionId) {
      return "会话ID不可用（需要HTTP传输）";
    }
    
    const state = sessionState.get(sessionId) || {};
    return JSON.stringify(state, null, 2);
  }
});
```

#### 8.2.16 部署配置和运维

**服务启动配置**：
```typescript
// HTTP Stream模式启动（推荐用于生产环境）
server.start({
  transportType: "httpStream",
  httpStream: {
    port: parseInt(process.env.MCP_PORT) || 8080,
    endpoint: process.env.MCP_ENDPOINT || "/mcp",
    stateless: process.env.MCP_STATELESS === "true", // 根据环境变量决定是否有状态
    keepAlive: true,
    maxConnections: parseInt(process.env.MCP_MAX_CONNECTIONS) || 100
  }
}).catch(error => {
  console.error("MCP服务器启动失败:", error);
  process.exit(1);
});
```

**环境变量配置**：
```bash
# MCP服务器配置
MCP_PORT=8080
MCP_ENDPOINT=/mcp
MCP_STATELESS=false
MCP_MAX_CONNECTIONS=100

# 内部服务地址
TEMPLATE_SERVICE_URL=http://localhost:5000
DOCUMENT_SERVICE_URL=http://localhost:5001
QUALITY_SERVICE_URL=http://localhost:5002
KNOWLEDGE_SERVICE_URL=http://localhost:5003

# API密钥
INTERNAL_API_KEY=your_internal_api_key
```

**Docker部署配置**：
```dockerfile
FROM node:22-alpine

WORKDIR /app

# 安装依赖
COPY package*.json ./
RUN npm ci --production

# 复制源代码
COPY . .

# 暴露端口
EXPOSE 8080

# 健康检查
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8080/health || exit 1

# 启动命令
CMD ["npx", "fastmcp", "dev", "src/mcp-server.ts"]
```

#### 8.2.17 测试和监控

**单元测试示例**：
```typescript
import { describe, it, expect } from "vitest";
import { FastMCP } from "fastmcp";

describe("MCP Server Tests", () => {
  let server: FastMCP;

  beforeEach(() => {
    server = new FastMCP({
      name: "Lumoscribe AI Test",
      version: "1.0.0"
    });
  });

  it("should parse template correctly", async () => {
    const result = await server.callTool({
      name: "template.parse",
      arguments: {
        filePath: "/test/templates/sample.docx",
        fileType: "docx"
      }
    });

    expect(result).toHaveProperty("content");
    expect(result.content[0].type).toBe("text");
  });
});
```

**监控和日志配置**：
```typescript
import { createLogger, format, transports } from "winston";

// 自定义日志记录器
const logger = createLogger({
  level: "info",
  format: format.combine(
    format.timestamp(),
    format.errors({ stack: true }),
    format.json()
  ),
  transports: [
    new transports.File({ filename: "logs/mcp-error.log", level: "error" }),
    new transports.File({ filename: "logs/mcp-combined.log" }),
    new transports.Console({
      format: format.combine(
        format.colorize(),
        format.simple()
      )
    })
  ]
});
```

#### 8.2.15 实施计划

**第一阶段（MVP版本）**：
- 实现核心模板解析和文档生成功能
- 支持基本的认证和会话管理
- 提供HTTP Stream和stdio两种传输方式

**第二阶段（增强版本）**：
- 添加流式响应和实时通信功能
- 实现OAuth 2.0认证集成
- 提供完整的监控和日志系统

**第三阶段（企业版本）**：
- 支持插件化架构和动态工具注册
- 实现多租户和权限隔离
- 提供高可用和负载均衡部署方案
```json
{
  "services": {
    "knowledge.manager": {
      "version": "1.0",
      "description": "知识库管理服务",
      "methods": {
        "upload_document": {
          "params": ["document_content", "metadata"],
          "returns": "document_id",
          "description": "上传文档到知识库"
        },
        "search_knowledge": {
          "params": ["query", "filters"],
          "returns": "search_results",
          "description": "在知识库中搜索相关内容"
        },
        "get_document": {
          "params": ["document_id"],
          "returns": "document_content",
          "description": "获取知识库中的文档"
        },
        "verify_document": {
          "params": ["document_id", "verification_status"],
          "returns": "verification_result",
          "description": "验证文档的准确性和可靠性"
        }
      }
    }
  }
}
```

---

## 9. 安全设计详细规范

### 9.1 安全架构设计

```mermaid
graph TB
    subgraph 网络层
        A[防火墙]
        B[入侵检测]
        C[WAF防护]
    end
    
    subgraph 应用层
        D[API认证]
        E[权限控制]
        F[数据加密]
    end
    
    subgraph 数据层
        G[数据库加密]
        H[文件加密]
        I[审计日志]
    end
    
    A --> D
    B --> D
    C --> D
    D --> E
    E --> F
    F --> G
    F --> H
    G --> I
    H --> I
```

### 9.2 安全实现

```python
class SecurityManager:
    """安全管理器"""
    
    def __init__(self):
        self.jwt_secret = os.getenv('JWT_SECRET_KEY')
        self.encryption_key = os.getenv('ENCRYPTION_KEY')
        self.rate_limit = RateLimiter()
        self.audit_logger = AuditLogger()
    
    def encrypt_sensitive_data(self, data: str) -> str:
        """加密敏感数据"""
        # 使用AES-256加密
        pass
    
    def log_security_event(self, event_type: str, user_id: str, details: dict):
        """记录安全事件"""
        self.audit_logger.log_event(event_type, user_id, details)
```

---

## 10. 部署架构详细设计

### 10.1 MVP版本部署

```bash
# MVP版本部署脚本
#!/bin/bash

# 环境检查
echo "检查Python版本..."
python3 --version

# 安装依赖
pip install -r requirements.txt

# 初始化数据库
python scripts/init_database.py

# 启动服务
python app.py
```

### 10.2 LangChain 1.0部署要求

#### 10.2.1 系统资源要求

LangChain 1.0集成对系统资源有额外要求：

```yaml
# LangChain 1.0资源要求
langchain_requirements:
  # CPU要求
  cpu:
    minimum: "4核心"
    recommended: "8核心"
    description: "LangChain 1.0中间件和工具调用需要额外CPU资源"
  
  # 内存要求
  memory:
    minimum: "8GB"
    recommended: "16GB"
    description: "结构化输出和状态管理需要额外内存"
  
  # 存储要求
  storage:
    minimum: "10GB可用空间"
    recommended: "20GB可用空间"
    description: "LangChain 1.0模型文件和状态存储"
  
  # 网络要求
  network:
    bandwidth: "100Mbps"
    latency: "<100ms"
    description: "工具调用和人机交互需要稳定网络连接"
```

#### 10.2.2 依赖包更新

```bash
# requirements.txt - LangChain 1.0相关依赖
# 核心LangChain 1.0包
langchain>=1.0.0
langchain-core>=1.0.0
langchain-community>=1.0.0

# LangChain 1.0扩展包
langchain-middleware>=1.0.0
langchain-structured-output>=1.0.0
langchain-human-in-the-loop>=1.0.0
langchain-enhanced-tools>=1.0.0
langchain-state-management>=1.0.0

# 支持库
pydantic>=2.0.0
asyncio-extra>=1.0.0
state-machine>=2.0.0

# OCR集成依赖
paddleocr>=3.3.0
paddlepaddle>=3.1.0
# 可选依赖
# paddleocr[all]  # 包含所有功能
# paddleocr[doc-parser]  # 文档解析功能
# paddleocr[ie]  # 信息提取功能
# paddleocr[trans]  # 文档翻译功能
```

#### 10.2.3 LangChain 1.0配置文件

```python
# langchain_deployment_config.py
LANGCHAIN_DEPLOYMENT_CONFIG = {
    # 中间件系统配置
    "middleware": {
        "enabled": True,
        "max_concurrent_middlewares": 10,
        "middleware_timeout": 30,
        "error_handling": "graceful",
        "default_middlewares": [
            "ocr_enhancement",
            "quality_control",
            "project_info_management",
            "knowledge_retrieval"
        ]
    },
    
    # 结构化输出配置
    "structured_output": {
        "enabled": True,
        "max_concurrent_processors": 5,
        "default_strategy": "auto",
        "validation_cache_size": 100,
        "fallback_enabled": True
    },
    
    # 人机交互配置
    "human_in_the_loop": {
        "enabled": True,
        "decision_queue_size": 100,
        "decision_timeout": 3600,
        "notification_enabled": True,
        "batch_processing": True
    },
    
    # 工具调用配置
    "tool_calling": {
        "enabled": True,
        "max_parallel_calls": 10,
        "call_timeout": 60,
        "retry_attempts": 3,
        "tool_cache_enabled": True
    },
    
    # 状态管理配置
    "state_management": {
        "enabled": True,
        "storage_path": "./langchain_states",
        "auto_checkpoint": True,
        "checkpoint_interval": 300,
        "state_ttl": 86400
    }
}

# 性能优化配置
LANGCHAIN_PERFORMANCE_CONFIG = {
    "middleware": {
        "async_execution": True,
        "worker_threads": 4,
        "queue_size": 100
    },
    "structured_output": {
        "batch_processing": True,
        "batch_size": 10,
        "parallel_validation": True
    },
    "human_in_the_loop": {
        "decision_workers": 2,
        "notification_workers": 1
    },
    "tool_calling": {
        "tool_workers": 4,
        "result_cache_ttl": 1800
    },
    "state_management": {
        "compression_enabled": True,
        "async_operations": True
    }
}
```

### 10.3 完整版本部署

```yaml
# docker-compose.yml
version: '3.8'

services:
  api-gateway:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf

  template-service:
    build: ./services/template-service
    environment:
      - DATABASE_URL=postgresql://user:pass@postgres:5432/lumoscribe
      - LANGCHAIN_CONFIG_PATH=/app/config/langchain.yaml
    depends_on:
      - postgres
      - redis
    volumes:
      - ./config/langchain.yaml:/app/config/langchain.yaml
      - langchain_states:/app/langchain_states

  knowledge-service:
    build: ./services/knowledge-service
    environment:
      - VECTOR_DB_URL=http://milvus:19530
      - LANGCHAIN_CONFIG_PATH=/app/config/langchain.yaml
    depends_on:
      - milvus
      - redis
    volumes:
      - ./config/langchain.yaml:/app/config/langchain.yaml

  langchain-middleware-service:
    build: ./services/langchain-middleware-service
    environment:
      - REDIS_URL=redis://redis:6379
      - LANGCHAIN_CONFIG_PATH=/app/config/langchain.yaml
    depends_on:
      - redis
    volumes:
      - ./config/langchain.yaml:/app/config/langchain.yaml

  langchain-hil-service:
    build: ./services/langchain-hil-service
    environment:
      - REDIS_URL=redis://redis:6379
      - LANGCHAIN_CONFIG_PATH=/app/config/langchain.yaml
    depends_on:
      - redis
    volumes:
      - ./config/langchain.yaml:/app/config/langchain.yaml

  postgres:
    image: postgres:15
    environment:
      - POSTGRES_DB=lumoscribe
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=pass
    volumes:
      - postgres_data:/var/lib/postgresql/data

  milvus:
    image: milvusdb/milvus:v2.3.0
    environment:
      - ETCD_ENDPOINT=etcd:2379
      - MINIO_ADDRESS=minio:9000

  redis:
    image: redis:7-alpine
    command: redis-server --appendonly yes
    volumes:
      - redis_data:/data

  # LangChain 1.0专用服务
  langchain-state-service:
    build: ./services/langchain-state-service
    environment:
      - STORAGE_PATH=/app/states
      - REDIS_URL=redis://redis:6379
    volumes:
      - langchain_states:/app/states
    depends_on:
      - redis

  langchain-tool-service:
    build: ./services/langchain-tool-service
    environment:
      - REDIS_URL=redis://redis:6379
      - OCR_SERVICE_URL=http://ocr-service:8080
    depends_on:
      - redis
      - ocr-service

  ocr-service:
    build: ./services/ocr-service
    environment:
      - PADDLEOCR_CONFIG_PATH=/app/config/ocr.yaml
    volumes:
      - ./config/ocr.yaml:/app/config/ocr.yaml
      - ocr_models:/app/models

volumes:
  postgres_data:
  redis_data:
  langchain_states:
  ocr_models:
```

### 10.4 LangChain 1.0部署脚本

```bash
#!/bin/bash
# deploy_langchain.sh - LangChain 1.0部署脚本

set -e

echo "开始部署Lumoscribe AI LangChain 1.0集成版本..."

# 1. 环境检查
echo "检查系统环境..."
python3 --version
docker --version
docker-compose --version

# 2. 创建必要目录
echo "创建目录结构..."
mkdir -p config
mkdir -p langchain_states
mkdir -p logs/langchain
mkdir -p data/ocr_models

# 3. 生成配置文件
echo "生成LangChain 1.0配置文件..."
cat > config/langchain.yaml << EOF
# LangChain 1.0配置文件
middleware:
  enabled: true
  default_middlewares:
    - ocr_enhancement
    - quality_control
    - project_info_management
    - knowledge_retrieval

structured_output:
  enabled: true
  default_strategy: auto
  strict_mode: false
  retry_attempts: 3

human_in_the_loop:
  enabled: true
  default_timeout: 3600
  decision_handlers:
    - document_approval
    - template_selection
    - quality_dispute
    - sensitive_info

tool_calling:
  enabled: true
  parallel_execution: true
  max_workers: 4
  timeout: 60

state_management:
  enabled: true
  storage_path: ./langchain_states
  auto_checkpoint: true
  checkpoint_interval: 300
EOF

# 4. 生成OCR配置文件
echo "生成OCR配置文件..."
cat > config/ocr.yaml << EOF
# OCR服务配置
paddleocr:
  use_gpu: false
  lang: ch
  show_log: false

pp_structurev3:
  output_format: json
  show_log: false

pp_chatocrv4:
  use_common_ocr: true
  use_seal_recognition: true
  show_log: false

paddleocr_vl:
  output_format: json
  show_log: false
EOF

# 5. 构建LangChain 1.0服务镜像
echo "构建LangChain 1.0服务镜像..."
docker-compose build langchain-middleware-service
docker-compose build langchain-hil-service
docker-compose build langchain-state-service
docker-compose build langchain-tool-service
docker-compose build ocr-service

# 6. 启动基础服务
echo "启动基础服务..."
docker-compose up -d postgres redis milvus

# 等待基础服务启动
echo "等待基础服务启动..."
sleep 30

# 7. 初始化数据库
echo "初始化数据库..."
docker-compose run --rm template-service python scripts/init_database.py

# 8. 启动LangChain 1.0服务
echo "启动LangChain 1.0服务..."
docker-compose up -d langchain-middleware-service
docker-compose up -d langchain-hil-service
docker-compose up -d langchain-state-service
docker-compose up -d langchain-tool-service
docker-compose up -d ocr-service

# 等待LangChain服务启动
echo "等待LangChain 1.0服务启动..."
sleep 20

# 9. 启动应用服务
echo "启动应用服务..."
docker-compose up -d template-service knowledge-service

# 10. 启动API网关
echo "启动API网关..."
docker-compose up -d api-gateway

# 11. 验证部署
echo "验证部署..."
curl -f http://localhost/api/v1/health || exit 1
curl -f http://localhost/api/v1/langchain/health || exit 1

echo "Lumoscribe AI LangChain 1.0集成版本部署完成！"
echo "访问地址: http://localhost"
echo "API文档: http://localhost/docs"
echo "LangChain管理界面: http://localhost/langchain"
```

### 10.5 LangChain 1.0监控配置

```yaml
# monitoring/langchain-monitoring.yml
version: '3.8'

services:
  prometheus:
    image: prom/prometheus:latest
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus-langchain.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--web.console.libraries=/etc/prometheus/console_libraries'
      - '--web.console.templates=/etc/prometheus/consoles'

  grafana:
    image: grafana/grafana:latest
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - grafana_data:/var/lib/grafana
      - ./grafana/langchain-dashboards:/etc/grafana/provisioning/dashboards
      - ./grafana/langchain-datasources:/etc/grafana/provisioning/datasources

  langchain-exporter:
    build: ./monitoring/langchain-exporter
    environment:
      - LANGCHAIN_SERVICE_URL=http://langchain-middleware-service:8080
    ports:
      - "9101:9101"
    depends_on:
      - langchain-middleware-service

volumes:
  prometheus_data:
  grafana_data:
```

### 10.6 LangChain 1.0健康检查

```python
# health_check.py - LangChain 1.0健康检查脚本
import requests
import json
import sys
from datetime import datetime

def check_service_health():
    """检查LangChain 1.0服务健康状态"""
    services = {
        "langchain-middleware": "http://localhost:8081/health",
        "langchain-hil": "http://localhost:8082/health",
        "langchain-tools": "http://localhost:8083/health",
        "langchain-state": "http://localhost:8084/health",
        "ocr-service": "http://localhost:8085/health"
    }
    
    results = {}
    
    for service_name, url in services.items():
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                results[service_name] = {
                    "status": "healthy",
                    "response_time": response.elapsed.total_seconds(),
                    "details": response.json()
                }
            else:
                results[service_name] = {
                    "status": "unhealthy",
                    "status_code": response.status_code,
                    "response_time": response.elapsed.total_seconds()
                }
        except Exception as e:
            results[service_name] = {
                "status": "error",
                "error": str(e)
            }
    
    return results

def check_langchain_functionality():
    """检查LangChain 1.0功能"""
    try:
        # 测试中间件系统
        middleware_response = requests.get("http://localhost:8081/api/v1/middleware", timeout=10)
        middleware_healthy = middleware_response.status_code == 200
        
        # 测试结构化输出
        structured_output_response = requests.post(
            "http://localhost:8082/api/v1/structured-output/test",
            json={"content": "测试内容", "standard": "general"},
            timeout=10
        )
        structured_output_healthy = structured_output_response.status_code == 200
        
        # 测试工具调用
        tools_response = requests.get("http://localhost:8083/api/v1/tools", timeout=10)
        tools_healthy = tools_response.status_code == 200
        
        # 测试状态管理
        state_response = requests.post(
            "http://localhost:8084/api/v1/state/test",
            json={"task_id": "test-task"},
            timeout=10
        )
        state_healthy = state_response.status_code == 200
        
        return {
            "middleware": middleware_healthy,
            "structured_output": structured_output_healthy,
            "tools": tools_healthy,
            "state_management": state_healthy
        }
    
    except Exception as e:
        return {
            "error": str(e),
            "middleware": False,
            "structured_output": False,
            "tools": False,
            "state_management": False
        }

def main():
    """主函数"""
    print(f"LangChain 1.0健康检查 - {datetime.now().isoformat()}")
    print("=" * 50)
    
    # 检查服务健康状态
    print("1. 检查服务健康状态...")
    service_health = check_service_health()
    
    all_healthy = True
    for service_name, health in service_health.items():
        status = health["status"]
        if status == "healthy":
            print(f"✓ {service_name}: 健康 (响应时间: {health['response_time']:.3f}s)")
        else:
            print(f"✗ {service_name}: 不健康 ({status})")
            all_healthy = False
    
    print()
    
    # 检查功能
    print("2. 检查LangChain 1.0功能...")
    functionality = check_langchain_functionality()
    
    if "error" in functionality:
        print(f"✗ 功能检查失败: {functionality['error']}")
        all_healthy = False
    else:
        for feature, healthy in functionality.items():
            if healthy:
                print(f"✓ {feature}: 正常")
            else:
                print(f"✗ {feature}: 异常")
                all_healthy = False
    
    print()
    
    # 输出结果
    if all_healthy:
        print("✓ LangChain 1.0系统整体健康")
        sys.exit(0)
    else:
        print("✗ LangChain 1.0系统存在问题")
        sys.exit(1)

if __name__ == "__main__":
    main()
```

---

## 11. 技术路线图

```mermaid
gantt
    title Lumoscribe AI 技术路线图
    dateFormat  YYYY-MM-DD
    section MVP版本
    需求分析           :done,    req_analysis,    2025-10-01, 2025-10-14
    架构设计           :done,    arch_design,     2025-10-15, 2025-10-31
    核心开发           :active,  core_dev,        2025-11-01, 2025-12-15
    功能测试           :         func_test,       2025-12-16, 2025-12-31
    
    section 完整版本
    本地知识库        :         knowledge_base,  2026-01-01, 2026-02-28
    微服务架构升级     :         microservices,   2026-02-01, 2026-03-31
    RAG系统集成       :         rag_integration, 2026-03-01, 2026-04-30
    Agent工作流       :         agent_workflow,  2026-04-01, 2026-05-31
    
    section 高级功能
    多模态生成       :         multimodal_gen,  2026-06-01, 2026-08-31
    知识图谱        :         knowledge_graph, 2026-08-01, 2026-10-31
    智能推荐        :         smart_recommend, 2026-10-01, 2027-01-31
```

---

## 12. 总结

本详细设计文档为Lumoscribe AI项目提供了完整的技术实现方案，特别增加了本地知识库、项目信息管理和OCR集成的详细设计，包括：

1. **MVP版本设计优化**：专注于CLI、API和MCP协议集成，移除Web界面，简化架构，快速验证核心功能
2. **本地知识库系统**：支持业务知识、技术知识（含用户上传文档）和互联网知识的存储、处理和应用
3. **项目信息管理**：提供完整的项目信息入口、验证、存储和上下文构建机制
4. **OCR集成增强**：集成PaddleOCR 3.0，提供文档解析、文本提取和智能信息提取功能
5. **完整的数据处理流程**：从文档上传、清洗、切分、向量化到检索的全流程设计
6. **知识应用机制**：RAG增强生成、语义搜索、智能推荐等知识应用场景
7. **分阶段技术演进**：MVP版本（CLI+API+MCP）到完整版本（Web+微服务）的清晰路径

### MVP版本核心特点
- **接口层**：命令行工具（CLI）、RESTful API、MCP协议集成，支持独立访问知识库
- **项目管理层**：项目信息管理、验证和上下文构建
- **OCR服务层**：统一管理PaddleOCR各组件，提供文档解析、文本提取和智能信息提取功能
- **轻量架构**：单体应用，SQLite + 本地文件系统
- **快速部署**：单机运行，无需复杂依赖
- **核心功能**：OCR增强的模板解析、文档生成、质量检查、知识库管理
- **知识库独立访问**：用户接口层可直接访问知识库，无需项目信息即可查询知识

### 技术亮点
- **AI集成**：多模型智能路由，RAG增强生成，Agent工作流编排
- **OCR增强**：PaddleOCR 3.0集成，支持多格式文档解析和智能信息提取
- **知识库**：文档向量化处理，语义搜索，智能推荐系统
- **项目管理**：标准化项目信息输入，自动上下文构建，知识关联
- **安全性**：端到端加密，数据脱敏，审计日志，权限控制

### OCR集成价值
- **多格式支持**：支持图像、PDF、Word等多种格式的文档处理
- **智能解析**：准确识别文档结构、标题层级、表格和图像
- **信息提取**：自动提取关键信息、最佳实践、注意事项和示例
- **质量提升**：通过OCR一致性检查和多源信息融合，显著提高文档质量
- **效率优化**：自动化文档处理流程，减少人工干预，提高工作效率

设计充分考虑了系统的可扩展性、安全性和性能要求，OCR集成的加入进一步增强了Lumoscribe AI的文档处理能力，为项目的成功实施提供了坚实的技术基础。
---

## 13. 长文档生成详细设计

### 13.1 长文档生成技术挑战

在处理上千页的长文档时，Lumoscribe AI系统面临以下主要技术挑战：

#### 13.1.1 内存和性能挑战
- **内存消耗**：大文档处理会占用大量内存，可能导致系统资源不足
- **处理时间**：生成时间随文档长度非线性增长，用户体验下降
- **模型限制**：大语言模型的上下文窗口限制，无法一次性处理超长内容

#### 13.1.2 结构一致性挑战
- **格式保持**：长文档需要保持格式一致性，避免风格不统一
- **交叉引用**：章节间的引用和链接管理复杂度高
- **版本控制**：部分更新时的版本管理和合并困难

#### 13.1.3 质量控制挑战
- **连贯性**：确保长文档内容逻辑连贯，前后一致
- **重复性**：避免内容重复和矛盾信息
- **完整性**：确保所有必要内容都已生成，无遗漏

### 13.2 长文档生成架构设计

```mermaid
graph TB
    A[长文档模板] --> B[智能分段策略]
    B --> C[并行生成引擎]
    C --> D[段间一致性检查]
    D --> E[智能合并引擎]
    E --> F[全局质量检查]
    F --> G[最终文档输出]
    
    subgraph 分段策略
        H[按章节分段]
        I[按内容类型分段]
        J[按逻辑单元分段]
        K[按页数分段]
    end
    
    subgraph 并行处理
        L[段内容生成]
        M[段格式应用]
        N[段质量检查]
        O[段缓存管理]
    end
    
    subgraph 一致性保证
        P[术语一致性]
        Q[格式一致性]
        R[引用一致性]
        S[版本一致性]
    end
    
    B --> H
    B --> I
    B --> J
    B --> K
    
    C --> L
    C --> M
    C --> N
    C --> O
    
    D --> P
    D --> Q
    D --> R
    D --> S
```

#### 13.2.1 分段生成策略

长文档生成采用智能分段策略，将大文档分解为可管理的单元：

1. **按章节分段**：根据文档结构层次自动分段
2. **按内容类型分段**：根据文本、表格、图表等类型分段
3. **按逻辑单元分段**：根据内容逻辑关系分段
4. **按页数分段**：控制每段最大页数，避免内存溢出

#### 13.2.2 并行处理机制

采用多线程/多进程并行处理提高生成效率：

1. **段内容并行生成**：多个段落同时生成，提高吞吐量
2. **段格式并行应用**：格式规则并行应用到各段
3. **段质量并行检查**：质量检查并行执行
4. **段缓存管理**：缓存已生成段落，避免重复计算

### 13.3 长文档生成核心实现

```python
import gc
import psutil
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Optional
import uuid
import time
import logging

class LongDocumentGenerator:
    """长文档专用生成器"""
    
    def __init__(self, max_memory_mb: int = 4096, max_segment_pages: int = 50):
        self.max_memory_mb = max_memory_mb
        self.max_segment_pages = max_segment_pages
        self.segment_generator = SegmentGenerator()
        self.consistency_checker = ConsistencyChecker()
        self.merger = DocumentMerger()
        self.memory_manager = MemoryManager(max_memory_mb)
        self.logger = logging.getLogger(__name__)
    
    def generate_long_document(self, template_data: dict, project_info: dict, 
                               generation_params: dict = None) -> dict:
        """生成长文档"""
        if generation_params is None:
            generation_params = {}
        
        start_time = time.time()
        
        # 1. 智能分段
        self.logger.info("开始智能分段...")
        segments = self._intelligent_segmentation(template_data)
        self.logger.info(f"文档已分为 {len(segments)} 个段落")
        
        # 2. 并行生成各段
        self.logger.info("开始并行生成段落...")
        generated_segments = self._parallel_generate_segments(
            segments, template_data, project_info, generation_params
        )
        
        # 3. 一致性检查和调整
        self.logger.info("执行段间一致性检查...")
        adjusted_segments = self.consistency_checker.check_and_adjust(
            generated_segments, template_data
        )
        
        # 4. 智能合并
        self.logger.info("开始智能合并段落...")
        final_document = self.merger.merge_segments(adjusted_segments)
        
        # 5. 全局质量检查
        self.logger.info("执行全局质量检查...")
        quality_result = self._global_quality_check(final_document, template_data)
        
        processing_time = time.time() - start_time
        
        return {
            'document': final_document,
            'metadata': {
                'generated_at': datetime.now().isoformat(),
                'segments_count': len(segments),
                'processing_time': processing_time,
                'quality_score': quality_result.get('overall_score', 0.0),
                'memory_peak_mb': self.memory_manager.get_peak_usage(),
                'generation_strategy': 'segmented_parallel'
            }
        }
    
    def _intelligent_segmentation(self, template_data: dict) -> List[Dict]:
        """智能分段策略"""
        segments = []
        structure = template_data.get('structure', {})
        
        # 1. 按章节分段
        for section in structure.get('sections', []):
            segment = {
                'id': str(uuid.uuid4()),
                'type': 'section',
                'title': section.get('title', ''),
                'level': section.get('level', 1),
                'content_type': self._infer_content_type(section),
                'dependencies': self._identify_dependencies(section, structure),
                'estimated_pages': self._estimate_pages(section)
            }
            segments.append(segment)
        
        # 2. 检查是否需要进一步分段
        final_segments = []
        for segment in segments:
            if segment['estimated_pages'] > self.max_segment_pages:
                # 大段落进一步分段
                sub_segments = self._split_large_segment(segment)
                final_segments.extend(sub_segments)
            else:
                final_segments.append(segment)
        
        return final_segments
    
    def _parallel_generate_segments(self, segments: List[Dict], template_data: dict,
                                project_info: dict, generation_params: dict) -> List[Dict]:
        """并行生成段落"""
        generated_segments = []
        max_workers = min(4, len(segments))  # 限制最大并发数
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # 提交所有生成任务
            future_to_segment = {
                executor.submit(
                    self._generate_single_segment,
                    segment, template_data, project_info, generation_params
                ): segment for segment in segments
            }
            
            # 收集结果
            for future in as_completed(future_to_segment):
                segment = future_to_segment[future]
                try:
                    with self.memory_manager.managed_context():
                        result = future.result(timeout=300)  # 5分钟超时
                        generated_segment = {
                            'id': segment['id'],
                            'type': segment['type'],
                            'title': segment['title'],
                            'content': result['content'],
                            'metadata': result.get('metadata', {}),
                            'generation_time': result.get('generation_time', 0),
                            'quality_score': result.get('quality_score', 0.0)
                        }
                        generated_segments.append(generated_segment)
                        self.logger.debug(f"段落 {segment['title']} 生成完成")
                except Exception as e:
                    self.logger.error(f"段落 {segment['title']} 生成失败: {str(e)}")
                    # 生成失败段落，使用默认内容
                    generated_segments.append({
                        'id': segment['id'],
                        'type': segment['type'],
                        'title': segment['title'],
                        'content': f"[{segment['title']} 内容生成失败，请手动补充]",
                        'metadata': {'error': str(e)},
                        'generation_time': 0,
                        'quality_score': 0.0
                    })
        
        # 按原始顺序排序
        segment_order = {seg['id']: i for i, seg in enumerate(segments)}
        generated_segments.sort(key=lambda x: segment_order.get(x['id'], 0))
        
        return generated_segments
    
    def _generate_single_segment(self, segment: Dict, template_data: dict,
                            project_info: dict, generation_params: dict) -> dict:
        """生成单个段落"""
        # 构建段落特定的上下文
        segment_context = self._build_segment_context(
            segment, template_data, project_info
        )
        
        # 生成段落内容
        segment_generator = self.segment_generator
        result = segment_generator.generate_segment_content(
            segment, segment_context, generation_params
        )
        
        return result
    
    def _global_quality_check(self, document: dict, template_data: dict) -> dict:
        """全局质量检查"""
        quality_checker = GlobalQualityChecker()
        return quality_checker.check_document_quality(document, template_data)
    
    def _infer_content_type(self, section: dict) -> str:
        """推断内容类型"""
        title = section.get('title', '').lower()
        if '表' in title or 'table' in title:
            return 'table'
        elif '图' in title or 'figure' in title or 'image' in title:
            return 'image'
        elif '附录' in title or 'appendix' in title:
            return 'appendix'
        else:
            return 'text'
    
    def _identify_dependencies(self, section: dict, structure: dict) -> List[str]:
        """识别段落依赖关系"""
        dependencies = []
        title = section.get('title', '')
        
        # 简化版本：基于标题关键词识别依赖
        if '引言' in title or '概述' in title:
            # 引言通常无前置依赖
            pass
        elif '设计' in title:
            # 设计依赖需求
            dependencies.append('requirements')
        elif '实现' in title:
            # 实现依赖设计
            dependencies.append('design')
        elif '测试' in title:
            # 测试依赖实现
            dependencies.append('implementation')
        
        return dependencies
    
    def _estimate_pages(self, section: dict) -> int:
        """估算段落数"""
        # 简化版本：基于标题级别和内容复杂度估算
        level = section.get('level', 1)
        base_pages = {
            1: 20,  # 一级标题约20页
            2: 15,  # 二级标题约15页
            3: 10,  # 三级标题约10页
            4: 5    # 四级标题约5页
        }
        return base_pages.get(level, 10)
    
    def _split_large_segment(self, segment: dict) -> List[Dict]:
        """拆分大段落"""
        sub_segments = []
        original_pages = segment['estimated_pages']
        sub_count = (original_pages + self.max_segment_pages - 1) // self.max_segment_pages
        
        for i in range(sub_count):
            sub_segment = {
                'id': str(uuid.uuid4()),
                'type': segment['type'],
                'title': f"{segment['title']} (部分 {i+1})",
                'level': segment['level'],
                'content_type': segment['content_type'],
                'dependencies': segment['dependencies'],
                'estimated_pages': min(self.max_segment_pages, 
                                   original_pages - i * self.max_segment_pages),
                'parent_id': segment['id']
            }
            sub_segments.append(sub_segment)
        
        return sub_segments
    
    def _build_segment_context(self, segment: dict, template_data: dict,
                            project_info: dict) -> dict:
        """构建段落特定上下文"""
        return {
            'segment_info': segment,
            'template_data': template_data,
            'project_info': project_info,
            'dependencies': self._get_dependency_content(segment),
            'generation_focus': segment['content_type']
        }
    
    def _get_dependency_content(self, segment: dict) -> dict:
        """获取依赖内容"""
        # 简化版本：实际应用中需要从已生成段落获取
        return {}

class MemoryManager:
    """内存管理器"""
    
    def __init__(self, max_memory_mb: int = 4096):
        self.max_memory_mb = max_memory_mb
        self.peak_usage = 0
        self.logger = logging.getLogger(__name__)
    
    @contextmanager
    def managed_context(self):
        """内存管理上下文"""
        initial_memory = self._get_memory_usage()
        try:
            yield
        finally:
            # 强制垃圾回收
            gc.collect()
            final_memory = self._get_memory_usage()
            self.peak_usage = max(self.peak_usage, final_memory)
            
            # 内存使用过高时警告
            if final_memory > self.max_memory_mb:
                self.logger.warning(f"内存使用过高: {final_memory}MB")
                self._optimize_memory()
    
    def _get_memory_usage(self) -> float:
        """获取当前内存使用量(MB)"""
        process = psutil.Process()
        return process.memory_info().rss / 1024 / 1024
    
    def _optimize_memory(self):
        """内存优化"""
        # 清理缓存
        # 释放未使用的对象
        # 压缩数据结构
        gc.collect()

class SegmentGenerator:
    """段落生成器"""
    
    def __init__(self):
        self.content_generator = ContentGenerator()
        self.format_applier = FormatApplier()
        self.quality_checker = SegmentQualityChecker()
    
    def generate_segment_content(self, segment: dict, context: dict,
                            generation_params: dict) -> dict:
        """生成段落内容"""
        start_time = time.time()
        
        # 1. 生成原始内容
        raw_content = self.content_generator.generate_content(
            segment, context, generation_params
        )
        
        # 2. 应用格式
        formatted_content = self.format_applier.apply_formatting(
            raw_content, segment, context
        )
        
        # 3. 质量检查
        quality_score = self.quality_checker.check_quality(
            formatted_content, segment, context
        )
        
        generation_time = time.time() - start_time
        
        return {
            'content': formatted_content,
            'metadata': {
                'generation_time': generation_time,
                'quality_score': quality_score,
                'content_type': segment['content_type']
            }
        }

class ConsistencyChecker:
    """一致性检查器"""
    
    def __init__(self):
        self.terminology_checker = TerminologyChecker()
        self.format_checker = FormatConsistencyChecker()
        self.reference_checker = ReferenceChecker()
        self.logger = logging.getLogger(__name__)
    
    def check_and_adjust(self, segments: List[Dict], template_data: dict) -> List[Dict]:
        """检查并调整段落一致性"""
        adjusted_segments = segments.copy()
        
        # 1. 术语一致性检查
        terminology_issues = self.terminology_checker.check_terminology(segments)
        if terminology_issues:
            adjusted_segments = self._fix_terminology_issues(
                adjusted_segments, terminology_issues
            )
        
        # 2. 格式一致性检查
        format_issues = self.format_checker.check_format_consistency(segments)
        if format_issues:
            adjusted_segments = self._fix_format_issues(
                adjusted_segments, format_issues
            )
        
        # 3. 引用一致性检查
        reference_issues = self.reference_checker.check_references(segments)
        if reference_issues:
            adjusted_segments = self._fix_reference_issues(
                adjusted_segments, reference_issues
            )
        
        return adjusted_segments
    
    def _fix_terminology_issues(self, segments: List[Dict], issues: List[Dict]) -> List[Dict]:
        """修复术语一致性问题"""
        # 实现术语统一逻辑
        return segments
    
    def _fix_format_issues(self, segments: List[Dict], issues: List[Dict]) -> List[Dict]:
        """修复格式一致性问题"""
        # 实现格式统一逻辑
        return segments
    
    def _fix_reference_issues(self, segments: List[Dict], issues: List[Dict]) -> List[Dict]:
        """修复引用一致性问题"""
        # 实现引用修复逻辑
        return segments

class DocumentMerger:
    """文档合并器"""
    
    def __init__(self):
        self.structure_builder = StructureBuilder()
        self.cross_ref_resolver = CrossReferenceResolver()
        self.toc_generator = TOCGenerator()
        self.logger = logging.getLogger(__name__)
    
    def merge_segments(self, segments: List[Dict]) -> dict:
        """合并段落为完整文档"""
        self.logger.info(f"开始合并 {len(segments)} 个段落...")
        
        # 1. 构建文档结构
        document_structure = self.structure_builder.build_structure(segments)
        
        # 2. 解析交叉引用
        resolved_document = self.cross_ref_resolver.resolve_references(
            document_structure, segments
        )
        
        # 3. 生成目录
        toc = self.toc_generator.generate_toc(resolved_document)
        
        # 4. 构建最终文档
        final_document = {
            'structure': resolved_document,
            'table_of_contents': toc,
            'metadata': {
                'segments_count': len(segments),
                'merged_at': datetime.now().isoformat(),
                'merge_strategy': 'intelligent_merge'
            }
        }
        
        self.logger.info("文档合并完成")
        return final_document

class GlobalQualityChecker:
    """全局质量检查器"""
    
    def __init__(self):
        self.coherence_checker = CoherenceChecker()
        self.completeness_checker = CompletenessChecker()
        self.consistency_checker = GlobalConsistencyChecker()
    
    def check_document_quality(self, document: dict, template_data: dict) -> dict:
        """检查文档整体质量"""
        # 1. 连贯性检查
        coherence_result = self.coherence_checker.check_coherence(document)
        
        # 2. 完整性检查
        completeness_result = self.completeness_checker.check_completeness(
            document, template_data
        )
        
        # 3. 一致性检查
        consistency_result = self.consistency_checker.check_consistency(document)
        
        # 4. 计算总体评分
        overall_score = self._calculate_overall_score(
            coherence_result, completeness_result, consistency_result
        )
        
        return {
            'overall_score': overall_score,
            'coherence_score': coherence_result['score'],
            'completeness_score': completeness_result['score'],
            'consistency_score': consistency_result['score'],
            'issues': (
                coherence_result.get('issues', []) +
                completeness_result.get('issues', []) +
                consistency_result.get('issues', [])
            )
        }
    
    def _calculate_overall_score(self, coherence_result: dict,
                              completeness_result: dict, consistency_result: dict) -> float:
        """计算总体质量评分"""
        weights = {
            'coherence': 0.4,
            'completeness': 0.3,
            'consistency': 0.3
        }
        
        overall_score = (
            coherence_result['score'] * weights['coherence'] +
            completeness_result['score'] * weights['completeness'] +
            consistency_result['score'] * weights['consistency']
        )
        
        return round(overall_score, 2)
```

### 13.4 增量生成与缓存机制

```python
class IncrementalGenerator:
    """增量生成器"""
    
    def __init__(self):
        self.cache = DocumentCache()
        self.diff_engine = DiffEngine()
        self.change_detector = ChangeDetector()
        self.logger = logging.getLogger(__name__)
    
    def generate_incremental(self, template_data: dict, project_info: dict, 
                           changes: dict = None, previous_version: dict = None) -> dict:
        """增量生成文档"""
        # 1. 检查缓存
        cached_version = self.cache.get_cached_version(template_data, project_info)
        
        if cached_version and not changes:
            self.logger.info("使用缓存版本")
            return cached_version
        
        # 2. 识别变更部分
        if changes:
            changed_sections = self.change_detector.identify_changed_sections(changes)
        else:
            changed_sections = self._get_all_sections(template_data)
        
        # 3. 只重新生成变更部分
        self.logger.info(f"重新生成 {len(changed_sections)} 个变更段落...")
        updated_sections = []
        for section in changed_sections:
            section_content = self._generate_section(section, project_info)
            updated_sections.append(section_content)
        
        # 4. 合并新旧内容
        if previous_version:
            final_document = self._merge_with_previous(
                previous_version, updated_sections, changed_sections
            )
        else:
            final_document = self._build_new_document(updated_sections)
        
        # 5. 更新缓存
        self.cache.update_cache(template_data, project_info, final_document)
        
        return final_document
    
    def _generate_section(self, section: dict, project_info: dict) -> dict:
        """生成单个段落"""
        # 段落生成逻辑
        pass
    
    def _merge_with_previous(self, previous_version: dict, updated_sections: List[dict],
                         changed_sections: List[dict]) -> dict:
        """与之前版本合并"""
        # 合并逻辑
        pass
    
    def _build_new_document(self, sections: List[dict]) -> dict:
        """构建新文档"""
        # 新文档构建逻辑
        pass

class DocumentCache:
    """文档缓存管理器"""
    
    def __init__(self, cache_dir: str = "./cache/documents"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.index_file = self.cache_dir / "index.json"
        self.logger = logging.getLogger(__name__)
        self._load_index()
    
    def get_cached_version(self, template_data: dict, project_info: dict) -> Optional[dict]:
        """获取缓存版本"""
        cache_key = self._generate_cache_key(template_data, project_info)
        
        if cache_key in self.cache_index:
            cache_info = self.cache_index[cache_key]
            cache_file = self.cache_dir / f"{cache_key}.json"
            
            if cache_file.exists():
                with open(cache_file, 'r', encoding='utf-8') as f:
                    cached_document = json.load(f)
                
                # 检查缓存是否过期
                if self._is_cache_valid(cache_info):
                    self.logger.info(f"使用缓存文档: {cache_key}")
                    return cached_document
                else:
                    self._remove_cache_entry(cache_key)
        
        return None
    
    def update_cache(self, template_data: dict, project_info: dict, document: dict):
        """更新缓存"""
        cache_key = self._generate_cache_key(template_data, project_info)
        cache_file = self.cache_dir / f"{cache_key}.json"
        
        # 保存文档
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(document, f, ensure_ascii=False, indent=2)
        
        # 更新索引
        self.cache_index[cache_key] = {
            'created_at': datetime.now().isoformat(),
            'template_hash': self._hash_template(template_data),
            'project_hash': self._hash_project_info(project_info),
            'file_size': cache_file.stat().st_size
        }
        
        self._save_index()
        self.logger.info(f"缓存已更新: {cache_key}")
    
    def _generate_cache_key(self, template_data: dict, project_info: dict) -> str:
        """生成缓存键"""
        template_hash = self._hash_template(template_data)
        project_hash = self._hash_project_info(project_info)
        return f"{template_hash}_{project_hash}"
    
    def _hash_template(self, template_data: dict) -> str:
        """计算模板哈希"""
        import hashlib
        content = json.dumps(template_data, sort_keys=True)
        return hashlib.md5(content.encode()).hexdigest()[:8]
    
    def _hash_project_info(self, project_info: dict) -> str:
        """计算项目信息哈希"""
        import hashlib
        content = json.dumps(project_info, sort_keys=True)
        return hashlib.md5(content.encode()).hexdigest()[:8]
    
    def _is_cache_valid(self, cache_info: dict) -> bool:
        """检查缓存是否有效"""
        # 简化版本：检查缓存时间是否在7天内
        created_at = datetime.fromisoformat(cache_info['created_at'])
        return (datetime.now() - created_at).days < 7
    
    def _remove_cache_entry(self, cache_key: str):
        """删除缓存条目"""
        cache_file = self.cache_dir / f"{cache_key}.json"
        if cache_file.exists():
            cache_file.unlink()
        
        if cache_key in self.cache_index:
            del self.cache_index[cache_key]
        
        self._save_index()
    
    def _load_index(self):
        """加载缓存索引"""
        if self.index_file.exists():
            try:
                with open(self.index_file, 'r', encoding='utf-8') as f:
                    self.cache_index = json.load(f)
            except Exception as e:
                self.logger.error(f"加载缓存索引失败: {str(e)}")
                self.cache_index = {}
        else:
            self.cache_index = {}
    
    def _save_index(self):
        """保存缓存索引"""
        with open(self.index_file, 'w', encoding='utf-8') as f:
            json.dump(self.cache_index, f, ensure_ascii=False, indent=2)
```

### 13.5 长文档生成API接口

```http
POST /api/v1/documents/generate-long
Content-Type: application/json

{
  "template_id": "gjb438c-software-requirements-v1.0",
  "project_info": {
    "project_name": "智能文档生成系统",
    "project_code": "IDGS-2025-001",
    "industry_standard": "GJB438C",
    "domain": "军用软件",
    "version": "1.0"
  },
  "generation_params": {
    "max_segment_pages": 50,
    "parallel_workers": 4,
    "enable_caching": true,
    "quality_check_level": "strict",
    "output_format": "docx"
  },
  "reference_documents": ["/path/to/ref1", "/path/to/ref2"]
}

响应格式:
{
  "success": true,
  "task_id": "long-doc-task-123456",
  "status": "processing",
  "estimated_time": 1800,
  "segments_count": 25,
  "processing_steps": [
    "智能分段",
    "并行生成",
    "一致性检查",
    "智能合并",
    "质量检查"
  ]
}

GET /api/v1/documents/generate-long/{task_id}
响应格式:
{
  "success": true,
  "task_id": "long-doc-task-123456",
  "status": "completed",
  "progress": 100,
  "current_step": "质量检查",
  "document": {
    "structure": {...},
    "table_of_contents": [...],
    "metadata": {...}
  },
  "processing_time": 1650,
  "quality_score": 0.92,
  "segments_generated": 25,
  "memory_peak_mb": 2048,
  "download_url": "/api/v1/documents/download/long-doc-task-123456"
}

GET /api/v1/documents/generate-long/{task_id}/progress
响应格式:
{
  "task_id": "long-doc-task-123456",
  "status": "processing",
  "progress": 65,
  "current_step": "智能合并",
  "completed_steps": [
    "智能分段",
    "并行生成"
  ],
  "remaining_steps": [
    "一致性检查",
    "智能合并",
    "质量检查"
  ],
  "estimated_remaining_time": 600,
  "memory_usage_mb": 1536,
  "segments_completed": 16,
  "segments_total": 25
}
```

### 13.6 长文档生成配置

```python
# long_document_config.py
LONG_DOCUMENT_CONFIG = {
    "segmentation": {
        "max_segment_pages": 50,        # 每段最大页数
        "min_segment_pages": 5,         # 每段最小页数
        "segmentation_strategy": "auto", # auto, chapter, content_type, logical
        "merge_small_segments": True     # 合并小段落
    },
    "parallel_processing": {
        "max_workers": 4,              # 最大并发工作线程数
        "worker_timeout": 300,          # 工作线程超时时间(秒)
        "queue_size": 100,             # 任务队列大小
        "retry_failed_tasks": True      # 重试失败任务
    },
    "memory_management": {
        "max_memory_mb": 4096,        # 最大内存使用量(MB)
        "gc_threshold": 0.8,           # 垃圾回收阈值
        "memory_check_interval": 10,     # 内存检查间隔(秒)
        "enable_memory_optimization": True # 启用内存优化
    },
    "quality_control": {
        "segment_quality_check": True,    # 段落质量检查
        "global_quality_check": True,    # 全局质量检查
        "consistency_check": True,       # 一致性检查
        "quality_threshold": 0.8         # 质量阈值
    },
    "caching": {
        "enable_cache": True,           # 启用缓存
        "cache_ttl_days": 7,           # 缓存有效期(天)
        "max_cache_size_mb": 1024,     # 最大缓存大小(MB)
        "cache_cleanup_interval": 24    # 缓存清理间隔(小时)
    },
    "output": {
        "default_format": "docx",       # 默认输出格式
        "generate_toc": True,           # 生成目录
        "generate_cross_refs": True,    # 生成交叉引用
        "compress_output": False        # 压缩输出文件
    }
}

# 性能优化配置
PERFORMANCE_OPTIMIZATION = {
    "streaming_processing": True,      # 流式处理
    "batch_size": 10,                # 批处理大小
    "prefetch_segments": True,        # 预取段落
    "async_io": True,                # 异步IO
    "compression_enabled": True,        # 启用压缩
    "profile_performance": False       # 性能分析
}
```

### 13.7 长文档生成优势总结

1. **高效处理能力**：通过智能分段和并行处理，显著提高长文档生成效率
2. **内存优化管理**：动态内存管理，避免内存溢出，支持超大文档处理
3. **质量保证机制**：多层次质量检查，确保长文档内容质量和一致性
4. **增量更新支持**：支持增量生成和缓存，避免重复计算，提高响应速度
5. **可扩展架构**：模块化设计，易于扩展和维护
6. **用户体验优化**：提供详细进度反馈，支持中断恢复，提升用户体验

### 13.8 部署和监控建议

#### 13.8.1 部署建议
- **硬件配置**：建议16GB以上内存，8核以上CPU，SSD存储
- **集群部署**：支持多节点分布式处理，提高处理能力
- **负载均衡**：合理分配长文档生成任务，避免单点过载

#### 13.8.2 监控指标
- **处理时间**：监控各阶段处理时间，识别性能瓶颈
- **内存使用**：实时监控内存使用，防止内存溢出
- **质量评分**：跟踪生成文档质量，持续优化算法
- **缓存命中率**：监控缓存效果，优化缓存策略

---

## 14. LangChain 1.0集成详细设计

### 14.1 LangChain 1.0新特性概述

LangChain 1.0引入了许多强大的新特性，这些特性与Lumoscribe AI的文档生成需求高度匹配：

#### 14.1.1 核心新特性

1. **中间件系统 (Middleware System)**
   - 提供完整的中间件架构，支持在模型调用前后、工具执行前后、Agent执行前后插入自定义逻辑
   - 支持多种中间件钩子：`before_model`, `after_model`, `wrap_model_call`, `wrap_tool_call`等
   - 支持动态工具过滤和添加
   - 支持状态管理和上下文传递

2. **结构化输出 (Structured Output)**
   - 支持多种响应格式策略：`ToolStrategy`, `ProviderStrategy`, `AutoStrategy`
   - 支持Pydantic模型、dataclass、TypedDict和JSON Schema
   - 提供自动错误处理和重试机制
   - 支持严格模式验证

3. **人机交互中间件 (Human-in-the-Loop)**
   - 提供完整的人机交互框架，支持审批、编辑、拒绝操作
   - 支持动态描述生成和上下文感知
   - 支持批量操作和条件中断
   - 支持自定义决策类型和验证规则

4. **工具调用增强 (Enhanced Tool Calling)**
   - 支持动态工具注册和过滤
   - 支持工具调用重试和错误处理
   - 支持并行工具调用
   - 支持工具调用拦截和修改

5. **状态管理 (State Management)**
   - 支持自定义状态模式
   - 支持状态持久化和恢复
   - 支持状态共享和传递
   - 支持状态版本控制

### 14.2 LangChain 1.0与Lumoscribe AI集成架构

```mermaid
graph TB
    subgraph 用户接口层
        A[CLI工具]
        B[RESTful API]
        C[MCP协议接口]
    end
    
    subgraph LangChain 1.0集成层
        D[LangChain中间件管理器]
        E[结构化输出处理器]
        F[人机交互管理器]
        G[工具调用管理器]
        H[状态管理器]
    end
    
    subgraph 核心处理层
        I[智能文档生成引擎]
        J[RAG检索服务]
        K[Agent工作流服务]
        L[质量控制服务]
    end
    
    subgraph OCR服务层
        M[OCR服务管理器]
        N[PaddleOCR-VL]
        O[PP-StructureV3]
        P[PP-ChatOCRv4]
    end
    
    subgraph 数据存储层
        Q[SQLite数据库]
        R[向量数据库]
        S[本地文件系统]
    end
    
    A --> D
    B --> D
    C --> D
    
    D --> E
    D --> F
    D --> G
    D --> H
    
    E --> I
    F --> I
    G --> I
    H --> I
    
    I --> J
    I --> K
    I --> L
    
    J --> M
    K --> M
    L --> M
    
    M --> N
    M --> O
    M --> P
    
    I --> Q
    J --> R
    K --> S
```

### 14.3 LangChain 1.0中间件系统实现

#### 14.3.1 中间件管理器

```python
from langchain_v1.middleware import MiddlewareManager, MiddlewareHook
from langchain_v1.tools import Tool
from langchain_v1.agents import AgentExecutor
from typing import Dict, List, Any, Optional, Callable
import logging
from datetime import datetime

class LumoscribeMiddlewareManager:
    """Lumoscribe AI中间件管理器"""
    
    def __init__(self):
        self.middleware_manager = MiddlewareManager()
        self.logger = logging.getLogger(__name__)
        self.registered_middlewares = {}
        
        # 注册默认中间件
        self._register_default_middlewares()
    
    def _register_default_middlewares(self):
        """注册默认中间件"""
        # OCR增强中间件
        self.register_middleware(
            "ocr_enhancement",
            MiddlewareHook.BEFORE_MODEL,
            self._ocr_enhancement_middleware,
            priority=10
        )
        
        # 质量控制中间件
        self.register_middleware(
            "quality_control",
            MiddlewareHook.AFTER_MODEL,
            self._quality_control_middleware,
            priority=20
        )
        
        # 项目信息管理中间件
        self.register_middleware(
            "project_info_management",
            MiddlewareHook.BEFORE_AGENT,
            self._project_info_middleware,
            priority=15
        )
        
        # 知识库检索中间件
        self.register_middleware(
            "knowledge_retrieval",
            MiddlewareHook.WRAP_MODEL_CALL,
            self._knowledge_retrieval_middleware,
            priority=5
        )
    
    def register_middleware(self, name: str, hook: MiddlewareHook,
                          middleware_func: Callable, priority: int = 0):
        """注册中间件"""
        self.middleware_manager.register(
            name=name,
            hook=hook,
            func=middleware_func,
            priority=priority
        )
        self.registered_middlewares[name] = {
            'hook': hook,
            'func': middleware_func,
            'priority': priority
        }
        self.logger.info(f"中间件 {name} 已注册到 {hook}")
    
    def _ocr_enhancement_middleware(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """OCR增强中间件 - 在模型调用前增强提示词"""
        try:
            # 获取OCR处理结果
            ocr_results = context.get('ocr_results', {})
            
            if ocr_results:
                # 构建OCR增强内容
                enhancement = self._build_ocr_enhancement(ocr_results)
                
                # 将OCR增强内容添加到提示词
                if 'messages' in context:
                    context['messages'].append({
                        'role': 'system',
                        'content': f"## OCR增强信息\n{enhancement}"
                    })
                elif 'prompt' in context:
                    context['prompt'] += f"\n\n## OCR增强信息\n{enhancement}"
                
                self.logger.debug("OCR增强中间件已执行")
            
            return context
        except Exception as e:
            self.logger.error(f"OCR增强中间件执行失败: {str(e)}")
            return context
    
    def _quality_control_middleware(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """质量控制中间件 - 在模型调用后执行质量检查"""
        try:
            # 获取模型输出
            model_output = context.get('output', '')
            
            if model_output:
                # 执行基本质量检查
                quality_score = self._basic_quality_check(model_output)
                
                # 将质量评分添加到上下文
                context['quality_score'] = quality_score
                
                # 如果质量分数过低，添加改进建议
                if quality_score < 0.7:
                    context['quality_suggestions'] = self._generate_quality_suggestions(model_output)
                
                self.logger.debug(f"质量控制中间件已执行，质量评分: {quality_score}")
            
            return context
        except Exception as e:
            self.logger.error(f"质量控制中间件执行失败: {str(e)}")
            return context
    
    def _project_info_middleware(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """项目信息管理中间件 - 在Agent执行前验证和标准化项目信息"""
        try:
            # 获取项目信息
            project_info = context.get('project_info', {})
            
            if project_info:
                # 验证项目信息
                validated_info = self._validate_project_info(project_info)
                
                # 标准化项目信息
                standardized_info = self._standardize_project_info(validated_info)
                
                # 更新上下文中的项目信息
                context['project_info'] = standardized_info
                
                self.logger.debug("项目信息管理中间件已执行")
            
            return context
        except Exception as e:
            self.logger.error(f"项目信息管理中间件执行失败: {str(e)}")
            return context
    
    def _knowledge_retrieval_middleware(self, context: Dict[str, Any]) -> Any:
        """知识库检索中间件 - 包装模型调用以实现RAG检索"""
        def wrapped_model_call(*args, **kwargs):
            try:
                # 从参数中提取查询
                query = self._extract_query_from_args(args, kwargs)
                
                if query:
                    # 执行知识检索
                    retrieval_results = self._execute_knowledge_retrieval(query)
                    
                    # 将检索结果添加到上下文
                    if 'messages' in kwargs:
                        kwargs['messages'].append({
                            'role': 'system',
                            'content': f"## 知识库检索结果\n{retrieval_results}"
                        })
                    elif 'prompt' in kwargs:
                        kwargs['prompt'] += f"\n\n## 知识库检索结果\n{retrieval_results}"
                
                # 执行原始模型调用
                return context['original_model_call'](*args, **kwargs)
            
            except Exception as e:
                self.logger.error(f"知识库检索中间件执行失败: {str(e)}")
                # 出错时执行原始模型调用
                return context['original_model_call'](*args, **kwargs)
        
        return wrapped_model_call
    
    def _build_ocr_enhancement(self, ocr_results: Dict) -> str:
        """构建OCR增强内容"""
        enhancement_parts = []
        
        # 添加结构化信息
        if 'structure' in ocr_results:
            structure = ocr_results['structure']
            enhancement_parts.append("### 文档结构信息")
            for element in structure.get('layout_elements', [])[:5]:
                enhancement_parts.append(f"- {element.get('type', '')}: {str(element.get('content', ''))[:100]}...")
        
        # 添加关键信息
        if 'key_info' in ocr_results:
            key_info = ocr_results['key_info']
            enhancement_parts.append("### 关键信息")
            for key, value in key_info.items():
                enhancement_parts.append(f"- {key}: {value}")
        
        return "\n".join(enhancement_parts)
    
    def _basic_quality_check(self, output: str) -> float:
        """基本质量检查"""
        score = 0.0
        
        # 检查长度
        if len(output) > 100:
            score += 0.2
        
        # 检查结构
        if any(marker in output for marker in ['##', '###', '1.', '2.']):
            score += 0.3
        
        # 检查格式
        if '\n' in output and output.strip():
            score += 0.2
        
        # 检查术语一致性（简化版本）
        score += 0.3  # 默认给予基础分数
        
        return min(score, 1.0)
    
    def _generate_quality_suggestions(self, output: str) -> List[str]:
        """生成质量改进建议"""
        suggestions = []
        
        if len(output) < 100:
            suggestions.append("内容过短，建议增加更多详细信息")
        
        if not any(marker in output for marker in ['##', '###', '1.', '2.']):
            suggestions.append("缺乏结构化内容，建议添加标题和编号")
        
        if '\n' not in output:
            suggestions.append("内容格式单一，建议使用段落分隔")
        
        return suggestions
    
    def _validate_project_info(self, project_info: Dict) -> Dict:
        """验证项目信息"""
        required_fields = ['project_name', 'project_code', 'industry_standard']
        
        for field in required_fields:
            if field not in project_info or not project_info[field]:
                raise ValueError(f"缺少必填字段: {field}")
        
        return project_info
    
    def _standardize_project_info(self, project_info: Dict) -> Dict:
        """标准化项目信息"""
        # 标准化行业名称
        industry_mapping = {
            'gjb438c': 'GJB438C',
            'iso': 'ISO',
            'ieee': 'IEEE'
        }
        
        if 'industry_standard' in project_info:
            standard = project_info['industry_standard'].lower()
            project_info['industry_standard'] = industry_mapping.get(standard, standard.upper())
        
        return project_info
    
    def _extract_query_from_args(self, args: tuple, kwargs: dict) -> Optional[str]:
        """从参数中提取查询"""
        # 从位置参数中提取
        if args:
            for arg in args:
                if isinstance(arg, str) and len(arg) > 10:
                    return arg
        
        # 从关键字参数中提取
        for key in ['prompt', 'input', 'query']:
            if key in kwargs and isinstance(kwargs[key], str):
                return kwargs[key]
        
        return None
    
    def _execute_knowledge_retrieval(self, query: str) -> str:
        """执行知识检索"""
        # 这里应该调用实际的知识检索服务
        # 简化版本，返回模拟结果
        return f"为查询 '{query}' 检索到的相关知识内容..."
```

#### 14.3.2 结构化输出处理器

```python
from langchain_v1.structured_output import StructuredOutputHandler
from langchain_v1.structured_output.strategies import ToolStrategy, ProviderStrategy, AutoStrategy
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import json

class DocumentSection(BaseModel):
    """文档章节模型"""
    title: str = Field(description="章节标题")
    level: int = Field(description="章节级别")
    content: str = Field(description="章节内容")
    subsections: List['DocumentSection'] = Field(default=[], description="子章节")

class GJB438CDocument(BaseModel):
    """GJB438C文档模型"""
    document_id: str = Field(description="文档ID")
    title: str = Field(description="文档标题")
    version: str = Field(description="文档版本")
    project_name: str = Field(description="项目名称")
    project_code: str = Field(description="项目代号")
    sections: List[DocumentSection] = Field(description="文档章节")
    metadata: Dict[str, Any] = Field(default={}, description="元数据")

class LumoscribeStructuredOutputHandler:
    """Lumoscribe AI结构化输出处理器"""
    
    def __init__(self):
        self.handlers = {
            'gjb438c': self._create_gjb438c_handler(),
            'iso': self._create_iso_handler(),
            'general': self._create_general_handler()
        }
        self.logger = logging.getLogger(__name__)
    
    def _create_gjb438c_handler(self) -> StructuredOutputHandler:
        """创建GJB438C标准文档处理器"""
        return StructuredOutputHandler(
            output_model=GJB438CDocument,
            strategy=ToolStrategy(),  # 使用工具策略确保格式严格
            strict_mode=True,        # 启用严格模式
            retry_attempts=3,        # 失败重试次数
            validation_rules=[
                self._validate_gjb438c_structure,
                self._validate_required_sections
            ]
        )
    
    def _create_iso_handler(self) -> StructuredOutputHandler:
        """创建ISO标准文档处理器"""
        # 定义ISO文档模型
        class ISODocument(BaseModel):
            document_id: str = Field(description="文档ID")
            title: str = Field(description="文档标题")
            iso_standard: str = Field(description="ISO标准号")
            sections: List[DocumentSection] = Field(description="文档章节")
            metadata: Dict[str, Any] = Field(default={}, description="元数据")
        
        return StructuredOutputHandler(
            output_model=ISODocument,
            strategy=ProviderStrategy(),  # 使用提供商策略
            strict_mode=True,
            retry_attempts=3
        )
    
    def _create_general_handler(self) -> StructuredOutputHandler:
        """创建通用文档处理器"""
        class GeneralDocument(BaseModel):
            title: str = Field(description="文档标题")
            content: str = Field(description="文档内容")
            sections: List[DocumentSection] = Field(description="文档章节")
            metadata: Dict[str, Any] = Field(default={}, description="元数据")
        
        return StructuredOutputHandler(
            output_model=GeneralDocument,
            strategy=AutoStrategy(),  # 使用自动策略
            strict_mode=False,        # 通用文档不需要严格模式
            retry_attempts=2
        )
    
    def process_output(self, content: str, standard: str, **kwargs) -> Dict[str, Any]:
        """处理结构化输出"""
        handler = self.handlers.get(standard, self.handlers['general'])
        
        try:
            result = handler.parse(content, **kwargs)
            
            # 额外的后处理
            processed_result = self._post_process_result(result, standard)
            
            self.logger.info(f"结构化输出处理成功，标准: {standard}")
            
            return {
                'success': True,
                'result': processed_result,
                'standard': standard,
                'processed_at': datetime.now().isoformat()
            }
        
        except Exception as e:
            self.logger.error(f"结构化输出处理失败: {str(e)}")
            
            return {
                'success': False,
                'error': str(e),
                'standard': standard,
                'fallback_result': self._create_fallback_result(content, standard)
            }
    
    def _validate_gjb438c_structure(self, document: Dict) -> bool:
        """验证GJB438C文档结构"""
        required_sections = [
            "1. 范围",
            "2. 规范性引用文件",
            "3. 术语和定义",
            "4. 需求规格说明"
        ]
        
        document_sections = [section.get('title', '') for section in document.get('sections', [])]
        
        for required_section in required_sections:
            if not any(required_section in section for section in document_sections):
                return False
        
        return True
    
    def _validate_required_sections(self, document: Dict) -> bool:
        """验证必需章节"""
        # 检查是否有至少一个章节
        return len(document.get('sections', [])) > 0
    
    def _post_process_result(self, result: Dict, standard: str) -> Dict:
        """后处理结果"""
        # 添加处理时间戳
        result['processed_at'] = datetime.now().isoformat()
        
        # 添加标准特定信息
        if standard == 'gjb438c':
            result['compliance_status'] = 'compliant' if self._validate_gjb438c_structure(result) else 'non_compliant'
        
        return result
    
    def _create_fallback_result(self, content: str, standard: str) -> Dict:
        """创建回退结果"""
        return {
            'title': '文档生成结果',
            'content': content,
            'sections': [],
            'metadata': {
                'standard': standard,
                'fallback': True,
                'reason': '结构化输出失败，使用原始内容'
            }
        }
```

#### 14.3.3 人机交互管理器

```python
from langchain_v1.human_in_the_loop import HumanInTheLoopManager, DecisionType
from typing import Dict, List, Any, Optional, Callable
import json
from datetime import datetime

class LumoscribeHumanInTheLoopManager:
    """Lumoscribe AI人机交互管理器"""
    
    def __init__(self):
        self.hil_manager = HumanInTheLoopManager()
        self.pending_decisions = {}
        self.decision_handlers = {}
        self.logger = logging.getLogger(__name__)
        
        # 注册默认决策处理器
        self._register_default_handlers()
    
    def _register_default_handlers(self):
        """注册默认决策处理器"""
        # 文档审批决策
        self.register_decision_handler(
            'document_approval',
            self._handle_document_approval,
            DecisionType.APPROVAL,
            description="文档内容审批"
        )
        
        # 模板选择决策
        self.register_decision_handler(
            'template_selection',
            self._handle_template_selection,
            DecisionType.SELECTION,
            description="模板选择确认"
        )
        
        # 质量争议决策
        self.register_decision_handler(
            'quality_dispute',
            self._handle_quality_dispute,
            DecisionType.EDIT,
            description="质量争议处理"
        )
        
        # 敏感信息处理决策
        self.register_decision_handler(
            'sensitive_info',
            self._handle_sensitive_info,
            DecisionType.REVIEW,
            description="敏感信息处理"
        )
    
    def register_decision_handler(self, name: str, handler: Callable,
                               decision_type: DecisionType, description: str = ""):
        """注册决策处理器"""
        self.hil_manager.register_handler(
            name=name,
            handler=handler,
            decision_type=decision_type,
            description=description
        )
        self.decision_handlers[name] = {
            'handler': handler,
            'type': decision_type,
            'description': description
        }
        self.logger.info(f"决策处理器 {name} 已注册")
    
    def request_decision(self, decision_type: str, context: Dict[str, Any],
                       options: List[Dict] = None, timeout: int = 3600) -> str:
        """请求人工决策"""
        try:
            # 创建决策请求
            decision_id = self.hil_manager.create_request(
                decision_type=decision_type,
                context=context,
                options=options or [],
                timeout=timeout
            )
            
            # 生成决策描述
            description = self._generate_decision_description(decision_type, context, options)
            
            # 存储待处理决策
            self.pending_decisions[decision_id] = {
                'type': decision_type,
                'context': context,
                'options': options,
                'description': description,
                'created_at': datetime.now().isoformat(),
                'timeout': timeout
            }
            
            self.logger.info(f"已请求人工决策: {decision_id}, 类型: {decision_type}")
            
            return decision_id
        
        except Exception as e:
            self.logger.error(f"请求人工决策失败: {str(e)}")
            raise
    
    def get_pending_decisions(self) -> List[Dict]:
        """获取待处理决策列表"""
        return [
            {
                'decision_id': decision_id,
                'type': info['type'],
                'description': info['description'],
                'created_at': info['created_at'],
                'timeout': info['timeout']
            }
            for decision_id, info in self.pending_decisions.items()
        ]
    
    def submit_decision(self, decision_id: str, decision: str,
                      comment: str = None) -> Dict[str, Any]:
        """提交人工决策"""
        try:
            if decision_id not in self.pending_decisions:
                raise ValueError(f"决策ID不存在: {decision_id}")
            
            # 处理决策
            result = self.hil_manager.process_decision(
                decision_id=decision_id,
                decision=decision,
                comment=comment
            )
            
            # 移除待处理决策
            del self.pending_decisions[decision_id]
            
            self.logger.info(f"决策已处理: {decision_id}, 结果: {decision}")
            
            return {
                'success': True,
                'decision_id': decision_id,
                'result': result,
                'processed_at': datetime.now().isoformat()
            }
        
        except Exception as e:
            self.logger.error(f"处理决策失败: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'decision_id': decision_id
            }
    
    def _handle_document_approval(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """处理文档审批决策"""
        document_content = context.get('document_content', '')
        project_info = context.get('project_info', {})
        
        # 生成审批描述
        approval_description = f"""
        项目: {project_info.get('project_name', '未知')}
        标准: {project_info.get('industry_standard', '未知')}
        
        请审批以下文档内容是否符合要求：
        
        {document_content[:1000]}...
        """
        
        return {
            'description': approval_description,
            'options': [
                {'value': 'approve', 'label': '批准'},
                {'value': 'reject', 'label': '拒绝'},
                {'value': 'request_changes', 'label': '要求修改'}
            ],
            'default_option': 'approve'
        }
    
    def _handle_template_selection(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """处理模板选择决策"""
        project_info = context.get('project_info', {})
        candidate_templates = context.get('candidate_templates', [])
        
        # 生成选择描述
        selection_description = f"""
        项目: {project_info.get('project_name', '未知')}
        领域: {project_info.get('domain', '未知')}
        
        系统检测到多个可能的模板，请选择最合适的模板：
        """
        
        options = []
        for template in candidate_templates:
            options.append({
                'value': template.get('id', ''),
                'label': f"{template.get('name', '')} ({template.get('category', '')})"
            })
        
        return {
            'description': selection_description,
            'options': options,
            'default_option': options[0]['value'] if options else ''
        }
    
    def _handle_quality_dispute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """处理质量争议决策"""
        quality_issues = context.get('quality_issues', [])
        document_content = context.get('document_content', '')
        
        # 生成争议描述
        dispute_description = f"""
        质量检查发现以下问题：
        
        {chr(10).join(f"- {issue}" for issue in quality_issues)}
        
        文档内容预览：
        {document_content[:500]}...
        
        请选择处理方式：
        """
        
        return {
            'description': dispute_description,
            'options': [
                {'value': 'auto_fix', 'label': '自动修复'},
                {'value': 'manual_edit', 'label': '手动编辑'},
                {'value': 'ignore', 'label': '忽略问题'},
                {'value': 'regenerate', 'label': '重新生成'}
            ],
            'default_option': 'auto_fix'
        }
    
    def _handle_sensitive_info(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """处理敏感信息决策"""
        sensitive_content = context.get('sensitive_content', [])
        document_content = context.get('document_content', '')
        
        # 生成敏感信息描述
        sensitive_description = f"""
        检测到可能的敏感信息：
        
        {chr(10).join(f"- {info}" for info in sensitive_content)}
        
        文档内容预览：
        {document_content[:500]}...
        
        请选择处理方式：
        """
        
        return {
            'description': sensitive_description,
            'options': [
                {'value': 'redact', 'label': '脱敏处理'},
                {'value': 'review', 'label': '人工审核'},
                {'value': 'keep', 'label': '保留原样'},
                {'value': 'remove', 'label': '删除内容'}
            ],
            'default_option': 'redact'
        }
    
    def _generate_decision_description(self, decision_type: str, context: Dict[str, Any],
                                   options: List[Dict]) -> str:
        """生成决策描述"""
        handler_info = self.decision_handlers.get(decision_type)
        if handler_info:
            return handler_info['description']
        
        return f"需要人工决策: {decision_type}"
```

### 14.4 LangChain 1.0工具调用增强

#### 14.4.1 工具调用管理器

```python
from langchain_v1.tools import Tool, ToolRegistry
from langchain_v1.tools.enhanced_calling import EnhancedToolCaller
from typing import Dict, List, Any, Optional, Callable
import asyncio
from concurrent.futures import ThreadPoolExecutor, as_completed

class LumoscribeToolManager:
    """Lumoscribe AI工具管理器"""
    
    def __init__(self):
        self.tool_registry = ToolRegistry()
        self.enhanced_caller = EnhancedToolCaller()
        self.registered_tools = {}
        self.logger = logging.getLogger(__name__)
        
        # 注册默认工具
        self._register_default_tools()
    
    def _register_default_tools(self):
        """注册默认工具"""
        # OCR工具
        self.register_tool(
            "ocr_extract_text",
            self._ocr_extract_text_tool,
            description="从图像或PDF中提取文本",
            parameters={
                "file_path": {"type": "string", "description": "文件路径"},
                "processing_type": {"type": "string", "description": "处理类型", "default": "auto"}
            }
        )
        
        # 知识库检索工具
        self.register_tool(
            "knowledge_search",
            self._knowledge_search_tool,
            description="在知识库中搜索相关内容",
            parameters={
                "query": {"type": "string", "description": "搜索查询"},
                "top_k": {"type": "integer", "description": "返回结果数量", "default": 5}
            }
        )
        
        # 模板解析工具
        self.register_tool(
            "template_parse",
            self._template_parse_tool,
            description="解析文档模板",
            parameters={
                "template_file": {"type": "string", "description": "模板文件路径"},
                "industry_standard": {"type": "string", "description": "行业标准"}
            }
        )
        
        # 质量检查工具
        self.register_tool(
            "quality_check",
            self._quality_check_tool,
            description="检查文档质量",
            parameters={
                "document_content": {"type": "string", "description": "文档内容"},
                "standard": {"type": "string", "description": "文档标准"}
            }
        )
    
    def register_tool(self, name: str, func: Callable, description: str,
                     parameters: Dict[str, Any]):
        """注册工具"""
        tool = Tool(
            name=name,
            func=func,
            description=description,
            parameters=parameters
        )
        
        self.tool_registry.register(tool)
        self.registered_tools[name] = tool
        
        self.logger.info(f"工具 {name} 已注册")
    
    def call_tool(self, tool_name: str, **kwargs) -> Dict[str, Any]:
        """调用单个工具"""
        try:
            if tool_name not in self.registered_tools:
                raise ValueError(f"工具不存在: {tool_name}")
            
            # 使用增强的工具调用
            result = self.enhanced_caller.call(
                tool_name=tool_name,
                **kwargs
            )
            
            self.logger.info(f"工具 {tool_name} 调用成功")
            
            return {
                'success': True,
                'result': result,
                'tool_name': tool_name,
                'called_at': datetime.now().isoformat()
            }
        
        except Exception as e:
            self.logger.error(f"工具 {tool_name} 调用失败: {str(e)}")
            
            return {
                'success': False,
                'error': str(e),
                'tool_name': tool_name,
                'called_at': datetime.now().isoformat()
            }
    
    def call_tools_parallel(self, tool_calls: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """并行调用多个工具"""
        results = []
        
        with ThreadPoolExecutor(max_workers=4) as executor:
            # 提交所有工具调用任务
            future_to_call = {
                executor.submit(
                    self.call_tool,
                    call['tool_name'],
                    **call.get('parameters', {})
                ): call for call in tool_calls
            }
            
            # 收集结果
            for future in as_completed(future_to_call):
                call = future_to_call[future]
                try:
                    result = future.result(timeout=60)  # 60秒超时
                    results.append(result)
                except Exception as e:
                    self.logger.error(f"并行工具调用失败: {str(e)}")
                    results.append({
                        'success': False,
                        'error': str(e),
                        'tool_name': call.get('tool_name', 'unknown'),
                        'called_at': datetime.now().isoformat()
                    })
        
        return results
    
    def _ocr_extract_text_tool(self, file_path: str, processing_type: str = "auto") -> Dict[str, Any]:
        """OCR文本提取工具"""
        # 这里应该调用实际的OCR服务
        # 简化版本，返回模拟结果
        return {
            'text': f"从文件 {file_path} 提取的文本内容...",
            'processing_type': processing_type,
            'confidence': 0.95
        }
    
    def _knowledge_search_tool(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        """知识库搜索工具"""
        # 这里应该调用实际的知识库搜索服务
        # 简化版本，返回模拟结果
        return {
            'query': query,
            'results': [
                {
                    'content': f"与查询 '{query}' 相关的知识内容 {i+1}",
                    'score': 0.9 - i * 0.1,
                    'source': f'knowledge_doc_{i+1}'
                }
                for i in range(min(top_k, 3))
            ],
            'total_found': 10
        }
    
    def _template_parse_tool(self, template_file: str, industry_standard: str) -> Dict[str, Any]:
        """模板解析工具"""
        # 这里应该调用实际的模板解析服务
        # 简化版本，返回模拟结果
        return {
            'template_file': template_file,
            'industry_standard': industry_standard,
            'structure': {
                'headings': [
                    {'title': '1. 范围', 'level': 1},
                    {'title': '2. 规范性引用文件', 'level': 1},
                    {'title': '3. 术语和定义', 'level': 1}
                ]
            },
            'placeholders': [
                {'name': '项目名称', 'type': 'text'},
                {'name': '版本', 'type': 'text'}
            ]
        }
    
    def _quality_check_tool(self, document_content: str, standard: str) -> Dict[str, Any]:
        """质量检查工具"""
        # 这里应该调用实际的质量检查服务
        # 简化版本，返回模拟结果
        return {
            'document_content': document_content[:100] + '...',
            'standard': standard,
            'quality_score': 0.85,
            'issues': [
                '建议增加更多技术细节',
                '部分章节内容过短'
            ],
            'suggestions': [
                '补充技术实现细节',
                '扩展章节内容'
            ]
        }
```

### 14.5 LangChain 1.0状态管理

#### 14.5.1 状态管理器

```python
from langchain_v1.state_management import StateManager, StateSchema
from typing import Dict, List, Any, Optional, Union
import json
from datetime import datetime
import uuid

class DocumentGenerationState(StateSchema):
    """文档生成状态模式"""
    task_id: str
    template_id: str
    project_info: Dict[str, Any]
    current_section: int
    total_sections: int
    generated_content: Dict[str, Any]
    quality_scores: Dict[str, float]
    processing_status: str
    created_at: str
    updated_at: str

class LumoscribeStateManager:
    """Lumoscribe AI状态管理器"""
    
    def __init__(self, storage_path: str = "./states"):
        self.state_manager = StateManager(storage_path=storage_path)
        self.active_states = {}
        self.logger = logging.getLogger(__name__)
    
    def create_state(self, task_id: str, template_id: str,
                    project_info: Dict[str, Any]) -> str:
        """创建新状态"""
        state_id = str(uuid.uuid4())
        
        state = DocumentGenerationState(
            task_id=task_id,
            template_id=template_id,
            project_info=project_info,
            current_section=0,
            total_sections=0,
            generated_content={},
            quality_scores={},
            processing_status='initialized',
            created_at=datetime.now().isoformat(),
            updated_at=datetime.now().isoformat()
        )
        
        # 保存状态
        self.state_manager.save(state_id, state)
        self.active_states[state_id] = state
        
        self.logger.info(f"状态已创建: {state_id}")
        
        return state_id
    
    def get_state(self, state_id: str) -> Optional[DocumentGenerationState]:
        """获取状态"""
        # 先从内存中获取
        if state_id in self.active_states:
            return self.active_states[state_id]
        
        # 从存储中获取
        state = self.state_manager.load(state_id, DocumentGenerationState)
        if state:
            self.active_states[state_id] = state
        
        return state
    
    def update_state(self, state_id: str, **kwargs) -> bool:
        """更新状态"""
        state = self.get_state(state_id)
        if not state:
            return False
        
        # 更新字段
        for key, value in kwargs.items():
            if hasattr(state, key):
                setattr(state, key, value)
        
        # 更新时间戳
        state.updated_at = datetime.now().isoformat()
        
        # 保存状态
        self.state_manager.save(state_id, state)
        self.active_states[state_id] = state
        
        self.logger.debug(f"状态已更新: {state_id}")
        
        return True
    
    def delete_state(self, state_id: str) -> bool:
        """删除状态"""
        try:
            # 从内存中删除
            if state_id in self.active_states:
                del self.active_states[state_id]
            
            # 从存储中删除
            self.state_manager.delete(state_id)
            
            self.logger.info(f"状态已删除: {state_id}")
            
            return True
        
        except Exception as e:
            self.logger.error(f"删除状态失败: {str(e)}")
            return False
    
    def list_active_states(self) -> List[Dict[str, Any]]:
        """列出活跃状态"""
        return [
            {
                'state_id': state_id,
                'task_id': state.task_id,
                'template_id': state.template_id,
                'processing_status': state.processing_status,
                'created_at': state.created_at,
                'updated_at': state.updated_at
            }
            for state_id, state in self.active_states.items()
        ]
    
    def checkpoint_state(self, state_id: str, checkpoint_name: str) -> bool:
        """创建状态检查点"""
        try:
            state = self.get_state(state_id)
            if not state:
                return False
            
            # 创建检查点
            self.state_manager.create_checkpoint(
                state_id=state_id,
                checkpoint_name=checkpoint_name,
                state=state
            )
            
            self.logger.info(f"状态检查点已创建: {state_id}/{checkpoint_name}")
            
            return True
        
        except Exception as e:
            self.logger.error(f"创建状态检查点失败: {str(e)}")
            return False
    
    def restore_state(self, state_id: str, checkpoint_name: str) -> bool:
        """恢复状态检查点"""
        try:
            # 恢复检查点
            state = self.state_manager.restore_checkpoint(
                state_id=state_id,
                checkpoint_name=checkpoint_name,
                state_schema=DocumentGenerationState
            )
            
            if state:
                self.active_states[state_id] = state
                self.logger.info(f"状态已恢复: {state_id}/{checkpoint_name}")
                return True
            
            return False
        
        except Exception as e:
            self.logger.error(f"恢复状态检查点失败: {str(e)}")
            return False
```

### 14.6 LangChain 1.0集成API接口

```http
POST /api/v1/langchain/middleware/register
Content-Type: application/json

{
  "name": "custom_middleware",
  "hook": "before_model",
  "priority": 10,
  "config": {
    "enabled": true,
    "parameters": {}
  }
}

响应格式:
{
  "success": true,
  "middleware_id": "middleware-123456",
  "registered_at": "2025-10-29T14:30:00Z"
}

POST /api/v1/langchain/structured-output/process
Content-Type: application/json

{
  "content": "生成的文档内容...",
  "standard": "gjb438c",
  "strict_mode": true,
  "retry_attempts": 3
}

响应格式:
{
  "success": true,
  "result": {
    "document_id": "doc-123456",
    "title": "软件需求规格说明书",
    "sections": [...],
    "metadata": {...}
  },
  "standard": "gjb438c",
  "processed_at": "2025-10-29T14:30:00Z"
}

POST /api/v1/langchain/hil/request-decision
Content-Type: application/json

{
  "decision_type": "document_approval",
  "context": {
    "document_content": "文档内容...",
    "project_info": {
      "project_name": "智能文档生成系统",
      "industry_standard": "GJB438C"
    }
  },
  "timeout": 3600
}

响应格式:
{
  "success": true,
  "decision_id": "decision-123456",
  "description": "请审批以下文档内容是否符合要求...",
  "options": [
    {"value": "approve", "label": "批准"},
    {"value": "reject", "label": "拒绝"},
    {"value": "request_changes", "label": "要求修改"}
  ],
  "created_at": "2025-10-29T14:30:00Z"
}

POST /api/v1/langchain/hil/submit-decision
Content-Type: application/json

{
  "decision_id": "decision-123456",
  "decision": "approve",
  "comment": "文档内容符合要求，批准通过"
}

响应格式:
{
  "success": true,
  "decision_id": "decision-123456",
  "result": {
    "approved": true,
    "processed_by": "user-123",
    "processed_at": "2025-10-29T14:35:00Z"
  }
}

POST /api/v1/langchain/tools/call
Content-Type: application/json

{
  "tool_name": "ocr_extract_text",
  "parameters": {
    "file_path": "/path/to/document.pdf",
    "processing_type": "auto"
  }
}

响应格式:
{
  "success": true,
  "result": {
    "text": "提取的文本内容...",
    "processing_type": "auto",
    "confidence": 0.95
  },
  "tool_name": "ocr_extract_text",
  "called_at": "2025-10-29T14:30:00Z"
}

POST /api/v1/langchain/tools/call-parallel
Content-Type: application/json

{
  "tool_calls": [
    {
      "tool_name": "ocr_extract_text",
      "parameters": {
        "file_path": "/path/to/doc1.pdf"
      }
    },
    {
      "tool_name": "knowledge_search",
      "parameters": {
        "query": "GJB438C标准要求",
        "top_k": 5
      }
    }
  ]
}

响应格式:
{
  "success": true,
  "results": [
    {
      "success": true,
      "result": {
        "text": "提取的文本内容..."
      },
      "tool_name": "ocr_extract_text"
    },
    {
      "success": true,
      "result": {
        "query": "GJB438C标准要求",
        "results": [...]
      },
      "tool_name": "knowledge_search"
    }
  ]
}

POST /api/v1/langchain/state/create
Content-Type: application/json

{
  "task_id": "task-123456",
  "template_id": "gjb438c-software-requirements",
  "project_info": {
    "project_name": "智能文档生成系统",
    "project_code": "IDGS-2025-001",
    "industry_standard": "GJB438C"
  }
}

响应格式:
{
  "success": true,
  "state_id": "state-123456",
  "created_at": "2025-10-29T14:30:00Z"
}

GET /api/v1/langchain/state/{state_id}
响应格式:
{
  "success": true,
  "state": {
    "task_id": "task-123456",
    "template_id": "gjb438c-software-requirements",
    "current_section": 3,
    "total_sections": 10,
    "processing_status": "generating",
    "created_at": "2025-10-29T14:30:00Z",
    "updated_at": "2025-10-29T14:35:00Z"
  }
}

PUT /api/v1/langchain/state/{state_id}
Content-Type: application/json

{
  "current_section": 4,
  "processing_status": "generating",
  "generated_content": {
    "section_3": "第三章内容..."
  }
}

响应格式:
{
  "success": true,
  "updated_at": "2025-10-29T14:36:00Z"
}

POST /api/v1/langchain/state/{state_id}/checkpoint
Content-Type: application/json

{
  "checkpoint_name": "before_quality_check"
}

响应格式:
{
  "success": true,
  "checkpoint_name": "before_quality_check",
  "created_at": "2025-10-29T14:37:00Z"
}
```

### 14.7 LangChain 1.0集成配置

```python
# langchain_config.py
LANGCHAIN_CONFIG = {
    "middleware": {
        "enabled": True,
        "default_middlewares": [
            "ocr_enhancement",
            "quality_control",
            "project_info_management",
            "knowledge_retrieval"
        ],
        "custom_middlewares": {},
        "execution_order": "priority"  # priority, registration
    },
    "structured_output": {
        "enabled": True,
        "default_strategy": "auto",  # auto, tool, provider
        "strict_mode": False,
        "retry_attempts": 3,
        "validation_enabled": True,
        "fallback_to_raw": True
    },
    "human_in_the_loop": {
        "enabled": True,
        "default_timeout": 3600,  # 1小时
        "auto_approve_threshold": 0.9,
        "decision_handlers": [
            "document_approval",
            "template_selection",
            "quality_dispute",
            "sensitive_info"
        ],
        "batch_decisions": True
    },
    "tool_calling": {
        "enabled": True,
        "parallel_execution": True,
        "max_workers": 4,
        "timeout": 60,
        "retry_failed_calls": True,
        "max_retries": 3,
        "tool_cache_enabled": True
    },
    "state_management": {
        "enabled": True,
        "storage_path": "./states",
        "auto_checkpoint": True,
        "checkpoint_interval": 300,  # 5分钟
        "max_checkpoints": 10,
        "state_ttl": 86400  # 24小时
    }
}

# 性能优化配置
LANGCHAIN_PERFORMANCE_CONFIG = {
    "middleware": {
        "async_execution": True,
        "middleware_timeout": 30,
        "error_handling": "graceful"  # strict, graceful
    },
    "structured_output": {
        "batch_processing": True,
        "batch_size": 10,
        "parallel_validation": True
    },
    "human_in_the_loop": {
        "decision_queue_size": 100,
        "decision_worker_threads": 2,
        "decision_cache_ttl": 3600
    },
    "tool_calling": {
        "tool_result_cache": True,
        "cache_ttl": 1800,  # 30分钟
        "parallel_tool_calls": True,
        "tool_call_timeout": 120
    },
    "state_management": {
        "state_compression": True,
        "compression_level": 6,
        "async_state_operations": True,
        "state_backup_interval": 3600  # 1小时
    }
}
```

### 14.8 LangChain 1.0集成优势总结

1. **中间件系统优势**：
   - 提供灵活的扩展机制，支持自定义业务逻辑
   - 实现OCR增强、质量控制等功能的模块化集成
   - 支持优先级和执行顺序控制，确保处理流程的可控性

2. **结构化输出优势**：
   - 确保生成文档符合GJB438C等标准格式要求
   - 提供多种策略适应不同场景需求
   - 自动验证和错误处理，提高系统稳定性

3. **人机交互优势**：
   - 支持复杂文档审批流程，确保文档质量
   - 提供灵活的决策机制，适应不同业务场景
   - 批量处理能力，提高工作效率

4. **工具调用增强优势**：
   - 并行执行提高处理效率
   - 动态工具注册支持系统扩展
   - 错误处理和重试机制提高可靠性

5. **状态管理优势**：
   - 支持长文档生成的分段处理
   - 检查点机制支持中断恢复
   - 状态持久化确保数据安全

### 14.9 部署和监控建议

#### 14.9.1 部署建议
- **资源分配**：LangChain 1.0集成需要额外内存和CPU资源，建议增加20%资源配额
- **依赖管理**：确保LangChain 1.0及其依赖包正确安装和版本兼容
- **配置管理**：使用集中配置管理，支持动态调整参数

#### 14.9.2 监控指标
- **中间件性能**：监控各中间件执行时间和成功率
- **结构化输出质量**：跟踪格式合规率和错误率
- **人机交互效率**：监控决策处理时间和积压情况
- **工具调用性能**：跟踪工具调用成功率和响应时间
- **状态管理健康度**：监控状态存储和恢复性能

通过LangChain 1.0的深度集成，Lumoscribe AI将获得更强大的文档生成能力、更灵活的扩展机制和更可靠的质量保证，为用户提供更优质的智能文档自动化生成服务。
