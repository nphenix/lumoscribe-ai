#!/usr/bin/env python3
"""
Lumoscribe AI - 文档处理端点
基于Phase 1架构设计的文档处理API
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
import logging
import os
from services.document_processing.document_type_detector import DocumentTypeDetector
from services.document_processing.chunker import DocumentChunker
from services.knowledge_base.unstructured_vectorizer import UnstructuredDirectVectorizer as UnstructuredVectorizer

logger = logging.getLogger(__name__)

# 创建路由器
router = APIRouter()

class DocumentTypeDetectionResponse(BaseModel):
    """文档类型检测响应模型"""
    document_type: str
    recommended_strategy: str
    processing_hints: Dict[str, Any]

class DocumentChunkingRequest(BaseModel):
    """文档分块请求模型"""
    text: str
    options: Dict[str, Any]

class DocumentChunkingResponse(BaseModel):
    """文档分块响应模型"""
    chunks: List[str]
    strategy: str
    processing_time: float

class DocumentVectorizationRequest(BaseModel):
    """文档向量化请求模型"""
    documents: List[str]
    options: Dict[str, Any]

class DocumentVectorizationResponse(BaseModel):
    """文档向量化响应模型"""
    vectors: List[List[float]]
    vector_count: int
    status: str

class DocumentVectorizationRequest(BaseModel):
    """文档向量化请求模型"""
    documents: List[str]
    options: Dict[str, Any]

class DocumentVectorizationResponse(BaseModel):
    """文档向量化响应模型"""
    vectors: List[List[float]]
    vector_count: int
    status: str

@router.post("/type-detection", response_model=DocumentTypeDetectionResponse)
async def detect_document_type(file: UploadFile = File(...)):
    """检测文档类型"""
    try:
        # 读取文件内容
        content = await file.read()
        
        # 检测文档类型
        detector = DocumentTypeDetector()
        document_type = detector.detect_type(content, file.filename)
        
        # 获取推荐策略和处理提示
        strategy = detector.get_recommended_strategy(document_type)
        file_ext = os.path.splitext(file.filename)[1].lower().lstrip('.') if file.filename else ""
        hints = detector.get_processing_hints(document_type, file_ext)
        
        return DocumentTypeDetectionResponse(
            document_type=document_type,
            recommended_strategy=strategy,
            processing_hints=hints
        )
    except Exception as e:
        logger.error(f"Failed to detect document type: {e}")
        raise HTTPException(status_code=500, detail="Failed to detect document type")

@router.post("/chunking", response_model=DocumentChunkingResponse)
async def chunk_document(request: DocumentChunkingRequest):
    """文档分块"""
    try:
        # 验证分块选项
        chunk_size = request.options.get("chunk_size", 1000)
        min_chunk_size = request.options.get("min_chunk_size")
        
        # 只有当明确指定了min_chunk_size且chunk_size < min_chunk_size时，才返回错误
        if min_chunk_size is not None and chunk_size < min_chunk_size:
            raise HTTPException(status_code=400, detail=f"分块大小不能小于最小分块大小: {chunk_size} < {min_chunk_size}")
        
        # 创建分块器
        chunker = DocumentChunker()
        
        # 执行分块
        import time
        start_time = time.time()
        chunks = chunker.chunk_text(request.text, request.options)
        processing_time = time.time() - start_time
        
        # 获取使用的策略
        strategy = request.options.get("strategy", "fixed_size")
        
        return DocumentChunkingResponse(
            chunks=chunks,
            strategy=strategy,
            processing_time=processing_time
        )
    except HTTPException:
        # 重新抛出HTTPException
        raise
    except Exception as e:
        logger.error(f"Failed to chunk document: {e}")
        # 检查是否是分块大小验证错误
        if "分块大小不能小于最小分块大小" in str(e):
            raise HTTPException(status_code=400, detail=str(e))
        else:
            raise HTTPException(status_code=400, detail=f"Failed to chunk document: {str(e)}")

@router.post("/vectorization", response_model=DocumentVectorizationResponse)
async def vectorize_documents(request: DocumentVectorizationRequest):
    """文档向量化"""
    try:
        # 创建向量化器
        vectorizer = UnstructuredVectorizer()
        
        # 执行向量化
        result = await vectorizer.vectorize(request.documents, request.options)
        
        # 检查向量化结果状态
        if hasattr(result, 'status') and result.status == "error":
            error_message = getattr(result, 'error_message', '向量化过程中发生错误')
            raise HTTPException(status_code=500, detail=error_message)
        
        return DocumentVectorizationResponse(
            vectors=result.vectors,
            vector_count=result.vector_count,
            status=result.status
        )
    except HTTPException:
        # 重新抛出HTTPException
        raise
    except Exception as e:
        logger.error(f"Failed to vectorize documents: {e}")
        raise HTTPException(status_code=500, detail="Failed to vectorize documents")