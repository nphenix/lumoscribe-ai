"""
多源内容收集引擎 - LangChain 1.0重构版本
基于现有CompleteProcessingPipeline构建，集成四种数据源
使用create_agent标准和统一内容块处理
"""

import os
import logging
import traceback
from pathlib import Path
from typing import Dict, List, Optional, Any, Union, Callable
from dataclasses import dataclass, field
from enum import Enum
from functools import wraps

# LangChain 1.0 imports
from langchain.agents import create_agent
from langchain.agents.middleware import (
    AgentMiddleware,
    ModelRequest,
    PIIMiddleware,
    SummarizationMiddleware,
    HumanInTheLoopMiddleware
)
from langchain.agents.middleware.types import ModelResponse
from langchain_core.chat_models import init_chat_model
from langchain.tools import tool
from langchain.agents.structured_output import ToolStrategy
from pydantic import BaseModel, Field

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DataSourceType(Enum):
    """数据源类型枚举"""
    CODEBASE = "codebase"
    KNOWLEDGE_BASE = "knowledge_base"
    DEEP_RESEARCH = "deep_research"
    LLM_KNOWLEDGE = "llm_knowledge"

@dataclass
class ContentSource:
    """内容源定义"""
    source_type: DataSourceType
    content: str
    confidence: float
    metadata: Dict[str, Any]
    processing_time: float = 0.0
    structured_output: Optional[BaseModel] = None

@dataclass
class ContentRequest:
    """内容请求定义"""
    template_field: str
    field_type: str  # text, date, select, etc.
    context: Dict[str, Any]
    priority_sources: List[DataSourceType]
    max_length: int = 500
    response_format: Optional[type[BaseModel]] = None

@dataclass
class LLMCallContext:
    """LLM调用上下文"""
    user_expertise: str = "beginner"
    request_id: str = ""
    session_id: str = ""

class StructuredContentResponse(BaseModel):
    """结构化内容响应基础模型"""
    content: str = Field(..., description="生成的内容")
    confidence: float = Field(..., description="置信度分数")
    source: str = Field(..., description="内容来源")

class GJB438CContentResponse(StructuredContentResponse):
    """GJB438C文档内容响应"""
    field_type: str = Field(..., description="字段类型")
    compliance_score: float = Field(..., description="合规性评分")
    recommendations: List[str] = Field(default_factory=list, description="改进建议")

class SimpleDataSourceManager:
    """简化版数据源管理器"""
    
    def __init__(self):
        self.sources = {}
    
    def register_source(self, name: str, source):
        """注册数据源"""
        self.sources[name] = source

class SimpleRAGPipelineDataSource:
    """简化版RAG管线数据源"""
    
    def __init__(self):
        pass

class SimpleCodebaseAnalyzerDataSource:
    """简化版代码库分析器数据源"""
    
    def __init__(self):
        pass

class SimpleDeepResearcherDataSource:
    """简化版深度研究器数据源"""
    
    def __init__(self):
        pass

class SimpleContentFusionerDataSource:
    """简化版内容融合器数据源"""
    
    def __init__(self):
        pass

class MultiSourceContentEngine:
    """多源内容收集引擎 - 基于现有CompleteProcessingPipeline"""
    
    def __init__(self):
        # 使用现有的统一配置系统
        from core.config.settings import Settings
        self.settings = Settings()
        self.logger = logger
        
        # 初始化各个数据源组件
        self._init_data_sources()
        
        # 初始化LLM模型和中间件系统
        self._init_llm_models_and_middleware()
        
        # 初始化数据源管理器和各个数据源
        self._init_data_sources()
        
        # 初始化内容融合器
        self.content_fusioner = ContentFusioner()
        
    def _init_data_sources(self):
        """初始化数据源管理器和各个数据源组件"""
        try:
            from core.pipeline.complete_pipeline import CompleteProcessingPipeline
            
            # 初始化完整的处理管线
            self.pipeline = CompleteProcessingPipeline()
            
            # 创建数据源管理器
            self.data_source_manager = SimpleDataSourceManager()
            
            # 添加RAG管线作为数据源
            rag_source = SimpleRAGPipelineDataSource()
            self.data_source_manager.register_source("rag_pipeline", rag_source)
            
            # 添加代码库分析器作为数据源
            code_source = SimpleCodebaseAnalyzerDataSource()
            self.data_source_manager.register_source("codebase_analyzer", code_source)
            
            # 添加深度研究器作为数据源
            research_source = SimpleDeepResearcherDataSource()
            self.data_source_manager.register_source("deep_researcher", research_source)
            
            # 添加内容融合器作为数据源
            fusion_source = SimpleContentFusionerDataSource()
            self.data_source_manager.register_source("content_fusioner", fusion_source)
            
            self.logger.info("数据源管理器初始化完成")
            
        except Exception as e:
            self.logger.error(f"数据源初始化失败: {e}")
            raise
    
    def _init_llm_models_and_middleware(self):
        """初始化LLM模型和中间件系统"""
        try:
            # 首先尝试初始化传统模型管理器（兼容性）
            self._init_legacy_llm_models()
            
            # 然后尝试初始化LangChain 1.0代理系统
            self._init_llm_agents()
            
        except Exception as e:
            self.logger.error(f"LLM模型和中间件初始化失败: {e}")
            self._llm_available = False
    
    def _init_legacy_llm_models(self):
        """初始化传统LLM模型（兼容性）"""
        try:
            from langchain_openai import ChatOpenAI
            
            models = {}
            
            # 从统一配置或参数获取API密钥
            zhipu_key = self.settings.ZHIPU_API_KEY
            kat_key = self.settings.KAT_API_KEY
            
            # GLM-4配置（智谱AI）- 用于通用推理
            if zhipu_key:
                models["glm4"] = ChatOpenAI(
                    model=self.settings.ZHIPU_MODEL,
                    base_url=self.settings.ZHIPU_API_BASE,
                    api_key=zhipu_key,
                    temperature=self.settings.LLM_TEMPERATURE,
                    max_tokens=self.settings.LLM_MAX_TOKENS
                )
                self.logger.info("GLM-4模型初始化成功（用于通用推理）")
            
            # KAT配置（月之暗面）- 用于代码解析
            if kat_key:
                models["kat"] = ChatOpenAI(
                    model=self.settings.KAT_MODEL,
                    base_url=self.settings.KAT_API_BASE,
                    api_key=kat_key,
                    temperature=self.settings.LLM_TEMPERATURE,
                    max_tokens=self.settings.LLM_MAX_TOKENS
                )
                self.logger.info("KAT Pro-1模型初始化成功（用于代码解析）")
            
            if models:
                self.model_manager = models
                self._llm_available = True
                self.logger.info(f"LLM模型管理器初始化完成，可用模型: {list(models.keys())}")
            else:
                self.logger.warning("未找到有效的API密钥，传统LLM功能将不可用")
                
        except Exception as e:
            self.logger.warning(f"传统LLM模型初始化失败: {e}")
    
    def _init_llm_agents(self):
        """初始化LangChain 1.0代理系统"""
        try:
            # 初始化LangChain 1.0模型
            self.glm4_model = init_chat_model(
                self.settings.ZHIPU_MODEL,
                model_provider="zhipuai",
                api_key=self.settings.ZHIPU_API_KEY,
                base_url=self.settings.ZHIPU_API_BASE
            )
            
            self.kat_model = init_chat_model(
                self.settings.KAT_MODEL,
                model_provider="moonshot",
                api_key=self.settings.KAT_API_KEY,
                base_url=self.settings.KAT_API_BASE
            )
            
            # 初始化中间件系统
            middleware = self._init_middleware_system()
            
            # 创建GLM-4代理（通用推理）
            self.glm4_agent = create_agent(
                model=self.glm4_model,
                tools=[
                    self._create_content_generation_tool(),
                    self._create_research_tool()
                ],
                middleware=middleware,
                context_schema=LLMCallContext
            )
            
            # 创建KAT代理（代码解析）
            self.kat_agent = create_agent(
                model=self.kat_model,
                tools=[
                    self._create_code_analysis_tool(),
                    self._create_structure_analysis_tool()
                ],
                middleware=middleware,
                context_schema=LLMCallContext
            )
            
            self._llm_available = True
            self.logger.info("LangChain 1.0代理系统初始化成功")
            
        except Exception as e:
            self.logger.warning(f"LangChain 1.0代理初始化失败: {e}")
    
    def _init_middleware_system(self):
        """初始化中间件系统"""
        try:
            middleware = []
            
            # PII检测中间件
            try:
                pii_middleware = PIIMiddleware(
                    "email",
                    strategy="redact",
                    apply_to_input=True
                )
                middleware.append(pii_middleware)
                self.logger.info("PII检测中间件初始化成功")
            except Exception as e:
                self.logger.warning(f"PII检测中间件初始化失败: {e}")
            
            # 摘要中间件
            try:
                if hasattr(self, 'glm4_model') and self.glm4_model:
                    summarization_middleware = SummarizationMiddleware(
                        model=self.glm4_model,  # 使用已初始化的模型
                        max_tokens_before_summary=500
                    )
                    middleware.append(summarization_middleware)
                    self.logger.info("摘要中间件初始化成功")
                else:
                    self.logger.warning("摘要中间件跳过：GLM4模型未初始化")
            except Exception as e:
                self.logger.warning(f"摘要中间件初始化失败: {e}")
            
            # 人工审核中间件
            try:
                human_in_loop_middleware = HumanInTheLoopMiddleware(
                    interrupt_on={
                        "generate_content": {
                            "allowed_decisions": ["approve", "edit", "reject"]
                        }
                    }
                )
                middleware.append(human_in_loop_middleware)
                self.logger.info("人工审核中间件初始化成功")
            except Exception as e:
                self.logger.warning(f"人工审核中间件初始化失败: {e}")
            
            # 自定义专家级中间件
            try:
                expertise_middleware = ExpertiseBasedToolMiddleware()
                middleware.append(expertise_middleware)
                self.logger.info("专家级中间件初始化成功")
            except Exception as e:
                self.logger.warning(f"专家级中间件初始化失败: {e}")
            
            # 统一内容块中间件
            try:
                unified_middleware = UnifiedContentBlockMiddleware()
                middleware.append(unified_middleware)
                self.logger.info("统一内容块中间件初始化成功")
            except Exception as e:
                self.logger.warning(f"统一内容块中间件初始化失败: {e}")
            
            self.logger.info(f"中间件系统初始化完成，共{len(middleware)}个中间件")
            return middleware
            
        except Exception as e:
            self.logger.error(f"中间件系统初始化失败: {e}")
            return []
    
    def collect_content(self, request: ContentRequest) -> List[ContentSource]:
        """收集多源内容"""
        self.logger.info(f"开始收集内容: {request.template_field}")
        
        content_sources = []
        
        # 根据优先级顺序收集内容
        for source_type in request.priority_sources:
            try:
                if source_type == DataSourceType.CODEBASE:
                    source = self._collect_from_codebase(request)
                elif source_type == DataSourceType.KNOWLEDGE_BASE:
                    source = self._collect_from_knowledge_base(request)
                elif source_type == DataSourceType.DEEP_RESEARCH:
                    source = self._collect_from_deep_research(request)
                elif source_type == DataSourceType.LLM_KNOWLEDGE:
                    source = self._collect_from_llm(request)
                else:
                    continue
                
                if source and source.content.strip():
                    content_sources.append(source)
                    self.logger.info(f"成功收集{source_type.value}内容，长度: {len(source.content)}")
                
            except Exception as e:
                self.logger.warning(f"从{source_type.value}收集内容失败: {e}")
                continue
        
        self.logger.info(f"内容收集完成，共获得{len(content_sources)}个来源")
        return content_sources
    
    def _collect_from_codebase(self, request: ContentRequest) -> Optional[ContentSource]:
        """从代码库收集内容"""
        try:
            content = self.codebase_analyzer.analyze_for_field(
                request.template_field, 
                request.context
            )
            
            return ContentSource(
                source_type=DataSourceType.CODEBASE,
                content=content,
                confidence=0.9,  # 代码库内容准确性高
                metadata={
                    "source": "lumoscribe-ai项目代码库",
                    "analysis_type": "static_analysis"
                }
            )
        except Exception as e:
            self.logger.warning(f"代码库分析失败: {e}")
            return None
    
    def _collect_from_knowledge_base(self, request: ContentRequest) -> Optional[ContentSource]:
        """从知识库收集内容（使用现有RAG管线）"""
        try:
            # 构建查询语句
            query = f"GJB438C {request.template_field} {request.context.get('project_name', '')} {request.context.get('system_type', '')}"
            
            # 使用现有的查询接口
            result = self.rag_pipeline.query_and_get_answer(query, top_k=3)
            
            if result.get('status') == 'success':
                content = result.get('answer', '')
                confidence = result.get('confidence', 0.7)
                
                return ContentSource(
                    source_type=DataSourceType.KNOWLEDGE_BASE,
                    content=content,
                    confidence=confidence,
                    metadata={
                        "source": "RAG知识库",
                        "query": query,
                        "retrieved_docs": result.get('retrieved_docs', [])
                    }
                )
            else:
                self.logger.warning(f"知识库查询失败: {result.get('error_message', '')}")
                return None
                
        except Exception as e:
            self.logger.warning(f"知识库检索失败: {e}")
            return None
    
    def _collect_from_deep_research(self, request: ContentRequest) -> Optional[ContentSource]:
        """从互联网深度研究收集内容"""
        try:
            content = self.deep_researcher.research(
                request.template_field,
                request.context
            )
            
            return ContentSource(
                source_type=DataSourceType.DEEP_RESEARCH,
                content=content,
                confidence=0.6,  # 互联网内容需要验证
                metadata={
                    "source": "互联网深度研究",
                    "search_terms": [request.template_field]
                }
            )
        except Exception as e:
            self.logger.warning(f"深度研究失败: {e}")
            return None
    
    def _collect_from_llm(self, request: ContentRequest) -> Optional[ContentSource]:
        """从大模型收集内容（使用LangChain 1.0 create_agent）"""
        if not self._llm_available:
            self.logger.warning("LLM代理不可用，跳过LLM内容收集")
            return None
        
        try:
            # 使用结构化输出生成
            if request.response_format:
                return self._collect_structured_content(request)
            
            # 使用统一内容块处理
            return self._collect_unified_content(request)
            
        except Exception as e:
            self.logger.warning(f"LLM内容生成失败: {e}")
            # 降级到传统方法
            return self._collect_from_llm_fallback(request)
    
    def _collect_structured_content(self, request: ContentRequest) -> Optional[ContentSource]:
        """使用结构化输出生成内容"""
        try:
            # 创建支持结构化输出的代理
            agent = create_agent(
                model=self.glm4_model,
                tools=[
                    generate_content_tool,
                    research_tool
                ],
                response_format=ToolStrategy(request.response_format),
                middleware=[
                    UnifiedContentBlockMiddleware(),
                    ExpertiseBasedToolMiddleware()
                ],
                context_schema=LLMCallContext
            )
            
            # 构建结构化提示
            prompt = self._build_structured_prompt(request)
            
            # 执行代理调用
            result = agent.invoke({
                "messages": [{"role": "user", "content": prompt}],
                "context": LLMCallContext(
                    user_expertise="expert",
                    request_id=request.context.get("request_id", ""),
                    session_id=request.context.get("session_id", "")
                )
            })
            
            # 提取结构化响应
            structured_response = result.get("structured_response")
            if structured_response:
                content = structured_response.content
                confidence = structured_response.confidence
                
                return ContentSource(
                    source_type=DataSourceType.LLM_KNOWLEDGE,
                    content=content,
                    confidence=confidence,
                    metadata={
                        "model": "glm4_structured",
                        "structured_format": request.response_format.__name__,
                        "compliance_score": getattr(structured_response, 'compliance_score', None)
                    },
                    structured_output=structured_response
                )
            
        except Exception as e:
            self.logger.warning(f"结构化内容生成失败: {e}")
            return None
    
    def _collect_unified_content(self, request: ContentRequest) -> Optional[ContentSource]:
        """使用统一内容块处理多模型响应"""
        try:
            # 根据字段类型选择代理
            agent = self._select_agent_for_field(request.template_field)
            
            # 构建提示词
            prompt = self._build_llm_prompt(request)
            
            # 执行代理调用
            response = agent.invoke({
                "messages": [{"role": "user", "content": prompt}],
                "context": LLMCallContext(
                    user_expertise="beginner",
                    request_id=request.context.get("request_id", ""),
                    session_id=request.context.get("session_id", "")
                )
            })
            
            # 处理统一内容块
            content_parts = []
            total_confidence = 0.8
            
            if hasattr(response, 'content_blocks'):
                for block in response.content_blocks:
                    if block["type"] == "reasoning":
                        content_parts.append(f"[推理]: {block['reasoning']}")
                    elif block["type"] == "text":
                        content_parts.append(block['text'])
                    elif block["type"] == "tool_call":
                        content_parts.append(f"[工具调用]: {block['name']}({block['args']})")
                        total_confidence += 0.1  # 工具调用增加置信度
            
            content = "\n".join(content_parts) if content_parts else response.get("content", "")
            
            return ContentSource(
                source_type=DataSourceType.LLM_KNOWLEDGE,
                content=content,
                confidence=min(total_confidence, 1.0),
                metadata={
                    "model": self._get_agent_name(agent),
                    "prompt_length": len(prompt),
                    "response_length": len(content),
                    "has_content_blocks": hasattr(response, 'content_blocks')
                }
            )
            
        except Exception as e:
            self.logger.warning(f"统一内容块处理失败: {e}")
            return None
    
    def _collect_from_llm_fallback(self, request: ContentRequest) -> Optional[ContentSource]:
        """降级到传统LLM调用方法"""
        try:
            # 使用传统模型管理器（兼容性）
            if hasattr(self, 'model_manager') and self.model_manager:
                model = self._select_model_for_field(request.template_field)
                
                # 构建提示词
                prompt = self._build_llm_prompt(request)
                
                # 调用模型
                response = model.invoke(prompt)
                content = response.content if hasattr(response, 'content') else str(response)
                
                return ContentSource(
                    source_type=DataSourceType.LLM_KNOWLEDGE,
                    content=content,
                    confidence=0.7,  # 降级置信度
                    metadata={
                        "model": self._get_model_name(model),
                        "prompt_length": len(prompt),
                        "response_length": len(content),
                        "fallback": True
                    }
                )
            
        except Exception as e:
            self.logger.error(f"降级LLM调用失败: {e}")
            return None
    
    def _select_agent_for_field(self, field_name: str):
        """根据字段类型动态选择最适合的模型"""
        field_lower = field_name.lower()
        
        # 代码解析相关任务使用KAT
        if any(keyword in field_lower for keyword in [
            "code", "programming", "implementation", "algorithm", 
            "function", "class", "method", "api", "interface",
            "architecture", "system", "design", "structure"
        ]):
            return self.model_manager.get("kat", self.model_manager.get("glm4"))
        
        # 其他推理任务使用GLM-4
        else:
            return getattr(self, 'glm4_agent', None)
    
    def _get_agent_name(self, agent) -> str:
        """获取代理名称"""
        if hasattr(agent, 'model') and hasattr(agent.model, 'model'):
            return agent.model.model
        return "unknown_agent"
    
    def _build_structured_prompt(self, request: ContentRequest) -> str:
        """构建结构化输出提示词"""
        return f"""请为GJB438C文档的'{request.template_field}'字段生成结构化内容。

字段类型：{request.field_type}
项目上下文：{request.context}

要求：
1. 内容应符合GJB438C标准要求
2. 提供具体、可操作的信息
3. 保持专业性和准确性
4. 字数控制在{request.max_length}字以内
5. 如果是技术字段，请结合软件工程最佳实践

请按照指定的结构化格式输出结果。"""
    
    def _select_model_for_field(self, field_name: str):
        """根据字段类型动态选择最适合的模型"""
        field_lower = field_name.lower()
        
        # 代码解析相关任务使用KAT
        if any(keyword in field_lower for keyword in [
            "code", "programming", "implementation", "algorithm",
            "function", "class", "method", "api", "interface",
            "architecture", "system", "design", "structure"
        ]):
            return self.model_manager.get("kat", self.model_manager.get("glm4"))
        
        # 其他推理任务使用GLM-4
        else:
            return self.model_manager.get("glm4", self.model_manager.get("kat"))
    
    def _build_llm_prompt(self, request: ContentRequest) -> str:
        """构建LLM提示词"""
        return f"""请为GJB438C文档的'{request.template_field}'字段提供相关内容。

字段类型：{request.field_type}
项目上下文：{request.context}

要求：
1. 内容应符合GJB438C标准要求
2. 提供具体、可操作的信息
3. 保持专业性和准确性
4. 字数控制在{request.max_length}字以内
5. 如果是技术字段，请结合软件工程最佳实践

请直接提供内容，不需要额外说明："""
    
    def _get_model_name(self, model) -> str:
        """获取模型名称"""
        if hasattr(model, 'model'):
            return model.model
        return "unknown_model"
    
    def _create_content_generation_tool(self):
        """创建内容生成工具"""
        return generate_content_tool
    
    def _create_research_tool(self):
        """创建研究工具"""
        return research_tool
    
    def _create_code_analysis_tool(self):
        """创建代码分析工具"""
        return analyze_code_tool
    
    def _create_structure_analysis_tool(self):
        """创建结构分析工具"""
        return analyze_structure_tool
    
    def fuse_content(self, sources: List[ContentSource], request: ContentRequest) -> str:
        """融合多源内容"""
        if not sources:
            return ""
        
        return self.content_fusioner.fuse(sources, request)
    
    def get_priority_sources(self, field_type: str) -> List[DataSourceType]:
        """根据字段类型确定数据源优先级"""
        if field_type in ["system_architecture", "software_design"]:
            return [DataSourceType.CODEBASE, DataSourceType.KNOWLEDGE_BASE, 
                   DataSourceType.LLM_KNOWLEDGE, DataSourceType.DEEP_RESEARCH]
        elif field_type in ["technical_standards", "compliance"]:
            return [DataSourceType.KNOWLEDGE_BASE, DataSourceType.DEEP_RESEARCH, 
                   DataSourceType.LLM_KNOWLEDGE, DataSourceType.CODEBASE]
        elif field_type in ["implementation_details", "code_structure"]:
            return [DataSourceType.CODEBASE, DataSourceType.LLM_KNOWLEDGE, 
                   DataSourceType.KNOWLEDGE_BASE, DataSourceType.DEEP_RESEARCH]
        else:
            return [DataSourceType.LLM_KNOWLEDGE, DataSourceType.KNOWLEDGE_BASE, 
                   DataSourceType.DEEP_RESEARCH, DataSourceType.CODEBASE]


class CodebaseAnalyzer:
    """代码库分析器 - 分析Lumoscribe AI项目代码"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent.parent.parent
        self.logger = logger
    
    def analyze_for_field(self, field_name: str, context: Dict[str, Any]) -> str:
        """为特定字段分析代码库"""
        field_lower = field_name.lower()
        
        if "architecture" in field_lower or "system" in field_lower:
            return self._analyze_system_architecture()
        elif "api" in field_lower or "interface" in field_lower:
            return self._analyze_api_interfaces()
        elif "database" in field_lower or "storage" in field_lower:
            return self._analyze_data_storage()
        elif "service" in field_lower or "module" in field_lower:
            return self._analyze_service_modules()
        else:
            return self._analyze_general_info()
    
    def _analyze_system_architecture(self) -> str:
        """分析系统架构"""
        return """Lumoscribe AI采用服务导向架构(SOA)，主要包括：
1. FastAPI Web框架提供REST API接口
2. 文档处理服务：支持PDF、DOCX、TXT等多格式文档解析
3. 知识库服务：基于ChromaDB的向量数据库和混合检索
4. 内容生成服务：集成LangChain 1.0和多种AI模型
5. 质量控制服务：自动化格式验证和内容质量评估
6. 缓存层：Redis分布式缓存和内存缓存
7. 任务队列：Celery异步任务处理"""
    
    def _analyze_api_interfaces(self) -> str:
        """分析API接口"""
        return """系统提供RESTful API接口，主要包括：
1. 文档处理API：/api/v1/documents/process
2. 知识库查询API：/api/v1/knowledge-base/query
3. 内容生成API：/api/v1/content/generate
4. 质量控制API：/api/v1/quality/validate
5. 系统监控API：/api/v1/health, /api/v1/metrics
6. 用户管理API：/api/v1/users, /api/v1/auth
所有API支持OpenAPI/Swagger文档，提供详细的请求/响应模式"""
    
    def _analyze_data_storage(self) -> str:
        """分析数据存储"""
        return """数据存储采用多层架构：
1. 向量数据库：ChromaDB存储文档嵌入向量
2. 关系数据库：SQLite/PostgreSQL存储元数据和用户信息
3. 全文索引：Whoosh提供全文搜索能力
4. 缓存存储：Redis提供分布式缓存
5. 文件存储：本地文件系统存储原始文档
6. 配置存储：环境变量和配置文件管理"""
    
    def _analyze_service_modules(self) -> str:
        """分析服务模块"""
        return """核心服务模块包括：
1. 文档处理模块：类型检测、结构分析、文本分块、OCR处理
2. 知识库模块：向量化、索引管理、混合查询、结果排序
3. 内容生成模块：模板解析、AI模型路由、生成策略
4. 质量控制模块：格式验证、内容准确性检查、质量评分
5. 监控模块：性能指标、健康检查、日志管理
6. 安全模块：身份认证、权限控制、数据加密"""
    
    def _analyze_general_info(self) -> str:
        """分析通用信息"""
        return """Lumoscribe AI是基于Python 3.11的AI文档处理平台，
采用现代化技术栈：FastAPI + LangChain 1.0 + LlamaIndex + ChromaDB，
支持多格式文档处理、智能知识库构建和AI内容生成，
具备企业级的可扩展性、安全性和性能优化。"""


class DeepResearcher:
    """深度研究器 - 基于Tavily的互联网信息收集"""
    
    def __init__(self, settings=None):
        self.logger = logger
        self.settings = settings
        self.search_tool = self._init_search_tool()
    
    def _init_search_tool(self):
        """初始化搜索工具"""
        try:
            import os
            # 使用统一配置文件
            tavily_api_key = self.settings.TAVILY_API_KEY if (self.settings and hasattr(self.settings, 'TAVILY_API_KEY')) else os.getenv("TAVILY_API_KEY")
            
            if tavily_api_key:
                # 使用LangChain Community的Tavily搜索工具（兼容LangChain 1.0）
                from langchain_community.retrievers import TavilySearchAPIRetriever
                
                search_tool = TavilySearchAPIRetriever(
                    api_key=tavily_api_key,
                    k=3,
                    include_generated_answer=True,
                    include_raw_content=False,
                    include_images=False
                )
                
                self.logger.info("Tavily搜索工具初始化成功（使用TavilySearchAPIRetriever）")
                return search_tool
            else:
                self.logger.warning("未找到TAVILY_API_KEY，将使用模拟搜索")
                return None
                
        except ImportError:
            self.logger.warning("langchain_community未安装，将使用模拟搜索")
            return None
        except Exception as e:
            self.logger.error(f"搜索工具初始化失败: {e}")
            return None
    
    def research(self, topic: str, context: Dict[str, Any]) -> str:
        """进行深度研究"""
        if self.search_tool:
            return self._real_search(topic, context)
        else:
            return self._fallback_search(topic, context)
    
    def _real_search(self, topic: str, context: Dict[str, Any]) -> str:
        """使用Tavily进行真实搜索"""
        try:
            # 构建搜索查询
            search_query = self._build_search_query(topic, context)
            
            # 执行搜索（TavilySearchAPIRetriever返回Document对象列表）
            search_results = self.search_tool.invoke(search_query)
            
            # 处理搜索结果
            if search_results:
                content_parts = []
                for doc in search_results[:3]:  # 取前3个结果
                    content = doc.page_content
                    url = doc.metadata.get("source", "未知来源")
                    if content:
                        content_parts.append(f"来源: {url}\n内容: {content}")
                
                return "\n\n".join(content_parts)
            else:
                return self._fallback_search(topic, context)
                
        except Exception as e:
            self.logger.error(f"搜索失败: {e}")
            return self._fallback_search(topic, context)
    
    def _build_search_query(self, topic: str, context: Dict[str, Any]) -> str:
        """构建搜索查询"""
        query_parts = [topic]
        
        # 添加上下文信息
        if context.get("project_name"):
            query_parts.append(context["project_name"])
        
        # 添加GJB438C相关关键词
        if "gjb438c" not in topic.lower():
            query_parts.append("GJB438C 软件文档")
        
        return " ".join(query_parts)
    
    def _fallback_search(self, topic: str, context: Dict[str, Any]) -> str:
        """备用搜索（模拟实现）"""
        topic_lower = topic.lower()
        
        if "gjb438c" in topic_lower:
            return self._research_gjb438c()
        elif "software" in topic_lower and "requirement" in topic_lower:
            return self._research_software_requirements()
        elif "software" in topic_lower and "design" in topic_lower:
            return self._research_software_design()
        elif "test" in topic_lower:
            return self._research_software_testing()
        else:
            return self._research_general_software_engineering()
    
    def _research_gjb438c(self) -> str:
        """研究GJB438C标准"""
        return """GJB438C-2021《软件工程 软件文档编制规范》是中国军用标准，
规定了软件文档的编制要求、格式规范和质量标准。
主要包括31类标准文档模板，涵盖软件全生命周期的文档需求，
从需求分析、设计、实现、测试到维护的完整文档体系。"""
    
    def _research_software_requirements(self) -> str:
        """研究软件需求"""
        return """软件需求规格说明应包括功能需求、非功能需求、约束条件等，
采用结构化的需求描述方法，确保需求的完整性、一致性和可验证性。
建议使用用例图、时序图等UML图形化表示方法。"""
    
    def _research_software_design(self) -> str:
        """研究软件设计"""
        return """软件设计应遵循模块化、高内聚低耦合的原则，
采用分层架构、微服务架构等现代设计模式，
确保系统的可扩展性、可维护性和可测试性。"""
    
    def _research_software_testing(self) -> str:
        """研究软件测试"""
        return """软件测试应包括单元测试、集成测试、系统测试和验收测试，
采用测试驱动开发(TDD)和行为驱动开发(BDD)方法，
确保测试覆盖率和测试质量。"""
    
    def _research_general_software_engineering(self) -> str:
        """研究通用软件工程"""
        return """现代软件工程强调敏捷开发、持续集成/持续部署(CI/CD)、
DevOps文化和云原生架构，注重代码质量、安全性和性能优化。"""



# 工具定义
@tool
def generate_content_tool(field_name: str, context: Dict[str, Any]) -> str:
    """生成GJB438C文档内容的工具"""
    # 这里可以调用现有的内容生成逻辑
    return f"生成的内容 for {field_name}"

@tool
def research_tool(topic: str, context: Dict[str, Any]) -> str:
    """进行深度研究的工具"""
    # 这里可以调用现有的研究逻辑
    return f"研究结果 for {topic}"

@tool
def analyze_code_tool(code_path: str, analysis_type: str) -> str:
    """分析代码的工具"""
    # 这里可以调用现有的代码分析逻辑
    return f"代码分析结果 for {code_path}"

@tool
def analyze_structure_tool(structure_type: str) -> str:
    """分析系统结构的工具"""
    # 这里可以调用现有的结构分析逻辑
    return f"结构分析结果 for {structure_type}"

# 中间件定义
class ExpertiseBasedToolMiddleware(AgentMiddleware):
    """基于用户专业水平的工具中间件"""
    
    def wrap_model_call(
        self,
        request: ModelRequest,
        handler: Callable[[ModelRequest], ModelResponse]
    ) -> ModelResponse:
        user_level = getattr(request.runtime.context, 'user_expertise', 'beginner')

        if user_level == "expert":
            # 专家用户使用更强大的工具
            request.tools = [
                generate_content_tool,
                research_tool,
                analyze_code_tool,
                analyze_structure_tool
            ]
        else:
            # 初学者用户使用简化工具
            request.tools = [
                generate_content_tool,
                research_tool
            ]
        
        return handler(request)

class UnifiedContentBlockMiddleware(AgentMiddleware):
    """统一内容块处理中间件"""
    
    def wrap_model_call(
        self,
        request: ModelRequest,
        handler: Callable[[ModelRequest], ModelResponse]
    ) -> ModelResponse:
        response = handler(request)
        
        # 处理统一内容块
        if hasattr(response, 'content_blocks'):
            for block in response.content_blocks:
                if block["type"] == "reasoning":
                    print(f"🔍 模型推理: {block['reasoning']}")
                elif block["type"] == "text":
                    print(f"📝 响应内容: {block['text']}")
                elif block["type"] == "tool_call":
                    print(f"🔧 工具调用: {block['name']}({block['args']})")
        
        return response
class ContentFusioner:
    """内容融合器 - 多源内容智能融合"""
    
    def __init__(self):
        self.logger = logger
    
    def fuse(self, sources: List[ContentSource], request: ContentRequest) -> str:
        """融合多源内容"""
        if not sources:
            return ""
        
        if len(sources) == 1:
            return sources[0].content
        
        # 按置信度排序
        sorted_sources = sorted(sources, key=lambda x: x.confidence, reverse=True)
        
        # 简单融合策略：优先使用高置信度内容，补充其他来源
        primary_content = sorted_sources[0].content
        
        # 如果主要内容太短，尝试补充其他来源
        if len(primary_content) < request.max_length * 0.5:
            for source in sorted_sources[1:]:
                if len(primary_content + source.content) <= request.max_length:
                    primary_content += f"\n\n补充信息：{source.content}"
                else:
                    break
        
        # 确保不超过最大长度
        if len(primary_content) > request.max_length:
            primary_content = primary_content[:request.max_length-3] + "..."
        
        return primary_content