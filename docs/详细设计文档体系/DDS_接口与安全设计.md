# 接口与安全设计文档

## 修订记录

| 版本 | 日期 | 作者 | 描述 |
|------|------|------|------|
| 1.0 | 2025-10-29 | 于海 | 初始版本 |

---

## 8. API接口设计

### 8.1 API架构设计

```mermaid
graph TB
    subgraph 客户端层
        A[Web前端]
        B[移动应用]
        C[桌面应用]
        D[CLI工具]
        E[第三方集成]
    end
    
    subgraph API网关层
        F[API Gateway]
        G[认证授权]
        H[限流熔断]
        I[负载均衡]
        J[请求路由]
    end
    
    subgraph 业务API层
        K[文档生成API]
        L[模板管理API]
        M[知识库API]
        N[项目管理API]
        O[质量控制API]
        P[用户管理API]
    end
    
    subgraph 核心服务层
        Q[文档生成服务]
        R[模板解析服务]
        S[知识检索服务]
        T[OCR处理服务]
        U[质量检查服务]
    end
    
    subgraph 数据层
        V[PostgreSQL]
        W[Redis]
        X[MinIO]
        Y[Milvus]
    end
    
    A --> F
    B --> F
    C --> F
    D --> F
    E --> F
    F --> G
    G --> H
    H --> I
    I --> J
    J --> K
    J --> L
    J --> M
    J --> N
    J --> O
    J --> P
    K --> Q
    L --> R
    M --> S
    N --> S
    O --> U
    P --> V
    Q --> V
    R --> V
    S --> Y
    T --> X
    U --> V
    V --> W
```

### 8.2 RESTful API设计

#### 8.2.1 API设计原则

1. **RESTful设计规范**
   - 使用HTTP动词表示操作：GET（查询）、POST（创建）、PUT（更新）、DELETE（删除）
   - 使用名词表示资源，避免动词
   - 使用复数形式表示资源集合
   - 使用嵌套路径表示资源关系

2. **统一响应格式**
   - 成功响应：`{"code": 200, "message": "success", "data": {}}`
   - 错误响应：`{"code": 400, "message": "error message", "details": {}}`
   - 分页响应：`{"code": 200, "data": {"items": [], "total": 100, "page": 1, "size": 10}}`

3. **版本控制**
   - 使用URL路径版本控制：`/api/v1/documents`
   - 向后兼容原则：新版本保持对旧版本的兼容
   - 废弃通知：提前通知API废弃计划

4. **状态码使用**
   - 200：成功
   - 201：创建成功
   - 400：请求参数错误
   - 401：未认证
   - 403：无权限
   - 404：资源不存在
   - 500：服务器内部错误

#### 8.2.2 核心API接口

##### 文档生成API

```python
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

router = APIRouter(prefix="/api/v1/documents", tags=["documents"])

class DocumentGenerationRequest(BaseModel):
    """文档生成请求模型"""
    template_id: str
    project_info: dict
    options: Optional[dict] = {}
    
class DocumentGenerationResponse(BaseModel):
    """文档生成响应模型"""
    task_id: str
    status: str
    message: str
    estimated_time: Optional[int] = None

class DocumentInfo(BaseModel):
    """文档信息模型"""
    id: str
    name: str
    type: str
    status: str
    created_at: datetime
    updated_at: datetime
    file_size: Optional[int] = None
    download_url: Optional[str] = None

@router.post("/generate", response_model=DocumentGenerationResponse)
async def generate_document(
    request: DocumentGenerationRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    生成文档
    
    - **template_id**: 模板ID
    - **project_info**: 项目信息
    - **options**: 生成选项
    """
    try:
        # 验证用户权限
        if not check_user_permission(current_user, "document:generate"):
            raise HTTPException(status_code=403, detail="无生成文档权限")
        
        # 验证模板存在
        template = get_template_by_id(request.template_id)
        if not template:
            raise HTTPException(status_code=404, detail="模板不存在")
        
        # 创建生成任务
        task_id = create_generation_task(
            user_id=current_user["id"],
            template_id=request.template_id,
            project_info=request.project_info,
            options=request.options
        )
        
        # 异步执行生成任务
        execute_generation_task.delay(task_id)
        
        return DocumentGenerationResponse(
            task_id=task_id,
            status="processing",
            message="文档生成任务已创建",
            estimated_time=estimate_generation_time(request.template_id, request.project_info)
        )
        
    except Exception as e:
        logger.error(f"文档生成失败: {str(e)}")
        raise HTTPException(status_code=500, detail="文档生成失败")

@router.get("/tasks/{task_id}", response_model=dict)
async def get_generation_status(
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    获取文档生成状态
    
    - **task_id**: 任务ID
    """
    try:
        # 验证任务归属
        task = get_generation_task(task_id)
        if not task or task["user_id"] != current_user["id"]:
            raise HTTPException(status_code=404, detail="任务不存在")
        
        return {
            "task_id": task_id,
            "status": task["status"],
            "progress": task.get("progress", 0),
            "message": task.get("message", ""),
            "created_at": task["created_at"],
            "updated_at": task["updated_at"],
            "result": task.get("result")
        }
        
    except Exception as e:
        logger.error(f"获取生成状态失败: {str(e)}")
        raise HTTPException(status_code=500, detail="获取状态失败")

@router.get("/", response_model=List[DocumentInfo])
async def list_documents(
    page: int = 1,
    size: int = 10,
    status: Optional[str] = None,
    type: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """
    获取文档列表
    
    - **page**: 页码
    - **size**: 每页数量
    - **status**: 状态过滤
    - **type**: 类型过滤
    """
    try:
        # 查询用户文档
        documents = get_user_documents(
            user_id=current_user["id"],
            page=page,
            size=size,
            status=status,
            type=type
        )
        
        return documents
        
    except Exception as e:
        logger.error(f"获取文档列表失败: {str(e)}")
        raise HTTPException(status_code=500, detail="获取文档列表失败")

@router.get("/{document_id}", response_model=DocumentInfo)
async def get_document(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    获取文档详情
    
    - **document_id**: 文档ID
    """
    try:
        # 验证文档归属
        document = get_document_by_id(document_id)
        if not document or document["user_id"] != current_user["id"]:
            raise HTTPException(status_code=404, detail="文档不存在")
        
        return document
        
    except Exception as e:
        logger.error(f"获取文档详情失败: {str(e)}")
        raise HTTPException(status_code=500, detail="获取文档详情失败")

@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    删除文档
    
    - **document_id**: 文档ID
    """
    try:
        # 验证文档归属
        document = get_document_by_id(document_id)
        if not document or document["user_id"] != current_user["id"]:
            raise HTTPException(status_code=404, detail="文档不存在")
        
        # 删除文档
        delete_document_by_id(document_id)
        
        return {"code": 200, "message": "文档删除成功"}
        
    except Exception as e:
        logger.error(f"删除文档失败: {str(e)}")
        raise HTTPException(status_code=500, detail="删除文档失败")

@router.get("/{document_id}/download")
async def download_document(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    下载文档
    
    - **document_id**: 文档ID
    """
    try:
        # 验证文档归属
        document = get_document_by_id(document_id)
        if not document or document["user_id"] != current_user["id"]:
            raise HTTPException(status_code=404, detail="文档不存在")
        
        # 获取文件路径
        file_path = get_document_file_path(document_id)
        if not file_path or not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="文档文件不存在")
        
        # 返回文件
        return FileResponse(
            path=file_path,
            filename=document["name"],
            media_type='application/octet-stream'
        )
        
    except Exception as e:
        logger.error(f"下载文档失败: {str(e)}")
        raise HTTPException(status_code=500, detail="下载文档失败")
```

##### 模板管理API

```python
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from typing import List, Optional
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/templates", tags=["templates"])

class TemplateCreateRequest(BaseModel):
    """模板创建请求模型"""
    name: str
    description: str
    type: str
    category: str
    tags: List[str] = []
    is_public: bool = False

class TemplateUpdateRequest(BaseModel):
    """模板更新请求模型"""
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    tags: Optional[List[str]] = None
    is_public: Optional[bool] = None

class TemplateInfo(BaseModel):
    """模板信息模型"""
    id: str
    name: str
    description: str
    type: str
    category: str
    tags: List[str]
    is_public: bool
    owner_id: str
    owner_name: str
    created_at: datetime
    updated_at: datetime
    usage_count: int
    rating: float
    file_size: int

@router.post("/", response_model=TemplateInfo)
async def create_template(
    name: str,
    description: str,
    type: str,
    category: str,
    tags: List[str] = [],
    is_public: bool = False,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """
    创建模板
    
    - **name**: 模板名称
    - **description**: 模板描述
    - **type**: 模板类型
    - **category**: 模板分类
    - **tags**: 标签
    - **is_public**: 是否公开
    - **file**: 模板文件
    """
    try:
        # 验证用户权限
        if not check_user_permission(current_user, "template:create"):
            raise HTTPException(status_code=403, detail="无创建模板权限")
        
        # 验证文件类型
        allowed_types = ["application/pdf", "application/msword", 
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]
        if file.content_type not in allowed_types:
            raise HTTPException(status_code=400, detail="不支持的文件类型")
        
        # 保存文件
        file_path = save_uploaded_file(file, current_user["id"])
        
        # 解析模板
        template_data = parse_template_file(file_path, type)
        
        # 创建模板记录
        template_id = create_template_record(
            name=name,
            description=description,
            type=type,
            category=category,
            tags=tags,
            is_public=is_public,
            file_path=file_path,
            template_data=template_data,
            owner_id=current_user["id"]
        )
        
        return get_template_by_id(template_id)
        
    except Exception as e:
        logger.error(f"创建模板失败: {str(e)}")
        raise HTTPException(status_code=500, detail="创建模板失败")

@router.get("/", response_model=List[TemplateInfo])
async def list_templates(
    page: int = 1,
    size: int = 10,
    category: Optional[str] = None,
    type: Optional[str] = None,
    tags: Optional[List[str]] = None,
    search: Optional[str] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    current_user: dict = Depends(get_current_user)
):
    """
    获取模板列表
    
    - **page**: 页码
    - **size**: 每页数量
    - **category**: 分类过滤
    - **type**: 类型过滤
    - **tags**: 标签过滤
    - **search**: 搜索关键词
    - **sort_by**: 排序字段
    - **sort_order**: 排序方向
    """
    try:
        # 查询模板
        templates = search_templates(
            user_id=current_user["id"],
            page=page,
            size=size,
            category=category,
            type=type,
            tags=tags,
            search=search,
            sort_by=sort_by,
            sort_order=sort_order
        )
        
        return templates
        
    except Exception as e:
        logger.error(f"获取模板列表失败: {str(e)}")
        raise HTTPException(status_code=500, detail="获取模板列表失败")

@router.get("/{template_id}", response_model=TemplateInfo)
async def get_template_detail(
    template_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    获取模板详情
    
    - **template_id**: 模板ID
    """
    try:
        # 获取模板
        template = get_template_by_id(template_id)
        if not template:
            raise HTTPException(status_code=404, detail="模板不存在")
        
        # 检查访问权限
        if not template["is_public"] and template["owner_id"] != current_user["id"]:
            raise HTTPException(status_code=403, detail="无访问权限")
        
        # 增加使用计数
        increment_template_usage(template_id)
        
        return template
        
    except Exception as e:
        logger.error(f"获取模板详情失败: {str(e)}")
        raise HTTPException(status_code=500, detail="获取模板详情失败")

@router.put("/{template_id}", response_model=TemplateInfo)
async def update_template(
    template_id: str,
    request: TemplateUpdateRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    更新模板
    
    - **template_id**: 模板ID
    """
    try:
        # 验证模板归属
        template = get_template_by_id(template_id)
        if not template:
            raise HTTPException(status_code=404, detail="模板不存在")
        
        if template["owner_id"] != current_user["id"]:
            raise HTTPException(status_code=403, detail="无修改权限")
        
        # 更新模板
        update_template_by_id(template_id, request.dict(exclude_unset=True))
        
        return get_template_by_id(template_id)
        
    except Exception as e:
        logger.error(f"更新模板失败: {str(e)}")
        raise HTTPException(status_code=500, detail="更新模板失败")

@router.delete("/{template_id}")
async def delete_template(
    template_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    删除模板
    
    - **template_id**: 模板ID
    """
    try:
        # 验证模板归属
        template = get_template_by_id(template_id)
        if not template:
            raise HTTPException(status_code=404, detail="模板不存在")
        
        if template["owner_id"] != current_user["id"]:
            raise HTTPException(status_code=403, detail="无删除权限")
        
        # 删除模板
        delete_template_by_id(template_id)
        
        return {"code": 200, "message": "模板删除成功"}
        
    except Exception as e:
        logger.error(f"删除模板失败: {str(e)}")
        raise HTTPException(status_code=500, detail="删除模板失败")

@router.post("/{template_id}/rate")
async def rate_template(
    template_id: str,
    rating: int,
    current_user: dict = Depends(get_current_user)
):
    """
    评价模板
    
    - **template_id**: 模板ID
    - **rating**: 评分(1-5)
    """
    try:
        # 验证评分范围
        if rating < 1 or rating > 5:
            raise HTTPException(status_code=400, detail="评分必须在1-5之间")
        
        # 验证模板存在
        template = get_template_by_id(template_id)
        if not template:
            raise HTTPException(status_code=404, detail="模板不存在")
        
        # 检查访问权限
        if not template["is_public"] and template["owner_id"] != current_user["id"]:
            raise HTTPException(status_code=403, detail="无访问权限")
        
        # 提交评价
        submit_template_rating(template_id, current_user["id"], rating)
        
        return {"code": 200, "message": "评价成功"}
        
    except Exception as e:
        logger.error(f"评价模板失败: {str(e)}")
        raise HTTPException(status_code=500, detail="评价模板失败")
```

##### 知识库API

```python
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from typing import List, Optional
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/knowledge", tags=["knowledge"])

class KnowledgeUploadRequest(BaseModel):
    """知识上传请求模型"""
    title: str
    description: str
    category: str
    tags: List[str] = []
    type: str  # business, technical, internet

class KnowledgeSearchRequest(BaseModel):
    """知识搜索请求模型"""
    query: str
    category: Optional[str] = None
    type: Optional[str] = None
    tags: Optional[List[str]] = None
    top_k: int = 10

class KnowledgeInfo(BaseModel):
    """知识信息模型"""
    id: str
    title: str
    description: str
    category: str
    tags: List[str]
    type: str
    content: str
    created_at: datetime
    updated_at: datetime
    file_size: Optional[int] = None
    relevance_score: Optional[float] = None

@router.post("/upload", response_model=KnowledgeInfo)
async def upload_knowledge(
    title: str,
    description: str,
    category: str,
    tags: List[str] = [],
    type: str = "business",
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """
    上传知识文档
    
    - **title**: 标题
    - **description**: 描述
    - **category**: 分类
    - **tags**: 标签
    - **type**: 知识类型
    - **file**: 知识文件
    """
    try:
        # 验证用户权限
        if not check_user_permission(current_user, "knowledge:upload"):
            raise HTTPException(status_code=403, detail="无上传知识权限")
        
        # 验证文件类型
        allowed_types = ["application/pdf", "text/plain", "application/msword",
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]
        if file.content_type not in allowed_types:
            raise HTTPException(status_code=400, detail="不支持的文件类型")
        
        # 保存文件
        file_path = save_uploaded_file(file, current_user["id"])
        
        # 处理文档内容
        content = process_knowledge_file(file_path)
        
        # 向量化内容
        vectors = vectorize_content(content)
        
        # 创建知识记录
        knowledge_id = create_knowledge_record(
            title=title,
            description=description,
            category=category,
            tags=tags,
            type=type,
            content=content,
            file_path=file_path,
            vectors=vectors,
            owner_id=current_user["id"]
        )
        
        return get_knowledge_by_id(knowledge_id)
        
    except Exception as e:
        logger.error(f"上传知识失败: {str(e)}")
        raise HTTPException(status_code=500, detail="上传知识失败")

@router.post("/search", response_model=List[KnowledgeInfo])
async def search_knowledge(
    request: KnowledgeSearchRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    搜索知识
    
    - **query**: 搜索查询
    - **category**: 分类过滤
    - **type**: 类型过滤
    - **tags**: 标签过滤
    - **top_k**: 返回数量
    """
    try:
        # 验证用户权限
        if not check_user_permission(current_user, "knowledge:search"):
            raise HTTPException(status_code=403, detail="无搜索知识权限")
        
        # 执行搜索
        results = search_knowledge_base(
            query=request.query,
            user_id=current_user["id"],
            category=request.category,
            type=request.type,
            tags=request.tags,
            top_k=request.top_k
        )
        
        return results
        
    except Exception as e:
        logger.error(f"搜索知识失败: {str(e)}")
        raise HTTPException(status_code=500, detail="搜索知识失败")

@router.get("/", response_model=List[KnowledgeInfo])
async def list_knowledge(
    page: int = 1,
    size: int = 10,
    category: Optional[str] = None,
    type: Optional[str] = None,
    tags: Optional[List[str]] = None,
    current_user: dict = Depends(get_current_user)
):
    """
    获取知识列表
    
    - **page**: 页码
    - **size**: 每页数量
    - **category**: 分类过滤
    - **type**: 类型过滤
    - **tags**: 标签过滤
    """
    try:
        # 查询知识
        knowledge_list = get_user_knowledge(
            user_id=current_user["id"],
            page=page,
            size=size,
            category=category,
            type=type,
            tags=tags
        )
        
        return knowledge_list
        
    except Exception as e:
        logger.error(f"获取知识列表失败: {str(e)}")
        raise HTTPException(status_code=500, detail="获取知识列表失败")

@router.get("/{knowledge_id}", response_model=KnowledgeInfo)
async def get_knowledge_detail(
    knowledge_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    获取知识详情
    
    - **knowledge_id**: 知识ID
    """
    try:
        # 获取知识
        knowledge = get_knowledge_by_id(knowledge_id)
        if not knowledge:
            raise HTTPException(status_code=404, detail="知识不存在")
        
        # 检查访问权限
        if knowledge["owner_id"] != current_user["id"] and not knowledge["is_public"]:
            raise HTTPException(status_code=403, detail="无访问权限")
        
        return knowledge
        
    except Exception as e:
        logger.error(f"获取知识详情失败: {str(e)}")
        raise HTTPException(status_code=500, detail="获取知识详情失败")

@router.put("/{knowledge_id}", response_model=KnowledgeInfo)
async def update_knowledge(
    knowledge_id: str,
    title: Optional[str] = None,
    description: Optional[str] = None,
    category: Optional[str] = None,
    tags: Optional[List[str]] = None,
    current_user: dict = Depends(get_current_user)
):
    """
    更新知识
    
    - **knowledge_id**: 知识ID
    """
    try:
        # 验证知识归属
        knowledge = get_knowledge_by_id(knowledge_id)
        if not knowledge:
            raise HTTPException(status_code=404, detail="知识不存在")
        
        if knowledge["owner_id"] != current_user["id"]:
            raise HTTPException(status_code=403, detail="无修改权限")
        
        # 更新知识
        update_data = {}
        if title is not None:
            update_data["title"] = title
        if description is not None:
            update_data["description"] = description
        if category is not None:
            update_data["category"] = category
        if tags is not None:
            update_data["tags"] = tags
        
        update_knowledge_by_id(knowledge_id, update_data)
        
        return get_knowledge_by_id(knowledge_id)
        
    except Exception as e:
        logger.error(f"更新知识失败: {str(e)}")
        raise HTTPException(status_code=500, detail="更新知识失败")

@router.delete("/{knowledge_id}")
async def delete_knowledge(
    knowledge_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    删除知识
    
    - **knowledge_id**: 知识ID
    """
    try:
        # 验证知识归属
        knowledge = get_knowledge_by_id(knowledge_id)
        if not knowledge:
            raise HTTPException(status_code=404, detail="知识不存在")
        
        if knowledge["owner_id"] != current_user["id"]:
            raise HTTPException(status_code=403, detail="无删除权限")
        
        # 删除知识
        delete_knowledge_by_id(knowledge_id)
        
        return {"code": 200, "message": "知识删除成功"}
        
    except Exception as e:
        logger.error(f"删除知识失败: {str(e)}")
        raise HTTPException(status_code=500, detail="删除知识失败")
```

### 8.3 MCP协议集成

#### 8.3.1 MCP服务器实现

```python
from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.server.stdio import stdio_server
from mcp.types import (
    Resource, Tool, TextContent, ImageContent, EmbeddedResource,
    CallToolRequest, CallToolResult, GetResourceRequest, GetResourceResult,
    ListResourcesRequest, ListResourcesResult,
    ListToolsRequest, ListToolsResult
)
from typing import Any, Sequence
import json
import asyncio

# 创建MCP服务器
app = Server("lumoscribe-ai")

@app.list_resources()
async def handle_list_resources() -> list[Resource]:
    """
    列出可用资源
    """
    return [
        Resource(
            uri="document://templates",
            name="文档模板",
            description="可用的文档模板列表",
            mimeType="application/json"
        ),
        Resource(
            uri="knowledge://base",
            name="知识库",
            description="用户知识库内容",
            mimeType="application/json"
        ),
        Resource(
            uri="project://info",
            name="项目信息",
            description="当前项目信息",
            mimeType="application/json"
        )
    ]

@app.get_resource()
async def handle_get_resource(uri: str) -> GetResourceResult:
    """
    获取资源内容
    """
    if uri == "document://templates":
        templates = get_available_templates()
        return GetResourceResult(
            contents=[
                TextContent(
                    type="text",
                    text=json.dumps(templates, ensure_ascii=False, indent=2)
                )
            ]
        )
    elif uri == "knowledge://base":
        knowledge = get_user_knowledge_base()
        return GetResourceResult(
            contents=[
                TextContent(
                    type="text",
                    text=json.dumps(knowledge, ensure_ascii=False, indent=2)
                )
            ]
        )
    elif uri == "project://info":
        project_info = get_current_project_info()
        return GetResourceResult(
            contents=[
                TextContent(
                    type="text",
                    text=json.dumps(project_info, ensure_ascii=False, indent=2)
                )
            ]
        )
    else:
        raise ValueError(f"未知资源URI: {uri}")

@app.list_tools()
async def handle_list_tools() -> list[Tool]:
    """
    列出可用工具
    """
    return [
        Tool(
            name="generate_document",
            description="生成文档",
            inputSchema={
                "type": "object",
                "properties": {
                    "template_id": {
                        "type": "string",
                        "description": "模板ID"
                    },
                    "project_info": {
                        "type": "object",
                        "description": "项目信息"
                    },
                    "options": {
                        "type": "object",
                        "description": "生成选项",
                        "properties": {
                            "output_format": {
                                "type": "string",
                                "enum": ["pdf", "docx", "html"],
                                "default": "pdf"
                            },
                            "quality_check": {
                                "type": "boolean",
                                "default": true
                            }
                        }
                    }
                },
                "required": ["template_id", "project_info"]
            }
        ),
        Tool(
            name="search_knowledge",
            description="搜索知识库",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "搜索查询"
                    },
                    "category": {
                        "type": "string",
                        "description": "知识分类"
                    },
                    "top_k": {
                        "type": "integer",
                        "description": "返回结果数量",
                        "default": 5
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="analyze_template",
            description="分析模板结构",
            inputSchema={
                "type": "object",
                "properties": {
                    "template_path": {
                        "type": "string",
                        "description": "模板文件路径"
                    }
                },
                "required": ["template_path"]
            }
        ),
        Tool(
            name="check_document_quality",
            description="检查文档质量",
            inputSchema={
                "type": "object",
                "properties": {
                    "document_path": {
                        "type": "string",
                        "description": "文档文件路径"
                    },
                    "check_types": {
                        "type": "array",
                        "description": "检查类型",
                        "items": {
                            "type": "string",
                            "enum": ["format", "content", "consistency"]
                        },
                        "default": ["format", "content"]
                    }
                },
                "required": ["document_path"]
            }
        )
    ]

@app.call_tool()
async def handle_call_tool(name: str, arguments: dict | None) -> list[TextContent | ImageContent | EmbeddedResource]:
    """
    调用工具
    """
    if name == "generate_document":
        return await generate_document_tool(arguments)
    elif name == "search_knowledge":
        return await search_knowledge_tool(arguments)
    elif name == "analyze_template":
        return await analyze_template_tool(arguments)
    elif name == "check_document_quality":
        return await check_document_quality_tool(arguments)
    else:
        raise ValueError(f"未知工具: {name}")

async def generate_document_tool(arguments: dict) -> list[TextContent]:
    """
    文档生成工具
    """
    try:
        template_id = arguments["template_id"]
        project_info = arguments["project_info"]
        options = arguments.get("options", {})
        
        # 生成文档
        result = await generate_document_async(
            template_id=template_id,
            project_info=project_info,
            options=options
        )
        
        return [
            TextContent(
                type="text",
                text=json.dumps(result, ensure_ascii=False, indent=2)
            )
        ]
        
    except Exception as e:
        return [
            TextContent(
                type="text",
                text=f"文档生成失败: {str(e)}"
            )
        ]

async def search_knowledge_tool(arguments: dict) -> list[TextContent]:
    """
    知识搜索工具
    """
    try:
        query = arguments["query"]
        category = arguments.get("category")
        top_k = arguments.get("top_k", 5)
        
        # 搜索知识
        results = await search_knowledge_async(
            query=query,
            category=category,
            top_k=top_k
        )
        
        return [
            TextContent(
                type="text",
                text=json.dumps(results, ensure_ascii=False, indent=2)
            )
        ]
        
    except Exception as e:
        return [
            TextContent(
                type="text",
                text=f"知识搜索失败: {str(e)}"
            )
        ]

async def analyze_template_tool(arguments: dict) -> list[TextContent]:
    """
    模板分析工具
    """
    try:
        template_path = arguments["template_path"]
        
        # 分析模板
        result = await analyze_template_async(template_path)
        
        return [
            TextContent(
                type="text",
                text=json.dumps(result, ensure_ascii=False, indent=2)
            )
        ]
        
    except Exception as e:
        return [
            TextContent(
                type="text",
                text=f"模板分析失败: {str(e)}"
            )
        ]

async def check_document_quality_tool(arguments: dict) -> list[TextContent]:
    """
    文档质量检查工具
    """
    try:
        document_path = arguments["document_path"]
        check_types = arguments.get("check_types", ["format", "content"])
        
        # 检查文档质量
        result = await check_document_quality_async(
            document_path=document_path,
            check_types=check_types
        )
        
        return [
            TextContent(
                type="text",
                text=json.dumps(result, ensure_ascii=False, indent=2)
            )
        ]
        
    except Exception as e:
        return [
            TextContent(
                type="text",
                text=f"文档质量检查失败: {str(e)}"
            )
        ]

async def generate_document_async(template_id: str, project_info: dict, options: dict) -> dict:
    """
    异步文档生成
    """
    # 这里调用实际的文档生成服务
    # 模拟实现
    await asyncio.sleep(2)  # 模拟处理时间
    
    return {
        "task_id": "task_123456",
        "status": "completed",
        "document_id": "doc_789012",
        "download_url": "/api/v1/documents/doc_789012/download",
        "message": "文档生成成功"
    }

async def search_knowledge_async(query: str, category: str = None, top_k: int = 5) -> list:
    """
    异步知识搜索
    """
    # 这里调用实际的知识搜索服务
    # 模拟实现
    await asyncio.sleep(1)  # 模拟处理时间
    
    return [
        {
            "id": "knowledge_1",
            "title": "软件开发最佳实践",
            "content": "软件开发应该遵循的最佳实践...",
            "relevance_score": 0.95
        },
        {
            "id": "knowledge_2",
            "title": "项目管理指南",
            "content": "项目管理的核心要素...",
            "relevance_score": 0.87
        }
    ]

async def analyze_template_async(template_path: str) -> dict:
    """
    异步模板分析
    """
    # 这里调用实际的模板分析服务
    # 模拟实现
    await asyncio.sleep(1.5)  # 模拟处理时间
    
    return {
        "template_id": "template_123",
        "type": "word",
        "structure": {
            "sections": ["引言", "正文", "结论"],
            "placeholders": ["{{project_name}}", "{{date}}"],
            "format_rules": {}
        },
        "analysis": {
            "complexity": "medium",
            "estimated_time": 5
        }
    }

async def check_document_quality_async(document_path: str, check_types: list) -> dict:
    """
    异步文档质量检查
    """
    # 这里调用实际的文档质量检查服务
    # 模拟实现
    await asyncio.sleep(2)  # 模拟处理时间
    
    return {
        "overall_score": 85,
        "checks": {
            "format": {
                "score": 90,
                "issues": []
            },
            "content": {
                "score": 80,
                "issues": [
                    {
                        "type": "completeness",
                        "severity": "medium",
                        "message": "缺少项目背景说明"
                    }
                ]
            }
        },
        "recommendations": [
            "添加项目背景说明",
            "完善技术细节描述"
        ]
    }

# 启动MCP服务器
async def main():
    # 使用stdio传输运行服务器
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="lumoscribe-ai",
                server_version="1.0.0",
                capabilities=app.get_capabilities(
                    notification_options=None,
                    experimental_capabilities=None,
                ),
            ),
        )

if __name__ == "__main__":
    asyncio.run(main())
```

#### 8.3.2 MCP客户端集成

```python
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import asyncio
import json

class LumoscribeMCPClient:
    def __init__(self):
        self.session = None
        self.server_params = StdioServerParameters(
            command="python",
            args=["mcp_server.py"],
            env=None
        )
    
    async def connect(self):
        """
        连接到MCP服务器
        """
        self.session = await stdio_client(self.server_params)
        await self.session.initialize()
    
    async def disconnect(self):
        """
        断开MCP连接
        """
        if self.session:
            await self.session.close()
    
    async def generate_document(self, template_id: str, project_info: dict, options: dict = None):
        """
        生成文档
        """
        if not self.session:
            await self.connect()
        
        arguments = {
            "template_id": template_id,
            "project_info": project_info,
            "options": options or {}
        }
        
        result = await self.session.call_tool("generate_document", arguments)
        
        # 解析结果
        content = result.content[0].text if result.content else "{}"
        return json.loads(content)
    
    async def search_knowledge(self, query: str, category: str = None, top_k: int = 5):
        """
        搜索知识
        """
        if not self.session:
            await self.connect()
        
        arguments = {
            "query": query,
            "category": category,
            "top_k": top_k
        }
        
        result = await self.session.call_tool("search_knowledge", arguments)
        
        # 解析结果
        content = result.content[0].text if result.content else "[]"
        return json.loads(content)
    
    async def analyze_template(self, template_path: str):
        """
        分析模板
        """
        if not self.session:
            await self.connect()
        
        arguments = {
            "template_path": template_path
        }
        
        result = await self.session.call_tool("analyze_template", arguments)
        
        # 解析结果
        content = result.content[0].text if result.content else "{}"
        return json.loads(content)
    
    async def check_document_quality(self, document_path: str, check_types: list = None):
        """
        检查文档质量
        """
        if not self.session:
            await self.connect()
        
        arguments = {
            "document_path": document_path,
            "check_types": check_types or ["format", "content"]
        }
        
        result = await self.session.call_tool("check_document_quality", arguments)
        
        # 解析结果
        content = result.content[0].text if result.content else "{}"
        return json.loads(content)
    
    async def get_templates(self):
        """
        获取模板列表
        """
        if not self.session:
            await self.connect()
        
        result = await self.session.get_resource("document://templates")
        
        # 解析结果
        content = result.content[0].text if result.content else "[]"
        return json.loads(content)
    
    async def get_knowledge_base(self):
        """
        获取知识库
        """
        if not self.session:
            await self.connect()
        
        result = await self.session.get_resource("knowledge://base")
        
        # 解析结果
        content = result.content[0].text if result.content else "[]"
        return json.loads(content)
    
    async def get_project_info(self):
        """
        获取项目信息
        """
        if not self.session:
            await self.connect()
        
        result = await self.session.get_resource("project://info")
        
        # 解析结果
        content = result.content[0].text if result.content else "{}"
        return json.loads(content)

# 使用示例
async def example_usage():
    client = LumoscribeMCPClient()
    
    try:
        # 连接服务器
        await client.connect()
        
        # 生成文档
        project_info = {
            "name": "示例项目",
            "type": "软件开发",
            "description": "这是一个示例项目"
        }
        
        result = await client.generate_document(
            template_id="template_123",
            project_info=project_info,
            options={"output_format": "pdf"}
        )
        
        print("文档生成结果:", result)
        
        # 搜索知识
        knowledge_results = await client.search_knowledge(
            query="软件开发最佳实践",
            top_k=3
        )
        
        print("知识搜索结果:", knowledge_results)
        
        # 分析模板
        template_analysis = await client.analyze_template("templates/example.docx")
        
        print("模板分析结果:", template_analysis)
        
    finally:
        # 断开连接
        await client.disconnect()

if __name__ == "__main__":
    asyncio.run(example_usage())
```

---

## 9. 安全设计

### 9.1 安全架构

```mermaid
graph TB
    subgraph 网络安全层
        A[WAF防火墙]
        B[DDoS防护]
        C[SSL/TLS加密]
        D[VPN接入]
    end
    
    subgraph 认证授权层
        E[身份认证]
        F[权限管理]
        G[单点登录SSO]
        H[多因素认证MFA]
    end
    
    subgraph 应用安全层
        I[输入验证]
        J[输出编码]
        K[会话管理]
        L[CSRF防护]
    end
    
    subgraph 数据安全层
        M[数据加密]
        N[数据脱敏]
        O[访问控制]
        P[审计日志]
    end
    
    subgraph 基础安全层
        Q[主机安全]
        R[容器安全]
        S[网络安全]
        T[监控告警]
    end
    
    A --> E
    B --> E
    C --> E
    D --> E
    E --> I
    F --> I
    G --> I
    H --> I
    I --> M
    J --> M
    K --> M
    L --> M
    M --> Q
    N --> Q
    O --> Q
    P --> Q
```

### 9.2 身份认证与授权

#### 9.2.1 认证系统设计

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from passlib.context import CryptContext
from datetime import datetime, timedelta
import secrets
import hashlib
import redis

# 配置
SECRET_KEY = secrets.token_urlsafe(32)
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7

# 密码加密
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT Bearer
security = HTTPBearer()

# Redis连接
redis_client = redis.Redis(host='localhost', port=6379, db=0)

class AuthService:
    def __init__(self):
        self.secret_key = SECRET_KEY
        self.algorithm = ALGORITHM
        self.access_token_expire_minutes = ACCESS_TOKEN_EXPIRE_MINUTES
        self.refresh_token_expire_days = REFRESH_TOKEN_EXPIRE_DAYS
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """
        验证密码
        """
        return pwd_context.verify(plain_password, hashed_password)
    
    def get_password_hash(self, password: str) -> str:
        """
        生成密码哈希
        """
        return pwd_context.hash(password)
    
    def create_access_token(self, data: dict, expires_delta: timedelta = None) -> str:
        """
        创建访问令牌
        """
        to_encode = data.copy()
        
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=self.access_token_expire_minutes)
        
        to_encode.update({"exp": expire, "type": "access"})
        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        
        # 将令牌存储到Redis（用于撤销）
        token_key = f"access_token:{encoded_jwt}"
        redis_client.setex(token_key, self.access_token_expire_minutes * 60, "valid")
        
        return encoded_jwt
    
    def create_refresh_token(self, data: dict) -> str:
        """
        创建刷新令牌
        """
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(days=self.refresh_token_expire_days)
        to_encode.update({"exp": expire, "type": "refresh"})
        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        
        # 将刷新令牌存储到Redis
        token_key = f"refresh_token:{encoded_jwt}"
        redis_client.setex(token_key, self.refresh_token_expire_days * 24 * 3600, "valid")
        
        return encoded_jwt
    
    def verify_token(self, token: str, token_type: str = "access") -> dict:
        """
        验证令牌
        """
        try:
            # 检查令牌是否在Redis中存在（未被撤销）
            token_key = f"{token_type}_token:{token}"
            if not redis_client.exists(token_key):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="令牌已被撤销",
                    headers={"WWW-Authenticate": "Bearer"},
                )
            
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            
            # 验证令牌类型
            if payload.get("type") != token_type:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="令牌类型不匹配",
                    headers={"WWW-Authenticate": "Bearer"},
                )
            
            return payload
            
        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="无效令牌",
                headers={"WWW-Authenticate": "Bearer"},
            )
    
    def revoke_token(self, token: str, token_type: str = "access"):
        """
        撤销令牌
        """
        token_key = f"{token_type}_token:{token}"
        redis_client.delete(token_key)
    
    def refresh_access_token(self, refresh_token: str) -> str:
        """
        刷新访问令牌
        """
        payload = self.verify_token(refresh_token, "refresh")
        
        # 创建新的访问令牌
        access_token = self.create_access_token(
            data={"sub": payload["sub"], "user_id": payload["user_id"]}
        )
        
        return access_token

class UserService:
    def __init__(self, db_session):
        self.db = db_session
        self.auth_service = AuthService()
    
    def authenticate_user(self, username: str, password: str) -> dict:
        """
        用户认证
        """
        # 查询用户
        user = self.db.query(User).filter(User.username == username).first()
        if not user:
            return None
        
        # 验证密码
        if not self.auth_service.verify_password(password, user.hashed_password):
            return None
        
        # 检查用户状态
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="用户账户已被禁用"
            )
        
        return user
    
    def create_user(self, username: str, email: str, password: str, **kwargs) -> dict:
        """
        创建用户
        """
        # 检查用户名是否已存在
        if self.db.query(User).filter(User.username == username).first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="用户名已存在"
            )
        
        # 检查邮箱是否已存在
        if self.db.query(User).filter(User.email == email).first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="邮箱已存在"
            )
        
        # 创建用户
        hashed_password = self.auth_service.get_password_hash(password)
        user = User(
            username=username,
            email=email,
            hashed_password=hashed_password,
            **kwargs
        )
        
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        
        return user
    
    def change_password(self, user_id: str, old_password: str, new_password: str):
        """
        修改密码
        """
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户不存在"
            )
        
        # 验证旧密码
        if not self.auth_service.verify_password(old_password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="旧密码不正确"
            )
        
        # 更新密码
        user.hashed_password = self.auth_service.get_password_hash(new_password)
        user.password_changed_at = datetime.utcnow()
        
        self.db.commit()
    
    def enable_mfa(self, user_id: str, mfa_secret: str, backup_codes: list):
        """
        启用多因素认证
        """
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户不存在"
            )
        
        user.mfa_enabled = True
        user.mfa_secret = mfa_secret
        user.backup_codes = backup_codes
        
        self.db.commit()

# 依赖注入
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """
    获取当前用户
    """
    auth_service = AuthService()
    token = credentials.credentials
    
    try:
        payload = auth_service.verify_token(token, "access")
        user_id = payload.get("user_id")
        
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="无效令牌",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # 从数据库获取用户信息
        user = get_user_by_id(user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户不存在",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        return user
        
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效令牌",
            headers={"WWW-Authenticate": "Bearer"},
        )

async def get_current_active_user(current_user: dict = Depends(get_current_user)) -> dict:
    """
    获取当前活跃用户
    """
    if not current_user.get("is_active"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="用户账户已被禁用"
        )
    return current_user

def check_user_permission(user: dict, permission: str) -> bool:
    """
    检查用户权限
    """
    user_permissions = user.get("permissions", [])
    return permission in user_permissions

def require_permission(permission: str):
    """
    权限装饰器
    """
    def permission_checker(current_user: dict = Depends(get_current_active_user)):
        if not check_user_permission(current_user, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="权限不足"
            )
        return current_user
    
    return permission_checker
```

#### 9.2.2 权限管理系统

```python
from enum import Enum
from typing import List, Dict, Set
import json

class Permission(Enum):
    """权限枚举"""
    # 文档权限
    DOCUMENT_CREATE = "document:create"
    DOCUMENT_READ = "document:read"
    DOCUMENT_UPDATE = "document:update"
    DOCUMENT_DELETE = "document:delete"
    DOCUMENT_DOWNLOAD = "document:download"
    
    # 模板权限
    TEMPLATE_CREATE = "template:create"
    TEMPLATE_READ = "template:read"
    TEMPLATE_UPDATE = "template:update"
    TEMPLATE_DELETE = "template:delete"
    TEMPLATE_SHARE = "template:share"
    
    # 知识库权限
    KNOWLEDGE_CREATE = "knowledge:create"
    KNOWLEDGE_READ = "knowledge:read"
    KNOWLEDGE_UPDATE = "knowledge:update"
    KNOWLEDGE_DELETE = "knowledge:delete"
    KNOWLEDGE_SEARCH = "knowledge:search"
    
    # 项目权限
    PROJECT_CREATE = "project:create"
    PROJECT_READ = "project:read"
    PROJECT_UPDATE = "project:update"
    PROJECT_DELETE = "project:delete"
    PROJECT_MANAGE = "project:manage"
    
    # 用户权限
    USER_CREATE = "user:create"
    USER_READ = "user:read"
    USER_UPDATE = "user:update"
    USER_DELETE = "user:delete"
    USER_MANAGE = "user:manage"
    
    # 系统权限
    SYSTEM_ADMIN = "system:admin"
    SYSTEM_MONITOR = "system:monitor"
    SYSTEM_CONFIG = "system:config"

class Role(Enum):
    """角色枚举"""
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    MANAGER = "manager"
    USER = "user"
    GUEST = "guest"

class PermissionManager:
    """权限管理器"""
    
    def __init__(self):
        self.role_permissions = self._init_role_permissions()
        self.resource_permissions = self._init_resource_permissions()
    
    def _init_role_permissions(self) -> Dict[Role, Set[Permission]]:
        """初始化角色权限映射"""
        return {
            Role.SUPER_ADMIN: {perm for perm in Permission},  # 超级管理员拥有所有权限
            
            Role.ADMIN: {
                # 文档权限
                Permission.DOCUMENT_CREATE, Permission.DOCUMENT_READ, 
                Permission.DOCUMENT_UPDATE, Permission.DOCUMENT_DELETE,
                
                # 模板权限
                Permission.TEMPLATE_CREATE, Permission.TEMPLATE_READ,
                Permission.TEMPLATE_UPDATE, Permission.TEMPLATE_DELETE,
                Permission.TEMPLATE_SHARE,
                
                # 知识库权限
                Permission.KNOWLEDGE_CREATE, Permission.KNOWLEDGE_READ,
                Permission.KNOWLEDGE_UPDATE, Permission.KNOWLEDGE_DELETE,
                Permission.KNOWLEDGE_SEARCH,
                
                # 项目权限
                Permission.PROJECT_CREATE, Permission.PROJECT_READ,
                Permission.PROJECT_UPDATE, Permission.PROJECT_DELETE,
                Permission.PROJECT_MANAGE,
                
                # 用户权限
                Permission.USER_CREATE, Permission.USER_READ,
                Permission.USER_UPDATE, Permission.USER_DELETE,
                
                # 系统权限
                Permission.SYSTEM_MONITOR, Permission.SYSTEM_CONFIG
            },
            
            Role.MANAGER: {
                # 文档权限
                Permission.DOCUMENT_CREATE, Permission.DOCUMENT_READ, 
                Permission.DOCUMENT_UPDATE, Permission.DOCUMENT_DOWNLOAD,
                
                # 模板权限
                Permission.TEMPLATE_CREATE, Permission.TEMPLATE_READ,
                Permission.TEMPLATE_UPDATE, Permission.TEMPLATE_SHARE,
                
                # 知识库权限
                Permission.KNOWLEDGE_CREATE, Permission.KNOWLEDGE_READ,
                Permission.KNOWLEDGE_UPDATE, Permission.KNOWLEDGE_SEARCH,
                
                # 项目权限
                Permission.PROJECT_CREATE, Permission.PROJECT_READ,
                Permission.PROJECT_UPDATE, Permission.PROJECT_MANAGE,
                
                # 用户权限
                Permission.USER_READ
            },
            
            Role.USER: {
                # 文档权限
                Permission.DOCUMENT_CREATE, Permission.DOCUMENT_READ, 
                Permission.DOCUMENT_UPDATE, Permission.DOCUMENT_DOWNLOAD,
                
                # 模板权限
                Permission.TEMPLATE_READ,
                
                # 知识库权限
                Permission.KNOWLEDGE_CREATE, Permission.KNOWLEDGE_READ,
                Permission.KNOWLEDGE_UPDATE, Permission.KNOWLEDGE_SEARCH,
                
                # 项目权限
                Permission.PROJECT_READ
            },
            
            Role.GUEST: {
                # 只读权限
                Permission.DOCUMENT_READ,
                Permission.TEMPLATE_READ,
                Permission.KNOWLEDGE_READ,
                Permission.PROJECT_READ
            }
        }
    
    def _init_resource_permissions(self) -> Dict[str, Set[Permission]]:
        """初始化资源权限映射"""
        return {
            "document": {
                Permission.DOCUMENT_CREATE, Permission.DOCUMENT_READ,
                Permission.DOCUMENT_UPDATE, Permission.DOCUMENT_DELETE,
                Permission.DOCUMENT_DOWNLOAD
            },
            "template": {
                Permission.TEMPLATE_CREATE, Permission.TEMPLATE_READ,
                Permission.TEMPLATE_UPDATE, Permission.TEMPLATE_DELETE,
                Permission.TEMPLATE_SHARE
            },
            "knowledge": {
                Permission.KNOWLEDGE_CREATE, Permission.KNOWLEDGE_READ,
                Permission.KNOWLEDGE_UPDATE, Permission.KNOWLEDGE_DELETE,
                Permission.KNOWLEDGE_SEARCH
            },
            "project": {
                Permission.PROJECT_CREATE, Permission.PROJECT_READ,
                Permission.PROJECT_UPDATE, Permission.PROJECT_DELETE,
                Permission.PROJECT_MANAGE
            },
            "user": {
                Permission.USER_CREATE, Permission.USER_READ,
                Permission.USER_UPDATE, Permission.USER_DELETE,
                Permission.USER_MANAGE
            },
            "system": {
                Permission.SYSTEM_ADMIN, Permission.SYSTEM_MONITOR,
                Permission.SYSTEM_CONFIG
            }
        }
    
    def get_role_permissions(self, role: Role) -> Set[Permission]:
        """获取角色权限"""
        return self.role_permissions.get(role, set())
    
    def get_resource_permissions(self, resource: str) -> Set[Permission]:
        """获取资源权限"""
        return self.resource_permissions.get(resource, set())
    
    def has_permission(self, user_permissions: Set[Permission], permission: Permission) -> bool:
        """检查是否有指定权限"""
        return permission in user_permissions
    
    def has_any_permission(self, user_permissions: Set[Permission], permissions: List[Permission]) -> bool:
        """检查是否有任意一个权限"""
        return any(perm in user_permissions for perm in permissions)
    
    def has_all_permissions(self, user_permissions: Set[Permission], permissions: List[Permission]) -> bool:
        """检查是否有所有权限"""
        return all(perm in user_permissions for perm in permissions)
    
    def can_access_resource(self, user_permissions: Set[Permission], resource: str, action: str) -> bool:
        """检查是否可以访问资源"""
        resource_permissions = self.get_resource_permissions(resource)
        
        # 构造权限名称
        permission_name = f"{resource}:{action}"
        
        try:
            permission = Permission(permission_name)
            return permission in user_permissions and permission in resource_permissions
        except ValueError:
            return False
    
    def add_role_permission(self, role: Role, permission: Permission):
        """为角色添加权限"""
        if role in self.role_permissions:
            self.role_permissions[role].add(permission)
    
    def remove_role_permission(self, role: Role, permission: Permission):
        """从角色移除权限"""
        if role in self.role_permissions:
            self.role_permissions[role].discard(permission)

class UserPermissionService:
    """用户权限服务"""
    
    def __init__(self, db_session):
        self.db = db_session
        self.permission_manager = PermissionManager()
    
    def get_user_permissions(self, user_id: str) -> Set[Permission]:
        """获取用户权限"""
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            return set()
        
        # 获取角色权限
        role = Role(user.role)
        role_permissions = self.permission_manager.get_role_permissions(role)
        
        # 获取用户自定义权限
        user_permissions = set()
        for user_perm in user.user_permissions:
            try:
                permission = Permission(user_perm.permission)
                user_permissions.add(permission)
            except ValueError:
                continue
        
        # 合并权限
        return role_permissions.union(user_permissions)
    
    def grant_user_permission(self, user_id: str, permission: Permission):
        """授予用户权限"""
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户不存在"
            )
        
        # 检查权限是否已存在
        existing = self.db.query(UserPermission).filter(
            UserPermission.user_id == user_id,
            UserPermission.permission == permission.value
        ).first()
        
        if existing:
            return  # 权限已存在
        
        # 添加权限
        user_permission = UserPermission(
            user_id=user_id,
            permission=permission.value
        )
        
        self.db.add(user_permission)
        self.db.commit()
    
    def revoke_user_permission(self, user_id: str, permission: Permission):
        """撤销用户权限"""
        user_permission = self.db.query(UserPermission).filter(
            UserPermission.user_id == user_id,
            UserPermission.permission == permission.value
        ).first()
        
        if user_permission:
            self.db.delete(user_permission)
            self.db.commit()
    
    def change_user_role(self, user_id: str, new_role: Role):
        """修改用户角色"""
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户不存在"
            )
        
        user.role = new_role.value
        self.db.commit()
    
    def check_user_permission(self, user_id: str, permission: Permission) -> bool:
        """检查用户权限"""
        user_permissions = self.get_user_permissions(user_id)
        return self.permission_manager.has_permission(user_permissions, permission)
    
    def check_user_resource_access(self, user_id: str, resource: str, action: str) -> bool:
        """检查用户资源访问权限"""
        user_permissions = self.get_user_permissions(user_id)
        return self.permission_manager.can_access_resource(user_permissions, resource, action)

# 权限装饰器
def require_permission(permission: Permission):
    """权限装饰器"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            # 获取当前用户
            current_user = kwargs.get('current_user')
            if not current_user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="未认证"
                )
            
            # 检查权限
            permission_service = UserPermissionService(get_db_session())
            if not permission_service.check_user_permission(current_user['id'], permission):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="权限不足"
                )
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator

def require_resource_access(resource: str, action: str):
    """资源访问权限装饰器"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            # 获取当前用户
            current_user = kwargs.get('current_user')
            if not current_user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="未认证"
                )
            
            # 检查资源访问权限
            permission_service = UserPermissionService(get_db_session())
            if not permission_service.check_user_resource_access(
                current_user['id'], resource, action
            ):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="权限不足"
                )
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator
```

### 9.3 数据安全

#### 9.3.1 数据加密

```python
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import os
import json
from typing import Any, Dict, Union

class DataEncryption:
    """数据加密服务"""
    
    def __init__(self, password: str = None):
        if password:
            self.key = self._derive_key(password)
        else:
            self.key = Fernet.generate_key()
        
        self.cipher = Fernet(self.key)
    
    def _derive_key(self, password: str) -> bytes:
        """从密码派生密钥"""
        salt = b'lumoscribe_salt'  # 在实际应用中应该使用随机盐
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return key
    
    def encrypt_data(self, data: Union[str, bytes, Dict, Any]) -> str:
        """加密数据"""
        if isinstance(data, dict):
            data = json.dumps(data, ensure_ascii=False).encode()
        elif isinstance(data, str):
            data = data.encode()
        
        encrypted_data = self.cipher.encrypt(data)
        return base64.urlsafe_b64encode(encrypted_data).decode()
    
    def decrypt_data(self, encrypted_data: str) -> Union[str, Dict]:
        """解密数据"""
        encrypted_bytes = base64.urlsafe_b64decode(encrypted_data.encode())
        decrypted_data = self.cipher.decrypt(encrypted_bytes)
        
        try:
            # 尝试解析为JSON
            return json.loads(decrypted_data.decode())
        except json.JSONDecodeError:
            # 如果不是JSON，返回字符串
            return decrypted_data.decode()

class FieldEncryption:
    """字段级加密"""
    
    def __init__(self):
        self.encryption_service = DataEncryption()
    
    def encrypt_sensitive_fields(self, data: Dict, sensitive_fields: List[str]) -> Dict:
        """加密敏感字段"""
        encrypted_data = data.copy()
        
        for field in sensitive_fields:
            if field in encrypted_data:
                value = encrypted_data[field]
                if value:  # 只加密非空值
                    encrypted_data[field] = self.encryption_service.encrypt_data(value)
        
        return encrypted_data
    
    def decrypt_sensitive_fields(self, data: Dict, sensitive_fields: List[str]) -> Dict:
        """解密敏感字段"""
        decrypted_data = data.copy()
        
        for field in sensitive_fields:
            if field in decrypted_data:
                value = decrypted_data[field]
                if value:  # 只解密非空值
                    try:
                        decrypted_data[field] = self.encryption_service.decrypt_data(value)
                    except Exception:
                        # 解密失败，保持原值
                        pass
        
        return decrypted_data

class DatabaseEncryption:
    """数据库加密"""
    
    def __init__(self):
        self.field_encryption = FieldEncryption()
        self.sensitive_fields = [
            'email', 'phone', 'id_card', 'bank_account',
            'password', 'secret_key', 'access_token'
        ]
    
    def encrypt_user_data(self, user_data: Dict) -> Dict:
        """加密用户数据"""
        return self.field_encryption.encrypt_sensitive_fields(
            user_data, self.sensitive_fields
        )
    
    def decrypt_user_data(self, user_data: Dict) -> Dict:
        """解密用户数据"""
        return self.field_encryption.decrypt_sensitive_fields(
            user_data, self.sensitive_fields
        )

class FileEncryption:
    """文件加密"""
    
    def __init__(self):
        self.encryption_service = DataEncryption()
    
    def encrypt_file(self, file_path: str, output_path: str = None) -> str:
        """加密文件"""
        if not output_path:
            output_path = file_path + '.encrypted'
        
        with open(file_path, 'rb') as f:
            file_data = f.read()
        
        encrypted_data = self.encryption_service.cipher.encrypt(file_data)
        
        with open(output_path, 'wb') as f:
            f.write(encrypted_data)
        
        return output_path
    
    def decrypt_file(self, encrypted_file_path: str, output_path: str = None) -> str:
        """解密文件"""
        if not output_path:
            # 移除.encrypted后缀
            if encrypted_file_path.endswith('.encrypted'):
                output_path = encrypted_file_path[:-10]
            else:
                output_path = encrypted_file_path + '.decrypted'
        
        with open(encrypted_file_path, 'rb') as f:
            encrypted_data = f.read()
        
        decrypted_data = self.encryption_service.cipher.decrypt(encrypted_data)
        
        with open(output_path, 'wb') as f:
            f.write(decrypted_data)
        
        return output_path
```

#### 9.3.2 数据脱敏

```python
import re
import hashlib
import random
import string
from typing import Dict, List, Any

class DataMasking:
    """数据脱敏服务"""
    
    def __init__(self):
        self.masking_rules = {
            'email': self.mask_email,
            'phone': self.mask_phone,
            'id_card': self.mask_id_card,
            'bank_account': self.mask_bank_account,
            'name': self.mask_name,
            'address': self.mask_address
        }
    
    def mask_data(self, data: Dict, masking_config: Dict = None) -> Dict:
        """脱敏数据"""
        if not masking_config:
            masking_config = {field: 'default' for field in data.keys()}
        
        masked_data = data.copy()
        
        for field, mask_type in masking_config.items():
            if field in masked_data:
                value = masked_data[field]
                if value:
                    if mask_type == 'default':
                        # 根据字段名自动选择脱敏规则
                        mask_type = self._detect_mask_type(field)
                    
                    if mask_type in self.masking_rules:
                        masked_data[field] = self.masking_rules[mask_type](value)
        
        return masked_data
    
    def _detect_mask_type(self, field_name: str) -> str:
        """检测脱敏类型"""
        field_name_lower = field_name.lower()
        
        if 'email' in field_name_lower or '邮箱' in field_name_lower:
            return 'email'
        elif 'phone' in field_name_lower or '电话' in field_name_lower or '手机' in field_name_lower:
            return 'phone'
        elif 'id_card' in field_name_lower or '身份证' in field_name_lower:
            return 'id_card'
        elif 'bank' in field_name_lower or '银行' in field_name_lower or 'account' in field_name_lower:
            return 'bank_account'
        elif 'name' in field_name_lower or '姓名' in field_name_lower:
            return 'name'
        elif 'address' in field_name_lower or '地址' in field_name_lower:
            return 'address'
        else:
            return 'default'
    
    def mask_email(self, email: str) -> str:
        """脱敏邮箱"""
        if '@' not in email:
            return email
        
        local, domain = email.split('@', 1)
        
        if len(local) <= 2:
            masked_local = '*' * len(local)
        else:
            masked_local = local[0] + '*' * (len(local) - 2) + local[-1]
        
        return f"{masked_local}@{domain}"
    
    def mask_phone(self, phone: str) -> str:
        """脱敏手机号"""
        # 移除非数字字符
        phone_digits = re.sub(r'\D', '', phone)
        
        if len(phone_digits) != 11:
            return phone
        
        return phone_digits[:3] + '*' * 4 + phone_digits[7:]
    
    def mask_id_card(self, id_card: str) -> str:
        """脱敏身份证"""
        # 移除非数字和X字符
        id_card_clean = re.sub(r'[^0-9X]', '', id_card.upper())
        
        if len(id_card_clean) != 18:
            return id_card
        
        return id_card_clean[:6] + '*' * 8 + id_card_clean[14:]
    
    def mask_bank_account(self, account: str) -> str:
        """脱敏银行账号"""
        # 移除非数字字符
        account_digits = re.sub(r'\D', '', account)
        
        if len(account_digits) <= 4:
            return account
        
        return '*' * (len(account_digits) - 4) + account_digits[-4:]
    
    def mask_name(self, name: str) -> str:
        """脱敏姓名"""
        if len(name) <= 1:
            return name
        elif len(name) == 2:
            return name[0] + '*'
        else:
            return name[0] + '*' * (len(name) - 2) + name[-1]
    
    def mask_address(self, address: str) -> str:
        """脱敏地址"""
        if len(address) <= 8:
            return '*' * len(address)
        else:
            return address[:4] + '*' * (len(address) - 8) + address[-4:]

class AuditLogService:
    """审计日志服务"""
    
    def __init__(self, db_session):
        self.db = db_session
        self.data_masking = DataMasking()
    
    def log_user_action(self, user_id: str, action: str, resource: str, 
                      resource_id: str = None, details: Dict = None):
        """记录用户操作"""
        audit_log = AuditLog(
            user_id=user_id,
            action=action,
            resource=resource,
            resource_id=resource_id,
            ip_address=self._get_client_ip(),
            user_agent=self._get_user_agent(),
            details=details or {}
        )
        
        self.db.add(audit_log)
        self.db.commit()
    
    def log_data_access(self, user_id: str, table: str, record_id: str, 
                      operation: str, fields: List[str] = None):
        """记录数据访问"""
        # 获取记录数据
        record = self._get_record(table, record_id)
        if not record:
            return
        
        # 脱敏敏感数据
        masking_config = {field: 'default' for field in fields} if fields else None
        masked_record = self.data_masking.mask_data(record, masking_config)
        
        audit_log = DataAccessLog(
            user_id=user_id,
            table_name=table,
            record_id=record_id,
            operation=operation,
            accessed_fields=fields,
            masked_data=masked_record,
            ip_address=self._get_client_ip(),
            timestamp=datetime.utcnow()
        )
        
        self.db.add(audit_log)
        self.db.commit()
    
    def log_security_event(self, event_type: str, severity: str, 
                         description: str, user_id: str = None, 
                         details: Dict = None):
        """记录安全事件"""
        security_log = SecurityLog(
            event_type=event_type,
            severity=severity,
            description=description,
            user_id=user_id,
            ip_address=self._get_client_ip(),
            details=details or {}
        )
        
        self.db.add(security_log)
        self.db.commit()
    
    def get_user_audit_logs(self, user_id: str, start_date: datetime = None, 
                          end_date: datetime = None, page: int = 1, 
                          size: int = 10) -> List[AuditLog]:
        """获取用户审计日志"""
        query = self.db.query(AuditLog).filter(AuditLog.user_id == user_id)
        
        if start_date:
            query = query.filter(AuditLog.timestamp >= start_date)
        
        if end_date:
            query = query.filter(AuditLog.timestamp <= end_date)
        
        return query.order_by(AuditLog.timestamp.desc()).offset(
            (page - 1) * size
        ).limit(size).all()
    
    def get_security_events(self, event_type: str = None, severity: str = None,
                          start_date: datetime = None, end_date: datetime = None,
                          page: int = 1, size: int = 10) -> List[SecurityLog]:
        """获取安全事件"""
        query = self.db.query(SecurityLog)
        
        if event_type:
            query = query.filter(SecurityLog.event_type == event_type)
        
        if severity:
            query = query.filter(SecurityLog.severity == severity)
        
        if start_date:
            query = query.filter(SecurityLog.timestamp >= start_date)
        
        if end_date:
            query = query.filter(SecurityLog.timestamp <= end_date)
        
        return query.order_by(SecurityLog.timestamp.desc()).offset(
            (page - 1) * size
        ).limit(size).all()
    
    def _get_client_ip(self) -> str:
        """获取客户端IP"""
        # 在实际应用中，应该从请求上下文中获取
        return "127.0.0.1"
    
    def _get_user_agent(self) -> str:
        """获取用户代理"""
        # 在实际应用中，应该从请求上下文中获取
        return "Lumoscribe AI Client"
    
    def _get_record(self, table: str, record_id: str) -> Dict:
        """获取记录数据"""
        # 在实际应用中，应该根据表名查询数据库
        return {}
```

### 9.4 安全监控与防护

#### 9.4.1 安全监控系统

```python
import time
import threading
from collections import defaultdict, deque
from datetime import datetime, timedelta
from typing import Dict, List, Callable, Any
import json
import requests

class SecurityMonitor:
    """安全监控系统"""
    
    def __init__(self):
        self.failed_login_attempts = defaultdict(list)
        self.api_requests = defaultdict(lambda: deque(maxlen=1000))
        self.suspicious_activities = []
        self.blocked_ips = set()
        self.alert_callbacks = []
        self.monitoring_active = True
        
        # 启动监控线程
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
    
    def register_alert_callback(self, callback: Callable[[Dict], None]):
        """注册告警回调"""
        self.alert_callbacks.append(callback)
    
    def record_failed_login(self, ip: str, username: str):
        """记录失败登录"""
        now = time.time()
        self.failed_login_attempts[ip].append(now)
        
        # 检查是否需要阻止IP
        self._check_failed_login_threshold(ip)
    
    def record_api_request(self, ip: str, endpoint: str, user_id: str = None):
        """记录API请求"""
        now = time.time()
        self.api_requests[ip].append({
            'timestamp': now,
            'endpoint': endpoint,
            'user_id': user_id
        })
        
        # 检查是否需要限流
        self._check_rate_limit(ip)
    
    def record_suspicious_activity(self, activity_type: str, ip: str, 
                                details: Dict = None):
        """记录可疑活动"""
        activity = {
            'type': activity_type,
            'ip': ip,
            'timestamp': datetime.utcnow(),
            'details': details or {}
        }
        
        self.suspicious_activities.append(activity)
        
        # 触发告警
        self._trigger_alert({
            'type': 'suspicious_activity',
            'severity': 'medium',
            'message': f'检测到可疑活动: {activity_type}',
            'data': activity
        })
    
    def block_ip(self, ip: str, duration: int = 3600, reason: str = None):
        """阻止IP"""
        self.blocked_ips.add(ip)
        
        # 记录阻止事件
        self._trigger_alert({
            'type': 'ip_blocked',
            'severity': 'high',
            'message': f'IP {ip} 已被阻止',
            'data': {
                'ip': ip,
                'duration': duration,
                'reason': reason
            }
        })
        
        # 设置定时解除阻止
        threading.Timer(duration, self._unblock_ip, args=[ip]).start()
    
    def is_ip_blocked(self, ip: str) -> bool:
        """检查IP是否被阻止"""
        return ip in self.blocked_ips
    
    def _check_failed_login_threshold(self, ip: str):
        """检查失败登录阈值"""
        now = time.time()
        recent_attempts = [
            attempt for attempt in self.failed_login_attempts[ip]
            if now - attempt < 300  # 5分钟内
        ]
        
        if len(recent_attempts) >= 5:  # 5分钟内失败5次
            self.block_ip(ip, 1800, "5分钟内登录失败次数过多")  # 阻止30分钟
            
            self._trigger_alert({
                'type': 'brute_force_attack',
                'severity': 'high',
                'message': f'检测到暴力破解攻击，IP: {ip}',
                'data': {
                    'ip': ip,
                    'attempts': len(recent_attempts),
                    'time_window': 300
                }
            })
    
    def _check_rate_limit(self, ip: str):
        """检查API限流"""
        now = time.time()
        recent_requests = [
            req for req in self.api_requests[ip]
            if now - req['timestamp'] < 60  # 1分钟内
        ]
        
        if len(recent_requests) > 100:  # 1分钟内超过100次请求
            self.block_ip(ip, 300, "API请求频率过高")  # 阻止5分钟
            
            self._trigger_alert({
                'type': 'rate_limit_exceeded',
                'severity': 'medium',
                'message': f'API请求频率过高，IP: {ip}',
                'data': {
                    'ip': ip,
                    'requests': len(recent_requests),
                    'time_window': 60
                }
            })
    
    def _unblock_ip(self, ip: str):
        """解除IP阻止"""
        self.blocked_ips.discard(ip)
        
        self._trigger_alert({
            'type': 'ip_unblocked',
            'severity': 'low',
            'message': f'IP {ip} 阻止已解除',
            'data': {'ip': ip}
        })
    
    def _trigger_alert(self, alert: Dict):
        """触发告警"""
        # 记录告警
        alert['timestamp'] = datetime.utcnow()
        
        # 调用所有注册的回调
        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                print(f"告警回调执行失败: {e}")
    
    def _monitor_loop(self):
        """监控循环"""
        while self.monitoring_active:
            try:
                # 清理过期的失败登录记录
                now = time.time()
                for ip in list(self.failed_login_attempts.keys()):
                    self.failed_login_attempts[ip] = [
                        attempt for attempt in self.failed_login_attempts[ip]
                        if now - attempt < 3600  # 保留1小时内的记录
                    ]
                    
                    if not self.failed_login_attempts[ip]:
                        del self.failed_login_attempts[ip]
                
                # 其他监控逻辑...
                
                time.sleep(60)  # 每分钟执行一次
                
            except Exception as e:
                print(f"监控循环出错: {e}")
                time.sleep(60)

class WebApplicationFirewall:
    """Web应用防火墙"""
    
    def __init__(self):
        self.rules = self._load_waf_rules()
        self.security_monitor = SecurityMonitor()
    
    def _load_waf_rules(self) -> List[Dict]:
        """加载WAF规则"""
        return [
            {
                'name': 'SQL注入检测',
                'pattern': r'(?i)(union|select|insert|update|delete|drop|create|alter|exec|execute)\s',
                'action': 'block',
                'severity': 'high'
            },
            {
                'name': 'XSS攻击检测',
                'pattern': r'(?i)(<script|<iframe|javascript:|vbscript:|onload=|onerror=)',
                'action': 'block',
                'severity': 'high'
            },
            {
                'name': '路径遍历检测',
                'pattern': r'(\.\./|\.\.\\)',
                'action': 'block',
                'severity': 'medium'
            },
            {
                'name': '命令注入检测',
                'pattern': r'(?i)(;|\||&|`|\$\(|\${)',
                'action': 'block',
                'severity': 'high'
            },
            {
                'name': '文件包含攻击检测',
                'pattern': r'(?i)(php://|file://|data://|expect://)',
                'action': 'block',
                'severity': 'high'
            }
        ]
    
    def check_request(self, request_data: Dict, client_ip: str) -> Dict:
        """检查请求"""
        # 检查IP是否被阻止
        if self.security_monitor.is_ip_blocked(client_ip):
            return {
                'allowed': False,
                'reason': 'IP已被阻止',
                'action': 'block'
            }
        
        # 检查WAF规则
        for rule in self.rules:
            if self._match_rule(rule, request_data):
                self.security_monitor.record_suspicious_activity(
                    activity_type=rule['name'],
                    ip=client_ip,
                    details={
                        'rule': rule['name'],
                        'pattern': rule['pattern'],
                        'matched_data': request_data
                    }
                )
                
                if rule['action'] == 'block':
                    return {
                        'allowed': False,
                        'reason': f'违反WAF规则: {rule["name"]}',
                        'action': 'block'
                    }
        
        return {'allowed': True}
    
    def _match_rule(self, rule: Dict, request_data: Dict) -> bool:
        """匹配规则"""
        pattern = rule['pattern']
        
        # 检查URL参数
        for key, value in request_data.get('query_params', {}).items():
            if re.search(pattern, str(value)):
                return True
        
        # 检查请求体
        body = request_data.get('body', '')
        if body and re.search(pattern, body):
            return True
        
        # 检查头部
        for key, value in request_data.get('headers', {}).items():
            if re.search(pattern, str(value)):
                return True
        
        return False

class IntrusionDetectionSystem:
    """入侵检测系统"""
    
    def __init__(self):
        self.anomaly_detector = AnomalyDetector()
        self.security_monitor = SecurityMonitor()
        self.baseline_metrics = {}
        self.alert_thresholds = {
            'error_rate': 0.05,  # 错误率超过5%
            'response_time': 2000,  # 响应时间超过2秒
            'memory_usage': 0.9,  # 内存使用率超过90%
            'cpu_usage': 0.9,  # CPU使用率超过90%
            'disk_usage': 0.9  # 磁盘使用率超过90%
        }
    
    def analyze_system_metrics(self, metrics: Dict):
        """分析系统指标"""
        anomalies = []
        
        for metric, value in metrics.items():
            if metric in self.alert_thresholds:
                threshold = self.alert_thresholds[metric]
                
                if value > threshold:
                    anomaly = {
                        'metric': metric,
                        'value': value,
                        'threshold': threshold,
                        'severity': 'high' if value > threshold * 1.5 else 'medium'
                    }
                    anomalies.append(anomaly)
        
        # 使用异常检测算法
        ml_anomalies = self.anomaly_detector.detect_anomalies(metrics)
        anomalies.extend(ml_anomalies)
        
        # 处理异常
        for anomaly in anomalies:
            self._handle_anomaly(anomaly)
    
    def analyze_user_behavior(self, user_id: str, behavior_data: Dict):
        """分析用户行为"""
        # 检测异常登录位置
        if 'login_location' in behavior_data:
            location = behavior_data['login_location']
            if self._is_unusual_location(user_id, location):
                self.security_monitor.record_suspicious_activity(
                    activity_type='unusual_login_location',
                    ip=behavior_data.get('ip'),
                    details={
                        'user_id': user_id,
                        'location': location
                    }
                )
        
        # 检测异常访问时间
        if 'access_time' in behavior_data:
            access_time = behavior_data['access_time']
            if self._is_unusual_access_time(user_id, access_time):
                self.security_monitor.record_suspicious_activity(
                    activity_type='unusual_access_time',
                    ip=behavior_data.get('ip'),
                    details={
                        'user_id': user_id,
                        'access_time': access_time
                    }
                )
        
        # 检测异常操作频率
        if 'operation_frequency' in behavior_data:
            frequency = behavior_data['operation_frequency']
            if self._is_unusual_frequency(user_id, frequency):
                self.security_monitor.record_suspicious_activity(
                    activity_type='unusual_operation_frequency',
                    ip=behavior_data.get('ip'),
                    details={
                        'user_id': user_id,
                        'frequency': frequency
                    }
                )
    
    def _handle_anomaly(self, anomaly: Dict):
        """处理异常"""
        self.security_monitor.record_suspicious_activity(
            activity_type='system_anomaly',
            ip='system',
            details=anomaly
        )
        
        # 触发告警
        self.security_monitor._trigger_alert({
            'type': 'system_anomaly',
            'severity': anomaly['severity'],
            'message': f'系统指标异常: {anomaly["metric"]}',
            'data': anomaly
        })
    
    def _is_unusual_location(self, user_id: str, location: str) -> bool:
        """检查是否为异常登录位置"""
        # 在实际应用中，应该与用户历史登录位置比较
        # 这里简化实现
        unusual_locations = ['Unknown', 'Foreign']
        return location in unusual_locations
    
    def _is_unusual_access_time(self, user_id: str, access_time: datetime) -> bool:
        """检查是否为异常访问时间"""
        # 在实际应用中，应该与用户历史访问时间比较
        # 这里简化实现，检查是否在凌晨2-4点
        hour = access_time.hour
        return 2 <= hour <= 4
    
    def _is_unusual_frequency(self, user_id: str, frequency: int) -> bool:
        """检查是否为异常操作频率"""
        # 在实际应用中，应该与用户历史操作频率比较
        # 这里简化实现
        return frequency > 100  # 每分钟超过100次操作

class AnomalyDetector:
    """异常检测器"""
    
    def __init__(self):
        self.model = None  # 在实际应用中，这里应该加载训练好的模型
        self.feature_scaler = None
    
    def detect_anomalies(self, metrics: Dict) -> List[Dict]:
        """检测异常"""
        anomalies = []
        
        # 在实际应用中，这里应该使用机器学习模型
        # 这里简化实现，使用规则检测
        
        # 检测指标突变
        for metric, value in metrics.items():
            if metric in self.baseline_metrics:
                baseline = self.baseline_metrics[metric]
                change_rate = abs(value - baseline) / baseline
                
                if change_rate > 0.5:  # 变化超过50%
                    anomalies.append({
                        'metric': metric,
                        'value': value,
                        'baseline': baseline,
                        'change_rate': change_rate,
                        'type': 'sudden_change'
                    })
        
        return anomalies
    
    def update_baseline(self, metrics: Dict):
        """更新基线"""
        for metric, value in metrics.items():
            if metric in self.baseline_metrics:
                # 使用指数移动平均更新基线
                alpha = 0.1  # 平滑因子
                self.baseline_metrics[metric] = (
                    alpha * value + 
                    (1 - alpha) * self.baseline_metrics[metric]
                )
            else:
                self.baseline_metrics[metric] = value

# 全局安全监控实例
security_monitor = SecurityMonitor()
waf = WebApplicationFirewall()
ids = IntrusionDetectionSystem()

# 注册告警回调
def email_alert_callback(alert: Dict):
    """邮件告警回调"""
    # 在实际应用中，这里应该发送邮件
    print(f"邮件告警: {alert}")

def slack_alert_callback(alert: Dict):
    """Slack告警回调"""
    # 在实际应用中，这里应该发送Slack消息
    print(f"Slack告警: {alert}")

security_monitor.register_alert_callback(email_alert_callback)
security_monitor.register_alert_callback(slack_alert_callback)
```

通过以上设计和实现，Lumoscribe AI系统建立了完整的安全防护体系，包括身份认证与授权、数据加密与脱敏、安全监控与防护等多个层面。这些安全措施确保了系统和用户数据的安全性，防止了各种安全威胁和攻击。