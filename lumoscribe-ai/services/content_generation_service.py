"""
内容生成服务 - 集成Phase 1 DynamicModelRouter + LangChain 1.0 LCEL
提供模板填充、智能生成、多源信息整合等核心功能
"""

from typing import Dict, Any, Optional, List
import logging
import json
from datetime import datetime
from abc import ABC, abstractmethod

# Phase 1基础设施集成
from core.base_service import BaseService, ServiceResult
from core.service_communication import ServiceCommunication

# Phase 1 DynamicModelRouter集成
from core.integrations.langchain import DynamicModelRouter

# Phase 2数据模型集成
from core.models.template_models import TemplateMeta

# LangChain 1.0 LCEL集成
from langchain_core.runnables import RunnableParallel, RunnableLambda, RunnablePassthrough


class ContentGenerationService(BaseService):
    """内容生成服务 - 集成Phase 1 DynamicModelRouter + LangChain 1.0 LCEL"""
    
    def __init__(self, service_communication: ServiceCommunication = None):
        super().__init__()
        
        # 直接复用Phase 1的DynamicModelRouter
        self.model_router = DynamicModelRouter()
        
        # Phase 2 TemplateMeta模型
        self.template_model = TemplateMeta
        
        # 服务通信
        self.service_communication = service_communication
        
        # 生成策略
        self.generation_strategies = {
            'template_fill': self._generate_by_template_fill,
            'instruction': self._generate_by_instruction,
            'hybrid': self._generate_by_hybrid,
            'incremental': self._generate_by_incremental
        }
    
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理内容生成的核心业务逻辑"""
        try:
            # 验证必需字段
            await self._validate_required_fields(input_data, ['template_id'])
            
            template_id = input_data['template_id']
            input_data_value = input_data.get('input_data', {})
            generation_type = input_data.get('generation_type', 'template_fill')
            model_preference = input_data.get('model_preference')
            
            # 切换到指定模型（如果提供）
            if model_preference:
                success = await self.switch_model(model_preference)
                if not success:
                    self.logger.warning(f"模型切换失败，使用默认模型: {model_preference}")
            
            # 检查缓存
            cache_key = f"content_generate:{template_id}:{generation_type}:{hash(str(input_data_value)[:50])}"
            cached_result = await self.get_cached_result(cache_key)
            if cached_result:
                return ServiceResult(
                    success=True,
                    data=cached_result,
                    metadata={"source": "cache", "generation_type": generation_type}
                ).to_dict()
            
            # 执行内容生成
            if generation_type in self.generation_strategies:
                result = await self.generation_strategies[generation_type](template_id, input_data_value)
            else:
                result = await self._generate_by_template_fill(template_id, input_data_value)
            
            # 缓存结果
            await self.set_cached_result(cache_key, result, ttl=3600)
            
            # 发布内容生成完成事件
            if self.service_communication:
                await self.service_communication.publish_document_event(
                    "generated", template_id, "completed", 
                    {"generation_type": generation_type, "content_length": len(str(result))}
                )
            
            return ServiceResult(
                success=True,
                data=result,
                metadata={
                    "generation_type": generation_type,
                    "model_used": self.get_model_info()["provider"],
                    "template_id": template_id
                }
            ).to_dict()
            
        except Exception as e:
            if self.service_communication:
                await self.service_communication.publish_document_event(
                    "generation_failed", input_data.get('template_id', 'unknown'), 
                    "failed", {"error": str(e)}
                )
            raise
    
    async def _generate_by_template_fill(self, template_id: str, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """基于模板填充的生成模式"""
        try:
            # 获取模板信息
            template_info = await self._get_template_info(template_id)
            
            # 构建提示词模板
            prompt_template = self._build_template_fill_prompt(template_info)
            
            # 创建LCEL链
            chain = self.create_llm_chain(prompt_template)
            
            # 生成内容
            generated_content = await self.invoke_chain_async(
                chain,
                {
                    "input_data": input_data,
                    **template_info,
                    "placeholders": template_info.get("placeholders", [])
                }
            )
            
            # 获取模型信息（get_model_info 是协程，需要 await）
            model_info = await self.get_model_info()
            
            return {
                "template_id": template_id,
                "generated_content": generated_content,
                "generation_type": "template_fill",
                "model_used": model_info["provider"],
                "confidence_score": 0.95,
                "generation_time": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"模板填充生成失败: {e}")
            raise
    
    async def _generate_by_instruction(self, template_id: str, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """基于指令的生成模式"""
        try:
            # 构建指令生成模板
            prompt_template = """
            基于以下指令生成内容：
            
            指令：{instruction}
            上下文：{context}
            要求：{requirements}
            
            请按照以下要求生成内容：
            1. 内容长度：{length}
            2. 语言风格：{style}
            3. 目标受众：{audience}
            4. 关键信息：{keywords}
            
            生成内容：
            """
            
            # 创建LCEL链
            chain = self.create_llm_chain(prompt_template)
            
            # 生成内容
            generated_content = await self.invoke_chain_async(
                chain,
                {
                    "instruction": input_data.get("instruction", ""),
                    "context": input_data.get("context", ""),
                    "requirements": input_data.get("requirements", ""),
                    "length": input_data.get("length", "中等"),
                    "style": input_data.get("style", "正式"),
                    "audience": input_data.get("audience", "通用"),
                    "keywords": input_data.get("keywords", "")
                }
            )
            
            return {
                "template_id": template_id,
                "generated_content": generated_content,
                "generation_type": "instruction",
                "model_used": self.get_model_info()["provider"],
                "confidence_score": 0.90,
                "generation_time": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"指令生成失败: {e}")
            raise
    
    async def _generate_by_hybrid(self, template_id: str, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """混合生成模式"""
        try:
            # 使用并行链同时进行模板填充和指令生成
            hybrid_chain = self.create_parallel_chain({
                "template_fill": self.create_llm_chain(
                    "基于模板填充生成内容：{template_info} + {input_data}"
                ),
                "instruction": self.create_llm_chain(
                    "基于指令生成内容：{instruction}"
                ),
                "fusion": self.create_llm_chain(
                    "融合以下内容，生成最终结果：\n模板填充结果：{template_fill}\n指令生成结果：{instruction}"
                )
            })
            
            # 执行混合生成
            hybrid_result = await self.invoke_chain_async(
                hybrid_chain,
                {
                    "template_info": await self._get_template_info(template_id),
                    "input_data": input_data,
                    "instruction": input_data.get("instruction", "")
                }
            )
            
            return {
                "template_id": template_id,
                "generated_content": hybrid_result.get("fusion", ""),
                "generation_type": "hybrid",
                "model_used": self.get_model_info()["provider"],
                "confidence_score": 0.93,
                "generation_time": datetime.utcnow().isoformat(),
                "hybrid_details": {
                    "template_fill": hybrid_result.get("template_fill", ""),
                    "instruction": hybrid_result.get("instruction", "")
                }
            }
            
        except Exception as e:
            self.logger.error(f"混合生成失败: {e}")
            raise
    
    async def _generate_by_incremental(self, template_id: str, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """增量生成模式"""
        try:
            # 获取已有内容
            existing_content = input_data.get("existing_content", "")
            increment_instructions = input_data.get("increment_instructions", "")
            
            # 构建增量生成模板
            prompt_template = """
            在以下现有内容基础上进行增量生成：
            
            现有内容：
            {existing_content}
            
            增量指令：
            {increment_instructions}
            
            请根据增量指令，在保持内容连贯性的前提下，对现有内容进行扩展和修改：
            """
            
            # 创建LCEL链
            chain = self.create_llm_chain(prompt_template)
            
            # 生成增量内容
            generated_content = await self.invoke_chain_async(
                chain,
                {
                    "existing_content": existing_content,
                    "increment_instructions": increment_instructions
                }
            )
            
            return {
                "template_id": template_id,
                "generated_content": generated_content,
                "generation_type": "incremental",
                "model_used": self.get_model_info()["provider"],
                "confidence_score": 0.88,
                "generation_time": datetime.utcnow().isoformat(),
                "original_content_length": len(existing_content),
                "final_content_length": len(generated_content)
            }
            
        except Exception as e:
            self.logger.error(f"增量生成失败: {e}")
            raise
    
    async def generate_content(self, template_id: str, input_data: Dict[str, Any], model_preference: str = None) -> Dict[str, Any]:
        """使用动态模型路由和LangChain 1.0 LCEL的内容生成"""
        try:
            # 切换到指定模型（如果提供）
            if model_preference:
                success = await self.model_router.switch_model(model_preference)
                if not success:
                    self.logger.warning(f"模型切换失败，使用默认模型: {model_preference}")
            
            # 获取当前模型
            model = self.model_router.get_current_model()
            
            # 基于Phase 2 TemplateMeta构建提示词模板
            template_info = await self._get_template_info(template_id)
            prompt_template = self._build_prompt_template(template_info)
            
            # 使用LangChain 1.0 LCEL创建生成链
            generation_chain = self.create_llm_chain(prompt_template)
            
            # 使用LCEL链生成内容
            generated_content = await self.invoke_chain_async(
                generation_chain,
                {**input_data, "template_info": template_info}
            )
            
            return {
                "template_id": template_id,
                "generated_content": generated_content,
                "model_used": self.model_router.get_model_info()["provider"],
                "confidence_score": 0.95,
                "prompt_template": prompt_template
            }
            
        except Exception as e:
            self.logger.error(f"内容生成失败: {e}")
            raise LumoscribeException(f"内容生成失败: {e}")
    
    async def get_model_info(self) -> Dict[str, Any]:
        """获取当前模型信息（直接复用Phase 1 DynamicModelRouter）"""
        return self.model_router.get_model_info()
    
    async def _get_template_info(self, template_id: str) -> Dict[str, Any]:
        """获取模板信息（集成Phase 2 TemplateMeta）"""
        try:
            # TODO: 从Phase 2 TemplateMeta模型获取模板信息
            # 暂时返回模拟数据
            return {
                "template_id": template_id,
                "name": f"模板_{template_id}",
                "description": "示例模板",
                "structure": {},
                "placeholders": [],
                "rules": [],
                "version": "1.0.0"
            }
        except Exception as e:
            self.logger.error(f"获取模板信息失败: {e}")
            raise LumoscribeException(f"获取模板信息失败: {e}")
    
    def _build_prompt_template(self, template_info: Dict[str, Any]) -> str:
        """基于模板信息构建提示词模板"""
        return """
        基于以下模板信息生成内容：
        
        模板名称：{name}
        模板ID：{template_id}
        模板描述：{description}
        
        模板结构：{structure}
        占位符：{placeholders}
        规则：{rules}
        
        输入数据：{input_data}
        
        请严格按照模板结构和规则生成相应内容，确保：
        1. 内容符合模板格式要求
        2. 正确填充所有占位符
        3. 遵循所有业务规则
        4. 保持内容的连贯性和一致性
        
        生成的内容：
        """
    
    def _build_template_fill_prompt(self, template_info: Dict[str, Any]) -> str:
        """构建模板填充提示词"""
        return """
        请根据以下模板信息进行内容填充：
        
        模板名称：{name}
        模板ID：{template_id}
        
        模板占位符：
        {placeholders}
        
        输入数据：
        {input_data}
        
        请将输入数据中的值填充到相应的占位符中，生成完整的内容：
        """
    
    async def create_content_generation_pipeline(self):
        """创建内容生成流水线（LangChain 1.0并行处理）"""
        # 使用LangChain 1.0 RunnableParallel创建并行生成流水线
        pipeline = self.create_parallel_chain({
            "draft": self.create_llm_chain("生成初稿：{input_data}"),
            "review": self.create_llm_chain("进行审阅和修改：{input_data}"),
            "edit": self.create_llm_chain("进行最终编辑：{input_data}"),
            "format": self.create_llm_chain("进行格式化和排版：{input_data}")
        })
        
        return pipeline
    
    async def batch_generate_content(self, requests: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """批量生成内容"""
        results = []
        
        for request in requests:
            try:
                result = await self.generate_content(
                    request['template_id'],
                    request.get('input_data', {}),
                    request.get('model_preference')
                )
                results.append({
                    "success": True,
                    "data": result,
                    "request_id": request.get('request_id')
                })
            except Exception as e:
                results.append({
                    "success": False,
                    "error": str(e),
                    "request_id": request.get('request_id')
                })
        
        return results


class GenerationStrategy(ABC):
    """内容生成策略抽象基类"""
    
    @abstractmethod
    async def generate(self, template_info: Dict[str, Any], input_data: Dict[str, Any]) -> Dict[str, Any]:
        """执行生成逻辑"""
        pass
    
    @abstractmethod
    def get_strategy_name(self) -> str:
        """获取策略名称"""
        pass


class TemplateFillStrategy(GenerationStrategy):
    """模板填充策略"""
    
    def __init__(self, service: ContentGenerationService):
        self.service = service
    
    async def generate(self, template_info: Dict[str, Any], input_data: Dict[str, Any]) -> Dict[str, Any]:
        return await self.service._generate_by_template_fill(
            template_info['template_id'], input_data
        )
    
    def get_strategy_name(self) -> str:
        return "template_fill"


class InstructionStrategy(GenerationStrategy):
    """指令生成策略"""
    
    def __init__(self, service: ContentGenerationService):
        self.service = service
    
    async def generate(self, template_info: Dict[str, Any], input_data: Dict[str, Any]) -> Dict[str, Any]:
        return await self.service._generate_by_instruction(
            template_info['template_id'], input_data
        )
    
    def get_strategy_name(self) -> str:
        return "instruction"


class HybridStrategy(GenerationStrategy):
    """混合生成策略"""
    
    def __init__(self, service: ContentGenerationService):
        self.service = service
    
    async def generate(self, template_info: Dict[str, Any], input_data: Dict[str, Any]) -> Dict[str, Any]:
        return await self.service._generate_by_hybrid(
            template_info['template_id'], input_data
        )
    
    def get_strategy_name(self) -> str:
        return "hybrid"


class IncrementalStrategy(GenerationStrategy):
    """增量生成策略"""
    
    def __init__(self, service: ContentGenerationService):
        self.service = service
    
    async def generate(self, template_info: Dict[str, Any], input_data: Dict[str, Any]) -> Dict[str, Any]:
        return await self.service._generate_by_incremental(
            template_info['template_id'], input_data
        )
    
    def get_strategy_name(self) -> str:
        return "incremental"


class GenerationOptimizer:
    """生成优化器"""
    
    def __init__(self):
        self.optimization_strategies = {
            "length_optimization": self._optimize_length,
            "style_optimization": self._optimize_style,
            "consistency_optimization": self._optimize_consistency
        }
    
    async def optimize_content(self, content: str, optimization_type: str, **kwargs) -> Dict[str, Any]:
        """优化生成的内容"""
        if optimization_type in self.optimization_strategies:
            return await self.optimization_strategies[optimization_type](content, **kwargs)
        else:
            return {"optimized_content": content, "optimization_type": "none"}
    
    async def _optimize_length(self, content: str, target_length: int = 1000) -> Dict[str, Any]:
        """优化内容长度"""
        # TODO: 实现内容长度优化
        return {
            "optimized_content": content[:target_length],
            "original_length": len(content),
            "optimized_length": len(content[:target_length]),
            "optimization_type": "length"
        }
    
    async def _optimize_style(self, content: str, target_style: str = "formal") -> Dict[str, Any]:
        """优化内容风格"""
        # TODO: 实现内容风格优化
        return {
            "optimized_content": content,
            "target_style": target_style,
            "optimization_type": "style"
        }
    
    async def _optimize_consistency(self, content: str) -> Dict[str, Any]:
        """优化内容一致性"""
        # TODO: 实现内容一致性优化
        return {
            "optimized_content": content,
            "optimization_type": "consistency"
        }


class GenerationMetrics:
    """生成指标收集器"""
    
    def __init__(self):
        self.metrics = {}
    
    def record_generation(self, template_id: str, generation_type: str, model_info: Dict[str, Any], 
                         content_length: int, confidence_score: float):
        """记录生成指标"""
        metric_key = f"{template_id}_{generation_type}"
        
        if metric_key not in self.metrics:
            self.metrics[metric_key] = {
                "template_id": template_id,
                "generation_type": generation_type,
                "model_info": model_info,
                "total_generations": 0,
                "total_content_length": 0,
                "average_confidence": 0.0,
                "last_generation_time": datetime.utcnow().isoformat()
            }
        
        self.metrics[metric_key]["total_generations"] += 1
        self.metrics[metric_key]["total_content_length"] += content_length
        self.metrics[metric_key]["average_confidence"] = (
            (self.metrics[metric_key]["average_confidence"] * (self.metrics[metric_key]["total_generations"] - 1) + confidence_score) 
            / self.metrics[metric_key]["total_generations"]
        )
        self.metrics[metric_key]["last_generation_time"] = datetime.utcnow().isoformat()
    
    def get_metrics_report(self) -> Dict[str, Any]:
        """获取指标报告"""
        return {
            "generation_summary": list(self.metrics.values()),
            "total_templates": len(set(m["template_id"] for m in self.metrics.values())),
            "total_generations": sum(m["total_generations"] for m in self.metrics.values()),
            "total_content_length": sum(m["total_content_length"] for m in self.metrics.values()),
            "average_confidence": sum(m["average_confidence"] for m in self.metrics.values()) / len(self.metrics) if self.metrics else 0.0,
            "report_time": datetime.utcnow().isoformat()
        }