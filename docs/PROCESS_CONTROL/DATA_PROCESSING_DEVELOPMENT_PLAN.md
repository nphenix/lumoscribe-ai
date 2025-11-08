# Lumoscribe AI 数据处理与知识库建设开发计划

## 修订记录

| 版本 | 日期 | 作者 | 描述 |
|------|------|------|------|
| 1.0 | 2025-11-02 | 技术经理 | 初始版本，基于DDS_数据处理与知识库建设文档制定开发计划 |

---

## 1. 项目概述

### 1.1 项目背景

基于《DDS_数据处理与知识库建设》和《DDS_索引设计与实现》详细设计文档，制定Lumoscribe AI平台数据处理与知识库建设的实施开发计划。本项目采用"Unstructured + LlamaIndex + LangChain 1.0"三层架构，构建企业级文档处理和智能知识库系统。存储层采用"向量数据库 + SQLite"的简化架构，专注于语义检索和简单关系管理。

### 1.2 项目目标

- **核心目标**：实现多格式文档的智能处理和知识库建设
- **技术目标**：构建完整的索引管理系统和语义检索能力
- **业务目标**：为后续的文档生成、质量控制等模块提供数据基础

### 1.3 技术架构

```mermaid
graph TB
    subgraph 文档输入层
        A[PDF文档]
        B[Word文档]
        C[Excel文档]
        D[PPT文档]
        E[CSV文档]
        F[图像文档]
    end
    
    subgraph Unstructured直接处理层
        G[文档类型检测]
        H[结构化文档处理]
        I[扫描文档处理]
        J[Unstructured原生分块]
    end
    
    subgraph 知识处理层
        K[文档清洗]
        L[向量化处理]
        M[实体关系提取]
    end
    
    subgraph 存储层
        N[向量数据库 + 元数据]
        O[SQLite关系数据库]
        P[对象存储]
    end
    
    subgraph 索引层
        Q[向量索引]
        R[全文索引]
        S[元数据索引]
    end
    
    subgraph 查询层
        T[混合查询]
        U[结果融合]
        V[智能回答]
    end
    
    A --> G
    B --> G
    C --> G
    D --> G
    E --> G
    F --> G
    
    G --> H
    G --> I
    H --> J
    I --> J
    J --> K
    K --> L
    K --> M
    
    L --> N
    M --> N
    M --> O
    J --> P
    
    N --> Q
    O --> R
    O --> S
    
    Q --> T
    R --> T
    S --> T
    T --> U
    U --> V
```

---

## 2. 开发阶段规划

### 2.1 阶段概览

| 阶段 | 时间 | 主要目标 | 关键交付物 | 技术重点 |
|------|------|----------|----------|----------|
| 第一阶段 | 1周 | 环境准备与依赖安装 | 开发环境、依赖库 | Unstructured、LlamaIndex集成 |
| 第二阶段 | 2周 | 文档处理核心模块 | 4个核心处理器 | Unstructured原生处理 |
| 第三阶段 | 2周 | 知识库存储与索引 | 存储架构、语义检索 | 向量数据库、SQLite集成 |
| 第四阶段 | 2周 | 索引管理系统 | 3类索引管理器 | 混合查询、性能优化 |
| 第五阶段 | 1周 | 系统集成与优化 | 标准化接口、性能优化 | 系统集成、缓存策略 |
| 第六阶段 | 1周 | 测试与部署 | 测试覆盖、部署准备 | 质量保证、监控 |

### 2.2 里程碑规划

- **M1**: 环境准备完成 (第1周)
- **M2**: 文档处理核心完成 (第3周)
- **M3**: 知识库存储完成 (第5周)
- **M4**: 索引系统完成 (第7周)
- **M5**: 系统集成完成 (第8周)
- **M6**: 测试部署完成 (第9周)

### 2.3 关键质量验证点

基于向量化与建索引的技术依赖关系，设置以下关键验证点：

- **V1**: 向量化质量验证 (第5周) - 完成向量化后进行Embedding质量评估
- **V2**: 索引性能基准测试 (第7周) - 完成索引构建后进行查询性能测试
- **V3**: 混合查询集成验证 (第8周) - 验证向量化和索引的协同效果

---

## 3. 详细开发任务

### 3.1 第一阶段：环境准备与依赖安装 (1周)

#### 3.1.1 任务清单

- [ ] 安装Unstructured依赖库
- [ ] 安装LlamaIndex依赖库
- [ ] 配置向量数据库环境
- [ ] 验证现有LangChain 1.0集成
- [ ] 准备测试数据集

#### 3.1.2 具体实施

**依赖安装脚本**：
```bash
# 安装核心依赖
pip install unstructured
pip install llama-index
pip install llama-index-embeddings-langchain
pip install llama-index-llms-langchain
pip install llama-index-vector-stores-chroma

# 安装CLI增强库
pip install rich          # 美观输出、进度条、表格、颜色编码
pip install questionary   # 交互式用户界面（选择、输入、确认）
pip install typer[all]    # 轻量级命令行参数处理

# 验证安装
python -c "import unstructured; print('Unstructured OK')"
python -c "import llama_index; print('LlamaIndex OK')"
python -c "import langchain_core; print('LangChain 1.0 OK')"
python -c "import rich; print('Rich OK')"
python -c "import questionary; print('Questionary OK')"
python -c "import typer; print('Typer OK')"
```

**环境配置**：
- 配置sqlite-vss向量数据库
- 设置OpenAI API密钥
- 验证LangChain 1.0集成
- 准备测试文档（PDF、Word、Excel各5个）

### 3.2 第二阶段：文档处理核心模块实现 (2周)

#### 3.2.1 Unstructured直接处理架构设计

**设计理念**：将Unstructured作为直接处理引擎，而非LangChain的Tool，充分发挥Unstructured在ETL阶段的原生能力，LangChain专注于查询处理和结果整合。

**架构优势**：
- **处理效率提升**：消除Tool封装带来的额外开销，直接处理提高效率
- **信息完整性**：保持文档原始结构和元数据，减少信息损失
- **系统简化**：架构更加清晰，职责分离明确
- **MVP聚焦**：专注于核心功能，避免过度设计
- **技术栈优化**：充分利用Unstructured原生能力，减少重复开发

#### 3.2.2 DocumentTypeDetector实现

**文件路径**：`lumoscribe-ai/core/document_processing/document_type_detector.py`

**核心功能**：
- 基于Unstructured的能力，自动检测文档格式和类型
- 将文档分为结构化文档和扫描文档两大类
- 根据文档类型推荐最优处理策略
- 提取文档的基本元数据信息

**代码框架**：
```python
class DocumentTypeDetector:
    def __init__(self):
        self.structured_formats = ['docx', 'xlsx', 'pptx', 'csv']
        self.scanned_formats = ['pdf', 'jpg', 'png', 'tiff', 'jpeg']
    
    def detect_type(self, file_path: str) -> dict:
        """检测文档类型和处理策略"""
        import os
        from unstructured.partition.auto import partition
        
        # 获取文件扩展名
        file_ext = os.path.splitext(file_path)[1].lower().lstrip('.')
        
        # 检测文档类型
        if file_ext in self.structured_formats:
            doc_type = "structured"
            strategy = "fast"
        elif file_ext in self.scanned_formats:
            doc_type = "scanned"
            strategy = "hi_res"
        else:
            # 使用Unstructured自动检测
            try:
                elements = partition(filename=file_path, strategy="auto")
                doc_type = "structured" if elements else "scanned"
                strategy = "auto"
            except Exception:
                doc_type = "scanned"
                strategy = "hi_res"
        
        return {
            "file_path": file_path,
            "file_extension": file_ext,
            "document_type": doc_type,
            "recommended_strategy": strategy,
            "processing_hints": self.get_processing_hints(doc_type, file_ext)
        }
    
    def get_processing_hints(self, doc_type: str, file_ext: str) -> dict:
        """获取处理提示"""
        hints = {}
        
        if doc_type == "structured":
            hints.update({
                "use_ocr": False,
                "infer_table_structure": True,
                "extract_images": False
            })
        else:  # scanned
            hints.update({
                "use_ocr": True,
                "ocr_languages": ["chi_sim", "eng"],
                "infer_table_structure": True,
                "extract_images": True
            })
        
        # 格式特定提示
        if file_ext == 'xlsx':
            hints["include_sheet_names"] = True
        elif file_ext == 'pptx':
            hints["extract_slide_notes"] = True
        elif file_ext in ['jpg', 'png', 'jpeg']:
            hints["image_enhancement"] = True
        
        return hints
```

#### 3.2.3 StructuredDocumentProcessor实现

**文件路径**：`lumoscribe-ai/core/document_processing/structured_processor.py`

**核心功能**：
- 基于Unstructured的原生能力，直接处理Word、Excel、PPT等结构化文档
- 使用Unstructured相应的partition函数直接解析文档
- 完整保留文档的原始结构和层次关系
- 提取丰富的元数据信息，包括坐标、页面等
- 自动识别和提取文档中的表格结构

**代码框架**：
```python
class StructuredDocumentProcessor:
    def __init__(self):
        self.processors = {
            'docx': self.process_docx,
            'xlsx': self.process_xlsx,
            'pptx': self.process_pptx,
            'csv': self.process_csv
        }
    
    async def process_document(self, file_path: str, options: dict = None) -> dict:
        """处理结构化文档"""
        import os
        file_ext = os.path.splitext(file_path)[1].lower().lstrip('.')
        
        if file_ext not in self.processors:
            raise ValueError(f"Unsupported structured format: {file_ext}")
        
        processor = self.processors[file_ext]
        return await processor(file_path, options or {})
    
    async def process_docx(self, file_path: str, options: dict) -> dict:
        """处理Word文档"""
        from unstructured.partition.docx import partition_docx
        
        elements = partition_docx(
            filename=file_path,
            include_metadata=True,
            infer_table_structure=options.get('infer_table_structure', True)
        )
        
        return {
            "elements": elements,
            "element_count": len(elements),
            "element_types": list(set(el.category for el in elements)),
            "document_type": "word",
            "processing_strategy": "direct"
        }
    
    async def process_xlsx(self, file_path: str, options: dict) -> dict:
        """处理Excel文档"""
        from unstructured.partition.xlsx import partition_xlsx
        
        elements = partition_xlsx(
            filename=file_path,
            include_metadata=True,
            include_header=options.get('include_header', True)
        )
        
        return {
            "elements": elements,
            "element_count": len(elements),
            "element_types": list(set(el.category for el in elements)),
            "document_type": "excel",
            "processing_strategy": "direct"
        }
    
    async def process_pptx(self, file_path: str, options: dict) -> dict:
        """处理PowerPoint文档"""
        from unstructured.partition.pptx import partition_pptx
        
        elements = partition_pptx(
            filename=file_path,
            include_metadata=True
        )
        
        return {
            "elements": elements,
            "element_count": len(elements),
            "element_types": list(set(el.category for el in elements)),
            "document_type": "powerpoint",
            "processing_strategy": "direct"
        }
```

#### 3.2.4 ScannedDocumentProcessor实现

**文件路径**：`lumoscribe-ai/core/document_processing/scanned_processor.py`

**核心功能**：
- 基于Unstructured的OCR能力，处理扫描PDF和图片文档
- 使用Unstructured的高精度OCR处理
- 支持中英文等多种语言的OCR识别
- 分析文档的版面结构和布局
- 识别扫描文档中的表格结构
- 自动优化图像质量提高识别精度

**代码框架**：
```python
class ScannedDocumentProcessor:
    def __init__(self):
        self.ocr_languages = ["chi_sim", "eng"]
        self.image_formats = ['jpg', 'jpeg', 'png', 'tiff', 'bmp']
    
    async def process_document(self, file_path: str, options: dict = None) -> dict:
        """处理扫描文档"""
        import os
        file_ext = os.path.splitext(file_path)[1].lower().lstrip('.')
        
        if file_ext in self.image_formats:
            return await self.process_image(file_path, options)
        elif file_ext == 'pdf':
            return await self.process_scanned_pdf(file_path, options)
        else:
            raise ValueError(f"Unsupported scanned format: {file_ext}")
    
    async def process_image(self, image_path: str, options: dict) -> dict:
        """处理图像文档"""
        from unstructured.partition.auto import partition
        
        elements = partition(
            filename=image_path,
            strategy="hi_res",
            ocr_languages=options.get('languages', self.ocr_languages),
            infer_table_structure=options.get('infer_table_structure', True),
            extract_image_block_to_payload=options.get('extract_images', False)
        )
        
        return {
            "elements": elements,
            "element_count": len(elements),
            "element_types": list(set(el.category for el in elements)),
            "document_type": "image",
            "processing_strategy": "ocr",
            "ocr_languages": options.get('languages', self.ocr_languages)
        }
    
    async def process_scanned_pdf(self, pdf_path: str, options: dict) -> dict:
        """处理扫描PDF文档"""
        from unstructured.partition.pdf import partition_pdf
        
        elements = partition_pdf(
            filename=pdf_path,
            strategy="hi_res",
            ocr_languages=options.get('languages', self.ocr_languages),
            infer_table_structure=options.get('infer_table_structure', True),
            extract_images_in_pdf=options.get('extract_images', True)
        )
        
        return {
            "elements": elements,
            "element_count": len(elements),
            "element_types": list(set(el.category for el in elements)),
            "document_type": "scanned_pdf",
            "processing_strategy": "ocr",
            "ocr_languages": options.get('languages', self.ocr_languages)
        }
```

#### 3.2.5 UnstructuredNativeChunker实现

**文件路径**：`lumoscribe-ai/core/document_processing/chunker.py`

**核心功能**：
- 使用Unstructured内置的分块能力，避免额外的分块处理
- 基于文档标题进行智能分块
- 按字符数进行简单分割
- 结合文档结构和语义边界进行分块
- 支持基于Token数量的自定义分块

**代码框架**：
```python
class UnstructuredNativeChunker:
    def __init__(self):
        self.chunking_strategies = {
            "title": self.chunk_by_title,
            "basic": self.chunk_by_basic,
            "semantic": self.chunk_by_semantic,
            "custom": self.chunk_by_custom
        }
    
    async def chunk_documents(self, elements, strategy: str = "title"):
        """基于Unstructured原生能力进行分块"""
        chunker = self.chunking_strategies.get(strategy, self.chunk_by_title)
        return chunker(elements)
    
    def chunk_by_title(self, elements):
        """基于标题的分块策略"""
        from unstructured.chunking.title import chunk_by_title
        
        return chunk_by_title(
            elements,
            max_characters=1500,
            new_after_n_chars=1000,
            combine_text_under_n_chars=500,
            multipage_sections=True,
            overlap=50
        )
    
    def chunk_by_basic(self, elements):
        """基础分块策略"""
        from unstructured.chunking.basic import chunk_elements
        
        return chunk_elements(
            elements,
            max_characters=1000,
            new_after_n_chars=800,
            overlap=50
        )
    
    def chunk_by_semantic(self, elements):
        """语义分块策略"""
        # 首先按标题分块，然后根据语义边界调整
        title_chunks = self.chunk_by_title(elements)
        return self.refine_semantic_chunks(title_chunks)
    
    def chunk_by_custom(self, elements, target_tokens: int = 512):
        """自定义分块策略"""
        # 基于Token数量的分块
        target_chars = target_tokens * 4  # 近似：1 token ≈ 4 characters
        
        from unstructured.chunking.title import chunk_by_title
        return chunk_by_title(
            elements,
            max_characters=target_chars,
            new_after_n_chars=int(target_chars * 0.8),
            combine_text_under_n_chars=int(target_chars * 0.3)
        )
    
    def refine_semantic_chunks(self, chunks):
        """基于语义边界优化分块"""
        # 实现语义边界识别和分块优化
        refined_chunks = []
        
        for chunk in chunks:
            # 分析分块的语义边界
            semantic_boundaries = self.analyze_semantic_boundaries(chunk.text)
            
            if semantic_boundaries:
                # 在语义边界处分割分块
                sub_chunks = self.split_at_semantic_boundaries(chunk, semantic_boundaries)
                refined_chunks.extend(sub_chunks)
            else:
                refined_chunks.append(chunk)
        
        return refined_chunks
    
    def analyze_semantic_boundaries(self, text: str):
        """分析文本的语义边界"""
        # 实现语义边界识别逻辑
        # 可以基于句子结束符、段落分隔符、逻辑连接词等
        boundaries = []
        
        # 简单实现：基于句子结束符
        import re
        sentences = re.split(r'[.!?。！？]', text)
        
        current_pos = 0
        for sentence in sentences:
            if sentence.strip():
                current_pos += len(sentence) + 1
                # 检查是否适合作为分块边界
                if current_pos > 200:  # 最小分块大小
                    boundaries.append(current_pos)
        
        return boundaries
    
    def split_at_semantic_boundaries(self, chunk, boundaries):
        """在语义边界处分割分块"""
        # 实现在语义边界处的分块分割
        sub_chunks = []
        text = chunk.text
        metadata = chunk.metadata
        
        start_pos = 0
        for boundary_pos in boundaries:
            if boundary_pos < len(text):
                chunk_text = text[start_pos:boundary_pos]
                sub_chunk = type(chunk)(
                    page_content=chunk_text,
                    metadata=metadata.copy()
                )
                sub_chunks.append(sub_chunk)
                start_pos = boundary_pos
        
        # 添加最后一个分块
        if start_pos < len(text):
            chunk_text = text[start_pos:]
            sub_chunk = type(chunk)(
                page_content=chunk_text,
                metadata=metadata.copy()
            )
            sub_chunks.append(sub_chunk)
        
        return sub_chunks
```

#### 3.2.6 CLI界面增强与命令扩展

**文件路径**：`lumoscribe-ai/run.py` (扩展)

**核心功能**：
- 扩展CLI命令处理
- 实现文档处理和知识库管理命令
- **CLI界面增强**：集成rich、questionary、typer库提升用户体验

**CLI增强特性**：
- ✅ 美观的输出格式和颜色编码（rich）
- ✅ 交互式配置向导和用户确认（questionary）
- ✅ 实时进度条和日志显示（rich）
- ✅ 轻量级命令行参数处理（typer）

**代码框架**：
```python
# 导入CLI增强库
import rich
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
import questionary
import typer

console = Console()

def cli_command():
    """CLI命令处理（增强版）"""
    if len(sys.argv) < 4:
        show_enhanced_help()
        return
    
    command = sys.argv[3]
    subcommand = sys.argv[4] if len(sys.argv) > 4 else None
    
    # 使用rich显示美观的命令执行信息
    console.print(f"[bold blue]执行命令:[/bold blue] {command} {subcommand or ''}")
    
    if command == "process":
        handle_process_command(subcommand, sys.argv[5:])
    elif command == "kb":
        handle_kb_command(subcommand, sys.argv[5:])
    # ... 其他命令处理

def show_enhanced_help():
    """显示美观的帮助信息"""
    console.print(Panel("""
[bold green]Lumoscribe AI - 智能文档处理平台[/bold green]

[bold]用法:[/bold]
  python run.py [命令] [子命令] [参数]

[bold]核心命令:[/bold]
  [cyan]check[/cyan]        检查运行环境
  [cyan]setup[/cyan]        设置运行环境
  [cyan]install[/cyan]      安装依赖
  [cyan]migrate[/cyan]      运行数据库迁移
  [cyan]start[/cyan]        启动应用
  [cyan]all[/cyan]          完整设置并启动
  [cyan]help[/cyan]         显示帮助信息

[bold]文档处理命令:[/bold]
  [cyan]process[/cyan]      文档处理相关操作
  [cyan]kb[/cyan]           知识库管理

[bold]示例:[/bold]
  python run.py all                    # 完整设置并启动
  python run.py start                  # 直接启动应用
  python run.py process upload file.pdf # 处理文档
""", title="Lumoscribe AI CLI", border_style="blue"))

def show_progress(task_description: str):
    """显示进度条"""
    with Progress(
        SpinnerColumn(),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TextColumn("{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task(task_description, total=100)
        return progress, task
```

**交互式配置向导实现**：
```python
def interactive_setup():
    """交互式设置向导"""
    console.print(Panel("欢迎使用Lumoscribe AI设置向导", title="设置向导", style="bold blue"))
    
    # 使用questionary进行交互式配置
    config = questionary.form(
        model_provider=questionary.select(
            "选择模型提供商",
            choices=["openai", "ollama", "local"]
        ),
        embedding_model=questionary.select(
            "选择嵌入模型",
            choices=["openai-text-embedding-3-large", "ollama-nomic-embed-text", "local-bge-small"]
        ),
        vector_db=questionary.select(
            "选择向量数据库",
            choices=["sqlite-vss", "chromadb", "qdrant"]
        ),
        confirm=questionary.confirm("确认配置？")
    ).ask()
    
    if config and config.get('confirm'):
        # 保存配置
        save_configuration(config)
        console.print("[green]✅ 配置完成！[/green]")
    else:
        console.print("[yellow]❌ 配置已取消[/yellow]")
```

### 3.3 第三阶段：知识库存储与索引系统 (2周)

#### 3.3.1 UnstructuredDirectVectorizer实现

**文件路径**：`lumoscribe-ai/core/vectorization/direct_vectorizer.py`

**核心功能**：
- 使用Unstructured内置的向量化能力，直接生成向量表示
- 集成OpenAI和HuggingFace嵌入模型
- 批量向量化处理
- 向量优化和降维
- **质量验证接口**：支持向量化质量评估和Embedding相似度测试

**代码框架**：
```python
class UnstructuredDirectVectorizer:
    def __init__(self, embedding_type: str = "openai", api_key: Optional[str] = None):
        self.embedding_type = embedding_type
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self._init_encoder()
    
    def _init_encoder(self):
        """初始化嵌入编码器"""
        if self.embedding_type == "openai":
            from unstructured.embed import OpenAIEmbeddingEncoder
            self.encoder = OpenAIEmbeddingEncoder(
                api_key=self.api_key,
                model_name="text-embedding-ada-002"
            )
        elif self.embedding_type == "huggingface":
            from unstructured.embed import HuggingFaceEmbeddingEncoder
            self.encoder = HuggingFaceEmbeddingEncoder(
                model_name="sentence-transformers/all-MiniLM-L6-v2"
            )
        else:
            raise ValueError(f"不支持的嵌入类型: {self.embedding_type}")
    
    async def vectorize_chunks(self, chunks: List[Any], vector_store: Optional[FAISS] = None) -> FAISS:
        """向量化分块"""
        if not chunks:
            return vector_store or FAISS.from_texts([], self.encoder)
        
        # 转换为Document对象
        documents = []
        for chunk in chunks:
            doc = Document(
                page_content=chunk.text if hasattr(chunk, 'text') else str(chunk),
                metadata=chunk.metadata.to_dict() if hasattr(chunk, 'metadata') else {}
            )
            documents.append(doc)
        
        # 创建或更新向量存储
        if vector_store is None:
            vector_store = FAISS.from_documents(documents, self.encoder)
        else:
            vector_store.add_documents(documents)
        
        return vector_store
    
    def validate_embedding_quality(self, test_samples: List[str]) -> Dict[str, float]:
        """验证Embedding质量"""
        # 实现质量验证逻辑
        pass
```

#### 3.3.2 简化知识库存储路由器实现

**文件路径**：`lumoscribe-ai/core/storage/simplified_storage_router.py`

**核心功能**：
- 向量数据库与SQLite的数据路由
- 智能数据分片策略
- 多副本管理
- 元数据统一管理

**代码框架**：
```python
class SimplifiedKnowledgeBaseStorageRouter:
    def __init__(self):
        self.vector_store = self._init_vector_store()
        self.sqlite_store = self._init_sqlite_store()
        self.sharding_strategy = self._init_sharding_strategy()
        self.replication_manager = self._init_replication_manager()
    
    def route_data(self, data_type: str, data: Any) -> str:
        """路由数据到合适的存储"""
        if data_type == "vector":
            return self._store_to_vector_db(data)
        elif data_type == "relation":
            return self._store_to_sqlite(data)
        elif data_type == "metadata":
            return self._store_to_both(data)
        else:
            raise ValueError(f"不支持的数据类型: {data_type}")
    
    def _init_vector_store(self):
        """初始化向量数据库"""
        from llama_index.vector_stores.chroma import ChromaVectorStore
        import chromadb
        
        chroma_client = chromadb.Client()
        chroma_collection = chroma_client.create_collection("lumoscribe_vectors")
        
        return ChromaVectorStore(chroma_collection=chroma_collection)
    
    def _init_sqlite_store(self):
        """初始化SQLite数据库"""
        import sqlite3
        
        db_path = "./data/knowledge_base.db"
        conn = sqlite3.connect(db_path)
        
        # 创建表结构
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS entities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                type TEXT NOT NULL,
                document_id TEXT NOT NULL,
                metadata TEXT
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS relations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                from_entity TEXT NOT NULL,
                to_entity TEXT NOT NULL,
                relation_type TEXT NOT NULL,
                document_id TEXT NOT NULL,
                confidence REAL DEFAULT 1.0
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                title TEXT,
                file_path TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT
            )
        """)
        
        # 创建索引
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_entities_name ON entities(name)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_relations_from_entity ON relations(from_entity)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_relations_to_entity ON relations(to_entity)")
        
        conn.commit()
        conn.close()
        
        return db_path
    
    def _init_sharding_strategy(self):
        """初始化数据分片策略"""
        return {
            "vector_shards": 4,  # 向量数据分片数
            "sqlite_shards": 2,  # SQLite分片数
            "shard_key": "document_type"  # 分片键
        }
    
    def _init_replication_manager(self):
        """初始化副本管理器"""
        return {
            "vector_replicas": 2,  # 向量数据副本数
            "sqlite_replicas": 1,  # SQLite副本数
            "replication_mode": "async"  # 异步复制
        }
```

#### 3.3.3 简化LangChain查询处理器

**文件路径**：`lumoscribe-ai/core/query/simplified_langchain_processor.py`

**核心功能**：
- 基于LangChain 1.0的查询链
- 向量检索与SQLite关系查询结合
- 结果整合和后处理

**代码框架**：
```python
class SimplifiedLangChainQueryProcessor:
    def __init__(self, vector_store, sqlite_db_path, openai_api_key: str):
        self.vector_store = vector_store
        self.sqlite_db_path = sqlite_db_path
        self.llm = ChatOpenAI(
            model="gpt-4",
            temperature=0,
            openai_api_key=openai_api_key
        )
        self.qa_chain = self._create_qa_chain()
    
    def _create_qa_chain(self):
        """创建问答链"""
        template = """基于以下上下文信息回答问题。如果上下文中没有相关信息，请说明无法基于提供的信息回答。

上下文信息：
{context}

问题：{question}

答案："""
        
        prompt = PromptTemplate(
            template=template,
            input_variables=["context", "question"]
        )
        
        qa_chain = RetrievalQA.from_chain_type(
            llm=self.llm,
            chain_type="stuff",
            retriever=self.vector_store.as_retriever(),
            chain_type_kwargs={"prompt": prompt},
            return_source_documents=True
        )
        
        return qa_chain
    
    async def process_query(self, query: str) -> Dict[str, Any]:
        """处理查询"""
        try:
            # 向量检索
            vector_results = await self.qa_chain.ainvoke({"query": query})
            
            # 关系查询（如果需要）
            relation_results = self._query_relations(query)
            
            # 结果整合
            integrated_results = self._integrate_results(
                vector_results, relation_results
            )
            
            return {
                "success": True,
                "answer": integrated_results["answer"],
                "source_documents": vector_results["source_documents"],
                "relation_results": relation_results,
                "query": query
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "query": query
            }
    
    def _query_relations(self, query: str) -> List[Dict]:
        """查询关系信息"""
        import sqlite3
        import re
        
        # 简单的实体提取
        entities = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', query)
        
        if not entities:
            return []
        
        conn = sqlite3.connect(self.sqlite_db_path)
        cursor = conn.cursor()
        
        results = []
        for entity in entities:
            cursor.execute("""
                SELECT to_entity, relation_type, document_id, confidence
                FROM relations
                WHERE from_entity = ?
                UNION
                SELECT from_entity, relation_type, document_id, confidence
                FROM relations
                WHERE to_entity = ?
            """, (entity, entity))
            
            for row in cursor.fetchall():
                results.append({
                    "entity": entity,
                    "related_entity": row[0],
                    "relation_type": row[1],
                    "document_id": row[2],
                    "confidence": row[3]
                })
        
        conn.close()
        return results
    
    def _integrate_results(self, vector_results, relation_results):
        """整合向量检索和关系查询结果"""
        # 简单的结果整合逻辑
        context = vector_results.get("result", "")
        
        if relation_results:
            context += "\n\n相关关系信息：\n"
            for rel in relation_results[:5]:  # 限制关系结果数量
                context += f"- {rel['entity']} {rel['relation_type']} {rel['related_entity']}\n"
        
        return {
            "answer": context,
            "relation_count": len(relation_results)
        }
```

### 3.4 第四阶段：索引管理系统实现 (2周)

#### 3.4.1 LlamaIndex索引管理器详细设计

**设计理念**：基于LlamaIndex构建完整的索引管理系统，支持多种索引类型和存储后端。

**核心组件**：
- **多索引类型**：VectorStoreIndex、SummaryIndex、KeywordTableIndex等
- **存储后端**：支持多种向量数据库和存储系统
- **查询引擎**：支持语义、关键词、混合查询
- **索引优化**：自动索引优化和性能调优
- **生命周期管理**：索引的创建、更新、删除和版本管理

#### 3.4.2 VectorIndexManager实现

**文件路径**：`lumoscribe-ai/core/index/vector_manager.py`

**核心功能**：
- 基于HNSW的高效相似度搜索
- 向量压缩和分区
- 实时增量更新
- 索引性能监控和自动优化

**代码框架**：
```python
class VectorIndexManager:
    def __init__(self, vector_store_config):
        from llama_index.core import VectorStoreIndex, StorageContext
        from llama_index.vector_stores.chroma import ChromaVectorStore
        from llama_index.embeddings.langchain import LangchainEmbedding
        from langchain.embeddings import HuggingFaceEmbeddings
        
        self.vector_store = ChromaVectorStore(**vector_store_config)
        self.embedding_model = LangchainEmbedding(
            HuggingFaceEmbeddings(
                model_name="sentence-transformers/all-MiniLM-L6-v2"
            )
        )
        self.storage_context = StorageContext.from_defaults(
            vector_store=self.vector_store
        )
        self.performance_monitor = IndexPerformanceMonitor()
        self.auto_optimizer = IndexAutoOptimizer()
    
    def create_index(self, documents):
        """创建向量索引"""
        from llama_index.core import VectorStoreIndex
        
        index = VectorStoreIndex.from_documents(
            documents,
            storage_context=self.storage_context,
            embed_model=self.embedding_model
        )
        
        # 启动性能监控
        self.performance_monitor.start_monitoring(index)
        
        return index
    
    def optimize_index(self, index):
        """优化索引性能"""
        return self.auto_optimizer.optimize_index(index)
    
    def get_performance_metrics(self, index):
        """获取索引性能指标"""
        return self.performance_monitor.get_metrics(index)
```

#### 3.4.3 FullTextIndexManager实现

**文件路径**：`lumoscribe-ai/core/index/fulltext_manager.py`

**核心功能**：
- 倒排索引结构
- TF-IDF权重计算
- 同义词扩展
- 索引压缩和分区
- 查询缓存策略

**代码框架**：
```python
class FullTextIndexManager:
    def __init__(self, storage_config):
        from llama_index.core import KeywordTableIndex, StorageContext
        
        self.storage_context = StorageContext.from_defaults(**storage_config)
        self.cache_manager = QueryCacheManager()
        self.compression_strategy = IndexCompressionStrategy()
    
    def create_index(self, documents):
        """创建全文索引"""
        from llama_index.core import KeywordTableIndex
        
        # 应用索引压缩
        compressed_docs = self.compression_strategy.compress_documents(documents)
        
        return KeywordTableIndex.from_documents(
            compressed_docs,
            storage_context=self.storage_context
        )
    
    def query_with_cache(self, query, cache_key=None):
        """带缓存的查询"""
        cache_key = cache_key or f"fulltext_{hash(query)}"
        
        # 检查缓存
        cached_result = self.cache_manager.get(cache_key)
        if cached_result:
            return cached_result
        
        # 执行查询
        result = self._execute_query(query)
        
        # 缓存结果
        self.cache_manager.set(cache_key, result, ttl=3600)
        
        return result
```

#### 3.4.4 移除StructureIndexManager
**删除原StructureIndexManager实现**，简化为三类索引管理器。

#### 3.4.5 MetadataIndexManager实现（修改）

**文件路径**：`lumoscribe-ai/core/index/simplified_metadata_manager.py`

**核心功能**：
- 基于SQLite的元数据索引
- 实体和关系的快速查询
- 复合索引优化
- 元数据缓存策略

**代码框架**：
```python
class SimplifiedMetadataIndexManager:
    def __init__(self, sqlite_db_path):
        self.sqlite_db_path = sqlite_db_path
        self._init_metadata_indexes()
        self.cache_manager = MetadataCacheManager()
    
    def _init_metadata_indexes(self):
        """初始化元数据索引"""
        import sqlite3
        
        conn = sqlite3.connect(self.sqlite_db_path)
        cursor = conn.cursor()
        
        # 创建复合索引
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_relations_composite ON relations(from_entity, relation_type)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_entities_composite ON entities(type, document_id)")
        
        conn.commit()
        conn.close()
    
    def create_index(self, documents):
        """创建元数据索引"""
        import sqlite3
        
        conn = sqlite3.connect(self.sqlite_db_path)
        cursor = conn.cursor()
        
        for doc in documents:
            # 提取元数据
            metadata = self._extract_metadata(doc)
            
            # 存储文档信息
            cursor.execute("""
                INSERT OR REPLACE INTO documents (id, title, file_path, metadata)
                VALUES (?, ?, ?, ?)
            """, (
                doc.metadata.get("id", str(hash(doc.page_content))),
                doc.metadata.get("title", ""),
                doc.metadata.get("source", ""),
                str(metadata)
            ))
            
            # 存储实体信息
            if "entities" in metadata:
                for entity in metadata["entities"]:
                    cursor.execute("""
                        INSERT OR IGNORE INTO entities (name, type, document_id, metadata)
                        VALUES (?, ?, ?, ?)
                    """, (
                        entity["name"],
                        entity["type"],
                        doc.metadata.get("id", ""),
                        str(entity.get("metadata", {}))
                    ))
            
            # 存储关系信息
            if "relations" in metadata:
                for relation in metadata["relations"]:
                    cursor.execute("""
                        INSERT OR IGNORE INTO relations
                        (from_entity, to_entity, relation_type, document_id, confidence)
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        relation["from"],
                        relation["to"],
                        relation["type"],
                        doc.metadata.get("id", ""),
                        relation.get("confidence", 1.0)
                    ))
        
        conn.commit()
        conn.close()
    
    def query_by_metadata(self, filters):
        """基于元数据过滤查询"""
        import sqlite3
        
        conn = sqlite3.connect(self.sqlite_db_path)
        cursor = conn.cursor()
        
        # 构建查询条件
        where_clauses = []
        params = []
        
        if "entity" in filters:
            where_clauses.append("entities.name = ?")
            params.append(filters["entity"])
        
        if "relation_type" in filters:
            where_clauses.append("relations.relation_type = ?")
            params.append(filters["relation_type"])
        
        if "document_type" in filters:
            where_clauses.append("documents.metadata LIKE ?")
            params.append(f"%'type': '{filters['document_type']}'%")
        
        where_clause = " AND ".join(where_clauses) if where_clauses else "1=1"
        
        # 执行查询
        query = f"""
            SELECT DISTINCT documents.id, documents.title, documents.file_path
            FROM documents
            LEFT JOIN entities ON documents.id = entities.document_id
            LEFT JOIN relations ON documents.id = relations.document_id
            WHERE {where_clause}
        """
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        conn.close()
        
        return [
            {
                "id": row[0],
                "title": row[1],
                "file_path": row[2]
            }
            for row in results
        ]
    
    def _extract_metadata(self, document):
        """提取文档元数据"""
        return document.metadata
```

#### 3.4.6 简化混合查询处理器实现

**文件路径**：`lumoscribe-ai/core/query/simplified_hybrid_processor.py`

**核心功能**：
- 向量查询与元数据查询结合
- 并行查询处理
- 结果预取和缓存
- 查询计划优化
- 简单的结果融合策略

**代码框架**：
```python
class SimplifiedHybridQueryProcessor:
    def __init__(self, vector_index_manager, metadata_index_manager, llm):
        self.vector_index_manager = vector_index_manager
        self.metadata_index_manager = metadata_index_manager
        self.llm = llm
        self.query_optimizer = QueryPlanOptimizer()
        self.result_prefetcher = ResultPrefetcher()
        
        self.query_strategies = {
            "semantic": self._semantic_query,
            "metadata": self._metadata_query,
            "hybrid": self._hybrid_query
        }
    
    def process_query(self, query, query_type="auto", options=None):
        """处理查询请求"""
        if query_type == "auto":
            query_type = self._detect_query_type(query)
        
        # 优化查询计划
        optimized_plan = self.query_optimizer.optimize_query(query, query_type, options)
        
        strategy = self.query_strategies.get(query_type, self._hybrid_query)
        return strategy(query, optimized_plan)
    
    def _semantic_query(self, query, options):
        """语义查询"""
        results = self.vector_index_manager.query_index(query, top_k=options.get("top_k", 10))
        return {
            "query_type": "semantic",
            "results": results,
            "metadata": {"strategy": "vector_search"}
        }
    
    def _metadata_query(self, query, options):
        """元数据查询"""
        filters = options.get("filters", {})
        results = self.metadata_index_manager.query_by_metadata(filters)
        return {
            "query_type": "metadata",
            "results": results,
            "metadata": {"strategy": "metadata_filter"}
        }
    
    def _hybrid_query(self, query, options):
        """混合查询"""
        # 并行执行语义查询和元数据查询
        import concurrent.futures
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
            semantic_future = executor.submit(self._semantic_query, query, options)
            metadata_future = executor.submit(self._metadata_query, query, options)
            
            semantic_results = semantic_future.result()
            metadata_results = metadata_future.result()
        
        # 预取相关结果
        prefetched_results = self.result_prefetcher.prefetch_related_results(
            semantic_results["results"], metadata_results["results"]
        )
        
        # 简单的结果融合
        fused_results = self._fuse_results(
            semantic_results["results"],
            metadata_results["results"],
            prefetched_results
        )
        
        return {
            "query_type": "hybrid",
            "results": fused_results,
            "metadata": {
                "strategy": "parallel_fusion",
                "semantic_count": len(semantic_results["results"]),
                "metadata_count": len(metadata_results["results"]),
                "prefetched_count": len(prefetched_results)
            }
        }
    
    def _detect_query_type(self, query):
        """自动检测查询类型"""
        # 简单的查询类型检测逻辑
        if any(keyword in query.lower() for keyword in ["find", "search", "look for"]):
            return "metadata"
        elif len(query.split()) > 3:
            return "semantic"
        else:
            return "hybrid"
    
    def _fuse_results(self, semantic_results, metadata_results, prefetched_results):
        """简单的结果融合"""
        # 基于文档ID去重
        seen_ids = set()
        fused_results = []
        
        # 优先保留语义查询结果
        for result in semantic_results:
            doc_id = getattr(result, 'id', str(hash(result.page_content)))
            if doc_id not in seen_ids:
                seen_ids.add(doc_id)
                fused_results.append(result)
        
        # 添加元数据查询结果
        for result in metadata_results:
            if result["id"] not in seen_ids:
                seen_ids.add(result["id"])
                fused_results.append(result)
        
        # 添加预取结果
        for result in prefetched_results:
            doc_id = getattr(result, 'id', str(hash(result.page_content)))
            if doc_id not in seen_ids:
                seen_ids.add(doc_id)
                fused_results.append(result)
        
        return fused_results[:10]  # 限制结果数量
```

### 3.5 第五阶段：系统集成与优化 (1周)

#### 3.5.1 标准化接口实现

**文件路径**：`lumoscribe-ai/core/interfaces/standard_interfaces.py`

**核心功能**：
- `KnowledgeBaseInterface` - 知识库标准化接口
- `DocumentProcessingInterface` - 文档处理标准化接口
- 基于LCEL的链式调用
- 接口注册机制
- 配置管理和动态配置

**代码框架**：
```python
from langchain_core.runnables import Runnable, RunnableConfig, ConfigurableField, RunnableSerializable
from langchain_core.documents import Document
from typing import List, Dict, Any, Optional
from abc import ABC, abstractmethod

class KnowledgeBaseInterface(RunnableSerializable[Dict[str, Any], Dict[str, Any]], ABC):
    """知识库标准化接口 - 基于LangChain 1.0 RunnableSerializable协议"""
    
    @abstractmethod
    def add_documents(self, documents: List[Document], config: Optional[RunnableConfig] = None) -> Dict[str, Any]:
        pass
    
    @abstractmethod
    def query_knowledge(self, query: str, config: Optional[RunnableConfig] = None) -> Dict[str, Any]:
        pass
    
    @abstractmethod
    def update_knowledge(self, doc_id: str, updates: Dict[str, Any], config: Optional[RunnableConfig] = None) -> Dict[str, Any]:
        pass
    
    @abstractmethod
    def delete_knowledge(self, doc_id: str, config: Optional[RunnableConfig] = None) -> Dict[str, Any]:
        pass
    
    # 实现Runnable协议的核心方法
    def invoke(self, input: Dict[str, Any], config: Optional[RunnableConfig] = None) -> Dict[str, Any]:
        """统一调用接口"""
        operation = input.get("operation")
        
        if operation == "add_documents":
            return self.add_documents(input.get("documents", []), config)
        elif operation == "query":
            return self.query_knowledge(input.get("query", ""), config)
        elif operation == "update":
            return self.update_knowledge(input.get("doc_id", ""), input.get("updates", {}), config)
        elif operation == "delete":
            return self.delete_knowledge(input.get("doc_id", ""), config)
        else:
            raise ValueError(f"不支持的操作: {operation}")

class DocumentProcessingInterface(RunnableSerializable[Dict[str, Any], Dict[str, Any]], ABC):
    """文档处理标准化接口 - 基于LangChain 1.0 RunnableSerializable协议"""
    
    @abstractmethod
    def process_document(self, document: Document, options: Dict[str, Any], config: Optional[RunnableConfig] = None) -> Dict[str, Any]:
        pass
    
    @abstractmethod
    def batch_process_documents(self, documents: List[Document], options: Dict[str, Any], config: Optional[RunnableConfig] = None) -> Dict[str, Any]:
        pass
    
    # 实现Runnable协议的核心方法
    def invoke(self, input: Dict[str, Any], config: Optional[RunnableConfig] = None) -> Dict[str, Any]:
        """统一调用接口"""
        operation = input.get("operation")
        
        if operation == "process_single":
            return self.process_document(input.get("document"), input.get("options", {}), config)
        elif operation == "batch_process":
            return self.batch_process_documents(input.get("documents", []), input.get("options", {}), config)
        else:
            raise ValueError(f"不支持的操作: {operation}")
```

#### 3.5.2 接口注册机制实现

**文件路径**：`lumoscribe-ai/core/interfaces/interface_registry.py`

**核心功能**：
- 接口注册与发现
- 可配置字段管理
- 动态配置支持
- 链式调用支持

**代码框架**：
```python
# 接口注册与发现机制
class InterfaceRegistry:
    """接口注册表"""
    
    def __init__(self):
        self._knowledge_base_implementations = {}
        self._document_processor_implementations = {}
    
    def register_knowledge_base(self, name: str, implementation: KnowledgeBaseInterface):
        """注册知识库实现"""
        self._knowledge_base_implementations[name] = implementation
    
    def register_document_processor(self, name: str, implementation: DocumentProcessingInterface):
        """注册文档处理器实现"""
        self._document_processor_implementations[name] = implementation
    
    def get_knowledge_base(self, name: str) -> KnowledgeBaseInterface:
        """获取知识库实现"""
        if name not in self._knowledge_base_implementations:
            raise ValueError(f"未找到知识库实现: {name}")
        return self._knowledge_base_implementations[name]
    
    def get_document_processor(self, name: str) -> DocumentProcessingInterface:
        """获取文档处理器实现"""
        if name not in self._document_processor_implementations:
            raise ValueError(f"未找到文档处理器实现: {name}")
        return self._document_processor_implementations[name]

# 全局接口注册表
interface_registry = InterfaceRegistry()

# 注册默认实现
interface_registry.register_knowledge_base("unstructured", UnstructuredKnowledgeBase(
    vector_store=get_vector_store(),
    sqlite_store=get_sqlite_store()
))

interface_registry.register_document_processor("unstructured", UnstructuredDocumentProcessor())
```

#### 3.5.3 配置管理实现

**文件路径**：`lumoscribe-ai/core/interfaces/configurable_manager.py`

**核心功能**：
- 基于LangChain 1.0的配置管理
- ConfigurableField支持
- 动态配置调整
- 运行时配置

**代码框架**：
```python
# 基于LangChain 1.0的配置管理
from langchain_core.runnables import ConfigurableField

class ConfigurableInterfaceManager:
    """可配置接口管理器"""
    
    def __init__(self):
        self.interface_registry = interface_registry
        
        # 创建可配置的知识库接口
        self.knowledge_base = (
            interface_registry.get_knowledge_base("unstructured")
            .configurable_fields(
                vector_store=ConfigurableField(
                    id="vector_store",
                    name="向量存储",
                    description="选择向量存储实现"
                ),
                sqlite_store=ConfigurableField(
                    id="sqlite_store",
                    name="SQLite存储",
                    description="选择SQLite存储实现"
                )
            )
        )
        
        # 创建可配置的文档处理接口
        self.document_processor = (
            interface_registry.get_document_processor("unstructured")
            .configurable_fields(
                chunking_strategy=ConfigurableField(
                    id="chunking_strategy",
                    name="分块策略",
                    description="选择文档分块策略"
                ),
                vectorization_model=ConfigurableField(
                    id="vectorization_model",
                    name="向量化模型",
                    description="选择向量化模型"
                )
            )
        )
    
    def get_knowledge_base(self, config: Dict[str, Any] = None):
        """获取配置化的知识库接口"""
        return self.knowledge_base.with_config(configurable=config)
    
    def get_document_processor(self, config: Dict[str, Any] = None):
        """获取配置化的文档处理接口"""
        return self.document_processor.with_config(configurable=config)

# 全局配置管理器
configurable_manager = ConfigurableInterfaceManager()
```

#### 3.5.4 链式调用实现

**文件路径**：`lumoscribe-ai/core/interfaces/chain_examples.py`

**核心功能**：
- 基于LCEL的链式调用
- 复杂处理链示例
- 并行处理支持
- 错误处理和重试

**代码框架**：
```python
# 基于LCEL的链式调用示例
from langchain_core.runnables import RunnablePassthrough, RunnableLambda, RunnableParallel, RunnableSerializable

def chain_usage_example():
    """链式调用示例"""
    
    # 获取接口
    processor = configurable_manager.get_document_processor()
    kb = configurable_manager.get_knowledge_base()
    
    # 构建处理链
    processing_chain = (
        RunnablePassthrough.assign(
            process_result=lambda x: processor.invoke({
                "operation": "process_single",
                "document": x["document"],
                "options": x.get("options", {})
            })
        )
        | RunnablePassthrough.assign(
            kb_result=lambda x: kb.invoke({
                "operation": "add_documents",
                "documents": [x["process_result"]["processed_doc"]]
            })
        )
    )
    
    # 执行链式调用
    document = Document(page_content="链式调用测试文档", metadata={"source": "chain_test.txt"})
    result = processing_chain.invoke({
        "document": document,
        "options": {"clean": True, "chunk": True}
    })
    
    return result

def parallel_processing_example():
    """并行处理示例"""
    
    # 获取接口
    processor = configurable_manager.get_document_processor()
    
    # 构建并行处理链
    parallel_chain = RunnableParallel({
        "semantic_processing": (
            RunnablePassthrough.assign(document=lambda x: x["document"])
            | processor
            | RunnableLambda(lambda x: x["process_result"])
        ),
        "metadata_extraction": (
            RunnablePassthrough.assign(document=lambda x: x["document"])
            | RunnableLambda(lambda x: extract_metadata(x["document"]))
        )
    })
    
    # 执行并行处理
    document = Document(page_content="并行处理测试文档", metadata={"source": "parallel_test.txt"})
    result = parallel_chain.invoke({"document": document})
    
    return result

def configurable_chain_example():
    """可配置链示例"""
    
    # 获取可配置接口
    processor = configurable_manager.get_document_processor()
    
    # 创建可配置的处理链
    configurable_chain = (
        RunnablePassthrough.assign(document=lambda x: x["document"])
        | processor
        | RunnableLambda(lambda x: x["process_result"])
    )
    
    # 使用不同配置执行链
    document = Document(page_content="可配置链测试文档", metadata={"source": "configurable_test.txt"})
    
    # 使用默认配置
    default_result = configurable_chain.invoke({
        "document": document,
        "options": {"clean": True}
    })
    
    # 使用自定义配置
    custom_result = configurable_chain.with_config(
        configurable={"chunking_strategy": "semantic"}
    ).invoke({
        "document": document,
        "options": {"clean": True}
    })
    
    return {
        "default_result": default_result,
        "custom_result": custom_result
    }

def fallback_chain_example():
    """回退链示例"""
    
    # 获取接口
    processor = configurable_manager.get_document_processor()
    
    # 创建主处理器和回退处理器
    primary_processor = processor.with_config(
        configurable={"vectorization_model": "openai"}
    )
    
    fallback_processor = processor.with_config(
        configurable={"vectorization_model": "huggingface"}
    )
    
    # 创建带回退的链
    fallback_chain = primary_processor.with_fallbacks([fallback_processor])
    
    # 执行带回退的链
    document = Document(page_content="回退链测试文档", metadata={"source": "fallback_test.txt"})
    result = fallback_chain.invoke({
        "operation": "process_single",
        "document": document,
        "options": {"clean": True}
    })
    
    return result
```

#### 3.5.5 性能优化实现

**文件路径**：`lumoscribe-ai/core/optimization/performance.py`

**核心功能**：
- 多级缓存策略
- 查询结果缓存
- 并行处理优化
- 内存使用优化
- 索引性能监控
- 自动优化机制

**代码框架**：
```python
class PerformanceOptimizer:
    def __init__(self):
        self.cache = RedisCache()
        self.metrics_collector = MetricsCollector()
        self.performance_monitor = IndexPerformanceMonitor()
        self.auto_optimizer = IndexAutoOptimizer()
    
    def optimize_query_performance(self, query_func):
        """查询性能优化装饰器"""
        import functools
        
        @functools.wraps(query_func)
        def wrapper(*args, **kwargs):
            # 实现性能优化逻辑
            start_time = time.time()
            
            # 检查缓存
            cache_key = self._generate_cache_key(args, kwargs)
            cached_result = self.cache.get(cache_key)
            if cached_result:
                return cached_result
            
            # 执行查询
            result = query_func(*args, **kwargs)
            
            # 缓存结果
            execution_time = time.time() - start_time
            self.cache.set(cache_key, result, ttl=self._calculate_ttl(execution_time))
            
            # 记录性能指标
            self.metrics_collector.record_query_performance(
                query_func.__name__, execution_time, len(result) if hasattr(result, '__len__') else 0
            )
            
            return result
        return wrapper

class IndexPerformanceMonitor:
    """索引性能监控器"""
    
    def __init__(self):
        self.metrics_history = {}
        self.alert_thresholds = {
            "query_time": 2.0,  # 查询时间阈值（秒）
            "memory_usage": 0.8,  # 内存使用率阈值
            "index_size": 1000000  # 索引大小阈值
        }
    
    def monitor_index_performance(self, index_name, metrics):
        """监控索引性能"""
        if index_name not in self.metrics_history:
            self.metrics_history[index_name] = []
        
        self.metrics_history[index_name].append({
            "timestamp": time.time(),
            "metrics": metrics
        })
        
        # 检查是否需要优化
        if self._should_optimize(index_name, metrics):
            self._trigger_optimization(index_name, metrics)
    
    def _should_optimize(self, index_name, metrics):
        """判断是否需要优化"""
        if metrics.get("query_time", 0) > self.alert_thresholds["query_time"]:
            return True
        
        if metrics.get("memory_usage", 0) > self.alert_thresholds["memory_usage"]:
            return True
        
        return False
    
    def _trigger_optimization(self, index_name, metrics):
        """触发优化"""
        # 发送优化请求
        auto_optimizer = IndexAutoOptimizer()
        auto_optimizer.optimize_index(index_name, metrics)

class IndexAutoOptimizer:
    """索引自动优化器"""
    
    def __init__(self):
        self.optimization_rules = []
        self._init_default_rules()
    
    def _init_default_rules(self):
        """初始化默认优化规则"""
        self.optimization_rules = [
            VectorCompressionRule(),
            IndexPartitionRule(),
            CacheOptimizationRule(),
            MemoryOptimizationRule()
        ]
    
    def optimize_index(self, index_name, metrics):
        """自动优化索引"""
        optimizations = []
        
        for rule in self.optimization_rules:
            if rule.should_apply(index_name, metrics):
                optimization = rule.apply(index_name, metrics)
                optimizations.append(optimization)
        
        return optimizations

class VectorCompressionRule:
    """向量压缩规则"""
    
    def should_apply(self, index_name, metrics):
        """判断是否应该应用向量压缩"""
        return metrics.get("index_size", 0) > 500000  # 索引大小超过50万
    
    def apply(self, index_name, metrics):
        """应用向量压缩"""
        return {
            "rule": "vector_compression",
            "action": "apply_pca",
            "parameters": {
                "target_dimensions": 256,
                "preserve_ratio": 0.95
            }
        }

class IndexPartitionRule:
    """索引分区规则"""
    
    def should_apply(self, index_name, metrics):
        """判断是否应该应用索引分区"""
        return metrics.get("query_time", 0) > 1.5  # 查询时间超过1.5秒
    
    def apply(self, index_name, metrics):
        """应用索引分区"""
        return {
            "rule": "index_partition",
            "action": "create_partitions",
            "parameters": {
                "partition_count": 4,
                "partition_key": "document_type"
            }
        }
```

### 3.6 第六阶段：测试与部署 (1周)

#### 3.6.1 测试策略

**文件路径**：`tests/data_processing/`

**测试类型**：
- 单元测试：覆盖核心组件
- 集成测试：验证端到端流程
- 性能测试：基准测试和负载测试

**测试框架**：
```python
class IndexSystemTester:
    def __init__(self, index_system):
        self.index_system = index_system
    
    def test_basic_functionality(self):
        """测试基础功能"""
        # 实现基础功能测试
        pass
    
    def test_performance(self):
        """测试性能"""
        # 实现性能测试
        pass
    
    def test_integration(self):
        """测试集成功能"""
        # 实现集成测试
        pass
```

#### 3.6.2 部署准备

**文件路径**：`deployments/data_processing/`

**部署内容**：
- 完善的监控和告警
- 日志系统和追踪
- 文档和用户指南
- 上线检查清单

---

## 4. 资源需求

### 4.1 人力资源

| 角色 | 数量 | 职责 |
|------|------|------|
| 技术经理 | 1 | 项目规划、进度管理 |
| 后端开发 | 3 | 核心模块开发 |
| 算法工程师 | 2 | 索引算法、向量化 |
| 测试工程师 | 1 | 质量保证、测试 |
| DevOps | 1 | 部署、监控 |

### 4.2 技术资源

| 资源类型 | 配置要求 |
|----------|----------|
| 开发环境 | Python 3.11, GPU支持 |
| 测试环境 | 独立的测试服务器 |
| 生产环境 | 单机或小规模集群 |
| 存储资源 | 向量数据库、SQLite数据库 |

### 4.3 时间资源

- **总工期**：9周
- **缓冲时间**：1周（应对风险）
- **关键路径**：文档处理 → 知识库存储 → 索引管理

---

## 5. 风险管理

### 5.1 技术风险

| 风险 | 概率 | 影响 | 应对措施 |
|------|------|------|----------|
| 依赖库兼容性 | 中 | 高 | 提前测试兼容性，准备备选方案 |
| 性能瓶颈 | 中 | 中 | 性能监控，及时优化 |
| 数据质量 | 低 | 高 | 完善数据验证机制 |
| SQLite性能限制 | 中 | 中 | 监控数据库性能，准备迁移方案 |

### 5.2 项目风险

| 风险 | 概率 | 影响 | 应对措施 |
|------|------|------|----------|
| 进度延误 | 中 | 中 | 严格进度管理，及时调整 |
| 需求变更 | 低 | 中 | 变更控制流程 |
| 人员变动 | 低 | 中 | 知识共享，文档完善 |

---

## 6. 成功标准

### 6.1 技术指标

- ✅ 支持8+种文档格式的Unstructured专业处理
- ✅ 实现向量+SQLite的简化存储架构
- ✅ 构建三类索引（向量、全文、元数据）
- ✅ 实现混合查询和语义检索
- ✅ 提供标准化的KnowledgeBaseInterface和DocumentProcessingInterface
- ✅ 完成CLI工具链和完整的测试覆盖
- ✅ 实现接口注册机制和配置管理
- ✅ 支持基于LCEL的链式调用
- ✅ 完成索引性能监控和自动优化机制

### 6.2 业务指标

- ✅ 文档处理准确率 ≥ 95%
- ✅ 知识检索响应时间 ≤ 2秒
- ✅ 系统可用性 ≥ 99.5%
- ✅ 用户满意度 ≥ 4.5/5.0

---

## 7. 附录

### 7.1 参考文档

- [DDS_数据处理与知识库建设.md](./DDS_数据处理与知识库建设.md)
- [DDS_索引设计与实现.md](./DDS_索引设计与实现.md)
- [SRS_需求规格说明书.md](../核心文档体系/SRS_需求规格说明书.md)

### 7.2 工具推荐

- **开发工具**：VSCode + Python扩展
- **版本控制**：Git + GitHub
- **项目管理**：Jira + Confluence
- **持续集成**：GitHub Actions
- **监控告警**：Prometheus + Grafana
- **CLI增强库**：
  - [rich](https://github.com/Textualize/rich)：美观输出、进度条、表格、颜色编码
  - [questionary](https://github.com/tmbo/questionary)：交互式用户界面（选择、输入、确认）
  - [typer](https://github.com/tiangolo/typer)：轻量级命令行参数处理

### 7.3 CLI增强特性说明

**rich库功能**：
- 🎨 丰富的颜色编码和样式
- 📊 美观的表格和数据展示
- 📈 进度条和加载动画
- 📝 结构化日志输出
- 🖼️ 图片和富文本支持

**questionary库功能**：
- 📝 交互式文本输入
- 🔘 单选和多选列表
- ✅ 确认对话框
- 🎯 密码输入框
- 📋 表单式配置向导

**typer库功能**：
- 🚀 基于Python类型提示的CLI框架
- 📖 自动生成帮助文档
- 🔧 轻量级参数解析
- 🌟 现代化的API设计
- 📱 Windows平台兼容性

**集成效果**：
- ✅ 显著提升开发者体验
- ✅ 美观的控制台输出
- ✅ 友好的交互式配置
- ✅ 实时的进度反馈
- ✅ 专业的CLI工具外观

---

*本开发计划基于详细设计文档制定，将根据实际开发情况进行动态调整。*