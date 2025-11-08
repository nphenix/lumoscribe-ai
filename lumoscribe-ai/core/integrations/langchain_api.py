"""
LangChain API 增强服务 - 提供AI增强的模板处理能力
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import asyncio

from .langchain import BaseLumoscribeRunnable, DynamicModelRouter, create_simple_chain


class EnhancedTemplateAIService:
    """增强的模板AI服务 - 集成LangChain 1.0能力"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.model_router = DynamicModelRouter()
        
    async def parallel_process_template(self, template_content: str) -> Dict[str, Any]:
        """并行处理模板内容"""
        try:
            # 创建并行处理链
            analysis_chain = create_simple_chain(
                "分析以下模板的结构和内容：{template_content}",
                self.model_router.get_current_model()
            )
            
            placeholder_chain = create_simple_chain(
                "提取以下模板中的所有占位符：{template_content}",
                self.model_router.get_current_model()
            )
            
            rule_chain = create_simple_chain(
                "提取以下模板中的格式规则：{template_content}",
                self.model_router.get_current_model()
            )
            
            suggestion_chain = create_simple_chain(
                "为以下模板提供优化建议：{template_content}",
                self.model_router.get_current_model()
            )
            
            # 并行执行
            tasks = [
                self._invoke_chain_async(analysis_chain, {"template_content": template_content}),
                self._invoke_chain_async(placeholder_chain, {"template_content": template_content}),
                self._invoke_chain_async(rule_chain, {"template_content": template_content}),
                self._invoke_chain_async(suggestion_chain, {"template_content": template_content})
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            return {
                "analysis": results[0] if not isinstance(results[0], Exception) else "",
                "placeholders": results[1] if not isinstance(results[1], Exception) else "",
                "rules": results[2] if not isinstance(results[2], Exception) else "",
                "suggestions": self._parse_suggestions(results[3]) if not isinstance(results[3], Exception) else [],
                "confidence": 0.95,
                "processing_time": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"并行处理模板失败: {e}")
            return {
                "analysis": "",
                "placeholders": "",
                "rules": "",
                "suggestions": [],
                "confidence": 0.0,
                "processing_time": datetime.utcnow().isoformat(),
                "error": str(e)
            }
    
    async def _invoke_chain_async(self, chain, inputs: Dict[str, Any]) -> str:
        """异步调用链"""
        try:
            if hasattr(chain, 'ainvoke'):
                return await chain.ainvoke(inputs)
            else:
                # 如果不支持异步，使用同步方法
                return chain.invoke(inputs)
        except Exception as e:
            self.logger.error(f"链调用失败: {e}")
            raise
    
    def _parse_suggestions(self, suggestions_text: str) -> List[str]:
        """解析建议文本"""
        if not suggestions_text:
            return []
        
        # 简单的文本分割，按行分割建议
        suggestions = []
        lines = suggestions_text.split('\n')
        for line in lines:
            line = line.strip()
            if line and not line.startswith('#'):
                suggestions.append(line)
        
        return suggestions[:5]  # 最多返回5个建议
    
    async def analyze_template_quality(self, template_content: str) -> Dict[str, Any]:
        """分析模板质量"""
        try:
            quality_chain = create_simple_chain(
                """分析以下模板的质量，包括：
                1. 结构完整性
                2. 占位符合理性
                3. 格式规范性
                4. 可读性
                
                模板内容：{template_content}
                
                请给出1-10分的评分和具体建议。""",
                self.model_router.get_current_model()
            )
            
            result = await self._invoke_chain_async(quality_chain, {"template_content": template_content})
            
            return {
                "quality_score": self._extract_score(result),
                "analysis": result,
                "recommendations": self._extract_recommendations(result),
                "analyzed_at": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"模板质量分析失败: {e}")
            return {
                "quality_score": 5.0,
                "analysis": f"分析失败: {str(e)}",
                "recommendations": [],
                "analyzed_at": datetime.utcnow().isoformat()
            }
    
    def _extract_score(self, analysis_text: str) -> float:
        """从分析文本中提取分数"""
        try:
            import re
            # 查找数字分数
            match = re.search(r'(\d+(?:\.\d+)?)\s*分', analysis_text)
            if match:
                return float(match.group(1))
            return 7.0  # 默认分数
        except:
            return 7.0
    
    def _extract_recommendations(self, analysis_text: str) -> List[str]:
        """从分析文本中提取建议"""
        recommendations = []
        lines = analysis_text.split('\n')
        for line in lines:
            line = line.strip()
            if line and ('建议' in line or '推荐' in line or '改进' in line):
                recommendations.append(line)
        return recommendations[:3]  # 最多返回3个建议


class TemplateAIService:
    """模板AI服务 - 兼容性类"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.enhanced_service = EnhancedTemplateAIService()
    
    async def analyze_template(self, template_content: str) -> Dict[str, Any]:
        """分析模板内容"""
        return await self.enhanced_service.parallel_process_template(template_content)
    
    async def extract_placeholders(self, template_content: str) -> List[str]:
        """提取占位符"""
        result = await self.enhanced_service.parallel_process_template(template_content)
        placeholders_text = result.get("placeholders", "")
        
        # 简单解析占位符
        placeholders = []
        import re
        matches = re.findall(r'\{(\w+)\}', placeholders_text)
        for match in matches:
            placeholders.append(match)
        
        return placeholders
    
    async def generate_suggestions(self, template_content: str) -> List[str]:
        """生成建议"""
        result = await self.enhanced_service.parallel_process_template(template_content)
        return result.get("suggestions", [])