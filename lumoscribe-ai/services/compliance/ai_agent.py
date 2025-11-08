#!/usr/bin/env python3
"""
GJB438C AI合规代理
基于LangChain 1.0的多模型协作智能分析系统
"""

import json
import logging
import asyncio
from typing import Dict, List, Optional, Any, Union, Tuple
from datetime import datetime
from enum import Enum
from dataclasses import dataclass
import uuid
import re

# LangChain 1.0核心组件
try:
    from langchain.agents import create_agent
    from langchain.tools import tool
    from langchain.agents.middleware import (
        PIIMiddleware,
        SummarizationMiddleware,
        HumanInTheLoopMiddleware
    )
    from langchain.agents.structured_output import ToolStrategy
    from langchain_openai import ChatOpenAI
    from langchain_ollama import ChatOllama
    from langchain.embeddings import init_embeddings
    from langchain.chat_models import init_chat_model
    from langchain.messages import AIMessage
    from pydantic import BaseModel, Field
    LANGCHAIN_AVAILABLE = True
except ImportError as e:
    LANGCHAIN_AVAILABLE = False
    logging.warning(f"LangChain不可用，AI代理功能将受限: {e}")

# 核心基础设施
from core.base_service import BaseService
from core.config import settings

# 数据模型
from .models import (
    ComplianceAnalysisResult, ComplianceViolation, ComplianceCategory, ComplianceLevel,
    ViolationType, FixStrategy, KnowledgeGraphQuery, FixSuggestion,
    KnowledgeNodeType, KnowledgeRelationType, ComplianceScore
)
from core.models.gjb438c_models import (
    GJB438CTemplate, TemplateField, DocumentElement, TableInfo
)

# 错误处理
from services.gjb438c_error_handler import get_error_handler, start_monitoring, end_monitoring, log_event

# 导入已实现的组件
from .rule_engine import ComplianceRuleEngine
from .knowledge_graph import KnowledgeGraphEngine


class AgentType(str, Enum):
    """代理类型枚举"""
    COMPLIANCE_ANALYZER = "compliance_analyzer"      # 合规分析代理
    VIOLATION_DETECTOR = "violation_detector"        # 违规检测代理
    FIX_SUGGESTER = "fix_suggester"                # 修复建议代理
    SEMANTIC_ANALYZER = "semantic_analyzer"          # 语义分析代理
    STANDARD_EXPERT = "standard_expert"              # 标准专家代理


@dataclass
class AgentContext:
    """代理执行上下文"""
    template: GJB438CTemplate
    violations: List[ComplianceViolation] = None
    knowledge_graph_results: Dict[str, Any] = None
    user_preferences: Dict[str, Any] = None
    organizational_rules: List[str] = None
    
    def __post_init__(self):
        if self.violations is None:
            self.violations = []
        if self.knowledge_graph_results is None:
            self.knowledge_graph_results = {}
        if self.user_preferences is None:
            self.user_preferences = {}
        if self.organizational_rules is None:
            self.organizational_rules = []


# 定义结构化输出模型
class FixSuggestionResponse(BaseModel):
    """修复建议响应模型"""
    title: str = Field(description="修复建议标题")
    description: str = Field(description="修复建议描述")
    steps: List[str] = Field(description="详细修复步骤列表")
    strategy: str = Field(description="修复策略")
    auto_fixable: bool = Field(description="是否可自动修复")
    content: str = Field(description="修复内容")
    parameters: Dict[str, Any] = Field(description="修复参数")
    priority: int = Field(description="优先级 (1-10)")
    confidence: float = Field(description="置信度 (0-1)")


class AIComplianceAgent(BaseService):
    """
    GJB438C AI合规代理
    
    功能特性：
    1. 基于LangChain 1.0的多模型协作系统
    2. 专业化代理分工（合规分析、违规检测、修复建议等）
    3. 中间件系统集成（PII检测、摘要、人工审核）
    4. 结构化输出处理
    5. 智能错误检测和分类
    6. 集成知识图谱推理
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """初始化AI合规代理"""
        super().__init__()
        
        self.config = config or {}
        self.error_handler = get_error_handler()
        
        # 检查LangChain可用性
        if not LANGCHAIN_AVAILABLE:
            raise ImportError("LangChain 1.0不可用，无法初始化AI代理系统")
        
        # 代理配置
        self.agent_configs = {
            AgentType.COMPLIANCE_ANALYZER: {
                "model_provider": settings.LLM_PROVIDER,
                "model_name": settings.DEFAULT_LLM_MODEL,
                "system_prompt": """你是GJB438C合规性分析专家，专门负责：
1. 分析文档的整体合规性
2. 识别潜在的合规风险
3. 评估文档质量
4. 提供合规性改进建议

请基于GJB438C标准进行全面分析，确保分析结果的准确性和专业性。""",
                "temperature": 0.3,
                "max_tokens": 4096
            },
            AgentType.VIOLATION_DETECTOR: {
                "model_provider": settings.LLM_PROVIDER,
                "model_name": settings.DEFAULT_LLM_MODEL,
                "system_prompt": """你是GJB438C违规检测专家，专门负责：
1. 精确识别文档中的违规项
2. 分析违规的严重程度和影响
3. 分类违规类型和原因
4. 提供违规的详细描述

请严格按照GJB438C标准进行检测，确保不遗漏任何违规项。""",
                "temperature": 0.2,
                "max_tokens": 4096
            },
            AgentType.FIX_SUGGESTER: {
                "model_provider": settings.LLM_PROVIDER,
                "model_name": settings.DEFAULT_LLM_MODEL,
                "system_prompt": """你是GJB438C修复建议专家，专门负责：
1. 分析违规的根本原因
2. 提供具体的修复方案
3. 评估修复的可行性和影响
4. 推荐最佳修复策略

请提供实用、可操作的修复建议，确保符合GJB438C标准要求。""",
                "temperature": 0.4,
                "max_tokens": 4096
            },
            AgentType.SEMANTIC_ANALYZER: {
                "model_provider": settings.LLM_PROVIDER,
                "model_name": settings.DEFAULT_LLM_MODEL,
                "system_prompt": """你是GJB438C语义分析专家，专门负责：
1. 分析文档的语义结构和逻辑
2. 识别内容的一致性和完整性
3. 检查术语和定义的准确性
4. 评估文档的可读性和理解性

请从语义角度深入分析文档内容，确保逻辑清晰、表达准确。""",
                "temperature": 0.3,
                "max_tokens": 4096
            },
            AgentType.STANDARD_EXPERT: {
                "model_provider": settings.LLM_PROVIDER,
                "model_name": settings.DEFAULT_LLM_MODEL,
                "system_prompt": """你是GJB438C标准专家，专门负责：
1. 解释GJB438C标准的具体要求
2. 分析标准条款的适用性
3. 提供标准实施的指导
4. 解答标准相关的技术问题

请基于GJB438C-2022标准提供权威、准确的专业解答。""",
                "temperature": 0.1,
                "max_tokens": 4096
            }
        }
        
        # 初始化中间件（必须在代理之前）
        self.middleware = []
        try:
            self.middleware = self._initialize_middleware()
        except Exception as e:
            self.logger.error(f"中间件初始化失败，使用空中间件列表: {e}")
            self.middleware = []
        
        # 创建工具
        self.tools = self._create_tools()
        
        # 初始化代理
        self.agents = {}
        self._initialize_agents()
        
        # 初始化依赖组件
        self.rule_engine = ComplianceRuleEngine()
        self.knowledge_graph = KnowledgeGraphEngine()
        
        self.logger.info("GJB438C AI合规代理系统初始化完成")
    
    def _initialize_agents(self):
        """初始化所有代理"""
        try:
            # 延迟初始化，确保middleware已经准备好
            if not hasattr(self, 'middleware'):
                self.middleware = []
            
            for agent_type, config in self.agent_configs.items():
                # 创建模型 - 根据配置选择不同的模型提供商
                try:
                    if config["model_provider"] == "openai":
                        model = ChatOpenAI(
                            model=config["model_name"],
                            temperature=config["temperature"],
                            max_tokens=config["max_tokens"],
                            api_key=settings.OPENAI_API_KEY
                        )
                    else:  # 默认使用Ollama
                        model = ChatOllama(
                            model=config["model_name"],
                            temperature=config["temperature"],
                            max_tokens=config["max_tokens"],
                            base_url=settings.OLLAMA_API_BASE
                        )
                except Exception as e:
                    self.logger.error(f"模型初始化失败，使用默认的ChatOpenAI: {e}")
                    # 降级到ChatOpenAI（可能会失败，但保持向后兼容）
                    model = ChatOpenAI(
                        model=config["model_name"],
                        temperature=config["temperature"],
                        max_tokens=config["max_tokens"],
                        api_key=settings.OPENAI_API_KEY or "dummy-key"
                    )
                
                # 创建代理 - 使用LangChain 1.0的create_agent
                # 如果middleware初始化失败，使用空列表
                middleware_list = self.middleware if hasattr(self, 'middleware') and self.middleware else []
                
                try:
                    agent = create_agent(
                        model=model,
                        tools=self._get_tools_for_agent(agent_type),
                        system_prompt=config["system_prompt"],
                        middleware=middleware_list
                    )
                except Exception as middleware_error:
                    self.logger.warning(f"中间件配置失败，使用无中间件代理: {middleware_error}")
                    agent = create_agent(
                        model=model,
                        tools=self._get_tools_for_agent(agent_type),
                        system_prompt=config["system_prompt"]
                    )
                
                self.agents[agent_type] = {
                    "agent": agent,
                    "model": model,
                    "config": config
                }
            
            self.logger.info(f"成功初始化{len(self.agents)}个代理")
            
        except Exception as e:
            self.logger.error(f"代理初始化失败: {e}")
            raise ImportError(f"代理初始化失败: {e}")
    
    def _initialize_middleware(self) -> List:
        """初始化中间件"""
        middleware = []
        
        try:
            # PII检测中间件 - 使用LangChain v1.0支持的PII类型
            try:
                pii_middleware = PIIMiddleware(
                    "email",  # 使用支持的email类型
                    strategy="redact",
                    apply_to_input=True
                )
                middleware.append(pii_middleware)
                self.logger.info("PII中间件初始化成功：email类型检测")
            except Exception as pii_error:
                self.logger.warning(f"PII中间件初始化失败，跳过: {pii_error}")
                # 记录到memory中
                self.logger.error(f"PII中间件配置错误详情: {str(pii_error)}")
            
            # 摘要中间件
            try:
                # 使用LangChain 1.0的init_chat_model函数
                summary_model_config = self.agent_configs[AgentType.COMPLIANCE_ANALYZER]
                summary_model = summary_model_config["model_name"]
                summary_provider = summary_model_config["model_provider"]
                
                # 使用init_chat_model创建模型实例
                if summary_provider == "openai":
                    model_identifier = f"openai:{summary_model}"
                else:  # ollama
                    model_identifier = f"ollama:{summary_model}"
                
                summary_model_instance = init_chat_model(
                    model_identifier,
                    temperature=0.1,
                    max_tokens=1000
                )
                
                summary_middleware = SummarizationMiddleware(
                    model=summary_model_instance,
                    max_tokens_before_summary=1000
                )
                middleware.append(summary_middleware)
                self.logger.info("摘要中间件初始化成功")
            except Exception as summary_error:
                self.logger.warning(f"摘要中间件初始化失败，跳过: {summary_error}")
            
            # 人工审核中间件（用于敏感操作）
            human_middleware = HumanInTheLoopMiddleware(
                interrupt_on={
                    "critical_violation": {
                        "allowed_decisions": ["approve", "edit", "reject"]
                    }
                }
            )
            middleware.append(human_middleware)
            
            self.logger.info("中间件初始化成功")
            
        except Exception as e:
            self.logger.error(f"中间件初始化失败: {e}")
        
        return middleware
    
    def _create_tools(self) -> Dict[str, Any]:
        """创建代理工具"""
        tools = {}
        
        @tool
        def check_gjb438c_compliance(document_content: str) -> str:
            """检查GJB438C合规性"""
            try:
                # 基本合规性检查
                compliance_check = {
                    "has_title": any(keyword in document_content for keyword in ["标题", "名称", "Title"]),
                    "has_version": bool(re.search(r'版本|Version|v\d+\.\d+', document_content)),
                    "has_document_id": bool(re.search(r'编号|ID|标识', document_content)),
                    "has_approval_section": any(keyword in document_content for keyword in ["批准", "审核", "签名"]),
                    "compliance_score": 0.0
                }
                
                # 计算合规性评分
                score = 0.0
                if compliance_check["has_title"]:
                    score += 0.25
                if compliance_check["has_version"]:
                    score += 0.25
                if compliance_check["has_document_id"]:
                    score += 0.25
                if compliance_check["has_approval_section"]:
                    score += 0.25
                
                compliance_check["compliance_score"] = score
                
                return json.dumps(compliance_check, ensure_ascii=False)
                
            except Exception as e:
                return json.dumps({"error": str(e)}, ensure_ascii=False)
        
        @tool
        def detect_violations(document_content: str, standard_requirements: str) -> str:
            """检测文档违规"""
            try:
                violations = []
                
                # 检测常见违规模式
                violation_patterns = [
                    {
                        "type": "missing_title",
                        "pattern": r"^(?!.*标题|.*名称|.*Title).*$",
                        "severity": "critical",
                        "description": "文档缺少标题"
                    },
                    {
                        "type": "missing_version",
                        "pattern": r"^(?!.*版本|.*Version|.*v\d+\.\d+).*$",
                        "severity": "major",
                        "description": "文档缺少版本信息"
                    },
                    {
                        "type": "missing_approval",
                        "pattern": r"^(?!.*批准|.*审核|.*签名).*$",
                        "severity": "critical",
                        "description": "文档缺少审批信息"
                    },
                    {
                        "type": "invalid_format",
                        "pattern": r".{10,}",  # 连续10个以上字符可能表示格式问题
                        "severity": "minor",
                        "description": "文档格式可能存在问题"
                    }
                ]
                
                for pattern_info in violation_patterns:
                    if re.search(pattern_info["pattern"], document_content, re.MULTILINE | re.IGNORECASE):
                        violations.append({
                            "type": pattern_info["type"],
                            "severity": pattern_info["severity"],
                            "description": pattern_info["description"],
                            "confidence": 0.8
                        })
                
                return json.dumps({"violations": violations, "count": len(violations)}, ensure_ascii=False)
                
            except Exception as e:
                return json.dumps({"error": str(e)}, ensure_ascii=False)
        
        @tool
        def analyze_semantic_structure(document_content: str) -> str:
            """分析文档语义结构"""
            try:
                analysis = {
                    "coherence_score": 0.0,
                    "completeness_score": 0.0,
                    "clarity_score": 0.0,
                    "terminology_consistency": 0.0,
                    "logical_flow": 0.0
                }
                
                # 简单的语义分析
                content_length = len(document_content)
                
                # 连贯性评分（基于段落结构）
                paragraphs = document_content.split('\n\n')
                analysis["coherence_score"] = min(1.0, len(paragraphs) / 10.0)
                
                # 完整性评分（基于内容长度）
                analysis["completeness_score"] = min(1.0, content_length / 5000.0)
                
                # 清晰度评分（基于句子长度）
                sentences = re.split(r'[.!?。！？]', document_content)
                avg_sentence_length = sum(len(s.strip()) for s in sentences) / len(sentences) if sentences else 0
                analysis["clarity_score"] = max(0.0, 1.0 - (avg_sentence_length - 20) / 50.0)
                
                # 术语一致性评分（基于术语重复）
                technical_terms = re.findall(r'[A-Z]{2,}|[a-zA-Z]+-\d+', document_content)
                if technical_terms:
                    term_frequency = {}
                    for term in technical_terms:
                        term_frequency[term] = term_frequency.get(term, 0) + 1
                    analysis["terminology_consistency"] = sum(1 for freq in term_frequency.values() if freq > 1) / len(technical_terms)
                else:
                    analysis["terminology_consistency"] = 1.0
                
                # 逻辑流程评分（基于过渡词）
                transition_words = ['因此', '所以', '然而', '但是', '此外', '另外', '首先', '其次', '最后']
                transition_count = sum(1 for word in transition_words if word in document_content)
                analysis["logical_flow"] = min(1.0, transition_count / 10.0)
                
                return json.dumps(analysis, ensure_ascii=False)
                
            except Exception as e:
                return json.dumps({"error": str(e)}, ensure_ascii=False)
        
        @tool
        def query_gjb438c_standard(standard_clause: str) -> str:
            """查询GJB438C标准条款"""
            try:
                # 模拟标准查询结果
                standard_responses = {
                    "文档结构": "GJB438C要求文档应包含封面、修订历史、目录、范围、规范性引用文件等章节",
                    "编制要求": "GJB438C要求文档编制应遵循统一的格式和术语规范",
                    "质量要求": "GJB438C要求文档应内容完整、逻辑清晰、表述准确",
                    "审批流程": "GJB438C要求文档必须经过编制、审核、批准的完整流程"
                }
                
                response = standard_responses.get(standard_clause, "未找到相关标准条款")
                
                return json.dumps({
                    "clause": standard_clause,
                    "response": response,
                    "source": "GJB438C-2022"
                }, ensure_ascii=False)
                
            except Exception as e:
                return json.dumps({"error": str(e)}, ensure_ascii=False)
        
        @tool
        def generate_fix_suggestion(violation_type: str, violation_context: str) -> str:
            """生成修复建议"""
            try:
                fix_suggestions = {
                    "missing_title": {
                        "strategy": "add_section",
                        "description": "在文档开头添加标题章节",
                        "template": "## {文档标题}\n\n",
                        "priority": "high"
                    },
                    "missing_version": {
                        "strategy": "add_section",
                        "description": "在文档中添加版本信息章节",
                        "template": "\n## 版本信息\n- 版本号：v1.0.0\n- 发布日期：{日期}\n- 修订内容：初始版本\n",
                        "priority": "high"
                    },
                    "missing_approval": {
                        "strategy": "add_section",
                        "description": "在文档末尾添加审批章节",
                        "template": "\n## 审批\n- 编制人：{姓名}\n- 审核人：{姓名}\n- 批准人：{姓名}\n- 日期：{日期}\n",
                        "priority": "critical"
                    },
                    "invalid_format": {
                        "strategy": "format_correction",
                        "description": "修正文档格式问题",
                        "suggestions": ["统一段落格式", "调整字体大小", "规范表格格式", "检查标点符号"],
                        "priority": "medium"
                    }
                }
                
                suggestion = fix_suggestions.get(violation_type, {
                    "strategy": "manual_review",
                    "description": "建议人工审核该问题",
                    "priority": "medium"
                })
                
                return json.dumps(suggestion, ensure_ascii=False)
                
            except Exception as e:
                return json.dumps({"error": str(e)}, ensure_ascii=False)
        
        # 注册所有工具
        tools.update({
            "check_gjb438c_compliance": check_gjb438c_compliance,
            "detect_violations": detect_violations,
            "analyze_semantic_structure": analyze_semantic_structure,
            "query_gjb438c_standard": query_gjb438c_standard,
            "generate_fix_suggestion": generate_fix_suggestion
        })
        
        return tools
    
    def _get_tools_for_agent(self, agent_type: AgentType) -> List:
        """获取特定代理的工具"""
        all_tools = self._create_tools()
        
        if agent_type == AgentType.COMPLIANCE_ANALYZER:
            return [
                all_tools["check_gjb438c_compliance"],
                all_tools["analyze_semantic_structure"],
                all_tools["query_gjb438c_standard"]
            ]
        elif agent_type == AgentType.VIOLATION_DETECTOR:
            return [
                all_tools["detect_violations"],
                all_tools["check_gjb438c_compliance"]
            ]
        elif agent_type == AgentType.FIX_SUGGESTER:
            return [
                all_tools["generate_fix_suggestion"],
                all_tools["query_gjb438c_standard"],
                all_tools["detect_violations"]
            ]
        elif agent_type == AgentType.SEMANTIC_ANALYZER:
            return [
                all_tools["analyze_semantic_structure"],
                all_tools["check_gjb438c_compliance"]
            ]
        elif agent_type == AgentType.STANDARD_EXPERT:
            return [
                all_tools["query_gjb438c_standard"],
                all_tools["check_gjb438c_compliance"]
            ]
        else:
            return []
    
    async def analyze_compliance_with_ai(self, template: GJB438CTemplate, **kwargs) -> ComplianceAnalysisResult:
        """
        使用AI代理进行合规性分析
        
        Args:
            template: GJB438C模板
            **kwargs: 其他参数
            
        Returns:
            ComplianceAnalysisResult: 合规分析结果
        """
        # 创建代理上下文
        context = AgentContext(
            template=template,
            violations=kwargs.get("violations", []),
            knowledge_graph_results=kwargs.get("knowledge_graph_results", {}),
            user_preferences=kwargs.get("user_preferences", {}),
            organizational_rules=kwargs.get("organizational_rules", [])
        )
        start_time = datetime.utcnow()
        analysis_id = str(uuid.uuid4())
        
        # 开始性能监控
        monitor_id = start_monitoring("ai_compliance_analysis", analysis_id)
        
        try:
            log_event("info", "ai_compliance_analysis_start", f"开始AI合规分析，分析ID: {analysis_id}", {
                "template_id": self._get_template_id(context),
                "agent_types": [agent_type.value for agent_type in self.agents.keys()]
            })
            
            # 准备共享上下文
            shared_context = self._prepare_shared_context(context)
            
            # 并行执行多个代理
            tasks = []
            
            # 合规分析
            tasks.append(self._run_agent(AgentType.COMPLIANCE_ANALYZER, shared_context))
            
            # 违规检测
            tasks.append(self._run_agent(AgentType.VIOLATION_DETECTOR, shared_context))
            
            # 语义分析
            tasks.append(self._run_agent(AgentType.SEMANTIC_ANALYZER, shared_context))
            
            # 标准专家咨询
            tasks.append(self._run_agent(AgentType.STANDARD_EXPERT, shared_context))
            
            # 等待所有任务完成
            agent_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 处理结果
            processed_results = self._process_agent_results(agent_results, shared_context)
            
            # 集成知识图谱分析
            if context.knowledge_graph_results:
                kg_analysis = await self._integrate_knowledge_graph_analysis(context)
                processed_results["knowledge_graph_analysis"] = kg_analysis
            
            # 生成综合分析结果
            analysis_result = await self._generate_comprehensive_analysis(processed_results, context)
            
            # 生成修复建议
            fix_suggestions = await self._generate_ai_fix_suggestions(analysis_result, context)
            # 创建新的ComplianceAnalysisResult对象，包含修复建议
            analysis_result = ComplianceAnalysisResult(
                template_id=analysis_result.template_id,
                template_name=analysis_result.template_name,
                violations=analysis_result.violations,
                compliance_score=analysis_result.compliance_score,
                total_checks=analysis_result.total_checks,
                passed_checks=analysis_result.passed_checks,
                failed_checks=analysis_result.failed_checks,
                analysis_time=analysis_result.analysis_time,
                fix_suggestions=fix_suggestions
            )
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            log_event("info", "ai_compliance_analysis_success", f"AI合规分析完成，分析ID: {analysis_id}", {
                "violations_count": len(analysis_result.violations),
                "compliance_score": analysis_result.compliance_score.overall_score,
                "processing_time": processing_time
            })
            
            end_monitoring(monitor_id, True)
            return analysis_result
            
        except Exception as e:
            error_msg = f"AI合规分析失败: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            end_monitoring(monitor_id, False)
            
            # 返回错误结果
            template_id = self._get_template_id(context)
            template_name = self._get_template_name(context)
            
            return ComplianceAnalysisResult(
                template_id=template_id,
                template_name=template_name,
                violations=[],
                compliance_score=ComplianceScore(
                    overall_score=0.0,
                    total_violations=0,
                    critical_violations=0,
                    major_violations=0,
                    minor_violations=0,
                    compliance_level=ComplianceLevel.CRITICAL
                ),
                total_checks=0,
                passed_checks=0,
                failed_checks=0,
                analysis_time=processing_time
            )
    
    def _prepare_shared_context(self, context: AgentContext) -> Dict[str, Any]:
        """准备共享上下文"""
        # 安全访问模板内容
        template_content = ""
        if hasattr(context, 'template') and context.template:
            if hasattr(context.template, 'raw_content') and context.template.raw_content:
                template_content = context.template.raw_content
            elif hasattr(context.template, 'content') and context.template.content:
                template_content = context.template.content
            else:
                template_content = str(context.template) if context.template else ""
        
        # 安全访问模板元数据
        template_id = "unknown"
        template_name = "unknown"
        template_type = "unknown"
        
        if hasattr(context, 'template') and context.template and hasattr(context.template, 'metadata'):
            metadata = context.template.metadata
            if hasattr(metadata, 'template_id'):
                template_id = metadata.template_id
            if hasattr(metadata, 'template_name'):
                template_name = metadata.template_name
            if hasattr(metadata, 'template_type'):
                template_type = metadata.template_type
        
        shared_context = {
            "template_content": template_content[:3000],  # 限制长度
            "template_id": template_id,
            "template_name": template_name,
            "template_type": template_type,
            "field_count": len(context.template.fields) if hasattr(context, 'template') and context.template and hasattr(context.template, 'fields') else 0,
            "element_count": len(context.template.elements) if hasattr(context, 'template') and context.template and hasattr(context.template, 'elements') else 0,
            "table_count": len(context.template.tables) if hasattr(context, 'template') and context.template and hasattr(context.template, 'tables') else 0,
            "existing_violations": len(context.violations) if context.violations else 0,
            "user_preferences": context.user_preferences if context.user_preferences else {},
            "organizational_rules": context.organizational_rules if context.organizational_rules else []
        }
        
        # 添加字段信息
        if hasattr(context, 'template') and context.template and hasattr(context.template, 'fields'):
            shared_context["field_names"] = [field.field_name for field in context.template.fields[:10]]
            shared_context["field_types"] = [field.field_type if isinstance(field.field_type, str) else field.field_type.value for field in context.template.fields[:10]]
        
        # 添加文档结构信息
        if hasattr(context, 'template') and context.template and hasattr(context.template, 'elements'):
            headings = []
            for el in context.template.elements:
                element_type_value = el.element_type.value if hasattr(el.element_type, 'value') else str(el.element_type)
                if element_type_value.lower() == "heading":
                    headings.append(el)
            shared_context["document_structure"] = {
                "heading_count": len(headings),
                "max_heading_level": max([h.level for h in headings if h.level] + [1])
            }
        
        return shared_context
    
    async def _run_agent(self, agent_type: AgentType, context: Dict[str, Any]) -> Dict[str, Any]:
        """运行单个代理"""
        try:
            agent_info = self.agents.get(agent_type)
            if not agent_info:
                raise ValueError(f"代理 {agent_type} 未初始化")
            
            agent = agent_info["agent"]
            
            # 构建输入
            input_text = f"""
请分析以下GJB438C模板内容：

模板信息：
- 模板ID：{context.get('template_id', '')}
- 模板名称：{context.get('template_name', '')}
- 模板类型：{context.get('template_type', '')}
- 字段数量：{context.get('field_count', 0)}
- 元素数量：{context.get('element_count', 0)}
- 表格数量：{context.get('table_count', 0)}

模板内容（前3000字符）：
{context.get('template_content', '')}

现有违规数量：{context.get('existing_violations', 0)}

请基于你的专业领域进行详细分析，并提供结构化的分析结果。
"""
            
            # 执行代理
            result = await agent.ainvoke({
                "messages": [{"role": "user", "content": input_text}]
            })
            
            return {
                "agent_type": agent_type.value,
                "result": result.get("content", ""),
                "success": True
            }
            
        except Exception as e:
            self.logger.error(f"代理 {agent_type} 执行失败: {e}")
            return {
                "agent_type": agent_type.value,
                "error": str(e),
                "success": False
            }
    
    def _process_agent_results(self, agent_results: List[Dict[str, Any]], context: Dict[str, Any]) -> Dict[str, Any]:
        """处理代理结果"""
        processed_results = {
            "successful_agents": [],
            "failed_agents": [],
            "analysis_summary": {},
            "compliance_analysis": {},
            "violation_analysis": {},
            "semantic_analysis": {},
            "standard_guidance": {},
            "confidence_scores": {}
        }
        
        agent_types = [AgentType.COMPLIANCE_ANALYZER, AgentType.VIOLATION_DETECTOR, 
                      AgentType.SEMANTIC_ANALYZER, AgentType.STANDARD_EXPERT]
        
        for i, agent_type in enumerate(agent_types):
            if i < len(agent_results):
                result = agent_results[i]
                
                if result.get("success"):
                    processed_results["successful_agents"].append(agent_type.value)
                    
                    # 解析代理结果
                    try:
                        result_text = result.get("result", "")
                        
                        if agent_type == AgentType.COMPLIANCE_ANALYZER:
                            # 解析合规分析结果
                            processed_results["compliance_analysis"] = {
                                "text_result": result_text,
                                "parsed": False
                            }
                        elif agent_type == AgentType.VIOLATION_DETECTOR:
                            # 解析违规检测结果
                            parsed_result = self._parse_agent_result(result_text)
                            processed_results["violation_analysis"] = parsed_result
                        elif agent_type == AgentType.SEMANTIC_ANALYZER:
                            # 解析语义分析结果
                            parsed_result = self._parse_agent_result(result_text)
                            processed_results["semantic_analysis"] = parsed_result
                        elif agent_type == AgentType.STANDARD_EXPERT:
                            # 解析标准指导结果
                            processed_results["standard_guidance"] = {
                                "text_result": result_text,
                                "parsed": False
                            }
                        
                        # 提取置信度
                        if isinstance(result_text, str) and len(result_text) > 0:
                            processed_results["confidence_scores"][agent_type.value] = 0.7
                        
                    except Exception as e:
                        self.logger.error(f"解析代理 {agent_type} 结果失败: {e}")
                        processed_results["analysis_summary"][agent_type.value] = {"error": str(e)}
                else:
                    processed_results["failed_agents"].append(agent_type.value)
                    processed_results["analysis_summary"][agent_type.value] = {"error": result.get("error", "未知错误")}
        
        return processed_results
    
    def _parse_agent_result(self, result_text: str) -> Dict[str, Any]:
        """解析代理结果"""
        try:
            # 尝试解析JSON
            if result_text.strip().startswith('{'):
                return json.loads(result_text)
            else:
                # 如果不是JSON，尝试从文本中提取结构化信息
                return self._extract_structured_data_from_text(result_text)
        except json.JSONDecodeError:
            # 如果JSON解析失败，尝试从文本中提取结构化信息
            return self._extract_structured_data_from_text(result_text)
    
    def _extract_structured_data_from_text(self, text: str) -> Dict[str, Any]:
        """从文本中提取结构化数据"""
        try:
            # 如果文本包含"修复建议"相关内容，尝试提取关键信息
            if "修复建议" in text or "建议" in text:
                # 基于文本内容创建一个基本的结构化响应
                return {
                    "title": "基于AI分析的修复建议",
                    "description": text[:200] + "..." if len(text) > 200 else text,
                    "steps": [
                        "1. 分析AI提供的修复建议",
                        "2. 根据GJB438C标准实施修复",
                        "3. 验证修复效果"
                    ],
                    "strategy": "suggest_fix",
                    "auto_fixable": True,
                    "content": text,
                    "parameters": {
                        "ai_generated": True,
                        "source": "ai_agent"
                    },
                    "priority": 5,
                    "confidence": 0.7
                }
            else:
                # 如果不包含修复建议内容，返回文本结果
                return {"text_result": text, "parsed": False}
        except Exception as e:
            self.logger.error(f"文本结构化提取失败: {e}")
            return {"text_result": text, "parsed": False}
    
    async def _integrate_knowledge_graph_analysis(self, context: AgentContext) -> Dict[str, Any]:
        """集成知识图谱分析"""
        try:
            kg_results = context.knowledge_graph_results
            
            if not kg_results:
                return {"error": "知识图谱分析结果为空"}
            
            integration = {
                "knowledge_graph_insights": {},
                "dependency_analysis": {},
                "semantic_relationships": {},
                "recommendation_enhancement": {}
            }
            
            # 处理知识图谱洞察
            if "compliance_analysis" in kg_results:
                integration["knowledge_graph_insights"] = kg_results["compliance_analysis"]
            
            # 处理依赖分析
            if "dependencies" in kg_results:
                integration["dependency_analysis"] = kg_results["dependencies"]
            
            # 处理语义关系
            if "semantic_relationships" in kg_results:
                integration["semantic_relationships"] = kg_results["semantic_relationships"]
            
            # 处理建议增强
            if "recommendations" in kg_results:
                integration["recommendation_enhancement"] = kg_results["recommendations"]
            
            return integration
            
        except Exception as e:
            self.logger.error(f"知识图谱分析集成失败: {e}")
            return {"error": str(e)}
    
    async def _generate_comprehensive_analysis(self, processed_results: Dict[str, Any], context: AgentContext) -> ComplianceAnalysisResult:
        """生成综合分析结果"""
        try:
            # 提取违规信息
            violations = []
            
            # 从违规检测代理结果中提取违规
            violation_analysis = processed_results.get("violation_analysis", {})
            if isinstance(violation_analysis, dict) and "violations" in violation_analysis:
                for violation_data in violation_analysis["violations"]:
                    violation = ComplianceViolation(
                        category=self._map_violation_category(violation_data.get("type", "unknown")),
                        level=self._map_violation_severity(violation_data.get("severity", "minor")),
                        violation_type=ViolationType.INVALID_DOCUMENT_STRUCTURE,
                        title=violation_data.get("description", "未知违规"),
                        description=violation_data.get("description", ""),
                        auto_fixable=violation_data.get("type") in ["invalid_format"]
                    )
                    violations.append(violation)
            
            # 从语义分析中提取问题
            semantic_analysis = processed_results.get("semantic_analysis", {})
            if isinstance(semantic_analysis, dict):
                coherence_score = semantic_analysis.get("coherence_score", 0)
                clarity_score = semantic_analysis.get("clarity_score", 0)
                
                if coherence_score < 0.6:
                    violations.append(ComplianceViolation(
                        category=ComplianceCategory.DOCUMENT_STRUCTURE,
                        level=ComplianceLevel.MAJOR,
                        violation_type=ViolationType.INVALID_DOCUMENT_STRUCTURE,
                        title="文档连贯性不足",
                        description="文档逻辑结构不够清晰，影响可读性",
                        auto_fixable=False
                    ))
                
                if clarity_score < 0.6:
                    violations.append(ComplianceViolation(
                        category=ComplianceCategory.CONTENT_FORMAT,
                        level=ComplianceLevel.MINOR,
                        violation_type=ViolationType.FORMAT_VIOLATION,
                        title="文档清晰度不足",
                        description="文档表达不够清晰，可能影响理解",
                        auto_fixable=True
                    ))
            
            # 计算合规评分
            compliance_score = self._calculate_ai_compliance_score(processed_results, violations)
            
            # 安全访问模板元数据
            template_id = self._get_template_id(context)
            
            # 创建分析结果
            analysis_result = ComplianceAnalysisResult(
                template_id=template_id,
                violations=violations,
                compliance_score=compliance_score,
                total_checks=len(processed_results.get("successful_agents", [])),
                passed_checks=max(0, len(processed_results.get("successful_agents", [])) - len(violations)),
                failed_checks=len(violations),
                analysis_time=0  # 将在调用处设置
            )
            
            return analysis_result
            
        except Exception as e:
            self.logger.error(f"综合分析结果生成失败: {e}")
            # 安全访问模板元数据
            template_id = self._get_template_id(context)
            
            # 返回基本结果，确保compliance_score不为None
            return ComplianceAnalysisResult(
                template_id=template_id,
                violations=[],
                compliance_score=ComplianceScore(
                    overall_score=0.0,
                    total_violations=0,
                    critical_violations=0,
                    major_violations=0,
                    minor_violations=0,
                    compliance_level=ComplianceLevel.CRITICAL
                ),
                total_checks=0,
                passed_checks=0,
                failed_checks=0,
                analysis_time=0
            )
    
    def _map_violation_category(self, violation_type: str) -> ComplianceCategory:
        """映射违规类型到类别"""
        mapping = {
            "missing_title": ComplianceCategory.DOCUMENT_STRUCTURE,
            "missing_version": ComplianceCategory.DOCUMENT_STRUCTURE,
            "missing_approval": ComplianceCategory.APPROVAL_WORKFLOW,
            "missing_document_id": ComplianceCategory.DOCUMENT_STRUCTURE,
            "invalid_format": ComplianceCategory.CONTENT_FORMAT,
            "coherence_issue": ComplianceCategory.DOCUMENT_STRUCTURE,
            "clarity_issue": ComplianceCategory.CONTENT_FORMAT
        }
        return mapping.get(violation_type, ComplianceCategory.DOCUMENT_STRUCTURE)
    
    def _map_violation_severity(self, severity: str) -> ComplianceLevel:
        """映射违规严重程度"""
        mapping = {
            "critical": ComplianceLevel.CRITICAL,
            "major": ComplianceLevel.MAJOR,
            "minor": ComplianceLevel.MINOR,
            "info": ComplianceLevel.INFO
        }
        return mapping.get(severity, ComplianceLevel.MINOR)
    
    def _calculate_ai_compliance_score(self, processed_results: Dict[str, Any], violations: List[ComplianceViolation]) -> ComplianceScore:
        """计算AI分析的合规评分"""
        try:
            # 基础分数
            base_score = 100.0
            
            # 根据违规扣分
            for violation in violations:
                if violation.level == ComplianceLevel.CRITICAL:
                    base_score -= 15
                elif violation.level == ComplianceLevel.MAJOR:
                    base_score -= 10
                elif violation.level == ComplianceLevel.MINOR:
                    base_score -= 5
                elif violation.level == ComplianceLevel.INFO:
                    base_score -= 2
            
            # 根据代理结果调整分数
            successful_agents = processed_results.get("successful_agents", [])
            confidence_scores = processed_results.get("confidence_scores", {})
            
            if confidence_scores:
                avg_confidence = sum(confidence_scores.values()) / len(confidence_scores)
                base_score = base_score * (0.7 + 0.3 * avg_confidence)
            
            # 确保分数在有效范围内
            base_score = max(0, min(100, base_score))
            
            # 确定合规级别
            if base_score >= 95:
                compliance_level = ComplianceLevel.COMPLIANT
            elif base_score >= 80:
                compliance_level = ComplianceLevel.MINOR
            elif base_score >= 60:
                compliance_level = ComplianceLevel.MAJOR
            else:
                compliance_level = ComplianceLevel.CRITICAL
            
            # 统计违规数量
            critical_count = sum(1 for v in violations if v.level == ComplianceLevel.CRITICAL)
            major_count = sum(1 for v in violations if v.level == ComplianceLevel.MAJOR)
            minor_count = sum(1 for v in violations if v.level == ComplianceLevel.MINOR)
            
            return ComplianceScore(
                overall_score=base_score,
                total_violations=len(violations),
                critical_violations=critical_count,
                major_violations=major_count,
                minor_violations=minor_count,
                compliance_level=compliance_level
            )
            
        except Exception as e:
            self.logger.error(f"合规评分计算失败: {e}")
            return ComplianceScore(
                overall_score=0.0,
                total_violations=0,
                critical_violations=0,
                major_violations=0,
                minor_violations=0,
                compliance_level=ComplianceLevel.CRITICAL
            )
    
    async def _generate_ai_fix_suggestions(self, analysis_result: ComplianceAnalysisResult, context: AgentContext) -> List[FixSuggestion]:
        """生成AI修复建议"""
        try:
            suggestions = []
            
            # 如果没有违规，创建一个默认建议
            if not analysis_result.violations:
                from .models import FixSuggestion, FixStrategy
                default_suggestion = FixSuggestion(
                    violation_id="default",
                    title="文档整体优化建议",
                    description="基于GJB438C标准的整体优化建议",
                    detailed_steps=[
                        "1. 检查文档结构完整性",
                        "2. 验证所有必填字段",
                        "3. 确认格式符合标准",
                        "4. 进行最终审核"
                    ],
                    strategy=FixStrategy.SUGGEST_FIX,
                    auto_fixable=False,
                    fix_content="请根据GJB438C标准进行全面检查和优化",
                    fix_parameters={},
                    priority=5,
                    confidence_score=0.7
                )
                suggestions.append(default_suggestion)
                return suggestions
            
            # 为每个违规生成修复建议
            for violation in analysis_result.violations:
                # 使用修复建议代理
                suggestion = await self._generate_fix_suggestion_for_violation(violation, context)
                if suggestion:
                    suggestions.append(suggestion)
                else:
                    # 如果AI代理失败，创建一个基本建议
                    from .models import FixSuggestion, FixStrategy
                    basic_suggestion = FixSuggestion(
                        violation_id=violation.violation_id,
                        title=f"修复{violation.title}",
                        description=violation.description or f"修复违规: {violation.title}",
                        detailed_steps=[
                            "1. 分析违规的具体原因",
                            "2. 参考GJB438C相关标准要求",
                            "3. 制定修复方案",
                            "4. 实施修复并验证"
                        ],
                        strategy=FixStrategy.SUGGEST_FIX,
                        auto_fixable=violation.auto_fixable,
                        fix_content=f"请根据GJB438C标准修复此问题: {violation.title}",
                        fix_parameters={
                            "violation_id": violation.violation_id,
                            "field_id": violation.field_id,
                            "element_id": violation.element_id
                        },
                        priority=5,
                        confidence_score=0.7
                    )
                    suggestions.append(basic_suggestion)
            
            return suggestions
            
        except Exception as e:
            self.logger.error(f"AI修复建议生成失败: {e}")
            # 返回一个默认建议，确保不会返回空列表
            from .models import FixSuggestion, FixStrategy
            return [FixSuggestion(
                violation_id="error_default",
                title="默认修复建议",
                description="请根据GJB438C标准修复此问题",
                detailed_steps=["1. 分析问题", "2. 修复问题", "3. 验证修复"],
                strategy=FixStrategy.SUGGEST_FIX,
                auto_fixable=False,
                fix_content="请修复此问题",
                fix_parameters={},
                priority=5,
                confidence_score=0.5
            )]
    
    async def _generate_fix_suggestion_for_violation(self, violation: ComplianceViolation, context: AgentContext) -> Optional[FixSuggestion]:
        """为特定违规生成修复建议"""
        try:
            agent_info = self.agents.get(AgentType.FIX_SUGGESTER)
            if not agent_info:
                self.logger.warning("修复建议代理未初始化，使用基本建议生成")
                return self._generate_basic_suggestion(violation)
            
            agent = agent_info["agent"]
            
            # 构建输入
            input_text = f"""
违规信息：
- 违规ID：{violation.violation_id}
- 违规标题：{violation.title}
- 违规描述：{violation.description}
- 违规级别：{violation.level}
- 违规类型：{violation.violation_type}
- 自动修复：{violation.auto_fixable}

模板上下文：
- 模板ID：{self._get_template_id(context)}
- 模板名称：{self._get_template_name(context)}
- 模板类型：{self._get_template_type(context)}

请为这个违规提供具体的修复建议。
"""
            
            # 执行代理
            result = await agent.ainvoke({
                "messages": [{"role": "user", "content": input_text}]
            })
            
            # 使用LangChain 1.0的content_blocks解析结果
            self.logger.info(f"AI代理返回结果类型: {type(result)}")
            self.logger.info(f"AI代理返回结果键: {list(result.keys()) if isinstance(result, dict) else 'Not a dict'}")
            
            # 尝试多种方式解析结果
            suggestion_data = None
            
            # 方法1: 检查structured_response
            if "structured_response" in result and result["structured_response"]:
                suggestion_data = result["structured_response"]
                self.logger.info(f"从structured_response获取数据: {type(suggestion_data)}")
                if hasattr(suggestion_data, 'model_dump'):
                    suggestion_data = suggestion_data.model_dump()
            
            # 方法2: 检查content_blocks
            if not suggestion_data and hasattr(result, 'content_blocks'):
                self.logger.info(f"检查content_blocks，数量: {len(result.content_blocks)}")
                for block in result.content_blocks:
                    self.logger.info(f"Block type: {block.get('type', 'unknown')}")
                    if block.get("type") == "text":
                        text_content = block.get("text", "")
                        suggestion_data = self._parse_agent_result(text_content)
                        if suggestion_data:
                            break
            
            # 方法3: 检查content字段
            if not suggestion_data:
                content = result.get("content", "")
                if content:
                    self.logger.info(f"从content字段解析，内容长度: {len(content)}")
                    suggestion_data = self._parse_agent_result(content)
            
            # 方法4: 检查messages字段
            if not suggestion_data and "messages" in result:
                messages = result["messages"]
                if messages:
                    last_message = messages[-1]
                    if isinstance(last_message, AIMessage):
                        content = last_message.content
                        self.logger.info(f"从AIMessage解析，内容长度: {len(content) if content else 0}")
                        suggestion_data = self._parse_agent_result(content)
            
            # 方法5: 尝试直接解析整个result对象
            if not suggestion_data:
                try:
                    # 如果result本身是一个包含所需数据的对象
                    if hasattr(result, 'dict') and callable(result.dict):
                        result_dict = result.dict()
                        self.logger.info(f"从result.dict()解析，键: {list(result_dict.keys())}")
                        if any(key in result_dict for key in ['title', 'description', 'steps']):
                            suggestion_data = result_dict
                except Exception as e:
                    self.logger.warning(f"result.dict()解析失败: {e}")
            
            # 方法6: 如果所有方法都失败，创建一个基于响应文本的基本建议
            if not suggestion_data:
                # 提取任何可用的文本内容
                text_content = ""
                if "content" in result:
                    text_content = str(result["content"])
                elif hasattr(result, 'content_blocks'):
                    for block in result.content_blocks:
                        if block.get("type") == "text":
                            text_content = block.get("text", "")
                            break
                
                if text_content and len(text_content.strip()) > 0:
                    self.logger.info(f"基于文本内容创建基本建议: {text_content[:100]}...")
                    # 基于文本内容创建一个基本建议
                    return FixSuggestion(
                        violation_id=violation.violation_id,
                        title=f"修复{violation.title}",
                        description=f"基于AI分析结果: {violation.description or ''}",
                        detailed_steps=[
                            "1. 分析AI提供的修复建议",
                            "2. 根据GJB438C标准实施修复",
                            "3. 验证修复效果"
                        ],
                        strategy=FixStrategy.SUGGEST_FIX,
                        auto_fixable=violation.auto_fixable,
                        fix_content=text_content,
                        fix_parameters={
                            "violation_id": violation.violation_id,
                            "field_id": violation.field_id,
                            "element_id": violation.element_id,
                            "ai_response": True
                        },
                        priority=5,
                        confidence_score=0.6
                    )
            
            if suggestion_data and isinstance(suggestion_data, dict):
                self.logger.info(f"成功解析AI建议数据: {list(suggestion_data.keys())}")
                return FixSuggestion(
                    violation_id=violation.violation_id,
                    title=suggestion_data.get("title", f"修复{violation.title}"),
                    description=suggestion_data.get("description", violation.description or ""),
                    detailed_steps=suggestion_data.get("steps", [
                        "1. 分析违规的具体原因",
                        "2. 参考GJB438C相关标准要求",
                        "3. 制定修复方案",
                        "4. 实施修复并验证"
                    ]),
                    strategy=self._map_fix_strategy(suggestion_data.get("strategy", "suggest_fix")),
                    auto_fixable=suggestion_data.get("auto_fixable", violation.auto_fixable),
                    fix_content=suggestion_data.get("content", f"请根据GJB438C标准修复此问题: {violation.title}"),
                    fix_parameters=suggestion_data.get("parameters", {
                        "violation_id": violation.violation_id,
                        "field_id": violation.field_id,
                        "element_id": violation.element_id
                    }),
                    priority=suggestion_data.get("priority", 5),
                    confidence_score=suggestion_data.get("confidence", 0.7)
                )
            else:
                self.logger.warning(f"AI代理返回无效数据，使用基本建议: {suggestion_data}")
                return self._generate_basic_suggestion(violation)
            
        except Exception as e:
            self.logger.error(f"违规修复建议生成失败: {e}")
            return self._generate_basic_suggestion(violation)
    
    def _generate_basic_suggestion(self, violation: ComplianceViolation) -> FixSuggestion:
        """生成基本修复建议"""
        from .models import FixSuggestion, FixStrategy
        
        # 根据违规类型生成不同的基本建议
        if violation.violation_type == ViolationType.MISSING_REQUIRED_FIELD:
            title = "补充必填字段"
            description = f"请补充必填字段: {violation.field_id or '未知字段'}"
            steps = [
                "1. 定位到缺失的字段位置",
                "2. 根据GJB438C标准要求填写字段",
                "3. 验证字段内容的完整性和准确性"
            ]
            strategy = FixStrategy.SUGGEST_FIX
        elif violation.violation_type == ViolationType.FORMAT_VIOLATION:
            title = "修正格式问题"
            description = f"请修正格式问题: {violation.title}"
            steps = [
                "1. 识别格式不符合标准的部分",
                "2. 参考GJB438C格式要求进行修正",
                "3. 验证修正后的格式符合标准"
            ]
            strategy = FixStrategy.AUTO_FIX
        else:
            title = f"修复{violation.title}"
            description = violation.description or f"修复违规: {violation.title}"
            steps = [
                "1. 分析违规的具体原因",
                "2. 参考GJB438C相关标准要求",
                "3. 制定修复方案",
                "4. 实施修复并验证"
            ]
            strategy = FixStrategy.SUGGEST_FIX
        
        return FixSuggestion(
            violation_id=violation.violation_id,
            title=title,
            description=description,
            detailed_steps=steps,
            strategy=strategy,
            auto_fixable=violation.auto_fixable,
            fix_content=f"请根据GJB438C标准修复此问题: {violation.title}",
            fix_parameters={
                "violation_id": violation.violation_id,
                "field_id": violation.field_id,
                "element_id": violation.element_id
            },
            priority=5,
            confidence_score=0.6
        )
    
    def _map_fix_strategy(self, strategy: str) -> FixStrategy:
        """映射修复策略"""
        mapping = {
            "add_section": FixStrategy.AUTO_FIX,
            "format_correction": FixStrategy.AUTO_FIX,
            "manual_review": FixStrategy.MANUAL_REVIEW,
            "template_update": FixStrategy.TEMPLATE_UPDATE,
            "suggest_fix": FixStrategy.SUGGEST_FIX,
            "auto_fix": FixStrategy.AUTO_FIX
        }
        return mapping.get(strategy, FixStrategy.AUTO_FIX)  # 默认使用AUTO_FIX策略
    
    def _get_template_id(self, context: AgentContext) -> str:
        """安全获取模板ID"""
        if hasattr(context, 'template') and context.template and hasattr(context.template, 'metadata'):
            metadata = context.template.metadata
            if hasattr(metadata, 'template_id'):
                return metadata.template_id
        return "unknown"
    
    def _get_template_name(self, context: AgentContext) -> str:
        """安全获取模板名称"""
        if hasattr(context, 'template') and context.template and hasattr(context.template, 'metadata'):
            metadata = context.template.metadata
            if hasattr(metadata, 'template_name'):
                return metadata.template_name
        return "unknown"
    
    def _get_template_type(self, context: AgentContext) -> str:
        """安全获取模板类型"""
        if hasattr(context, 'template') and context.template and hasattr(context.template, 'metadata'):
            metadata = context.template.metadata
            if hasattr(metadata, 'template_type'):
                return metadata.template_type
        return "unknown"
    
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """实现BaseService的抽象方法"""
        # 转换输入数据为上下文对象
        if "template" in input_data:
            template = GJB438CTemplate(**input_data["template"])
            context = AgentContext(
                template=template,
                violations=input_data.get("violations", []),
                knowledge_graph_results=input_data.get("knowledge_graph_results", {}),
                user_preferences=input_data.get("user_preferences", {}),
                organizational_rules=input_data.get("organizational_rules", [])
            )
            
            # 执行AI合规分析
            result = await self.analyze_compliance_with_ai(context)
            
            # 返回标准响应格式
            return result.model_dump()
        
        return {"error": "无效的输入数据"}
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        base_health = await super().health_check()
        
        # 添加AI代理特定的健康检查
        agent_health = {
            "total_agents": len(self.agents),
            "available_agents": list(self.agents.keys()),
            "total_tools": len(self.tools),
            "middleware_count": len(self.middleware) if self.middleware else 0,
            "langchain_available": LANGCHAIN_AVAILABLE
        }
        
        # 检查代理状态
        agent_status = {}
        for agent_type, agent_info in self.agents.items():
            agent_status[agent_type.value] = {
                "model": agent_info["config"]["model_name"],
                "temperature": agent_info["config"]["temperature"],
                "initialized": True
            }
        
        agent_health["agent_status"] = agent_status
        
        base_health.update(agent_health)
        return base_health