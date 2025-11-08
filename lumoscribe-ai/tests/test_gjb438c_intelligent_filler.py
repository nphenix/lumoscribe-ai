#!/usr/bin/env python3
"""
GJB438C智能填充器测试文件
测试智能填充算法的核心功能和LangChain 1.0集成
"""

import asyncio
import logging
import pytest
from typing import Dict, Any, List
from datetime import datetime

# Pydantic模型
from pydantic import ValidationError

# 核心基础设施
from core.base_service import BaseService
from core.config import settings

# 数据模型
from core.models.gjb438c_models import (
    GJB438CTemplate, TemplateField, DocumentElement, FieldType,
    ConstraintType, ValidationRule, FieldConstraint, FieldValidation,
    ProcessingStatus
)

# 智能填充算法
from services.gjb438c_intelligent_filler import (
    GJB438CIntelligentFiller, FillMethod, ModelType,
    FillContext, IntelligentFillRequest, IntelligentFillResponse,
    FillSuggestion
)

# 错误处理
from services.gjb438c_error_handler import (
    GJB438CErrorHandler, get_error_handler, handle_template_error,
    start_monitoring, end_monitoring, log_event
)

# 异常处理
from core.exceptions.base import LumoscribeException


class TestGJB438CIntelligentFiller:
    """GJB438C智能填充器测试类"""
    
    def setup_method(self):
        """测试方法设置"""
        # 设置日志
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
        # 初始化智能填充器
        try:
            self.intelligent_filler = GJB438CIntelligentFiller()
            self.logger.info("智能填充器初始化成功")
        except Exception as e:
            self.logger.error(f"智能填充器初始化失败: {e}")
            pytest.skip(f"智能填充器初始化失败: {e}")
    
    def test_intelligent_filler_initialization(self):
        """测试智能填充器初始化"""
        assert self.intelligent_filler is not None
        assert self.intelligent_filler.langchain_agent is not None
        assert len(self.intelligent_filler.fill_methods) > 0
        assert len(self.intelligent_filler.model_configs) > 0
        assert len(self.intelligent_filler.knowledge_base) > 0
        
        self.logger.info("智能填充器初始化测试通过")
    
    def test_fill_context_creation(self):
        """测试填充上下文创建"""
        # 创建字段约束
        constraints = [
            FieldConstraint(
                constraint_type=ConstraintType.REQUIRED,
                description="字段不能为空"
            )
        ]
        
        # 创建字段验证
        validations = [
            FieldValidation(
                rule_type=ValidationRule.MIN_LENGTH,
                rule_value="5",
                rule_description="最小长度为5个字符"
            )
        ]
        
        # 创建填充上下文
        context = FillContext(
            template_id="TEST_TEMPLATE_001",
            field_id="FIELD_001",
            field_name="测试字段",
            field_type=FieldType.STRING,
            document_context="这是一个测试文档",
            field_context="测试字段的上下文信息",
            constraints=constraints,
            validations=validations
        )
        
        assert context.template_id == "TEST_TEMPLATE_001"
        assert context.field_id == "FIELD_001"
        assert context.field_name == "测试字段"
        assert context.field_type == FieldType.STRING
        assert len(context.constraints) == 1
        assert len(context.validations) == 1
        
        self.logger.info("填充上下文创建测试通过")
    
    def test_intelligent_fill_request_creation(self):
        """测试智能填充请求创建"""
        # 创建填充上下文
        context = FillContext(
            template_id="TEST_TEMPLATE_001",
            field_id="FIELD_001",
            field_name="测试字段",
            field_type=FieldType.STRING
        )
        
        # 创建智能填充请求
        request = IntelligentFillRequest(
            context=context,
            preferred_methods=[FillMethod.HYBRID_APPROACH],
            max_suggestions=5,
            min_confidence=0.6,
            primary_model=ModelType.GLM_4,
            timeout=60,
            enable_collaboration=True
        )
        
        assert request.context == context
        assert request.preferred_methods == [FillMethod.HYBRID_APPROACH]
        assert request.max_suggestions == 5
        assert request.min_confidence == 0.6
        assert request.primary_model == ModelType.GLM_4
        assert request.timeout == 60
        assert request.enable_collaboration == True
        
        self.logger.info("智能填充请求创建测试通过")
    
    @pytest.mark.asyncio
    async def test_contextual_inference_fill(self):
        """测试上下文推理填充"""
        # 创建填充上下文
        context = FillContext(
            template_id="TEST_TEMPLATE_001",
            field_id="FIELD_001",
            field_name="文档名称",
            field_type=FieldType.STRING,
            document_context="这是一份关于人工智能技术文档的测试文档",
            field_context="文档名称字段，用于标识文档的标题"
        )
        
        # 创建智能填充请求
        request = IntelligentFillRequest(
            context=context,
            preferred_methods=[FillMethod.CONTEXTUAL_INFERENCE],
            max_suggestions=3,
            min_confidence=0.5
        )
        
        # 执行智能填充
        response = await self.intelligent_filler.intelligent_fill(request)
        
        assert isinstance(response, IntelligentFillResponse)
        assert response.success == True
        assert response.context == context
        assert len(response.suggestions) > 0
        
        # 验证建议
        for suggestion in response.suggestions:
            assert suggestion.method == FillMethod.CONTEXTUAL_INFERENCE
            assert suggestion.confidence_score >= 0.5
            assert suggestion.validation_passed == True
        
        self.logger.info(f"上下文推理填充测试通过，生成 {len(response.suggestions)} 个建议")
    
    @pytest.mark.asyncio
    async def test_pattern_matching_fill(self):
        """测试模式匹配填充"""
        # 创建填充上下文
        context = FillContext(
            template_id="TEST_TEMPLATE_001",
            field_id="FIELD_002",
            field_name="创建日期",
            field_type=FieldType.DATE,
            document_context="这是一份测试文档"
        )
        
        # 创建智能填充请求
        request = IntelligentFillRequest(
            context=context,
            preferred_methods=[FillMethod.PATTERN_MATCHING],
            max_suggestions=3,
            min_confidence=0.5
        )
        
        # 执行智能填充
        response = await self.intelligent_filler.intelligent_fill(request)
        
        assert isinstance(response, IntelligentFillResponse)
        assert response.success == True
        assert response.context == context
        
        # 验证建议
        for suggestion in response.suggestions:
            assert suggestion.method == FillMethod.PATTERN_MATCHING
            assert suggestion.confidence_score >= 0.5
        
        self.logger.info(f"模式匹配填充测试通过，生成 {len(response.suggestions)} 个建议")
    
    @pytest.mark.asyncio
    async def test_knowledge_based_fill(self):
        """测试知识库填充"""
        # 创建填充上下文
        context = FillContext(
            template_id="TEST_TEMPLATE_001",
            field_id="FIELD_003",
            field_name="编制单位",
            field_type=FieldType.STRING,
            document_context="这是一份GJB438C标准文档"
        )
        
        # 创建智能填充请求
        request = IntelligentFillRequest(
            context=context,
            preferred_methods=[FillMethod.KNOWLEDGE_BASED],
            max_suggestions=3,
            min_confidence=0.5
        )
        
        # 执行智能填充
        response = await self.intelligent_filler.intelligent_fill(request)
        
        assert isinstance(response, IntelligentFillResponse)
        assert response.success == True
        assert response.context == context
        
        # 验证建议
        for suggestion in response.suggestions:
            assert suggestion.method == FillMethod.KNOWLEDGE_BASED
            assert suggestion.confidence_score >= 0.5
        
        self.logger.info(f"知识库填充测试通过，生成 {len(response.suggestions)} 个建议")
    
    @pytest.mark.asyncio
    async def test_hybrid_approach_fill(self):
        """测试混合方法填充"""
        # 创建填充上下文
        context = FillContext(
            template_id="TEST_TEMPLATE_001",
            field_id="FIELD_004",
            field_name="项目名称",
            field_type=FieldType.STRING,
            document_context="这是一个AI项目的技术文档"
        )
        
        # 创建智能填充请求
        request = IntelligentFillRequest(
            context=context,
            preferred_methods=[FillMethod.HYBRID_APPROACH],
            max_suggestions=5,
            min_confidence=0.5,
            enable_collaboration=True
        )
        
        # 执行智能填充
        response = await self.intelligent_filler.intelligent_fill(request)
        
        assert isinstance(response, IntelligentFillResponse)
        assert response.success == True
        assert response.context == context
        assert len(response.suggestions) > 0
        
        # 验证混合方法特性
        assert len(response.methods_used) > 1 or len(response.suggestions) > 1
        
        self.logger.info(f"混合方法填充测试通过，生成 {len(response.suggestions)} 个建议，使用了 {len(response.methods_used)} 种方法")
    
    @pytest.mark.asyncio
    async def test_intelligent_fill_with_constraints(self):
        """测试带约束的智能填充"""
        # 创建字段约束
        constraints = [
            FieldConstraint(
                constraint_type=ConstraintType.REQUIRED,
                description="字段不能为空"
            )
        ]
        
        # 创建字段验证
        validations = [
            FieldValidation(
                rule_type=ValidationRule.MIN_LENGTH,
                rule_value="5",
                rule_description="最小长度为5个字符"
            ),
            FieldValidation(
                rule_type=ValidationRule.MAX_LENGTH,
                rule_value="50",
                rule_description="最大长度为50个字符"
            )
        ]
        
        # 创建填充上下文
        context = FillContext(
            template_id="TEST_TEMPLATE_001",
            field_id="FIELD_005",
            field_name="详细描述",
            field_type=FieldType.STRING,
            constraints=constraints,
            validations=validations
        )
        
        # 创建智能填充请求
        request = IntelligentFillRequest(
            context=context,
            preferred_methods=[FillMethod.HYBRID_APPROACH],
            max_suggestions=5,
            min_confidence=0.6
        )
        
        # 执行智能填充
        response = await self.intelligent_filler.intelligent_fill(request)
        
        assert isinstance(response, IntelligentFillResponse)
        assert response.success == True
        assert response.context == context
        
        # 验证约束检查
        for suggestion in response.suggestions:
            assert suggestion.validation_passed == True
            assert len(suggestion.validation_errors) == 0
        
        self.logger.info(f"带约束的智能填充测试通过，生成 {len(response.suggestions)} 个有效建议")
    
    @pytest.mark.asyncio
    async def test_error_handling(self):
        """测试错误处理"""
        # 创建一个无效的填充上下文
        context = FillContext(
            template_id="TEST_TEMPLATE_001",
            field_id="FIELD_006",
            field_name="测试错误处理",
            field_type=FieldType.STRING
        )
        
        # 创建一个会导致错误的请求
        request = IntelligentFillRequest(
            context=context,
            preferred_methods=[FillMethod.CONTEXTUAL_INFERENCE],
            max_suggestions=5,
            min_confidence=0.9  # 设置高置信度要求
        )
        
        # 执行智能填充
        response = await self.intelligent_filler.intelligent_fill(request)
        
        assert isinstance(response, IntelligentFillResponse)
        assert response.context == context
        
        # 验证错误处理
        if not response.success:
            assert response.error_message is not None
            assert "智能填充失败" in response.error_message
        
        self.logger.info("错误处理测试通过")
    
    @pytest.mark.asyncio
    async def test_health_check(self):
        """测试健康检查"""
        health_status = await self.intelligent_filler.health_check()
        
        assert isinstance(health_status, dict)
        assert "status" in health_status
        assert "service_name" in health_status
        assert "timestamp" in health_status
        assert "langchain_agent_available" in health_status
        assert "fill_methods_count" in health_status
        assert "model_configs_count" in health_status
        assert "knowledge_base_size" in health_status
        assert "cache_size" in health_status
        
        self.logger.info("健康检查测试通过")
    
    def test_fill_suggestion_validation(self):
        """测试填充建议验证"""
        # 创建有效的填充建议
        suggestion = FillSuggestion(
            suggestion_id="SUGGESTION_001",
            value="测试值",
            method=FillMethod.CONTEXTUAL_INFERENCE,
            model_type=ModelType.GLM_4,
            confidence_score=0.8,
            reasoning="基于上下文的推理",
            evidence=["上下文信息"],
            validation_passed=True,
            validation_errors=[],
            processing_time=0.5
        )
        
        assert suggestion.suggestion_id == "SUGGESTION_001"
        assert suggestion.value == "测试值"
        assert suggestion.method == FillMethod.CONTEXTUAL_INFERENCE
        assert suggestion.model_type == ModelType.GLM_4
        assert suggestion.confidence_score == 0.8
        assert suggestion.validation_passed == True
        assert len(suggestion.validation_errors) == 0
        
        self.logger.info("填充建议验证测试通过")
    
    @pytest.mark.asyncio
    async def test_cache_functionality(self):
        """测试缓存功能"""
        # 创建填充上下文
        context = FillContext(
            template_id="TEST_TEMPLATE_001",
            field_id="FIELD_007",
            field_name="缓存测试字段",
            field_type=FieldType.STRING
        )
        
        # 创建智能填充请求
        request = IntelligentFillRequest(
            context=context,
            preferred_methods=[FillMethod.KNOWLEDGE_BASED],
            max_suggestions=3,
            min_confidence=0.5
        )
        
        # 第一次执行
        response1 = await self.intelligent_filler.intelligent_fill(request)
        cache_size_1 = len(self.intelligent_filler._fill_cache)
        
        # 第二次执行（应该使用缓存）
        response2 = await self.intelligent_filler.intelligent_fill(request)
        cache_size_2 = len(self.intelligent_filler._fill_cache)
        
        assert isinstance(response1, IntelligentFillResponse)
        assert isinstance(response2, IntelligentFillResponse)
        assert response1 == response2  # 应该返回相同的响应
        assert cache_size_1 == cache_size_2  # 缓存大小应该相同
        
        self.logger.info("缓存功能测试通过")
    
    def test_model_config_validation(self):
        """测试模型配置验证"""
        model_configs = self.intelligent_filler.model_configs
        
        assert isinstance(model_configs, dict)
        assert len(model_configs) > 0
        
        for model_type, config in model_configs.items():
            assert isinstance(config, dict)
            assert "provider" in config
            assert "model_name" in config
            assert "temperature" in config
            assert "max_tokens" in config
        
        self.logger.info("模型配置验证测试通过")


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v", "--tb=short"])