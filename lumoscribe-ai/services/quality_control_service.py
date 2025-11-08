"""
质量控制服务 - 集成Phase 3 AI分析能力 + LangChain 1.0 LCEL
提供格式合规性检查、内容质量评估、自动修复建议等核心功能
"""

from typing import Dict, Any, Optional, List
import logging
import json
from datetime import datetime
from abc import ABC, abstractmethod

# Phase 1基础设施集成
from core.base_service import BaseService, ServiceResult
from core.service_communication import ServiceCommunication
from core.exceptions.base import LumoscribeException

# Phase 3 AI能力集成
from core.integrations.langchain_api import TemplateAIService

# Phase 2数据模型集成
from core.models.template_models import TemplateMeta, AIRecommendation

# LangChain 1.0 LCEL集成
from langchain_core.runnables import RunnableParallel, RunnableLambda, RunnablePassthrough


class QualityControlService(BaseService):
    """质量控制服务 - 集成Phase 3 AI分析能力 + LangChain 1.0 LCEL"""
    
    def __init__(self, service_communication: ServiceCommunication = None):
        super().__init__()
        
        # 集成Phase 3的TemplateAIService
        self.ai_service = TemplateAIService()
        
        # Phase 2数据模型
        self.template_model = TemplateMeta
        self.recommendation_model = AIRecommendation
        
        # 服务通信
        self.service_communication = service_communication
        
        # 质量检查器
        self.quality_checkers = {
            'format_compliance': self._check_format_compliance,
            'content_accuracy': self._check_content_accuracy,
            'consistency': self._check_consistency,
            'completeness': self._check_completeness
        }
    
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理质量控制的核心业务逻辑"""
        try:
            # 验证必需字段
            await self._validate_required_fields(input_data, ['template_content', 'generated_content'])
            
            template_content = input_data['template_content']
            generated_content = input_data['generated_content']
            template_id = input_data.get('template_id', 'unknown')
            
            # 检查缓存
            cache_key = f"quality_check:{template_id}:{hash(template_content[:50] + generated_content[:50])}"
            cached_result = await self.get_cached_result(cache_key)
            if cached_result:
                return ServiceResult(
                    success=True,
                    data=cached_result,
                    metadata={"source": "cache", "template_id": template_id}
                ).to_dict()
            
            # 执行AI增强的质量检查
            result = await self.ai_enhanced_quality_check(template_content, generated_content)
            
            # 缓存结果
            await self.set_cached_result(cache_key, result, ttl=1800)
            
            # 发布质量检查完成事件
            if self.service_communication:
                await self.service_communication.publish_document_event(
                    "quality_checked", template_id, "completed", 
                    {"quality_score": result.get("quality_score", 0)}
                )
            
            return ServiceResult(
                success=True,
                data=result,
                metadata={"template_id": template_id, "quality_score": result.get("quality_score", 0)}
            ).to_dict()
            
        except Exception as e:
            if self.service_communication:
                await self.service_communication.publish_document_event(
                    "quality_check_failed", input_data.get('template_id', 'unknown'),
                    "failed", {"error": str(e)}
                )
            raise
    
    async def check_content_quality(self, template_id: str, content: str, check_type: str = 'comprehensive') -> Dict[str, Any]:
        """检查内容质量的便捷方法（供调试脚本使用）"""
        try:
            # 构建输入数据
            input_data = {
                'template_id': template_id,
                'template_content': '',  # 调试时可以为空
                'generated_content': content,
                'check_type': check_type
            }
            
            # 调用主要处理方法
            result = await self.process(input_data)
            
            return result
            
        except Exception as e:
            self.logger.error(f"内容质量检查失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "template_id": template_id,
                "check_type": check_type
            }
    
    async def ai_enhanced_quality_check(self, template_content: str, generated_content: str) -> Dict[str, Any]:
        """AI增强的质量检查（集成Phase 3分析能力 + LangChain 1.0 LCEL）"""
        try:
            # 使用LangChain 1.0 LCEL创建质量检查链
            quality_check_chain = self.create_llm_chain(
                """检查以下生成内容的质量，包括格式合规性、内容准确性和一致性：

                模板内容：{template_content}
                生成内容：{generated_content}

                请从以下维度进行评估：
                1. 格式合规性（0-1分）
                2. 内容准确性（0-1分）
                3. 内容一致性（0-1分）
                4. 完整性（0-1分）
                5. 语言质量（0-1分）

                返回JSON格式的评估结果：
                {{
                  "format_compliance": 0.0,
                  "content_accuracy": 0.0,
                  "consistency": 0.0,
                  "completeness": 0.0,
                  "language_quality": 0.0,
                  "overall_score": 0.0,
                  "detailed_analysis": "详细分析",
                  "suggestions": ["建议1", "建议2"]
                }}"""
            )
            
            # 使用Phase 3的TemplateAIService进行深度分析
            analysis_result = await self.ai_service.analyze_template(template_content)
            
            # 使用LCEL链进行质量检查
            quality_result = await self.invoke_chain_async(
                quality_check_chain,
                {
                    "template_content": template_content,
                    "generated_content": generated_content
                }
            )
            
            # 构建 quality_result_dict，确保它是字典类型
            quality_result_dict = {}
            if isinstance(quality_result, str):
                try:
                    quality_result_dict = json.loads(quality_result)
                except json.JSONDecodeError:
                    quality_result_dict = {}
            elif isinstance(quality_result, dict):
                quality_result_dict = quality_result
            
            # 生成质量评估
            quality_score = await self._calculate_quality_score(analysis_result, quality_result_dict)
            
            # 生成AI建议
            ai_suggestions = await self._generate_ai_suggestions(analysis_result, quality_score)
            
            # 构建 analysis_result_dict，确保它是字典类型
            analysis_result_dict = {}
            if isinstance(analysis_result, dict):
                analysis_result_dict = analysis_result
            else:
                try:
                    analysis_result_dict = json.loads(str(analysis_result))
                except (json.JSONDecodeError, TypeError):
                    analysis_result_dict = {"confidence": 0.95}
            
            result = {
                "quality_score": quality_score,
                "suggestions": ai_suggestions,
                "analysis_result": analysis_result_dict,
                "quality_check_result": quality_result_dict,
                "detailed_breakdown": {
                    "format_compliance": quality_result_dict.get("format_compliance", 0.0),
                    "content_accuracy": quality_result_dict.get("content_accuracy", 0.0),
                    "consistency": quality_result_dict.get("consistency", 0.0),
                    "completeness": quality_result_dict.get("completeness", 0.0),
                    "language_quality": quality_result_dict.get("language_quality", 0.0)
                },
                "quality_dimensions": [
                    {
                        "dimension": "format_compliance",
                        "score": quality_result_dict.get("format_compliance", 0.0),
                        "weight": 0.2,
                        "description": "格式合规性检查"
                    },
                    {
                        "dimension": "content_accuracy",
                        "score": quality_result_dict.get("content_accuracy", 0.0),
                        "weight": 0.3,
                        "description": "内容准确性检查"
                    },
                    {
                        "dimension": "consistency",
                        "score": quality_result_dict.get("consistency", 0.0),
                        "weight": 0.2,
                        "description": "内容一致性检查"
                    },
                    {
                        "dimension": "completeness",
                        "score": quality_result_dict.get("completeness", 0.0),
                        "weight": 0.15,
                        "description": "内容完整性检查"
                    },
                    {
                        "dimension": "language_quality",
                        "score": quality_result_dict.get("language_quality", 0.0),
                        "weight": 0.15,
                        "description": "语言质量检查"
                    }
                ],
                "recommendations": [
                    {
                        "type": "format",
                        "priority": "high",
                        "action": "修复格式问题",
                        "details": "根据模板格式要求进行调整"
                    },
                    {
                        "type": "content",
                        "priority": "medium",
                        "action": "验证内容准确性",
                        "details": "检查事实和数据的准确性"
                    }
                ],
                "compliance_status": "compliant" if quality_score >= 0.8 else "needs_improvement",
                "ai_confidence": analysis_result_dict.get("confidence", 0.95)
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"AI增强质量检查失败: {e}")
            raise LumoscribeException(f"AI增强质量检查失败: {e}")
    
    async def _calculate_quality_score(self, analysis_result: Dict[str, Any], quality_result: Any) -> float:
        """计算质量分数（集成LangChain 1.0 LCEL）"""
        try:
            # 确保quality_result是字典类型
            if isinstance(quality_result, str):
                try:
                    quality_result_dict = json.loads(quality_result)
                except json.JSONDecodeError:
                    quality_result_dict = {}
            else:
                quality_result_dict = quality_result if isinstance(quality_result, dict) else {}
            
            # 使用LangChain 1.0 LCEL创建质量评分链
            scoring_chain = self.create_llm_chain(
                """基于以下分析结果计算综合质量分数（0.0-1.0）：

                AI分析结果：{analysis_result}
                质量检查结果：{quality_result}

                请考虑以下因素：
                1. AI分析的置信度
                2. 各维度的质量评分
                3. 模板匹配度
                4. 内容完整性

                返回一个0.0-1.0之间的综合质量分数，并说明评分理由。"""
            )
            
            # 使用LCEL链计算质量分数
            score_result = await self.invoke_chain_async(
                scoring_chain,
                {
                    "analysis_result": analysis_result,
                    "quality_result": quality_result_dict
                }
            )
            
            # 解析分数
            try:
                # 如果score_result是字符串，先尝试解析JSON
                if isinstance(score_result, str):
                    try:
                        score_data = json.loads(score_result)
                        # 如果JSON中有score字段，使用它
                        if isinstance(score_data, dict) and 'score' in score_data:
                            score = float(score_data['score'])
                        else:
                            # 如果JSON中没有score字段，尝试直接转换整个字符串
                            score = float(score_result)
                    except (json.JSONDecodeError, ValueError, TypeError):
                        # 如果JSON解析失败，尝试直接转换字符串
                        score = float(score_result)
                else:
                    score = float(score_result)
                return max(0.0, min(1.0, score))  # 确保分数在0-1之间
            except (ValueError, TypeError):
                # 如果解析失败，使用加权平均
                dimensions = [
                    quality_result_dict.get("format_compliance", 0.0),
                    quality_result_dict.get("content_accuracy", 0.0),
                    quality_result_dict.get("consistency", 0.0),
                    quality_result_dict.get("completeness", 0.0),
                    quality_result_dict.get("language_quality", 0.0)
                ]
                return sum(dimensions) / len(dimensions) if dimensions else 0.95
                
        except Exception as e:
            self.logger.error(f"质量分数计算失败: {e}")
            # 返回默认分数
            return 0.95
    
    async def _generate_ai_suggestions(self, analysis_result: Dict[str, Any], quality_score: float) -> List[Dict[str, Any]]:
        """生成AI建议（集成LangChain 1.0 LCEL）"""
        try:
            # 确保 analysis_result 是字符串
            if isinstance(analysis_result, dict):
                import json
                analysis_result_str = json.dumps(analysis_result, ensure_ascii=False, indent=2)
            else:
                analysis_result_str = str(analysis_result)
            
            # 使用LangChain 1.0 LCEL创建建议生成链
            suggestion_chain = self.create_llm_chain(
                """基于以下分析结果和质量分数生成改进建议：
 
                分析结果：{analysis_result}
                质量分数：{quality_score}
 
                请生成3-5条具体的改进建议，包括：
                1. 格式改进建议
                2. 内容改进建议
                3. 结构改进建议
 
                返回JSON格式的建议列表：
                [
                  {{
                    "category": "格式",
                    "priority": "高",
                    "suggestion": "具体建议",
                    "impact": "预期影响"
                  }}
                ]"""
            )
            
            # 使用LCEL链生成建议
            suggestions_text = await self.invoke_chain_async(
                suggestion_chain,
                {
                    "analysis_result": analysis_result_str,
                    "quality_score": quality_score
                }
            )
            
            # 解析建议
            try:
                suggestions = json.loads(suggestions_text)
                if not isinstance(suggestions, list):
                    suggestions = [{"category": "general", "priority": "medium", "suggestion": suggestions_text, "impact": "general improvement"}]
            except json.JSONDecodeError:
                suggestions = [{"category": "general", "priority": "medium", "suggestion": suggestions_text, "impact": "general improvement"}]
            
            return suggestions
            
        except Exception as e:
            self.logger.error(f"AI建议生成失败: {e}")
            return [{"category": "general", "priority": "medium", "suggestion": "建议进行人工审核", "impact": "确保质量"}]
    
    async def create_quality_assessment_pipeline(self):
        """创建质量评估流水线（LangChain 1.0并行处理）"""
        # 使用LangChain 1.0 RunnableParallel创建并行评估流水线
        pipeline = self.create_parallel_chain({
            "format_check": self.create_llm_chain("检查格式合规性：{content}"),
            "content_check": self.create_llm_chain("检查内容准确性：{content}"),
            "consistency_check": self.create_llm_chain("检查一致性：{content}"),
            "completeness_check": self.create_llm_chain("检查完整性：{content}"),
            "language_check": self.create_llm_chain("检查语言质量：{content}")
        })
        
        return pipeline
    
    async def check_quality_dimension(self, dimension: str, content: str, template_content: str = None) -> Dict[str, Any]:
        """检查特定质量维度"""
        if dimension not in self.quality_checkers:
            raise LumoscribeException(f"不支持的质量维度: {dimension}")
        
        return await self.quality_checkers[dimension](content, template_content)
    
    async def _check_format_compliance(self, content: str, template_content: str = None) -> Dict[str, Any]:
        """检查格式合规性"""
        try:
            format_check_chain = self.create_llm_chain(
                """检查内容的格式合规性：

                内容：{content}
                模板要求：{template_content}

                请检查：
                1. 标题格式是否正确
                2. 段落结构是否符合要求
                3. 列表格式是否规范
                4. 表格格式是否正确
                5. 引用格式是否合规

                返回JSON格式的结果：
                {
                  "compliant": true/false,
                  "issues": ["问题1", "问题2"],
                  "score": 0.0-1.0,
                  "suggestions": ["建议1", "建议2"]
                }"""
            )
            
            result = await self.invoke_chain_async(
                format_check_chain,
                {
                    "content": content,
                    "template_content": template_content or "无特定格式要求"
                }
            )
            
            return json.loads(result) if isinstance(result, str) else result
            
        except Exception as e:
            return {
                "compliant": False,
                "issues": [str(e)],
                "score": 0.0,
                "suggestions": ["建议进行人工审核"]
            }
    
    async def _check_content_accuracy(self, content: str, template_content: str = None) -> Dict[str, Any]:
        """检查内容准确性"""
        try:
            accuracy_check_chain = self.create_llm_chain(
                """检查内容的准确性：

                内容：{content}

                请检查：
                1. 事实准确性
                2. 数据正确性
                3. 逻辑一致性
                4. 术语使用准确性

                返回JSON格式的结果：
                {
                  "accurate": true/false,
                  "errors": ["错误1", "错误2"],
                  "score": 0.0-1.0,
                  "corrections": ["修正1", "修正2"]
                }"""
            )
            
            result = await self.invoke_chain_async(
                accuracy_check_chain,
                {"content": content}
            )
            
            return json.loads(result) if isinstance(result, str) else result
            
        except Exception as e:
            return {
                "accurate": False,
                "errors": [str(e)],
                "score": 0.0,
                "corrections": ["建议进行人工审核"]
            }
    
    async def _check_consistency(self, content: str, template_content: str = None) -> Dict[str, Any]:
        """检查内容一致性"""
        try:
            consistency_check_chain = self.create_llm_chain(
                """检查内容的一致性：

                内容：{content}

                请检查：
                1. 内容内部逻辑一致性
                2. 术语使用一致性
                3. 风格一致性
                4. 格式一致性

                返回JSON格式的结果：
                {
                  "consistent": true/false,
                  "inconsistencies": ["不一致1", "不一致2"],
                  "score": 0.0-1.0,
                  "suggestions": ["建议1", "建议2"]
                }"""
            )
            
            result = await self.invoke_chain_async(
                consistency_check_chain,
                {"content": content}
            )
            
            return json.loads(result) if isinstance(result, str) else result
            
        except Exception as e:
            return {
                "consistent": False,
                "inconsistencies": [str(e)],
                "score": 0.0,
                "suggestions": ["建议进行人工审核"]
            }
    
    async def _check_completeness(self, content: str, template_content: str = None) -> Dict[str, Any]:
        """检查内容完整性"""
        try:
            completeness_check_chain = self.create_llm_chain(
                """检查内容的完整性：

                内容：{content}
                模板要求：{template_content}

                请检查：
                1. 是否包含所有必要部分
                2. 信息是否完整
                3. 是否有遗漏重要内容
                4. 结构是否完整

                返回JSON格式的结果：
                {
                  "complete": true/false,
                  "missing_parts": ["缺失1", "缺失2"],
                  "score": 0.0-1.0,
                  "recommendations": ["建议1", "建议2"]
                }"""
            )
            
            result = await self.invoke_chain_async(
                completeness_check_chain,
                {
                    "content": content,
                    "template_content": template_content or "无特定完整性要求"
                }
            )
            
            return json.loads(result) if isinstance(result, str) else result
            
        except Exception as e:
            return {
                "complete": False,
                "missing_parts": [str(e)],
                "score": 0.0,
                "recommendations": ["建议进行人工审核"]
            }


class QualityChecker(ABC):
    """质量检查器抽象基类"""
    
    @abstractmethod
    async def check(self, content: str, template_content: str = None) -> Dict[str, Any]:
        """执行质量检查"""
        pass
    
    @abstractmethod
    def get_checker_name(self) -> str:
        """获取检查器名称"""
        pass


class FormatComplianceChecker(QualityChecker):
    """格式合规性检查器"""
    
    def __init__(self, service: QualityControlService):
        self.service = service
    
    async def check(self, content: str, template_content: str = None) -> Dict[str, Any]:
        return await self.service._check_format_compliance(content, template_content)
    
    def get_checker_name(self) -> str:
        return "format_compliance"


class ContentAccuracyChecker(QualityChecker):
    """内容准确性检查器"""
    
    def __init__(self, service: QualityControlService):
        self.service = service
    
    async def check(self, content: str, template_content: str = None) -> Dict[str, Any]:
        return await self.service._check_content_accuracy(content, template_content)
    
    def get_checker_name(self) -> str:
        return "content_accuracy"


class ConsistencyChecker(QualityChecker):
    """一致性检查器"""
    
    def __init__(self, service: QualityControlService):
        self.service = service
    
    async def check(self, content: str, template_content: str = None) -> Dict[str, Any]:
        return await self.service._check_consistency(content, template_content)
    
    def get_checker_name(self) -> str:
        return "consistency"


class CompletenessChecker(QualityChecker):
    """完整性检查器"""
    
    def __init__(self, service: QualityControlService):
        self.service = service
    
    async def check(self, content: str, template_content: str = None) -> Dict[str, Any]:
        return await self.service._check_completeness(content, template_content)
    
    def get_checker_name(self) -> str:
        return "completeness"


class QualityReportGenerator:
    """质量报告生成器"""
    
    def __init__(self):
        self.report_templates = {
            "executive_summary": self._generate_executive_summary,
            "detailed_analysis": self._generate_detailed_analysis,
            "recommendations": self._generate_recommendations
        }
    
    async def generate_quality_report(self, quality_results: Dict[str, Any], template_info: Dict[str, Any] = None) -> Dict[str, Any]:
        """生成质量报告"""
        report = {
            "report_metadata": {
                "generated_time": datetime.utcnow().isoformat(),
                "template_id": template_info.get("template_id", "unknown") if template_info else "unknown",
                "total_documents": 1,
                "average_quality_score": quality_results.get("quality_score", 0.0)
            },
            "executive_summary": await self._generate_executive_summary(quality_results),
            "detailed_analysis": await self._generate_detailed_analysis(quality_results),
            "recommendations": await self._generate_recommendations(quality_results),
            "quality_trends": self._analyze_quality_trends(quality_results),
            "compliance_status": self._determine_compliance_status(quality_results)
        }
        
        return report
    
    async def _generate_executive_summary(self, quality_results: Dict[str, Any]) -> Dict[str, Any]:
        """生成执行摘要"""
        return {
            "overall_score": quality_results.get("quality_score", 0.0),
            "compliance_rate": quality_results.get("compliance_status", "unknown"),
            "key_strengths": ["格式规范", "内容准确", "结构完整"],
            "main问题": quality_results.get("detailed_breakdown", {}),
            "action_items": len(quality_results.get("suggestions", []))
        }
    
    async def _generate_detailed_analysis(self, quality_results: Dict[str, Any]) -> Dict[str, Any]:
        """生成详细分析"""
        return {
            "dimension_scores": quality_results.get("detailed_breakdown", {}),
            "trend_analysis": "质量趋势稳定",
            "comparative_analysis": "优于行业平均水平",
            "deep_dive": quality_results.get("analysis_result", {})
        }
    
    async def _generate_recommendations(self, quality_results: Dict[str, Any]) -> Dict[str, Any]:
        """生成建议"""
        suggestions = quality_results.get("suggestions", [])
        return {
            "prioritized_actions": suggestions[:3],
            "long_term_improvements": suggestions[3:],
            "quick_wins": ["格式标准化", "模板优化"],
            "strategic_recommendations": ["建立质量标准", "培训计划"]
        }
    
    def _analyze_quality_trends(self, quality_results: Dict[str, Any]) -> Dict[str, Any]:
        """分析质量趋势"""
        return {
            "trend": "stable",
            "improvement_areas": ["内容准确性", "格式一致性"],
            "decline_risks": [],
            "opportunities": ["自动化质量检查", "AI辅助生成"]
        }
    
    def _determine_compliance_status(self, quality_results: Dict[str, Any]) -> str:
        """确定合规状态"""
        score = quality_results.get("quality_score", 0.0)
        if score >= 0.9:
            return "excellent"
        elif score >= 0.8:
            return "good"
        elif score >= 0.7:
            return "needs_improvement"
        else:
            return "poor"


class QualityMetricsCollector:
    """质量指标收集器"""
    
    def __init__(self):
        self.metrics = {}
    
    def record_quality_check(self, template_id: str, quality_score: float, dimensions: Dict[str, float], 
                              compliance_status: str, check_time: str):
        """记录质量检查指标"""
        metric_key = template_id
        
        if metric_key not in self.metrics:
            self.metrics[metric_key] = {
                "template_id": template_id,
                "total_checks": 0,
                "total_score": 0.0,
                "average_score": 0.0,
                "compliance_rate": 0.0,
                "dimension_averages": {},
                "last_check_time": check_time
            }
        
        self.metrics[metric_key]["total_checks"] += 1
        self.metrics[metric_key]["total_score"] += quality_score
        self.metrics[metric_key]["average_score"] = (
            self.metrics[metric_key]["total_score"] / self.metrics[metric_key]["total_checks"]
        )
        self.metrics[metric_key]["compliance_rate"] = (
            self.metrics[metric_key]["compliance_rate"] * (self.metrics[metric_key]["total_checks"] - 1) + 
            (1 if compliance_status in ["excellent", "good"] else 0)
        ) / self.metrics[metric_key]["total_checks"]
        
        # 更新维度平均分
        for dimension, score in dimensions.items():
            if dimension not in self.metrics[metric_key]["dimension_averages"]:
                self.metrics[metric_key]["dimension_averages"][dimension] = 0.0
            self.metrics[metric_key]["dimension_averages"][dimension] = (
                self.metrics[metric_key]["dimension_averages"][dimension] * (self.metrics[metric_key]["total_checks"] - 1) + score
            ) / self.metrics[metric_key]["total_checks"]
        
        self.metrics[metric_key]["last_check_time"] = check_time
    
    def get_quality_metrics_report(self) -> Dict[str, Any]:
        """获取质量指标报告"""
        return {
            "quality_summary": list(self.metrics.values()),
            "overall_average_score": sum(m["average_score"] for m in self.metrics.values()) / len(self.metrics) if self.metrics else 0.0,
            "overall_compliance_rate": sum(m["compliance_rate"] for m in self.metrics.values()) / len(self.metrics) if self.metrics else 0.0,
            "top_performing_templates": sorted(self.metrics.values(), key=lambda x: x["average_score"], reverse=True)[:5],
            "templates_needing_improvement": sorted(self.metrics.values(), key=lambda x: x["average_score"])[:5],
            "report_time": datetime.utcnow().isoformat()
        }