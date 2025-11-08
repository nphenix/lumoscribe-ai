# 增强文档处理指南

基于Context7查询的Unstructured最佳实践，本文档介绍了优化后的文档处理模块的功能和使用方法。

## 概述

增强文档处理模块包含以下核心组件：

1. **enhanced_chunker.py** - 增强分块器
2. **enhanced_structured_processor.py** - 增强结构化处理器
3. **enhanced_document_processor.py** - 统一文档处理器

## 主要优化功能

### 1. 增强的语义分块策略（chunk_by_title优化）

基于Unstructured最佳实践的增强分块功能：

```python
from services.document_processing.enhanced_chunker import (
    EnhancedDocumentChunker,
    EnhancedChunkingOptions
)

# 创建增强分块选项
options = EnhancedChunkingOptions(
    chunk_size=1500,
    new_after_n_chars=1000,  # 软最大值
    combine_text_under_n_chars=500,  # 合并小分块
    multipage_sections=True,  # 允许跨页分块
    overlap_all=True,  # 对所有分块应用重叠
    include_orig_elements=True  # 保留原始元素
)

# 执行分块
chunker = EnhancedDocumentChunker()
result = chunker.chunk_documents(elements, options)
```

**优化特性：**
- 支持`multipage_sections`：允许分块跨越页面边界
- 支持`overlap_all`：对所有分块应用重叠，不仅仅是分割的分块
- 支持`include_orig_elements`：在元数据中保留原始元素
- 智能分块大小控制：软最大值和硬最大值分离

### 2. 表格提取和HTML结构保留功能

增强的表格处理能力：

```python
from services.document_processing.enhanced_structured_processor import (
    EnhancedStructuredDocumentProcessor,
    EnhancedProcessingOptions
)

# 创建处理选项
options = EnhancedProcessingOptions(
    infer_table_structure=True,
    preserve_table_html=True,
    extract_table_images=True
)

# 处理文档
processor = EnhancedStructuredDocumentProcessor()
result = await processor.process_document(file_path, options)

# 访问表格数据
for table in result.tables:
    print(f"表格内容: {table['content']}")
    print(f"HTML结构: {table['html_content']}")
    print(f"页面位置: {table['page_number']}")
```

**优化特性：**
- 自动表格结构推断
- HTML格式保留
- 表格坐标信息
- 多表格支持

### 3. 增强元数据保留和图像嵌入支持

完整的元数据和图像处理：

```python
# 图像提取选项
options = EnhancedProcessingOptions(
    extract_images=True,
    extract_image_block_types=["Table", "Image", "Figure"],
    extract_image_block_to_payload=True,  # 嵌入为base64
    extract_image_block_output_dir="./extracted_images"
)

# 处理后访问图像
for image in result.images:
    print(f"图像类型: {image['type']}")
    if image.get("base64_data"):
        print(f"Base64数据长度: {len(image['base64_data'])}")
        print(f"MIME类型: {image['mime_type']}")
```

**优化特性：**
- 图像base64嵌入
- 多种图像类型支持
- 图像坐标和元数据
- 灵活的输出选项

### 4. 优化PDF和DOCX处理的高级选项

高级PDF处理功能：

```python
# PDF高级选项
options = EnhancedProcessingOptions(
    strategy="hi_res",  # 高分辨率处理
    hi_res_model_name="yolox",  # 布局检测模型
    pdf_password="secret123",  # 密码保护
    extract_forms=True,  # 表单提取
    form_extraction_skip_tables=True,
    include_page_breaks=True,
    starting_page_number=1,
    
    # PDFMiner参数调优
    pdfminer_line_margin=0.5,
    pdfminer_char_margin=2.0,
    pdfminer_word_margin=0.185,
    pdfminer_line_overlap=0.5
)
```

**优化特性：**
- 高分辨率布局检测
- 密码保护PDF支持
- 表单提取功能
- PDFMiner参数调优
- 页面范围控制

### 5. 多语言支持和OCR功能

多语言OCR支持：

```python
# 多语言OCR配置
options = EnhancedProcessingOptions(
    enable_ocr=True,
    ocr_languages="eng+chi_sim+fra+deu",  # 多语言支持
    detect_language_per_element=True  # 按元素检测语言
)

# 或使用多语言分块策略
from services.document_processing.enhanced_chunker import MultiLanguageOCRChunker

chunker = MultiLanguageOCRChunker()
result = chunker.chunk(elements, options)
```

**优化特性：**
- 多语言OCR支持
- 自动语言检测
- 按元素语言检测
- 优化的OCR语言配置

### 6. GJB438C模板感知分块

专门针对GJB438C标准的分块策略：

```python
# GJB438C模板感知
options = EnhancedChunkingOptions(
    strategy="gjb438c_template",
    gjb438c_template_aware=True,
    section_hierarchy=["章", "节", "条", "款"]
)

# 处理GJB438C文档
chunker = GJB438CTemplateChunker()
result = chunker.chunk(elements, options)

# 访问GJB438C元数据
for chunk in result.chunks:
    if hasattr(chunk, 'metadata'):
        print(f"GJB438C章节: {chunk.metadata.gjb438c_section}")
        print(f"符合性: {chunk.metadata.gjb438c_compliant}")
```

**优化特性：**
- GJB438C章节自动识别
- 标准符合性评分
- 专门的分块参数优化
- 章节层次结构支持

## 统一使用接口

### 简单使用

```python
from services.document_processing.enhanced_document_processor import (
    EnhancedDocumentProcessor,
    UnifiedProcessingOptions
)

# 创建处理器
processor = EnhancedDocumentProcessor()

# 创建统一选项
options = UnifiedProcessingOptions(
    language="zh",
    gjb438c_template_aware=True,
    chunk_size=1500,
    enable_ocr=True,
    extract_tables=True,
    extract_images=True
)

# 处理文档
result = await processor.process_document("document.pdf", options)

print(f"分块数量: {len(result.chunks)}")
print(f"表格数量: {len(result.tables)}")
print(f"图像数量: {len(result.images)}")
print(f"检测语言: {result.language_detected}")
```

### 批量处理

```python
# 批量处理多个文档
file_paths = ["doc1.pdf", "doc2.docx", "doc3.xlsx"]
results = await processor.batch_process_documents(file_paths, options)

for result in results:
    print(f"文件: {result.file_path}")
    print(f"分块: {len(result.chunks)}")
```

### 导出功能

```python
# 导出JSON结果
json_path = processor.export_results_to_json(result, "output.json")

# 导出表格为CSV
csv_files = processor.export_tables_to_csv(result, "output_dir")

# 导出图像文件
image_files = processor.export_images_to_files(result, "output_dir")
```

## 性能优化建议

### 1. 策略选择

- **PDF文档**：使用`hi_res`策略 + `yolox`模型
- **Word文档**：使用`hi_res`策略，通常不需要OCR
- **Excel文档**：使用`fast`策略，专注于表格提取
- **扫描文档**：启用多语言OCR，增加重叠

### 2. 分块参数优化

```python
# 根据文档类型优化
if document_type == "excel":
    chunk_size = 1000  # 较小的分块
    overlap = 50
elif document_type == "pdf":
    chunk_size = 1500  # 标准分块
    overlap = 150  # 较大重叠
elif document_type == "word":
    chunk_size = 1200  # 中等分块
    overlap = 80
```

### 3. 内存优化

```python
# 对于大文档，使用流式处理
options = EnhancedProcessingOptions(
    strategy="fast",  # 使用更快的策略
    extract_images=False,  # 禁用图像提取以节省内存
    chunk_size=800  # 使用较小的分块
)
```

## 错误处理

```python
try:
    result = await processor.process_document(file_path, options)
except ImportError as e:
    print(f"缺少依赖库: {e}")
except ValueError as e:
    print(f"参数错误: {e}")
except RuntimeError as e:
    print(f"处理错误: {e}")
```

## 依赖要求

确保安装以下Unstructured依赖：

```bash
pip install unstructured
pip install unstructured[pdf]
pip install unstructured[docx]
pip install unstructured[xlsx]
pip install unstructured[pptx]
pip install unstructured[ocr]
```

## 测试

运行测试验证功能：

```bash
cd lumoscribe-ai
python tests/test_enhanced_document_processor.py
```

## 总结

增强文档处理模块基于Context7查询的Unstructured最佳实践，提供了以下主要改进：

1. **高级分块策略**：支持跨页分块、全重叠、原始元素保留
2. **完整表格处理**：HTML结构保留、坐标信息、多表格支持
3. **图像嵌入支持**：base64编码、多格式支持、元数据保留
4. **PDF高级功能**：密码保护、表单提取、参数调优
5. **多语言OCR**：自动语言检测、多语言支持
6. **GJB438C适配**：专门的标准文档处理策略

这些优化显著提升了文档处理的准确性、完整性和适用性，特别适合处理复杂的技术文档和标准化文档。