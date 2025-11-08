#!/usr/bin/env python3
"""
GJB438C模板字段填充引擎 - 核心组件
基于LangChain 1.0结构化输出和多Agent协作的智能字段填充系统
"""

import json
import asyncio
import logging
from typing import Dict, List, Optional, Any, Union, Tuple
from datetime import datetime
from enum import Enum
import uuid
import re

# Pydantic模型定义（独立导入，确保始终可用）
from pydantic import BaseModel, Field, field_validator

# LangChain 1.0核心组件
try:
    # 尝试导入LangChain组件 - 混合导入策略
    from langchain.agents import create_agent
    from langchain.tools import tool
    from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
    from langchain_core.output_parsers import PydanticOutputParser
    from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
    # BaseMemory 在 LangChain 1.0 中已被重构，不直接导入
    LANGCHAIN_CORE_AVAILABLE = True
except ImportError as e:
    LANGCHAIN_CORE_AVAILABLE = False
    logging.warning(f"LangChain Core不可用，字段填充功能将受限: {e}")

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


class FillStrategy(str, Enum):
    """填充策略枚举"""
    AI_GENERATED = "ai_generated"          # AI生成填充
    TEMPLATE_BASED = "template_based"      # 基于模板填充
    RULE_BASED = "rule_based"              # 基于规则填充
    MANUAL_CONFIRM = "manual_confirm"      # 手动确认填充
    HYBRID = "hybrid"                       # 混合策略填充


class FillStatus(str, Enum):
    """填充状态枚举"""
    PENDING = "pending"                     # 待填充
    PROCESSING = "processing"               # 填充中
    COMPLETED = "completed"                 # 已完成
    FAILED = "failed"                       # 填充失败
    REQUIRES_REVIEW = "requires_review"     # 需要审核
    SKIPPED = "skipped"                     # 已跳过


class FieldFillRequest(BaseModel):
    """字段填充请求模型"""
    field_id: str = Field(..., description="字段ID")
    field_name: str = Field(..., description="字段名称")
    field_type: FieldType = Field(..., description="字段类型")
    context: Optional[str] = Field(None, description="填充上下文")
    template_content: Optional[str] = Field(None, description="模板内容")
    constraints: List[FieldConstraint] = Field(default_factory=list, description="字段约束")
    validations: List[FieldValidation] = Field(default_factory=list, description="验证规则")
    
    # 填充策略
    fill_strategy: FillStrategy = Field(default=FillStrategy.HYBRID, description="填充策略")
    require_confirmation: bool = Field(default=False, description="是否需要确认")
    
    # 填充参数
    max_attempts: int = Field(default=3, ge=1, le=10, description="最大尝试次数")
    timeout: int = Field(default=30, ge=5, le=300, description="超时时间（秒）")
    
    # 元数据
    request_id: Optional[str] = Field(None, description="请求ID")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="请求时间")


class FieldFillResponse(BaseModel):
    """字段填充响应模型"""
    success: bool = Field(..., description="填充是否成功")
    field_id: str = Field(..., description="字段ID")
    filled_value: Optional[Union[str, int, float, bool, List[str]]] = Field(None, description="填充值")
    
    # 填充信息
    fill_strategy: FillStrategy = Field(..., description="使用的填充策略")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="置信度")
    fill_status: FillStatus = Field(..., description="填充状态")
    
    # 处理信息
    processing_time: float = Field(..., description="处理时间（秒）")
    attempts: int = Field(default=1, description="尝试次数")
    
    # 验证结果
    validation_passed: bool = Field(default=True, description="验证是否通过")
    validation_errors: List[str] = Field(default_factory=list, description="验证错误")
    
    # 元数据
    request_id: Optional[str] = Field(None, description="请求ID")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="响应时间")
    
    # 错误信息
    error_message: Optional[str] = Field(None, description="错误消息")
    error_details: Optional[Dict[str, Any]] = Field(None, description="错误详情")


class TemplateFillRequest(BaseModel):
    """模板填充请求模型"""
    template_id: str = Field(..., description="模板ID")
    template: GJB438CTemplate = Field(..., description="模板数据")
    
    # 填充配置
    fill_all_fields: bool = Field(default=True, description="是否填充所有字段")
    field_ids: Optional[List[str]] = Field(None, description="指定填充的字段ID列表")
    skip_fields: Optional[List[str]] = Field(None, description="跳过的字段ID列表")
    
    # 填充策略
    default_strategy: FillStrategy = Field(default=FillStrategy.HYBRID, description="默认填充策略")
    require_confirmation_for_required: bool = Field(default=True, description="必填字段是否需要确认")
    
    # 处理配置
    max_concurrent_fields: int = Field(default=5, ge=1, le=20, description="最大并发字段数")
    timeout_per_field: int = Field(default=60, ge=10, le=600, description="每个字段超时时间")
    
    # 元数据
    request_id: Optional[str] = Field(None, description="请求ID")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="请求时间")


class TemplateFillResponse(BaseModel):
    """模板填充响应模型"""
    success: bool = Field(..., description="填充是否成功")
    template_id: str = Field(..., description="模板ID")
    
    # 填充结果
    filled_fields: List[FieldFillResponse] = Field(default_factory=list, description="已填充字段")
    failed_fields: List[FieldFillResponse] = Field(default_factory=list, description="填充失败字段")
    skipped_fields: List[FieldFillResponse] = Field(default_factory=list, description="跳过的字段")
    
    # 统计信息
    total_fields: int = Field(..., description="总字段数")
    filled_count: int = Field(default=0, description="已填充字段数")
    failed_count: int = Field(default=0, description="填充失败字段数")
    skipped_count: int = Field(default=0, description="跳过字段数")
    
    # 处理信息
    processing_time: float = Field(..., description="总处理时间（秒）")
    average_confidence: float = Field(..., ge=0.0, le=1.0, description="平均置信度")
    
    # 元数据
    request_id: Optional[str] = Field(None, description="请求ID")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="响应时间")
    
    # 错误信息
    error_message: Optional[str] = Field(None, description="错误消息")
    error_details: Optional[Dict[str, Any]] = Field(None, description="错误详情")


class TemplateFieldFiller(BaseService):
    """
    GJB438C模板字段填充引擎核心类
    
    功能特性：
    1. LangChain 1.0结构化输出填充
    2. 多Agent协作（提取、验证、生成）
    3. GJB438C格式验证规则
    4. 智能填充建议和手动确认机制
    5. 错误处理和故障转移
    6. 性能优化和并发处理
    """
    
    def __init__(self):
        """初始化模板字段填充引擎"""
        super().__init__()
        
        # LangChain代理系统
        self.langchain_agent = None
        self.langchain_available = LANGCHAIN_CORE_AVAILABLE
        
        if self.langchain_available:
            try:
                self.langchain_agent = GJB438CLangChainAgent()
                self.logger.info("LangChain代理系统初始化成功")
            except Exception as e:
                self.logger.warning(f"LangChain代理系统初始化失败，将使用降级模式: {e}")
                self.langchain_available = False
        else:
            self.logger.warning("LangChain Core不可用，将使用降级模式")
        
        # 填充策略映射
        self.fill_strategies = {
            FillStrategy.AI_GENERATED: self._ai_generated_fill,
            FillStrategy.TEMPLATE_BASED: self._template_based_fill,
            FillStrategy.RULE_BASED: self._rule_based_fill,
            FillStrategy.MANUAL_CONFIRM: self._manual_confirm_fill,
            FillStrategy.HYBRID: self._hybrid_fill
        }
        
        # 字段类型验证器
        self.field_validators = {
            FieldType.STRING: self._validate_string_field,
            FieldType.NUMBER: self._validate_number_field,
            FieldType.DATE: self._validate_date_field,
            FieldType.BOOLEAN: self._validate_boolean_field,
            FieldType.SELECT: self._validate_select_field,
            FieldType.MULTI_SELECT: self._validate_multi_select_field,
            FieldType.TEXT_AREA: self._validate_text_area_field,
            FieldType.FILE: self._validate_file_field,
            FieldType.TABLE: self._validate_table_field,
            FieldType.LIST: self._validate_list_field,
            FieldType.CUSTOM: self._validate_custom_field
        }
        
        # 错误处理器
        self.error_handler = get_error_handler()
        
        # 填充缓存
        self._fill_cache = {}
        
        self.logger.info("GJB438C模板字段填充引擎初始化完成")
    
    async def fill_template(self, request: TemplateFillRequest) -> TemplateFillResponse:
        """
        填充整个模板
        
        Args:
            request: 模板填充请求
            
        Returns:
            TemplateFillResponse: 填充响应
        """
        start_time = datetime.utcnow()
        request_id = request.request_id or str(uuid.uuid4())
        
        # 开始性能监控
        monitor_id = start_monitoring("template_filling", request_id)
        
        try:
            log_event("info", "template_filling_start", f"开始填充模板，请求ID: {request_id}", {
                "template_id": request.template_id,
                "total_fields": len(request.template.fields),
                "fill_all_fields": request.fill_all_fields,
                "default_strategy": request.default_strategy.value
            })
            
            # 确定要填充的字段
            fields_to_fill = self._determine_fields_to_fill(request)
            
            if not fields_to_fill:
                self.logger.warning(f"没有需要填充的字段，模板ID: {request.template_id}")
                return TemplateFillResponse(
                    success=True,
                    template_id=request.template_id,
                    filled_fields=[],
                    failed_fields=[],
                    skipped_fields=[],
                    total_fields=0,
                    processing_time=(datetime.utcnow() - start_time).total_seconds(),
                    average_confidence=0.0,
                    request_id=request_id
                )
            
            # 并发填充字段
            semaphore = asyncio.Semaphore(request.max_concurrent_fields)
            
            async def fill_field_with_semaphore(field: TemplateField) -> FieldFillResponse:
                async with semaphore:
                    return await self.fill_field(FieldFillRequest(
                        field_id=field.field_id,
                        field_name=field.field_name,
                        field_type=field.field_type,
                        context=self._extract_field_context(field, request.template),
                        template_content=request.template.raw_content,
                        constraints=field.constraints,
                        validations=field.validations,
                        fill_strategy=request.default_strategy,
                        require_confirmation=(
                            request.require_confirmation_for_required and 
                            any(c.constraint_type == ConstraintType.REQUIRED for c in field.constraints)
                        ),
                        timeout=request.timeout_per_field,
                        request_id=f"{request_id}_{field.field_id}"
                    ))
            
            # 执行并发填充
            fill_tasks = [fill_field_with_semaphore(field) for field in fields_to_fill]
            field_responses = await asyncio.gather(*fill_tasks, return_exceptions=True)
            
            # 分类处理结果
            filled_fields = []
            failed_fields = []
            skipped_fields = []
            
            total_confidence = 0.0
            valid_responses_count = 0
            
            for response in field_responses:
                if isinstance(response, Exception):
                    # 处理异常
                    error_response = FieldFillResponse(
                        success=False,
                        field_id="unknown",
                        fill_strategy=request.default_strategy,
                        confidence_score=0.0,
                        fill_status=FillStatus.FAILED,
                        processing_time=0.0,
                        validation_passed=False,
                        error_message=str(response)
                    )
                    failed_fields.append(error_response)
                else:
                    if response.fill_status == FillStatus.COMPLETED:
                        filled_fields.append(response)
                        total_confidence += response.confidence_score
                        valid_responses_count += 1
                    elif response.fill_status == FillStatus.FAILED:
                        failed_fields.append(response)
                    elif response.fill_status == FillStatus.SKIPPED:
                        skipped_fields.append(response)
            
            # 计算平均置信度
            average_confidence = total_confidence / valid_responses_count if valid_responses_count > 0 else 0.0
            
            # 构建响应
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            response = TemplateFillResponse(
                success=len(failed_fields) == 0,
                template_id=request.template_id,
                filled_fields=filled_fields,
                failed_fields=failed_fields,
                skipped_fields=skipped_fields,
                total_fields=len(fields_to_fill),
                filled_count=len(filled_fields),
                failed_count=len(failed_fields),
                skipped_count=len(skipped_fields),
                processing_time=processing_time,
                average_confidence=average_confidence,
                request_id=request_id
            )
            
            log_event("info", "template_filling_complete", f"模板填充完成，请求ID: {request_id}", {
                "filled_count": len(filled_fields),
                "failed_count": len(failed_fields),
                "skipped_count": len(skipped_fields),
                "processing_time": processing_time,
                "average_confidence": average_confidence
            })
            
            end_monitoring(monitor_id, True)
            return response
            
        except Exception as e:
            error_msg = f"模板填充失败: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            # 处理错误
            error_info = await handle_template_error(e, {
                "operation": "template_filling",
                "template_id": request.template_id,
                "request_id": request_id,
                "processing_time": processing_time
            }, request_id)
            
            end_monitoring(monitor_id, False, error_info)
            
            return TemplateFillResponse(
                success=False,
                template_id=request.template_id,
                filled_fields=[],
                failed_fields=[],
                skipped_fields=[],
                total_fields=len(request.template.fields),
                processing_time=processing_time,
                average_confidence=0.0,
                error_message=error_msg,
                error_details={"error": str(e), "type": type(e).__name__},
                request_id=request_id
            )
    
    async def fill_field(self, request: FieldFillRequest) -> FieldFillResponse:
        """
        填充单个字段
        
        Args:
            request: 字段填充请求
            
        Returns:
            FieldFillResponse: 字段填充响应
        """
        start_time = datetime.utcnow()
        request_id = request.request_id or str(uuid.uuid4())
        
        # 开始性能监控
        monitor_id = start_monitoring("field_filling", request_id)
        
        try:
            log_event("info", "field_filling_start", f"开始填充字段，请求ID: {request_id}", {
                "field_id": request.field_id,
                "field_name": request.field_name,
                "field_type": request.field_type.value,
                "fill_strategy": request.fill_strategy.value
            })
            
            # 检查缓存
            cache_key = f"field_fill:{hash(str(request))}"
            if cache_key in self._fill_cache:
                cached_response = self._fill_cache[cache_key]
                self.logger.info(f"使用缓存结果，字段ID: {request.field_id}")
                end_monitoring(monitor_id, True)
                return cached_response
            
            # 执行填充策略
            fill_strategy_func = self.fill_strategies.get(request.fill_strategy, self._hybrid_fill)
            
            attempts = 0
            last_error = None
            
            while attempts < request.max_attempts:
                attempts += 1
                
                try:
                    # 执行填充
                    fill_result = await fill_strategy_func(request)
                    
                    if fill_result is not None:
                        # 验证填充结果
                        validation_result = await self._validate_field_value(
                            fill_result, request.field_type, request.validations
                        )
                        
                        if validation_result["valid"]:
                            # 创建成功响应
                            response = FieldFillResponse(
                                success=True,
                                field_id=request.field_id,
                                filled_value=fill_result,
                                fill_strategy=request.fill_strategy,
                                confidence_score=validation_result.get("confidence", 0.8),
                                fill_status=FillStatus.COMPLETED,
                                processing_time=(datetime.utcnow() - start_time).total_seconds(),
                                attempts=attempts,
                                validation_passed=True,
                                request_id=request_id
                            )
                            
                            # 缓存结果
                            self._fill_cache[cache_key] = response
                            
                            # 限制缓存大小
                            if len(self._fill_cache) > 1000:
                                oldest_key = next(iter(self._fill_cache))
                                del self._fill_cache[oldest_key]
                            
                            log_event("info", "field_filling_success", f"字段填充成功，请求ID: {request_id}", {
                                "field_id": request.field_id,
                                "filled_value": str(fill_result)[:100],
                                "confidence": response.confidence_score,
                                "attempts": attempts
                            })
                            
                            end_monitoring(monitor_id, True)
                            return response
                        else:
                            last_error = validation_result.get("error", "验证失败")
                            self.logger.warning(f"字段验证失败，尝试 {attempts}/{request.max_attempts}: {last_error}")
                    
                except Exception as e:
                    last_error = str(e)
                    self.logger.warning(f"字段填充失败，尝试 {attempts}/{request.max_attempts}: {last_error}")
            
            # 所有尝试都失败
            response = FieldFillResponse(
                success=False,
                field_id=request.field_id,
                fill_strategy=request.fill_strategy,
                confidence_score=0.0,
                fill_status=FillStatus.FAILED,
                processing_time=(datetime.utcnow() - start_time).total_seconds(),
                attempts=attempts,
                validation_passed=False,
                validation_errors=[last_error] if last_error else [],
                error_message=f"字段填充失败，已尝试{attempts}次",
                request_id=request_id
            )
            
            end_monitoring(monitor_id, False)
            return response
            
        except Exception as e:
            error_msg = f"字段填充异常: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            end_monitoring(monitor_id, False)
            
            return FieldFillResponse(
                success=False,
                field_id=request.field_id,
                fill_strategy=request.fill_strategy,
                confidence_score=0.0,
                fill_status=FillStatus.FAILED,
                processing_time=processing_time,
                validation_passed=False,
                error_message=error_msg,
                error_details={"error": str(e), "type": type(e).__name__},
                request_id=request_id
            )
    
    def _determine_fields_to_fill(self, request: TemplateFillRequest) -> List[TemplateField]:
        """确定需要填充的字段"""
        fields = request.template.fields
        
        # 如果指定了特定字段ID
        if request.field_ids:
            fields = [f for f in fields if f.field_id in request.field_ids]
        
        # 跳过指定字段
        if request.skip_fields:
            fields = [f for f in fields if f.field_id not in request.skip_fields]
        
        # 如果不是填充所有字段，只填充有默认值或必填的字段
        if not request.fill_all_fields:
            fields = [
                f for f in fields 
                if f.default_value is not None or 
                any(c.constraint_type == ConstraintType.REQUIRED for c in f.constraints)
            ]
        
        return fields
    
    def _extract_field_context(self, field: TemplateField, template: GJB438CTemplate) -> str:
        """提取字段上下文"""
        context_parts = []
        
        # 添加字段描述
        if field.description:
            context_parts.append(f"字段描述: {field.description}")
        
        # 添加字段位置信息
        if field.position:
            context_parts.append(f"位置信息: {field.position}")
        
        # 添加相关文档元素内容
        related_elements = [
            elem for elem in template.elements 
            if field.field_id in elem.field_ids
        ]
        
        if related_elements:
            context_parts.append("相关文档内容:")
            for elem in related_elements[:3]:  # 限制数量
                context_parts.append(f"- {elem.content[:200]}...")
        
        # 添加模板整体上下文
        if template.raw_content:
            # 提取字段周围的上下文
            field_name = field.field_name
            if field_name in template.raw_content:
                # 找到字段在文档中的位置
                pos = template.raw_content.find(field_name)
                if pos != -1:
                    # 提取前后各200个字符的上下文
                    start = max(0, pos - 200)
                    end = min(len(template.raw_content), pos + len(field_name) + 200)
                    context_parts.append(f"文档上下文: {template.raw_content[start:end]}")
        
        return "\n".join(context_parts)
    
    async def _ai_generated_fill(self, request: FieldFillRequest) -> Any:
        """AI生成填充策略"""
        try:
            # 使用LangChain代理生成填充值
            if not self.langchain_agent:
                raise LumoscribeException("LangChain代理系统不可用")
            
            # 构建填充提示
            prompt = f"""
请为以下GJB438C模板字段生成合适的填充值：

字段名称: {request.field_name}
字段类型: {request.field_type.value}
字段描述: {request.description or '无'}
上下文信息: {request.context or '无'}

字段约束:
{chr(10).join([f"- {c.constraint_type.value}: {c.value or c.description}" for c in request.constraints])}

验证规则:
{chr(10).join([f"- {v.rule_type.value}: {v.rule_description or v.rule_value}" for v in request.validations])}

请生成一个符合字段类型、约束和验证规则的填充值。
只返回填充值本身，不要包含解释或其他文本。
"""
            
            # 使用通用分析代理生成填充值
            agent_result = await self.langchain_agent._run_agent(
                AgentType.GENERAL_ANALYZER,
                {
                    "template_content": prompt,
                    "field_filling": True,
                    "field_type": request.field_type.value
                }
            )
            
            if agent_result.get("success"):
                result_text = agent_result.get("result", "")
                
                # 尝试解析结果
                try:
                    # 如果是JSON格式
                    if result_text.strip().startswith('{'):
                        result_data = json.loads(result_text)
                        return result_data.get("value", result_text)
                    else:
                        # 直接返回文本结果
                        return result_text.strip()
                except json.JSONDecodeError:
                    return result_text.strip()
            else:
                raise LumoscribeException(f"AI代理填充失败: {agent_result.get('error', '未知错误')}")
                
        except Exception as e:
            self.logger.error(f"AI生成填充失败: {e}")
            raise
    
    async def _template_based_fill(self, request: FieldFillRequest) -> Any:
        """基于模板的填充策略"""
        try:
            # 使用默认值
            if request.field_type == FieldType.STRING and request.field_name:
                # 基于字段名称生成默认值
                if "名称" in request.field_name or "标题" in request.field_name:
                    return f"示例{request.field_name}"
                elif "日期" in request.field_name:
                    return datetime.now().strftime("%Y年%m月%d日")
                elif "编号" in request.field_name or "ID" in request.field_name:
                    return f"ID{datetime.now().strftime('%Y%m%d%H%M%S')}"
                else:
                    return f"示例{request.field_name}"
            
            elif request.field_type == FieldType.NUMBER:
                return 1
            elif request.field_type == FieldType.DATE:
                return datetime.now().strftime("%Y-%m-%d")
            elif request.field_type == FieldType.BOOLEAN:
                return True
            else:
                return "示例值"
                
        except Exception as e:
            self.logger.error(f"模板填充失败: {e}")
            raise
    
    async def _rule_based_fill(self, request: FieldFillRequest) -> Any:
        """基于规则的填充策略"""
        try:
            # 检查验证规则
            for validation in request.validations:
                if validation.rule_type == ValidationRule.REGEX and validation.rule_pattern:
                    # 使用正则表达式生成匹配的值
                    pattern = validation.rule_pattern
                    
                    # 简单的模式匹配生成
                    if r'\d' in pattern:
                        return "123"
                    elif r'[A-Za-z]' in pattern:
                        return "Example"
                    elif r'\w' in pattern:
                        return "Example123"
                
                elif validation.rule_type == ValidationRule.MIN_LENGTH and validation.rule_value:
                    min_length = int(validation.rule_value)
                    return "A" * min_length
                
                elif validation.rule_type == ValidationRule.MAX_LENGTH and validation.rule_value:
                    max_length = int(validation.rule_value)
                    return "A" * min(max_length, 5)
            
            # 检查约束条件
            for constraint in request.constraints:
                if constraint.constraint_type == ConstraintType.REQUIRED:
                    # 必填字段，生成基本值
                    if request.field_type == FieldType.STRING:
                        return f"必需的{request.field_name}"
                    elif request.field_type == FieldType.NUMBER:
                        return 1
                    else:
                        return "必需值"
            
            # 默认规则填充
            return await self._template_based_fill(request)
            
        except Exception as e:
            self.logger.error(f"规则填充失败: {e}")
            raise
    
    async def _manual_confirm_fill(self, request: FieldFillRequest) -> Any:
        """手动确认填充策略"""
        # 在实际应用中，这里应该触发人工确认流程
        # 这里返回一个标记需要人工确认的值
        return f"[需要手动确认] {request.field_name}"
    
    async def _hybrid_fill(self, request: FieldFillRequest) -> Any:
        """混合填充策略"""
        try:
            # 尝试AI生成填充
            try:
                return await self._ai_generated_fill(request)
            except Exception as e:
                self.logger.warning(f"AI填充失败，尝试模板填充: {e}")
            
            # 尝试基于模板的填充
            try:
                return await self._template_based_fill(request)
            except Exception as e:
                self.logger.warning(f"模板填充失败，尝试规则填充: {e}")
            
            # 最后尝试基于规则的填充
            try:
                return await self._rule_based_fill(request)
            except Exception as e:
                self.logger.warning(f"规则填充失败，使用默认值: {e}")
            
            # 最后的默认值
            return "默认值"
            
        except Exception as e:
            self.logger.error(f"混合填充失败: {e}")
            raise
    
    async def _validate_field_value(self, value: Any, field_type: FieldType, 
                                  validations: List[FieldValidation]) -> Dict[str, Any]:
        """验证字段值"""
        try:
            validation_result = {
                "valid": True,
                "confidence": 0.8,
                "error": None
            }
            
            # 类型验证
            type_validator = self.field_validators.get(field_type)
            if type_validator:
                type_result = await type_validator(value)
                if not type_result["valid"]:
                    validation_result["valid"] = False
                    validation_result["error"] = type_result["error"]
                    return validation_result
                validation_result["confidence"] = min(validation_result["confidence"], type_result.get("confidence", 0.8))
            
            # 自定义验证规则
            for validation in validations:
                rule_result = await self._apply_validation_rule(value, validation)
                if not rule_result["valid"]:
                    validation_result["valid"] = False
                    validation_result["error"] = rule_result["error"]
                    return validation_result
                validation_result["confidence"] = min(validation_result["confidence"], rule_result.get("confidence", 0.8))
            
            return validation_result
            
        except Exception as e:
            return {
                "valid": False,
                "confidence": 0.0,
                "error": f"验证过程异常: {str(e)}"
            }
    
    async def _apply_validation_rule(self, value: Any, validation: FieldValidation) -> Dict[str, Any]:
        """应用验证规则"""
        try:
            if validation.rule_type == ValidationRule.REGEX and validation.rule_pattern:
                import re
                pattern = validation.rule_pattern
                if not re.match(pattern, str(value)):
                    return {
                        "valid": False,
                        "error": f"值 '{value}' 不匹配正则表达式模式 '{pattern}'"
                    }
            
            elif validation.rule_type == ValidationRule.MIN_LENGTH and validation.rule_value:
                min_length = int(validation.rule_value)
                if len(str(value)) < min_length:
                    return {
                        "valid": False,
                        "error": f"值长度 {len(str(value))} 小于最小长度 {min_length}"
                    }
            
            elif validation.rule_type == ValidationRule.MAX_LENGTH and validation.rule_value:
                max_length = int(validation.rule_value)
                if len(str(value)) > max_length:
                    return {
                        "valid": False,
                        "error": f"值长度 {len(str(value))} 大于最大长度 {max_length}"
                    }
            
            elif validation.rule_type == ValidationRule.MIN_VALUE and validation.rule_value:
                min_value = float(validation.rule_value)
                if float(value) < min_value:
                    return {
                        "valid": False,
                        "error": f"值 {value} 小于最小值 {min_value}"
                    }
            
            elif validation.rule_type == ValidationRule.MAX_VALUE and validation.rule_value:
                max_value = float(validation.rule_value)
                if float(value) > max_value:
                    return {
                        "valid": False,
                        "error": f"值 {value} 大于最大值 {max_value}"
                    }
            
            elif validation.rule_type == ValidationRule.EMAIL:
                import re
                email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
                if not re.match(email_pattern, str(value)):
                    return {
                        "valid": False,
                        "error": f"值 '{value}' 不是有效的邮箱地址"
                    }
            
            elif validation.rule_type == ValidationRule.PHONE:
                import re
                phone_pattern = r'^1[3-9]\d{9}$'
                if not re.match(phone_pattern, str(value)):
                    return {
                        "valid": False,
                        "error": f"值 '{value}' 不是有效的手机号码"
                    }
            
            return {"valid": True, "confidence": 0.9}
            
        except Exception as e:
            return {
                "valid": False,
                "error": f"验证规则应用异常: {str(e)}"
            }
    
    # 字段类型验证器
    async def _validate_string_field(self, value: Any) -> Dict[str, Any]:
        """验证字符串字段"""
        try:
            if not isinstance(value, str):
                return {
                    "valid": False,
                    "error": f"值 '{value}' 不是字符串类型",
                    "confidence": 0.0
                }
            return {"valid": True, "confidence": 1.0}
        except Exception as e:
            return {"valid": False, "error": str(e), "confidence": 0.0}
    
    async def _validate_number_field(self, value: Any) -> Dict[str, Any]:
        """验证数字字段"""
        try:
            if isinstance(value, (int, float)):
                return {"valid": True, "confidence": 1.0}
            elif isinstance(value, str) and value.replace('.', '').isdigit():
                return {"valid": True, "confidence": 0.9}
            else:
                return {
                    "valid": False,
                    "error": f"值 '{value}' 不是有效的数字",
                    "confidence": 0.0
                }
        except Exception as e:
            return {"valid": False, "error": str(e), "confidence": 0.0}
    
    async def _validate_date_field(self, value: Any) -> Dict[str, Any]:
        """验证日期字段"""
        try:
            from datetime import datetime
            
            if isinstance(value, str):
                # 尝试多种日期格式
                date_formats = [
                    "%Y-%m-%d",
                    "%Y/%m/%d",
                    "%Y年%m月%d日",
                    "%Y-%m-%d %H:%M:%S",
                    "%Y/%m/%d %H:%M:%S"
                ]
                
                for fmt in date_formats:
                    try:
                        datetime.strptime(value, fmt)
                        return {"valid": True, "confidence": 1.0}
                    except ValueError:
                        continue
                
                return {
                    "valid": False,
                    "error": f"值 '{value}' 不是有效的日期格式",
                    "confidence": 0.0
                }
            else:
                return {
                    "valid": False,
                    "error": f"日期字段值必须是字符串类型",
                    "confidence": 0.0
                }
        except Exception as e:
            return {"valid": False, "error": str(e), "confidence": 0.0}
    
    async def _validate_boolean_field(self, value: Any) -> Dict[str, Any]:
        """验证布尔字段"""
        try:
            if isinstance(value, bool):
                return {"valid": True, "confidence": 1.0}
            elif isinstance(value, str):
                if value.lower() in ["true", "false", "1", "0", "yes", "no", "是", "否"]:
                    return {"valid": True, "confidence": 0.9}
                else:
                    return {
                        "valid": False,
                        "error": f"值 '{value}' 不是有效的布尔值",
                        "confidence": 0.0
                    }
            else:
                return {
                    "valid": False,
                    "error": f"值 '{value}' 不是布尔类型",
                    "confidence": 0.0
                }
        except Exception as e:
            return {"valid": False, "error": str(e), "confidence": 0.0}
    
    async def _validate_select_field(self, value: Any) -> Dict[str, Any]:
        """验证选择字段"""
        try:
            # 选择字段验证逻辑需要根据具体选项来实现
            return {"valid": True, "confidence": 0.8}
        except Exception as e:
            return {"valid": False, "error": str(e), "confidence": 0.0}
    
    async def _validate_multi_select_field(self, value: Any) -> Dict[str, Any]:
        """验证多选字段"""
        try:
            if isinstance(value, list):
                return {"valid": True, "confidence": 1.0}
            elif isinstance(value, str):
                # 假设逗号分隔的多选值
                return {"valid": True, "confidence": 0.9}
            else:
                return {
                    "valid": False,
                    "error": f"多选字段值必须是列表或逗号分隔的字符串",
                    "confidence": 0.0
                }
        except Exception as e:
            return {"valid": False, "error": str(e), "confidence": 0.0}
    
    async def _validate_text_area_field(self, value: Any) -> Dict[str, Any]:
        """验证文本区域字段"""
        try:
            if isinstance(value, str):
                return {"valid": True, "confidence": 1.0}
            else:
                return {
                    "valid": False,
                    "error": f"文本区域字段值必须是字符串类型",
                    "confidence": 0.0
                }
        except Exception as e:
            return {"valid": False, "error": str(e), "confidence": 0.0}
    
    async def _validate_file_field(self, value: Any) -> Dict[str, Any]:
        """验证文件字段"""
        try:
            # 文件字段验证逻辑需要根据具体要求来实现
            return {"valid": True, "confidence": 0.8}
        except Exception as e:
            return {"valid": False, "error": str(e), "confidence": 0.0}
    
    async def _validate_table_field(self, value: Any) -> Dict[str, Any]:
        """验证表格字段"""
        try:
            # 表格字段验证逻辑需要根据具体要求来实现
            return {"valid": True, "confidence": 0.8}
        except Exception as e:
            return {"valid": False, "error": str(e), "confidence": 0.0}
    
    async def _validate_list_field(self, value: Any) -> Dict[str, Any]:
        """验证列表字段"""
        try:
            if isinstance(value, list):
                return {"valid": True, "confidence": 1.0}
            else:
                return {
                    "valid": False,
                    "error": f"列表字段值必须是列表类型",
                    "confidence": 0.0
                }
        except Exception as e:
            return {"valid": False, "error": str(e), "confidence": 0.0}
    
    async def _validate_custom_field(self, value: Any) -> Dict[str, Any]:
        """验证自定义字段"""
        try:
            # 自定义字段验证逻辑需要根据具体要求来实现
            return {"valid": True, "confidence": 0.8}
        except Exception as e:
            return {"valid": False, "error": str(e), "confidence": 0.0}
    
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """实现BaseService的抽象方法"""
        # 判断是模板填充还是字段填充
        if "template_id" in input_data and "template" in input_data:
            # 模板填充
            request = TemplateFillRequest(**input_data)
            response = await self.fill_template(request)
        elif "field_id" in input_data:
            # 字段填充
            request = FieldFillRequest(**input_data)
            response = await self.fill_field(request)
        else:
            raise ValueError("无效的输入数据，无法确定填充类型")
        
        # 返回标准响应格式
        return response.model_dump()
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        base_health = await super().health_check()
        
        # 添加字段填充器特定的健康检查
        filler_health = {
            "langchain_agent_available": self.langchain_agent is not None,
            "fill_strategies_count": len(self.fill_strategies),
            "field_validators_count": len(self.field_validators),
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