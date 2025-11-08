#!/usr/bin/env python3
"""
Lumoscribe AI - 增强的 LangChain 1.0 集成模块
基于 LangChain 1.0 标准实现的高级工作流和模型路由功能
"""

import os
import json
import logging
import asyncio
from datetime import datetime
from typing import Any, Dict, Optional, Callable, List, Union
from enum import Enum
from dataclasses import dataclass, field

# LangChain 1.0 核心组件
try:
    from langchain_core.runnables import (
        Runnable, RunnableConfig, RunnableLambda, RunnableParallel, 
        RunnablePassthrough, RunnableBranch, RunnableWithFallbacks
    )
    from langchain_core.runnables import ConfigurableField
    from langchain_core.prompts import ChatPromptTemplate
    from langchain_core.output_parsers import JsonOutputParser
    from langchain_core.callbacks import BaseCallbackHandler
    from langchain_core.exceptions import LangChainError
    from langchain_core.tools import tool
    from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
    LANGCHAIN_CORE_AVAILABLE = True
except ImportError:
    # 如果LangChain core不可用，提供占位符实现
    Runnable = object
    RunnableConfig = dict
    RunnableLambda = object
    RunnableParallel = object
    RunnablePassthrough = object
    RunnableBranch = object
    RunnableWithFallbacks = object
    ConfigurableField = object
    ChatPromptTemplate = object
    JsonOutputParser = object
    BaseCallbackHandler = object
    LangChainError = Exception
    LANGCHAIN_CORE_AVAILABLE = False

# 尝试导入OpenAI组件
try:
    from langchain_openai import ChatOpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    ChatOpenAI = object
    OPENAI_AVAILABLE = False

# 尝试导入Ollama组件
try:
    from langchain_ollama import ChatOllama
    OLLAMA_AVAILABLE = True
except ImportError:
    ChatOllama = object
    OLLAMA_AVAILABLE = False

# 尝试导入Anthropic组件
try:
    from langchain_anthropic import ChatAnthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ChatAnthropic = object
    ANTHROPIC_AVAILABLE = False

from ..config import settings
from ..exceptions.base import LumoscribeException as LumoscribeLangChainError

class TaskType(Enum):
    """任务类型枚举"""
    CREATIVE = "creative"
    ANALYTICAL = "analytical"
    TRANSLATION = "translation"
    SUMMARIZATION = "summarization"
    CODE_GENERATION = "code_generation"
    QUALITY_CHECK = "quality_check"

@dataclass
class ModelMetrics:
    """模型性能指标"""
    provider: str
    model: str
    avg_response_time: float = 0.0
    success_rate: float = 1.0
    cost_per_token: float = 0.0
    total_requests: int = 0
    successful_requests: int = 0
    last_used: Optional[datetime] = None
    capabilities: List[str] = field(default_factory=list)

@dataclass
class WorkflowStep:
    """工作流步骤定义"""
    name: str
    runnable: Runnable
    required_fields: List[str] = field(default_factory=list)
    conditions: Optional[Callable[[Dict[str, Any]], bool]] = None
    retry_count: int = 3
    timeout: int = 30
    dependencies: List[str] = field(default_factory=list)
    parallel: bool = False

class EnhancedLocalTracingCallback(BaseCallbackHandler):
    """增强的本地追踪回调处理器"""
    
    def __init__(self, trace_dir: str = None):
        self.trace_dir = trace_dir or settings.LOCAL_TRACE_DIR
        self.logger = logging.getLogger(__name__)
        self._ensure_trace_dir()
        self.current_workflow_id = None
        self.step_start_times = {}
    
    def _ensure_trace_dir(self):
        """确保追踪目录存在"""
        if not os.path.exists(self.trace_dir):
            os.makedirs(self.trace_dir, exist_ok=True)
    
    def set_workflow_id(self, workflow_id: str):
        """设置当前工作流ID"""
        self.current_workflow_id = workflow_id
    
    def on_chain_start(self, serialized, inputs, **kwargs):
        """链开始执行"""
        step_name = serialized.get('name', 'unknown')
        self.step_start_times[step_name] = datetime.now()
        
        self.logger.info(f"[{self.current_workflow_id}] Chain started: {step_name}")
        self._log_event({
            "workflow_id": self.current_workflow_id,
            "event": "chain_start",
            "chain_name": step_name,
            "inputs": str(inputs)[:200] + "..." if len(str(inputs)) > 200 else str(inputs),
            "timestamp": datetime.now().isoformat()
        })
    
    def on_chain_end(self, outputs, **kwargs):
        """链结束执行"""
        step_name = kwargs.get('name', 'unknown')
        duration = None
        
        if step_name in self.step_start_times:
            start_time = self.step_start_times[step_name]
            duration = (datetime.now() - start_time).total_seconds()
            del self.step_start_times[step_name]
        
        self.logger.info(f"[{self.current_workflow_id}] Chain ended: {step_name}, duration: {duration}s")
        self._log_event({
            "workflow_id": self.current_workflow_id,
            "event": "chain_end",
            "chain_name": step_name,
            "duration": duration,
            "timestamp": datetime.now().isoformat()
        })
    
    def on_chain_error(self, error, **kwargs):
        """链执行错误"""
        step_name = kwargs.get('name', 'unknown')
        self.logger.error(f"[{self.current_workflow_id}] Chain error: {step_name} - {error}")
        self._log_event({
            "workflow_id": self.current_workflow_id,
            "event": "chain_error",
            "chain_name": step_name,
            "error": str(error),
            "timestamp": datetime.now().isoformat()
        })
    
    def _log_event(self, data: dict):
        """将事件写入本地文件"""
        try:
            log_file = os.path.join(
                self.trace_dir,
                f"trace_{datetime.now().strftime('%Y%m%d')}.jsonl"
            )
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(data, ensure_ascii=False) + '\n')
        except Exception as e:
            self.logger.error(f"Failed to write trace log: {e}")

class IntelligentModelRouter:
    """智能模型路由器，基于 LangChain 1.0 标准"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.model_cache = {}
        self.model_metrics = {}
        self._current_provider = settings.LLM_PROVIDER
        
        # 任务类型到模型的映射
        self.task_type_mapping = {
            TaskType.CREATIVE: ["openai", "anthropic"],
            TaskType.ANALYTICAL: ["openai", "ollama"],
            TaskType.TRANSLATION: ["openai", "anthropic"],
            TaskType.SUMMARIZATION: ["ollama", "openai"],
            TaskType.CODE_GENERATION: ["openai", "anthropic"],
            TaskType.QUALITY_CHECK: ["ollama", "openai"]
        }
        
        # 初始化模型指标
        self._initialize_model_metrics()
    
    def _initialize_model_metrics(self):
        """初始化模型指标"""
        providers = ["openai", "ollama", "anthropic"]
        for provider in providers:
            self.model_metrics[provider] = ModelMetrics(
                provider=provider,
                model=getattr(settings, f"{provider.upper()}_MODEL", "unknown"),
                capabilities=self._get_model_capabilities(provider)
            )
    
    def _get_model_capabilities(self, provider: str) -> List[str]:
        """获取模型能力"""
        capabilities = {
            "openai": ["creative", "analytical", "translation", "summarization", "code_generation"],
            "ollama": ["analytical", "summarization", "quality_check"],
            "anthropic": ["creative", "analytical", "translation", "code_generation"]
        }
        return capabilities.get(provider, [])
    
    def create_configurable_model_router(self):
        """创建符合 LangChain 1.0 标准的可配置模型路由器"""
        if not LANGCHAIN_CORE_AVAILABLE:
            self.logger.warning("LangChain core 不可用，返回基本模型")
            return self._create_basic_model()
        
        # 创建不同模型的实例
        models = {}
        
        if OPENAI_AVAILABLE:
            models["openai_gpt35"] = ChatOpenAI(
                model=settings.OPENAI_MODEL,
                temperature=settings.LLM_TEMPERATURE,
                max_tokens=settings.LLM_MAX_TOKENS
            )
            models["openai_gpt4"] = ChatOpenAI(
                model="gpt-4",
                temperature=settings.LLM_TEMPERATURE,
                max_tokens=settings.LLM_MAX_TOKENS
            )
        
        if OLLAMA_AVAILABLE:
            models["ollama"] = ChatOllama(
                model=settings.OLLAMA_MODEL,
                temperature=settings.LLM_TEMPERATURE,
                max_tokens=settings.LLM_MAX_TOKENS,
                base_url=settings.OLLAMA_API_BASE
            )
        
        if ANTHROPIC_AVAILABLE:
            models["anthropic_claude"] = ChatAnthropic(
                model="claude-3-5-sonnet-latest",
                temperature=settings.LLM_TEMPERATURE,
                max_tokens=settings.LLM_MAX_TOKENS
            )
        
        # 使用 LangChain 1.0 的 configurable_alternatives
        if models:
            default_model = list(models.values())[0]
            return default_model.configurable_alternatives(
                ConfigurableField(id="model"),
                default_key=list(models.keys())[0],
                **models
            )
        else:
            return self._create_placeholder_model("No models available")
    
    def create_conditional_workflow(self):
        """创建基于条件的 LangChain 1.0 工作流"""
        if not LANGCHAIN_CORE_AVAILABLE:
            self.logger.warning("LangChain core 不可用，返回基本工作流")
            return self._create_basic_workflow()
        
        # 创建不同任务类型的处理链
        creative_chain = self._create_task_chain(TaskType.CREATIVE)
        analytical_chain = self._create_task_chain(TaskType.ANALYTICAL)
        translation_chain = self._create_task_chain(TaskType.TRANSLATION)
        summarization_chain = self._create_task_chain(TaskType.SUMMARIZATION)
        
        # 使用 LangChain 1.0 的 RunnableBranch
        return RunnableBranch(
            (lambda x: x.get("task_type") == TaskType.CREATIVE.value, creative_chain),
            (lambda x: x.get("task_type") == TaskType.ANALYTICAL.value, analytical_chain),
            (lambda x: x.get("task_type") == TaskType.TRANSLATION.value, translation_chain),
            (lambda x: x.get("task_type") == TaskType.SUMMARIZATION.value, summarization_chain),
            analytical_chain  # 默认分支
        )
    
    def _create_task_chain(self, task_type: TaskType):
        """创建特定任务类型的处理链"""
        # 选择最优模型
        optimal_provider = self.select_optimal_model(task_type)
        model = self._get_model_instance(optimal_provider)
        
        # 根据任务类型创建不同的提示模板
        prompts = {
            TaskType.CREATIVE: "请创意地处理以下内容：{input}",
            TaskType.ANALYTICAL: "请分析性地处理以下内容：{input}",
            TaskType.TRANSLATION: "请翻译以下内容：{input}",
            TaskType.SUMMARIZATION: "请总结以下内容：{input}",
            TaskType.CODE_GENERATION: "请生成代码来处理以下需求：{input}",
            TaskType.QUALITY_CHECK: "请检查以下内容的质量：{input}"
        }
        
        prompt = ChatPromptTemplate.from_template(prompts.get(task_type, "{input}"))
        
        if LANGCHAIN_CORE_AVAILABLE:
            # 使用with_structured_output替代StrOutputParser
            if hasattr(model, 'with_structured_output'):
                # 创建一个任务输出模型
                from pydantic import BaseModel, Field
                
                class TaskOutput(BaseModel):
                    result: str = Field(description="任务执行结果")
                    confidence: float = Field(description="置信度，0-1之间")
                    metadata: Dict[str, Any] = Field(default_factory=dict, description="元数据")
                
                model_with_structure = model.with_structured_output(TaskOutput)
                return prompt | model_with_structure
            else:
                # 如果不支持with_structured_output，使用原始模型
                return prompt | model
        else:
            return self._create_basic_chain(prompt, model)
    
    def select_optimal_model(self, task_type: TaskType, 
                           requirements: Dict[str, Any] = None) -> str:
        """根据任务类型和要求选择最优模型"""
        candidates = self.task_type_mapping.get(task_type, ["ollama"])
        
        # 基于性能指标选择模型
        best_model = None
        best_score = -1
        
        for provider in candidates:
            if provider not in self.model_metrics:
                continue
                
            metrics = self.model_metrics[provider]
            
            # 检查模型是否支持所需能力
            if requirements and "required_capability" in requirements:
                if requirements["required_capability"] not in metrics.capabilities:
                    continue
            
            # 计算综合评分
            score = self._calculate_model_score(metrics, requirements)
            if score > best_score:
                best_score = score
                best_model = provider
        
        return best_model or candidates[0]
    
    def _calculate_model_score(self, metrics: ModelMetrics, 
                             requirements: Dict[str, Any] = None) -> float:
        """计算模型评分"""
        # 基于响应时间、成功率、成本等因素计算评分
        time_score = 1 / (1 + metrics.avg_response_time) if metrics.avg_response_time > 0 else 1.0
        success_score = metrics.success_rate
        cost_score = 1 / (1 + metrics.cost_per_token) if metrics.cost_per_token > 0 else 1.0
        
        # 根据需求调整权重
        if requirements:
            if requirements.get("speed_priority"):
                return 0.5 * time_score + 0.3 * success_score + 0.2 * cost_score
            elif requirements.get("quality_priority"):
                return 0.3 * time_score + 0.5 * success_score + 0.2 * cost_score
            elif requirements.get("cost_priority"):
                return 0.2 * time_score + 0.2 * success_score + 0.6 * cost_score
        
        # 默认平衡权重
        return 0.35 * time_score + 0.45 * success_score + 0.2 * cost_score
    
    def _get_model_instance(self, provider: str):
        """获取模型实例"""
        if provider in self.model_cache:
            return self.model_cache[provider]
        
        model = self._create_model_for_provider(provider)
        self.model_cache[provider] = model
        return model
    
    def _create_model_for_provider(self, provider: str):
        """为特定提供者创建模型"""
        if provider == "openai" and OPENAI_AVAILABLE:
            return ChatOpenAI(
                model=settings.OPENAI_MODEL,
                temperature=settings.LLM_TEMPERATURE,
                max_tokens=settings.LLM_MAX_TOKENS,
                openai_api_key=settings.OPENAI_API_KEY,
                openai_api_base=settings.OPENAI_API_BASE
            )
        elif provider == "ollama" and OLLAMA_AVAILABLE:
            return ChatOllama(
                model=settings.OLLAMA_MODEL,
                temperature=settings.LLM_TEMPERATURE,
                max_tokens=settings.LLM_MAX_TOKENS,
                base_url=settings.OLLAMA_API_BASE
            )
        elif provider == "anthropic" and ANTHROPIC_AVAILABLE:
            return ChatAnthropic(
                model="claude-3-5-sonnet-latest",
                temperature=settings.LLM_TEMPERATURE,
                max_tokens=settings.LLM_MAX_TOKENS
            )
        else:
            return self._create_placeholder_model(f"Model {provider} not available")
    
    def create_model_with_fallbacks(self, primary_provider: str = None):
        """创建带回退机制的模型"""
        if not LANGCHAIN_CORE_AVAILABLE:
            return self._create_basic_model()
        
        primary_provider = primary_provider or self._current_provider
        primary_model = self._get_model_instance(primary_provider)
        
        # 创建回退模型列表
        fallback_models = []
        for provider in ["openai", "ollama", "anthropic"]:
            if provider != primary_provider and provider in self.model_metrics:
                fallback_models.append(self._get_model_instance(provider))
        
        # 使用 LangChain 1.0 的 with_fallbacks
        if fallback_models:
            return primary_model.with_fallbacks(fallback_models)
        else:
            return primary_model
    
    def update_model_metrics(self, provider: str, execution_time: float, success: bool):
        """更新模型性能指标"""
        if provider not in self.model_metrics:
            return
        
        metrics = self.model_metrics[provider]
        metrics.total_requests += 1
        metrics.total_time = getattr(metrics, 'total_time', 0) + execution_time
        metrics.avg_response_time = metrics.total_time / metrics.total_requests
        
        if success:
            metrics.successful_requests += 1
        
        metrics.success_rate = metrics.successful_requests / metrics.total_requests
        metrics.last_used = datetime.now()
    
    def get_model_info(self) -> Dict[str, Any]:
        """获取当前模型信息"""
        return {
            "current_provider": self._current_provider,
            "available_providers": list(self.model_metrics.keys()),
            "model_metrics": {
                provider: {
                    "model": metrics.model,
                    "avg_response_time": metrics.avg_response_time,
                    "success_rate": metrics.success_rate,
                    "capabilities": metrics.capabilities
                }
                for provider, metrics in self.model_metrics.items()
            }
        }
    
    def _create_basic_model(self):
        """创建基本模型（当 LangChain 不可用时）"""
        def basic_model(input_data, config=None, **kwargs):
            # 确保返回字典格式，与工作流引擎兼容
            if isinstance(input_data, dict):
                return {"result": f"Basic model response for: {str(input_data)[:100]}..."}
            else:
                return {"result": f"Basic model response for: {str(input_data)[:100]}..."}
        
        # 添加 invoke 和 ainvoke 方法以符合 LangChain 1.0 标准
        if LANGCHAIN_CORE_AVAILABLE:
            return RunnableLambda(basic_model)
        else:
            # 为基本函数添加 invoke 和 ainvoke 方法
            def invoke_wrapper(x, config=None, **kwargs):
                return basic_model(x, config)
            
            async def ainvoke_wrapper(x, config=None, **kwargs):
                return basic_model(x, config)
            
            basic_model.invoke = invoke_wrapper
            basic_model.ainvoke = ainvoke_wrapper
            return basic_model
    
    def _create_basic_workflow(self):
        """创建基本工作流（当 LangChain 不可用时）"""
        def basic_workflow(input_data, config=None, **kwargs):
            # 确保返回字典格式，与工作流引擎兼容
            if isinstance(input_data, dict):
                return {"result": f"Basic workflow processing: {str(input_data)[:100]}..."}
            else:
                return {"result": f"Basic workflow processing: {str(input_data)[:100]}..."}
        
        # 添加 invoke 和 ainvoke 方法以符合 LangChain 1.0 标准
        if LANGCHAIN_CORE_AVAILABLE:
            return RunnableLambda(basic_workflow)
        else:
            # 为基本函数添加 invoke 和 ainvoke 方法
            def invoke_wrapper(x, config=None, **kwargs):
                return basic_workflow(x, config)
            
            async def ainvoke_wrapper(x, config=None, **kwargs):
                return basic_workflow(x, config)
            
            basic_workflow.invoke = invoke_wrapper
            basic_workflow.ainvoke = ainvoke_wrapper
            return basic_workflow
    
    def _create_basic_chain(self, prompt, model):
        """创建基本链（当 LangChain 不可用时）"""
        def basic_chain(input_data, config=None, **kwargs):
            try:
                # 处理字符串切片问题
                if isinstance(input_data, dict):
                    # 确保所有键都存在
                    safe_input = {}
                    for key in input_data.keys():
                        if isinstance(key, str):
                            safe_input[key] = input_data[key]
                    prompt_text = str(prompt).format(**safe_input)
                else:
                    prompt_text = str(prompt).format(input=input_data)
                return {"result": f"Basic chain response: {prompt_text[:100]}..."}
            except Exception as e:
                return {"result": f"Basic chain error: {str(e)}"}
        
        # 添加 invoke 和 ainvoke 方法以符合 LangChain 1.0 标准
        if LANGCHAIN_CORE_AVAILABLE:
            return RunnableLambda(basic_chain)
        else:
            # 为基本函数添加 invoke 和 ainvoke 方法
            def invoke_wrapper(x, config=None, **kwargs):
                return basic_chain(x, config)
            
            async def ainvoke_wrapper(x, config=None, **kwargs):
                return basic_chain(x, config)
            
            basic_chain.invoke = invoke_wrapper
            basic_chain.ainvoke = ainvoke_wrapper
            return basic_chain
    
    def _create_placeholder_model(self, error_msg: str):
        """创建占位符模型"""
        def placeholder_model(input_data, config=None, **kwargs):
            # 确保返回字典格式，与工作流引擎兼容
            return {"result": f"Placeholder model response (error: {error_msg})"}
        
        # 添加 invoke 和 ainvoke 方法以符合 LangChain 1.0 标准
        if LANGCHAIN_CORE_AVAILABLE:
            return RunnableLambda(placeholder_model)
        else:
            # 为基本函数添加 invoke 和 ainvoke 方法
            def invoke_wrapper(x, config=None, **kwargs):
                return placeholder_model(x, config)
            
            async def ainvoke_wrapper(x, config=None, **kwargs):
                return placeholder_model(x, config)
            
            placeholder_model.invoke = invoke_wrapper
            placeholder_model.ainvoke = ainvoke_wrapper
            return placeholder_model

class EnhancedWorkflowEngine:
    """增强的工作流引擎，基于 LangChain 1.0 标准"""
    
    def __init__(self, workflow_id: str = None):
        self.workflow_id = workflow_id or f"workflow_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.steps = {}
        self.step_order = []
        self.results = {}
        self.errors = []
        self.status = "pending"
        self.created_at = datetime.now()
        self.updated_at = datetime.now()
        self.current_step = None
        self.trace_callback = EnhancedLocalTracingCallback()
        self.trace_callback.set_workflow_id(self.workflow_id)
        self.model_router = IntelligentModelRouter()
        self.logger = logging.getLogger(__name__)
    
    def add_step(self, step: WorkflowStep):
        """添加工作流步骤"""
        self.steps[step.name] = step
        if step.name not in self.step_order:
            self.step_order.append(step.name)
    
    def add_parallel_steps(self, steps: List[WorkflowStep]):
        """添加并行步骤"""
        if not LANGCHAIN_CORE_AVAILABLE:
            # 如果 LangChain 不可用，顺序添加步骤
            for step in steps:
                self.add_step(step)
            return
        
        # 创建并行执行的可运行对象
        parallel_runnables = {}
        for step in steps:
            parallel_runnables[step.name] = step.runnable
            self.steps[step.name] = step
        
        # 使用 LangChain 1.0 的 RunnableParallel
        parallel_step = WorkflowStep(
            name="parallel_execution",
            runnable=RunnableParallel(parallel_runnables),
            required_fields=[]
        )
        self.add_step(parallel_step)
    
    def add_conditional_branch(self, condition: Callable, true_steps: List[WorkflowStep], 
                            false_steps: List[WorkflowStep] = None):
        """添加条件分支"""
        if not LANGCHAIN_CORE_AVAILABLE:
            # 如果 LangChain 不可用，添加 true_steps
            for step in true_steps:
                self.add_step(step)
            return
        
        # 创建 true 和 false 分支的可运行对象
        true_chain = self._create_chain_from_steps(true_steps)
        false_chain = self._create_chain_from_steps(false_steps or [])
        
        # 使用 LangChain 1.0 的 RunnableBranch
        conditional_step = WorkflowStep(
            name="conditional_branch",
            runnable=RunnableBranch(
                (condition, true_chain),
                false_chain  # 默认分支
            ),
            required_fields=[]
        )
        self.add_step(conditional_step)
    
    def _create_chain_from_steps(self, steps: List[WorkflowStep]):
        """从步骤列表创建链"""
        if not steps:
            return RunnablePassthrough()
        
        # 顺序连接步骤
        chain = steps[0].runnable
        for step in steps[1:]:
            chain = chain | step.runnable
        
        return chain
    
    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """执行工作流"""
        self.status = "running"
        self.updated_at = datetime.now()
        current_data = input_data.copy()
        
        try:
            for step_name in self.step_order:
                if step_name not in self.steps:
                    continue
                
                step = self.steps[step_name]
                self.current_step = step_name
                
                # 验证必需字段
                missing_fields = [field for field in step.required_fields 
                               if field not in current_data]
                if missing_fields:
                    raise LumoscribeLangChainError(
                        f"步骤 {step_name} 缺少必需字段: {missing_fields}"
                    )
                
                # 检查条件
                if step.conditions and not step.conditions(current_data):
                    self.logger.info(f"跳过步骤 {step_name}，条件不满足")
                    continue
                
                # 执行步骤
                start_time = datetime.now()
                
                try:
                    # 检查是否是 LangChain Runnable 对象
                    if hasattr(step.runnable, 'ainvoke'):
                        result = await step.runnable.ainvoke(
                            current_data,
                            config={"callbacks": [self.trace_callback]}
                        )
                    elif hasattr(step.runnable, 'invoke'):
                        result = step.runnable.invoke(
                            current_data,
                            config={"callbacks": [self.trace_callback]}
                        )
                    else:
                        # 基本函数调用
                        if asyncio.iscoroutinefunction(step.runnable):
                            result = await step.runnable(current_data)
                        else:
                            result = step.runnable(current_data)
                    
                    execution_time = (datetime.now() - start_time).total_seconds()
                    
                    # 更新模型指标
                    if hasattr(step.runnable, 'model_provider'):
                        self.model_router.update_model_metrics(
                            step.runnable.model_provider, execution_time, True
                        )
                    
                    self.results[step_name] = result
                    current_data.update(result)
                    
                    self.logger.info(f"工作流步骤 {step_name} 执行成功")
                    
                except Exception as e:
                    execution_time = (datetime.now() - start_time).total_seconds()
                    
                    # 更新模型指标
                    if hasattr(step.runnable, 'model_provider'):
                        self.model_router.update_model_metrics(
                            step.runnable.model_provider, execution_time, False
                        )
                    
                    error_msg = f"工作流步骤 {step_name} 执行失败: {str(e)}"
                    self.logger.error(error_msg)
                    self.errors.append(error_msg)
                    
                    # 工作流步骤失败时立即停止执行
                    break
            
            self.status = "completed" if len(self.errors) == 0 else "failed"
            self.updated_at = datetime.now()
            
            return {
                "workflow_id": self.workflow_id,
                "success": len(self.errors) == 0,
                "results": self.results,
                "errors": self.errors,
                "total_steps": len(self.step_order),
                "completed_steps": len(self.results),
                "status": self.status,
                "model_metrics": self.model_router.get_model_info()
            }
            
        except Exception as e:
            self.status = "failed"
            self.updated_at = datetime.now()
            error_msg = f"工作流执行失败: {str(e)}"
            self.logger.error(error_msg)
            self.errors.append(error_msg)
            
            return {
                "workflow_id": self.workflow_id,
                "success": False,
                "results": self.results,
                "errors": self.errors,
                "total_steps": len(self.step_order),
                "completed_steps": len(self.results),
                "status": self.status,
                "model_metrics": self.model_router.get_model_info()
            }

# 工具函数
def create_enhanced_document_generation_chain(task_type: TaskType = TaskType.ANALYTICAL):
    """创建增强的文档生成链"""
    router = IntelligentModelRouter()
    
    # 根据任务类型选择最优模型
    optimal_provider = router.select_optimal_model(task_type)
    model = router._get_model_instance(optimal_provider)
    
    # 创建带回退机制的模型
    model_with_fallbacks = router.create_model_with_fallbacks(optimal_provider)
    
    # 根据任务类型创建提示模板
    prompts = {
        TaskType.CREATIVE: "基于以下要求创意地生成文档：{requirements}",
        TaskType.ANALYTICAL: "基于以下要求分析性地生成文档：{requirements}",
        TaskType.TRANSLATION: "基于以下要求翻译文档：{requirements}",
        TaskType.SUMMARIZATION: "基于以下要求总结文档：{requirements}",
        TaskType.CODE_GENERATION: "基于以下要求生成代码文档：{requirements}",
        TaskType.QUALITY_CHECK: "基于以下要求检查文档质量：{requirements}"
    }
    
    if LANGCHAIN_CORE_AVAILABLE:
        prompt = ChatPromptTemplate.from_template(prompts.get(task_type, "{requirements}"))
        
        # 使用with_structured_output替代StrOutputParser
        if hasattr(model_with_fallbacks, 'with_structured_output'):
            # 创建一个文档生成输出模型
            from pydantic import BaseModel, Field
            
            class DocumentOutput(BaseModel):
                content: str = Field(description="生成的文档内容")
                quality_score: float = Field(description="质量评分，0-1之间")
                metadata: Dict[str, Any] = Field(default_factory=dict, description="元数据")
            
            model_with_structure = model_with_fallbacks.with_structured_output(DocumentOutput)
            return prompt | model_with_structure
        else:
            # 如果不支持with_structured_output，使用原始模型
            return prompt | model_with_fallbacks
    else:
        return router._create_basic_chain(prompts.get(task_type, "{requirements}"), model)

def create_enhanced_quality_check_chain(check_type: str = "full"):
    """创建增强的质量检查链"""
    router = IntelligentModelRouter()
    model = router.create_model_with_fallbacks()
    
    # 根据检查类型创建提示模板
    prompts = {
        "format": "检查以下生成内容的格式合规性：\n模板内容：{template_content}\n生成内容：{generated_content}\n\n请检查格式是否符合模板要求。",
        "content": "检查以下生成内容的准确性：\n模板内容：{template_content}\n生成内容：{generated_content}\n\n请检查内容是否准确无误。",
        "comprehensive": "全面检查以下生成内容的质量：\n模板内容：{template_content}\n生成内容：{generated_content}\n\n请检查格式合规性、内容准确性和一致性。"
    }
    
    prompt_template = prompts.get(check_type, prompts["comprehensive"])
    
    if LANGCHAIN_CORE_AVAILABLE:
        prompt = ChatPromptTemplate.from_template(prompt_template)
        
        # 使用with_structured_output替代StrOutputParser
        if hasattr(model, 'with_structured_output'):
            # 创建一个质量检查输出模型
            from pydantic import BaseModel, Field
            
            class QualityCheckOutput(BaseModel):
                is_compliant: bool = Field(description="是否合规")
                issues: List[str] = Field(description="发现的问题列表")
                suggestions: List[str] = Field(description="改进建议")
                confidence: float = Field(description="置信度，0-1之间")
            
            model_with_structure = model.with_structured_output(QualityCheckOutput)
            return prompt | model_with_structure
        else:
            # 如果不支持with_structured_output，使用原始模型
            return prompt | model
    else:
        return router._create_basic_chain(prompt_template, model)

# 初始化增强的 LangChain 环境
def initialize_enhanced_langchain():
    """初始化增强的 LangChain 1.0 环境"""
    # 禁用所有云端服务（离线模式）
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
    os.environ["LANGSMITH_TRACING_V2"] = "false"
    os.environ["LANGCHAIN_API_KEY"] = ""
    os.environ["LANGCHAIN_ENDPOINT"] = ""
    
    # 启用本地日志记录
    logging.basicConfig(level=logging.INFO)
    print(f"[OK] 增强的 LangChain 1.0 已初始化")
    print(f"   支持的模型提供者: OpenAI, Ollama, Anthropic")
    print(f"   当前模型提供者: {settings.LLM_PROVIDER}")

# 自动初始化
initialize_enhanced_langchain()