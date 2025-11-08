#!/usr/bin/env python3
"""
GJB438C智能填充算法 - 核心组件
基于PydanticOutputParser的JSON格式输出和多模型协作的智能填充系统
"""

import json
import asyncio
import logging
import re
from typing import Dict, List, Optional, Any, Union, Tuple
from datetime import datetime
from enum import Enum
import uuid
from dataclasses import dataclass

# Pydantic模型定义（独立导入，确保始终可用）
from pydantic import BaseModel, Field, field_validator

# LangChain 1.0核心组件
try:
    # 使用LangChain 1.0现代方法
    try:
        from langchain.agents import create_agent
        from langchain.tools import tool
        from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
        from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
        LANGCHAIN_CORE_AVAILABLE = True
    except ImportError as e:
        LANGCHAIN_CORE_AVAILABLE = False
        logging.warning(f"LangChain Core不可用，智能填充功能将受限: {e}")
        
        # 提供占位符实现
        create_agent = None
        ToolStrategy = None
        tool = None
        ChatPromptTemplate = None
        MessagesPlaceholder = None
        HumanMessage = None
        AIMessage = None
        SystemMessage = None
    LANGCHAIN_CORE_AVAILABLE = True
except ImportError as e:
    LANGCHAIN_CORE_AVAILABLE = False
    logging.warning(f"LangChain Core不可用，智能填充功能将受限: {e}")

# 核心基础设施
from core.base_service import BaseService
from core.config import settings

# 数据模型
from core.models.gjb438c_models import (
    GJB438CTemplate, TemplateField, DocumentElement, FieldType,
    ConstraintType, ValidationRule, FieldConstraint, FieldValidation,
    ProcessingStatus
)

# LangChain代理集成
from services.gjb438c_langchain_agent import GJB438CLangChainAgent, AgentType

# 错误处理
from services.gjb438c_error_handler import (
    GJB438CErrorHandler, get_error_handler, handle_template_error,
    start_monitoring, end_monitoring, log_event
)

# 异常处理
from core.exceptions.base import LumoscribeException


class FillMethod(str, Enum):
    """填充方法枚举"""
    CONTEXTUAL_INFERENCE = "contextual_inference"    # 上下文推理
    PATTERN_MATCHING = "pattern_matching"            # 模式匹配
    KNOWLEDGE_BASED = "knowledge_based"             # 知识库填充
    COLLABORATIVE_INFERENCE = "collaborative_inference"  # 协作推理
    HYBRID_APPROACH = "hybrid_approach"             # 混合方法


class ModelType(str, Enum):
    """模型类型枚举"""
    GLM_4 = "glm_4"                    # GLM-4通用模型
    KAT = "kat"                         # KAT技术模型
    ENSEMBLE = "ensemble"                # 集成模型
    FALLBACK = "fallback"                # 备用模型


class FillContext(BaseModel):
    """填充上下文模型"""
    template_id: str = Field(..., description="模板ID")
    field_id: str = Field(..., description="字段ID")
    field_name: str = Field(..., description="字段名称")
    field_type: FieldType = Field(..., description="字段类型")
    
    # 上下文信息
    document_context: Optional[str] = Field(None, description="文档上下文")
    field_context: Optional[str] = Field(None, description="字段上下文")
    related_fields: List[str] = Field(default_factory=list, description="相关字段")
    
    # 约束和验证
    constraints: List[FieldConstraint] = Field(default_factory=list, description="字段约束")
    validations: List[FieldValidation] = Field(default_factory=list, description="验证规则")
    
    # 历史信息
    previous_values: List[Any] = Field(default_factory=list, description="历史值")
    similar_fields: List[Dict[str, Any]] = Field(default_factory=list, description="相似字段")
    
    # 元数据
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")


class FillSuggestion(BaseModel):
    """填充建议模型"""
    suggestion_id: str = Field(..., description="建议ID")
    value: Union[str, int, float, bool, List[str]] = Field(..., description="建议值")
    
    # 建议信息
    method: FillMethod = Field(..., description="填充方法")
    model_type: ModelType = Field(..., description="模型类型")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="置信度")
    
    # 推理过程
    reasoning: Optional[str] = Field(None, description="推理过程")
    evidence: List[str] = Field(default_factory=list, description="证据")
    
    # 验证结果
    validation_passed: bool = Field(default=True, description="验证是否通过")
    validation_errors: List[str] = Field(default_factory=list, description="验证错误")
    
    # 元数据
    processing_time: float = Field(..., description="处理时间（秒）")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")


class IntelligentFillRequest(BaseModel):
    """智能填充请求模型"""
    context: FillContext = Field(..., description="填充上下文")
    
    # 填充配置
    preferred_methods: List[FillMethod] = Field(
        default=[FillMethod.HYBRID_APPROACH],
        description="首选填充方法"
    )
    max_suggestions: int = Field(default=5, ge=1, le=10, description="最大建议数量")
    min_confidence: float = Field(default=0.6, ge=0.0, le=1.0, description="最小置信度")
    
    # 模型配置
    primary_model: ModelType = Field(default=ModelType.GLM_4, description="主要模型")
    fallback_models: List[ModelType] = Field(
        default=[ModelType.KAT, ModelType.FALLBACK],
        description="备用模型"
    )
    
    # 处理配置
    timeout: int = Field(default=60, ge=5, le=300, description="超时时间（秒）")
    enable_collaboration: bool = Field(default=True, description="启用协作推理")
    
    # 元数据
    request_id: Optional[str] = Field(None, description="请求ID")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="请求时间")


class IntelligentFillResponse(BaseModel):
    """智能填充响应模型"""
    success: bool = Field(..., description="填充是否成功")
    context: FillContext = Field(..., description="填充上下文")
    
    # 填充建议
    suggestions: List[FillSuggestion] = Field(default_factory=list, description="填充建议列表")
    primary_suggestion: Optional[FillSuggestion] = Field(None, description="主要建议")
    
    # 协作结果
    collaboration_results: Optional[Dict[str, Any]] = Field(None, description="协作推理结果")
    
    # 统计信息
    total_suggestions: int = Field(default=0, description="总建议数")
    valid_suggestions: int = Field(default=0, description="有效建议数")
    average_confidence: float = Field(default=0.0, ge=0.0, le=1.0, description="平均置信度")
    
    # 处理信息
    processing_time: float = Field(..., description="处理时间（秒）")
    methods_used: List[FillMethod] = Field(default_factory=list, description="使用的填充方法")
    models_used: List[ModelType] = Field(default_factory=list, description="使用的模型")
    
    # 元数据
    request_id: Optional[str] = Field(None, description="请求ID")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="响应时间")
    
    # 错误信息
    error_message: Optional[str] = Field(None, description="错误消息")
    error_details: Optional[Dict[str, Any]] = Field(None, description="错误详情")


class GJB438CIntelligentFiller(BaseService):
    """
    GJB438C智能填充算法核心类
    
    功能特性：
    1. PydanticOutputParser确保JSON格式输出
    2. 上下文管理和提示工程优化
    3. 多模型协作（GLM-4 + KAT）
    4. 错误处理和故障转移机制
    5. 智能推理和模式匹配
    6. 知识库驱动的填充
    """
    
    def __init__(self):
        """初始化智能填充算法"""
        super().__init__()
        
        if not LANGCHAIN_CORE_AVAILABLE:
            raise LumoscribeException("LangChain Core不可用，无法初始化智能填充算法")
        
        # LangChain代理系统
        self.langchain_agent = None
        try:
            self.langchain_agent = GJB438CLangChainAgent()
            self.logger.info("LangChain代理系统初始化成功")
        except Exception as e:
            self.logger.error(f"LangChain代理系统初始化失败: {e}")
            raise
        
        # 填充方法映射
        self.fill_methods = {
            FillMethod.CONTEXTUAL_INFERENCE: self._contextual_inference_fill,
            FillMethod.PATTERN_MATCHING: self._pattern_matching_fill,
            FillMethod.KNOWLEDGE_BASED: self._knowledge_based_fill,
            FillMethod.COLLABORATIVE_INFERENCE: self._collaborative_inference_fill,
            FillMethod.HYBRID_APPROACH: self._hybrid_approach_fill
        }
        
        # 模型配置
        self.model_configs = {
            ModelType.GLM_4: {
                "provider": "zhipu",
                "model_name": settings.ZHIPU_MODEL,
                "temperature": 0.3,
                "max_tokens": 2048
            },
            ModelType.KAT: {
                "provider": "kat",
                "model_name": settings.KAT_MODEL,
                "temperature": 0.2,
                "max_tokens": 2048
            },
            ModelType.FALLBACK: {
                "provider": "openai",
                "model_name": "gpt-3.5-turbo",
                "temperature": 0.5,
                "max_tokens": 1024
            }
        }
        
        # 知识库数据
        self._init_knowledge_base()
        
        # 错误处理器
        self.error_handler = get_error_handler()
        
        # 填充缓存
        self._fill_cache = {}
        
        self.logger.info("GJB438C智能填充算法初始化完成")
    
    def _init_knowledge_base(self):
        """初始化知识库"""
        self.knowledge_base = {
            # GJB438C标准字段值
            "gjb438c_standard_values": {
                "文档类型": ["技术规范", "设计规范", "测试规范", "验收规范", "维护规范"],
                "密级": ["公开", "内部", "秘密", "机密"],
                "版本号": ["V1.0.0", "V1.1.0", "V2.0.0"],
                "编制单位": ["研发部", "质量部", "测试部", "技术部"],
                "审核状态": ["已审核", "待审核", "审核中", "审核不通过"]
            },
            
            # 常用模式
            "common_patterns": {
                "日期": r"\d{4}年\d{1,2}月\d{1,2}日",
                "版本号": r"V\d+\.\d+(\.\d+)?",
                "文档编号": r"[A-Z]{2,4}-\d{4}-\d{3}",
                "电话": r"1[3-9]\d{9}",
                "邮箱": r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
            },
            
            # 字段类型默认值
            "field_defaults": {
                FieldType.STRING: "示例文本",
                FieldType.NUMBER: 0,
                FieldType.DATE: datetime.now().strftime("%Y年%m月%d日"),
                FieldType.BOOLEAN: False,
                FieldType.SELECT: "选项1",
                FieldType.MULTI_SELECT: ["选项1"],
                FieldType.TEXT_AREA: "示例长文本内容",
                FieldType.LIST: ["项目1", "项目2"]
            }
        }
    
    async def intelligent_fill(self, request: IntelligentFillRequest) -> IntelligentFillResponse:
        """
        智能填充字段
        
        Args:
            request: 智能填充请求
            
        Returns:
            IntelligentFillResponse: 填充响应
        """
        start_time = datetime.utcnow()
        request_id = request.request_id or str(uuid.uuid4())
        
        # 开始性能监控
        monitor_id = start_monitoring("intelligent_filling", request_id)
        
        try:
            log_event("info", "intelligent_filling_start", f"开始智能填充，请求ID: {request_id}", {
                "template_id": request.context.template_id,
                "field_id": request.context.field_id,
                "field_name": request.context.field_name,
                "field_type": request.context.field_type.value,
                "preferred_methods": [method.value for method in request.preferred_methods]
            })
            
            # 检查缓存
            cache_key = f"intelligent_fill:{hash(str(request))}"
            if cache_key in self._fill_cache:
                cached_response = self._fill_cache[cache_key]
                self.logger.info(f"使用缓存填充结果，字段ID: {request.context.field_id}")
                end_monitoring(monitor_id, True)
                return cached_response
            
            # 执行填充方法
            all_suggestions = []
            methods_used = []
            models_used = []
            
            # 并发执行多种填充方法
            semaphore = asyncio.Semaphore(3)  # 限制并发数
            
            async def fill_method_with_semaphore(method: FillMethod) -> List[FillSuggestion]:
                async with semaphore:
                    try:
                        suggestions = await self._execute_fill_method(method, request)
                        return suggestions
                    except Exception as e:
                        self.logger.warning(f"填充方法 {method.value} 执行失败: {e}")
                        return []
            
            # 执行填充方法
            fill_tasks = []
            for method in request.preferred_methods:
                if method in self.fill_methods:
                    fill_tasks.append(fill_method_with_semaphore(method))
            
            if fill_tasks:
                method_results = await asyncio.gather(*fill_tasks, return_exceptions=True)
                
                for result in method_results:
                    if isinstance(result, list):
                        all_suggestions.extend(result)
                        if result:
                            methods_used.append(result[0].method)
                            models_used.append(result[0].model_type)
            
            # 过滤和排序建议
            valid_suggestions = [
                s for s in all_suggestions 
                if s.confidence_score >= request.min_confidence and s.validation_passed
            ]
            
            # 按置信度排序
            valid_suggestions.sort(key=lambda x: x.confidence_score, reverse=True)
            
            # 限制建议数量
            valid_suggestions = valid_suggestions[:request.max_suggestions]
            
            # 选择主要建议
            primary_suggestion = valid_suggestions[0] if valid_suggestions else None
            
            # 计算统计信息
            total_suggestions = len(all_suggestions)
            valid_count = len(valid_suggestions)
            average_confidence = sum(s.confidence_score for s in valid_suggestions) / valid_count if valid_count > 0 else 0.0
            
            # 构建响应
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            response = IntelligentFillResponse(
                success=len(valid_suggestions) > 0,
                context=request.context,
                suggestions=valid_suggestions,
                primary_suggestion=primary_suggestion,
                total_suggestions=total_suggestions,
                valid_suggestions=valid_count,
                average_confidence=average_confidence,
                processing_time=processing_time,
                methods_used=methods_used,
                models_used=models_used,
                request_id=request_id
            )
            
            # 缓存结果
            self._fill_cache[cache_key] = response
            
            # 限制缓存大小
            if len(self._fill_cache) > 500:
                oldest_key = next(iter(self._fill_cache))
                del self._fill_cache[oldest_key]
            
            log_event("info", "intelligent_filling_complete", f"智能填充完成，请求ID: {request_id}", {
                "total_suggestions": total_suggestions,
                "valid_suggestions": valid_count,
                "average_confidence": average_confidence,
                "primary_suggestion": primary_suggestion.value if primary_suggestion else None,
                "processing_time": processing_time
            })
            
            end_monitoring(monitor_id, True)
            return response
            
        except Exception as e:
            error_msg = f"智能填充失败: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            # 处理错误
            error_info = await handle_template_error(e, {
                "operation": "intelligent_filling",
                "template_id": request.context.template_id,
                "field_id": request.context.field_id,
                "request_id": request_id,
                "processing_time": processing_time
            }, request_id)
            
            end_monitoring(monitor_id, False, error_info)
            
            return IntelligentFillResponse(
                success=False,
                context=request.context,
                suggestions=[],
                total_suggestions=0,
                valid_suggestions=0,
                average_confidence=0.0,
                processing_time=processing_time,
                methods_used=[],
                models_used=[],
                error_message=error_msg,
                error_details={"error": str(e), "type": type(e).__name__},
                request_id=request_id
            )
    
    async def _execute_fill_method(self, method: FillMethod, request: IntelligentFillRequest) -> List[FillSuggestion]:
        """执行填充方法"""
        start_time = datetime.utcnow()
        
        try:
            # 执行填充方法
            method_func = self.fill_methods[method]
            suggestions = await method_func(request)
            
            # 设置处理时间
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            for suggestion in suggestions:
                suggestion.processing_time = processing_time
            
            return suggestions
            
        except Exception as e:
            self.logger.error(f"填充方法 {method.value} 执行失败: {e}")
            return []
    
    async def _contextual_inference_fill(self, request: IntelligentFillRequest) -> List[FillSuggestion]:
        """上下文推理填充"""
        try:
            # 使用LangChain 1.0的with_structured_output确保结构化输出
            if self.langchain_agent:
                # 构建上下文推理提示
                prompt = ChatPromptTemplate.from_messages([
                    ("system", """你是GJB438C标准文档填充专家，专门基于上下文进行智能推理。
  
请根据提供的上下文信息，为字段生成合适的填充值。
  
要求：
1. 仔细分析文档上下文和字段上下文
2. 考虑字段类型、约束和验证规则
3. 基于上下文进行逻辑推理
4. 提供高置信度的建议值"""),
                    ("human", """请为以下字段生成填充值：
  
字段信息：
- 字段名称: {field_name}
- 字段类型: {field_type}
- 字段描述: {field_description}
  
上下文信息：
- 文档上下文: {document_context}
- 字段上下文: {field_context}
  
约束条件：
{constraints}
  
验证规则：
{validations}
  
相关字段：
{related_fields}
  
请基于上下文推理生成最合适的填充值。""")
                ])
                
                input_data = {
                    "field_name": request.context.field_name,
                    "field_type": request.context.field_type.value,
                    "field_description": "基于上下文的智能填充",
                    "document_context": request.context.document_context or "无",
                    "field_context": request.context.field_context or "无",
                    "constraints": "\n".join([f"- {c.constraint_type.value}: {c.description}" for c in request.context.constraints]),
                    "validations": "\n".join([f"- {v.rule_type.value}: {v.rule_description}" for v in request.context.validations]),
                    "related_fields": ", ".join(request.context.related_fields) if request.context.related_fields else "无"
                }
                
                # 使用LangChain代理执行推理
                agent_result = await self.langchain_agent._run_agent(
                    AgentType.GENERAL_ANALYZER,
                    {
                        "template_content": prompt.format(**input_data),
                        "contextual_inference": True,
                        "field_type": request.context.field_type.value
                    }
                )
                
                if agent_result.get("success"):
                    result_text = agent_result.get("result", "")
                    
                    # 使用with_structured_output解析结构化输出
                    try:
                        # 使用langchain_core中的模型初始化
                        from langchain_core.chat_models import init_chat_model
                        
                        # 使用GLM-4模型进行结构化输出
                        model = init_chat_model(
                            settings.ZHIPU_MODEL,
                            provider="zhipu",
                            temperature=0.3
                        )
                        
                        # 使用with_structured_output确保Pydantic模型输出
                        model_with_structure = model.with_structured_output(FillSuggestion)
                        
                        # 生成结构化输出
                        structured_result = await model_with_structure.ainvoke(prompt.format(**input_data))
                        
                        suggestion = structured_result
                        suggestion.suggestion_id = str(uuid.uuid4())
                        suggestion.method = FillMethod.CONTEXTUAL_INFERENCE
                        suggestion.model_type = ModelType.GLM_4
                        suggestion.reasoning = "基于文档和字段上下文的智能推理"
                        
                        # 验证建议值
                        validation_result = await self._validate_suggestion_value(
                            suggestion.value, request.context
                        )
                        suggestion.validation_passed = validation_result["valid"]
                        suggestion.validation_errors = validation_result.get("errors", [])
                        
                        return [suggestion]
                        
                    except Exception as e:
                        self.logger.warning(f"结构化输出解析失败: {e}")
            
            # 备用方法：基于上下文的简单推理
            fallback_suggestion = await self._fallback_contextual_inference(request)
            return [fallback_suggestion]
            
        except Exception as e:
            self.logger.error(f"上下文推理填充失败: {e}")
            return []
    
    async def _pattern_matching_fill(self, request: IntelligentFillRequest) -> List[FillSuggestion]:
        """模式匹配填充"""
        try:
            suggestions = []
            
            # 检查字段名称模式
            field_name = request.context.field_name.lower()
            
            # 日期字段模式
            if any(keyword in field_name for keyword in ["日期", "时间", "date", "time"]):
                date_value = datetime.now().strftime("%Y年%m月%d日")
                suggestion = FillSuggestion(
                    suggestion_id=str(uuid.uuid4()),
                    value=date_value,
                    method=FillMethod.PATTERN_MATCHING,
                    model_type=ModelType.FALLBACK,
                    confidence_score=0.9,
                    reasoning="字段名称包含日期关键词，生成当前日期",
                    evidence=[f"字段名: {request.context.field_name}"],
                    processing_time=0.1
                )
                suggestions.append(suggestion)
            
            # 编号字段模式
            elif any(keyword in field_name for keyword in ["编号", "id", "序号", "number"]):
                id_value = f"ID{datetime.now().strftime('%Y%m%d%H%M%S')}"
                suggestion = FillSuggestion(
                    suggestion_id=str(uuid.uuid4()),
                    value=id_value,
                    method=FillMethod.PATTERN_MATCHING,
                    model_type=ModelType.FALLBACK,
                    confidence_score=0.8,
                    reasoning="字段名称包含编号关键词，生成唯一标识符",
                    evidence=[f"字段名: {request.context.field_name}"],
                    processing_time=0.1
                )
                suggestions.append(suggestion)
            
            # 版本号字段模式
            elif any(keyword in field_name for keyword in ["版本", "version", "ver"]):
                version_value = "V1.0.0"
                suggestion = FillSuggestion(
                    suggestion_id=str(uuid.uuid4()),
                    value=version_value,
                    method=FillMethod.PATTERN_MATCHING,
                    model_type=ModelType.FALLBACK,
                    confidence_score=0.9,
                    reasoning="字段名称包含版本关键词，使用标准版本格式",
                    evidence=[f"字段名: {request.context.field_name}"],
                    processing_time=0.1
                )
                suggestions.append(suggestion)
            
            # 检查正则表达式验证规则
            for validation in request.context.validations:
                if validation.rule_type == ValidationRule.REGEX and validation.rule_pattern:
                    pattern = validation.rule_pattern
                    
                    # 根据模式生成匹配值
                    if r'\d{4}年' in pattern:  # 日期模式
                        date_value = datetime.now().strftime("%Y年%m月%d日")
                        if re.match(pattern, date_value):
                            suggestion = FillSuggestion(
                                suggestion_id=str(uuid.uuid4()),
                                value=date_value,
                                method=FillMethod.PATTERN_MATCHING,
                                model_type=ModelType.FALLBACK,
                                confidence_score=0.9,
                                reasoning=f"根据正则表达式模式生成匹配值: {pattern}",
                                evidence=[f"正则模式: {pattern}"],
                                processing_time=0.1
                            )
                            suggestions.append(suggestion)
                    
                    elif r'[A-Z]{2,4}-\d{4}' in pattern:  # 文档编号模式
                        doc_id = f"GJB-{datetime.now().strftime('%Y')}-001"
                        if re.match(pattern, doc_id):
                            suggestion = FillSuggestion(
                                suggestion_id=str(uuid.uuid4()),
                                value=doc_id,
                                method=FillMethod.PATTERN_MATCHING,
                                model_type=ModelType.FALLBACK,
                                confidence_score=0.8,
                                reasoning=f"根据正则表达式模式生成文档编号: {pattern}",
                                evidence=[f"正则模式: {pattern}"],
                                processing_time=0.1
                            )
                            suggestions.append(suggestion)
            
            return suggestions
            
        except Exception as e:
            self.logger.error(f"模式匹配填充失败: {e}")
            return []
    
    async def _knowledge_based_fill(self, request: IntelligentFillRequest) -> List[FillSuggestion]:
        """知识库填充"""
        try:
            suggestions = []
            
            # 基于字段名称查找知识库
            field_name = request.context.field_name
            
            # 检查GJB438C标准值
            for key, values in self.knowledge_base["gjb438c_standard_values"].items():
                if key in field_name:
                    for value in values:
                        suggestion = FillSuggestion(
                            suggestion_id=str(uuid.uuid4()),
                            value=value,
                            method=FillMethod.KNOWLEDGE_BASED,
                            model_type=ModelType.FALLBACK,
                            confidence_score=0.8,
                            reasoning=f"从GJB438C标准知识库中获取 {key} 的标准值",
                            evidence=[f"知识库类别: {key}", f"标准值: {value}"],
                            processing_time=0.1
                        )
                        suggestions.append(suggestion)
            
            # 基于字段类型的默认值
            default_value = self.knowledge_base["field_defaults"].get(request.context.field_type)
            if default_value is not None:
                suggestion = FillSuggestion(
                    suggestion_id=str(uuid.uuid4()),
                    value=default_value,
                    method=FillMethod.KNOWLEDGE_BASED,
                    model_type=ModelType.FALLBACK,
                    confidence_score=0.6,
                    reasoning=f"使用字段类型 {request.context.field_type.value} 的默认值",
                    evidence=[f"字段类型: {request.context.field_type.value}"],
                    processing_time=0.1
                )
                suggestions.append(suggestion)
            
            return suggestions
            
        except Exception as e:
            self.logger.error(f"知识库填充失败: {e}")
            return []
    
    async def _collaborative_inference_fill(self, request: IntelligentFillRequest) -> List[FillSuggestion]:
        """协作推理填充"""
        try:
            if not request.enable_collaboration or not self.langchain_agent:
                return []
            
            # 使用多个代理协作推理
            agents_to_use = [
                AgentType.GENERAL_ANALYZER,
                AgentType.FIELD_EXTRACTOR
            ]
            
            collaborative_results = {}
            
            for agent_type in agents_to_use:
                try:
                    agent_result = await self.langchain_agent._run_agent(
                        agent_type,
                        {
                            "template_content": f"请为字段 '{request.context.field_name}' ({request.context.field_type.value}) 生成填充值",
                            "collaborative_inference": True,
                            "field_context": request.context.field_context or "",
                            "document_context": request.context.document_context or ""
                        }
                    )
                    
                    if agent_result.get("success"):
                        collaborative_results[agent_type.value] = agent_result.get("result", "")
                        
                except Exception as e:
                    self.logger.warning(f"协作代理 {agent_type.value} 执行失败: {e}")
            
            # 综合协作结果
            suggestions = []
            
            for agent_type, result in collaborative_results.items():
                if result:
                    # 尝试提取建议值
                    value = self._extract_value_from_agent_result(result)
                    if value:
                        model_type = ModelType.GLM_4 if agent_type == "general_analyzer" else ModelType.KAT
                        
                        suggestion = FillSuggestion(
                            suggestion_id=str(uuid.uuid4()),
                            value=value,
                            method=FillMethod.COLLABORATIVE_INFERENCE,
                            model_type=model_type,
                            confidence_score=0.7,
                            reasoning=f"基于 {agent_type} 代理的协作推理结果",
                            evidence=[f"代理类型: {agent_type}", f"推理结果: {result[:100]}..."],
                            processing_time=0.5
                        )
                        suggestions.append(suggestion)
            
            return suggestions
            
        except Exception as e:
            self.logger.error(f"协作推理填充失败: {e}")
            return []
    
    async def _hybrid_approach_fill(self, request: IntelligentFillRequest) -> List[FillSuggestion]:
        """混合方法填充"""
        try:
            all_suggestions = []
            
            # 并发执行多种方法
            methods_to_try = [
                FillMethod.CONTEXTUAL_INFERENCE,
                FillMethod.PATTERN_MATCHING,
                FillMethod.KNOWLEDGE_BASED
            ]
            
            if request.enable_collaboration:
                methods_to_try.append(FillMethod.COLLABORATIVE_INFERENCE)
            
            # 创建子请求
            sub_request = IntelligentFillRequest(
                context=request.context,
                preferred_methods=methods_to_try,
                max_suggestions=3,
                min_confidence=0.5,
                primary_model=request.primary_model,
                fallback_models=request.fallback_models,
                timeout=request.timeout // 2,  # 减少超时时间
                enable_collaboration=request.enable_collaboration
            )
            
            # 执行各种方法
            for method in methods_to_try:
                try:
                    method_suggestions = await self._execute_fill_method(method, sub_request)
                    all_suggestions.extend(method_suggestions)
                except Exception as e:
                    self.logger.warning(f"混合方法中的 {method.value} 执行失败: {e}")
            
            # 去重和合并
            unique_suggestions = {}
            for suggestion in all_suggestions:
                key = str(suggestion.value)
                if key not in unique_suggestions or suggestion.confidence_score > unique_suggestions[key].confidence_score:
                    unique_suggestions[key] = suggestion
            
            # 更新方法标记
            for suggestion in unique_suggestions.values():
                suggestion.method = FillMethod.HYBRID_APPROACH
                suggestion.reasoning = f"混合方法综合结果，原始方法: {suggestion.method.value}"
                suggestion.confidence_score = min(suggestion.confidence_score * 1.1, 1.0)  # 提升置信度
            
            return list(unique_suggestions.values())
            
        except Exception as e:
            self.logger.error(f"混合方法填充失败: {e}")
            return []
    
    async def _fallback_contextual_inference(self, request: IntelligentFillRequest) -> FillSuggestion:
        """备用上下文推理"""
        try:
            # 简单的上下文推理
            field_name = request.context.field_name
            field_type = request.context.field_type
            
            # 基于字段名称和类型的简单推理
            if "名称" in field_name or "标题" in field_name:
                value = f"示例{field_name}"
            elif "日期" in field_name:
                value = datetime.now().strftime("%Y年%m月%d日")
            elif "编号" in field_name or "ID" in field_name:
                value = f"ID{datetime.now().strftime('%Y%m%d%H%M%S')}"
            else:
                value = f"示例{field_name}"
            
            suggestion = FillSuggestion(
                suggestion_id=str(uuid.uuid4()),
                value=value,
                method=FillMethod.CONTEXTUAL_INFERENCE,
                model_type=ModelType.FALLBACK,
                confidence_score=0.5,
                reasoning="备用上下文推理方法",
                evidence=[f"字段名: {field_name}", f"字段类型: {field_type.value}"],
                processing_time=0.1
            )
            
            return suggestion
            
        except Exception as e:
            self.logger.error(f"备用上下文推理失败: {e}")
            # 返回最基本的建议
            return FillSuggestion(
                suggestion_id=str(uuid.uuid4()),
                value="默认值",
                method=FillMethod.CONTEXTUAL_INFERENCE,
                model_type=ModelType.FALLBACK,
                confidence_score=0.3,
                reasoning="最后的备用建议",
                evidence=[],
                processing_time=0.1
            )
    
    def _extract_value_from_agent_result(self, result: str) -> Optional[Any]:
        """从代理结果中提取值"""
        try:
            # 尝试解析JSON
            if result.strip().startswith('{'):
                data = json.loads(result)
                if "value" in data:
                    return data["value"]
                elif "suggestion" in data:
                    return data["suggestion"]
                elif "result" in data:
                    return data["result"]
            
            # 尝试提取引号内的值
            quoted_values = re.findall(r'"([^"]+)"', result)
            if quoted_values:
                return quoted_values[0]
            
            # 如果都不行，返回原始结果的前100个字符
            return result[:100] if result else None
            
        except Exception as e:
            self.logger.warning(f"提取代理结果值失败: {e}")
            return None
    
    async def _validate_suggestion_value(self, value: Any, context: FillContext) -> Dict[str, Any]:
        """验证建议值"""
        try:
            validation_result = {
                "valid": True,
                "errors": []
            }
            
            # 基本类型检查
            if context.field_type == FieldType.STRING and not isinstance(value, str):
                validation_result["valid"] = False
                validation_result["errors"].append(f"字符串字段值应为字符串类型，当前为: {type(value).__name__}")
            
            elif context.field_type == FieldType.NUMBER and not isinstance(value, (int, float)):
                validation_result["valid"] = False
                validation_result["errors"].append(f"数字字段值应为数字类型，当前为: {type(value).__name__}")
            
            elif context.field_type == FieldType.BOOLEAN and not isinstance(value, bool):
                validation_result["valid"] = False
                validation_result["errors"].append(f"布尔字段值应为布尔类型，当前为: {type(value).__name__}")
            
            # 验证规则检查
            for validation in context.validations:
                if validation.rule_type == ValidationRule.MIN_LENGTH and validation.rule_value:
                    min_length = int(validation.rule_value)
                    if len(str(value)) < min_length:
                        validation_result["valid"] = False
                        validation_result["errors"].append(f"值长度 {len(str(value))} 小于最小长度 {min_length}")
                
                elif validation.rule_type == ValidationRule.MAX_LENGTH and validation.rule_value:
                    max_length = int(validation.rule_value)
                    if len(str(value)) > max_length:
                        validation_result["valid"] = False
                        validation_result["errors"].append(f"值长度 {len(str(value))} 大于最大长度 {max_length}")
                
                elif validation.rule_type == ValidationRule.REGEX and validation.rule_pattern:
                    if not re.match(validation.rule_pattern, str(value)):
                        validation_result["valid"] = False
                        validation_result["errors"].append(f"值 '{value}' 不匹配正则表达式模式 '{validation.rule_pattern}'")
            
            return validation_result
            
        except Exception as e:
            return {
                "valid": False,
                "errors": [f"验证过程异常: {str(e)}"]
            }
    
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """实现BaseService的抽象方法"""
        request = IntelligentFillRequest(**input_data)
        response = await self.intelligent_fill(request)
        
        # 返回标准响应格式
        return response.model_dump()
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        base_health = await super().health_check()
        
        # 添加智能填充器特定的健康检查
        filler_health = {
            "langchain_agent_available": self.langchain_agent is not None,
            "fill_methods_count": len(self.fill_methods),
            "model_configs_count": len(self.model_configs),
            "knowledge_base_size": sum(len(values) for values in self.knowledge_base.values()),
            "cache_size": len(self._fill_cache)
        }
        
        # 添加LangChain代理状态
        if self.langchain_agent:
            agent_status = self.langchain_agent.get_agent_status()
            filler_health["langchain_agent"] = agent_status
        else:
            filler_health["langchain_agent"] = {"status": "not_initialized"}
        
        base_health.update(filler_health)
        return base_health