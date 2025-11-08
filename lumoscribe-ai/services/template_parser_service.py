"""
模板解析服务 - 深度集成Phase 2数据模型、Phase 3 AI能力 + LangChain 1.0 LCEL
提供模板文件上传、解析、占位符识别、规则提取等核心功能
"""

from typing import List, Dict, Optional, Any
import logging
import json
from datetime import datetime
from abc import ABC, abstractmethod

# Phase 1基础设施集成
from core.base_service import BaseService, ServiceResult
from core.service_communication import ServiceCommunication

# Phase 2数据模型集成
from core.models.template_models import TemplateMeta, Placeholder, RuleLibrary

# Phase 3 AI能力集成
from core.integrations.langchain_api import EnhancedTemplateAIService

# LangChain 1.0 LCEL集成
from langchain_core.runnables import RunnableParallel, RunnableLambda, RunnablePassthrough


class TemplateParserService(BaseService):
    """模板解析服务 - 深度集成Phase 2数据模型、Phase 3 AI能力 + LangChain 1.0 LCEL"""
    
    def __init__(self, service_communication: ServiceCommunication = None):
        super().__init__()
        
        # 集成Phase 3的EnhancedTemplateAIService
        self.ai_service = EnhancedTemplateAIService()
        
        # 集成Phase 2的数据库模型
        self.template_model = TemplateMeta
        self.placeholder_model = Placeholder
        self.rule_model = RuleLibrary
        
        # 服务通信
        self.service_communication = service_communication
        
        # 文件格式处理器
        self.format_processors = {
            'docx': self._process_docx,
            'pdf': self._process_pdf,
            'md': self._process_markdown,
            'txt': self._process_text
        }
    
    async def _process_docx(self, file_content: bytes) -> Dict[str, Any]:
        """处理DOCX文件"""
        processor = DOCXProcessor()
        return await processor.process(file_content)
    
    async def _process_pdf(self, file_content: bytes) -> Dict[str, Any]:
        """处理PDF文件"""
        processor = PDFProcessor()
        return await processor.process(file_content)
    
    async def _process_markdown(self, file_content: bytes) -> Dict[str, Any]:
        """处理Markdown文件"""
        processor = MarkdownProcessor()
        return await processor.process(file_content)
    
    async def _process_text(self, file_content: bytes) -> Dict[str, Any]:
        """处理文本文件"""
        processor = TextProcessor()
        return await processor.process(file_content)
    
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理模板解析的核心业务逻辑"""
        try:
            # 验证必需字段
            await self._validate_required_fields(input_data, ['template_content', 'template_id'])
            
            template_content = input_data['template_content']
            template_id = input_data['template_id']
            file_format = input_data.get('file_format', 'txt')
            
            # 检查缓存
            cache_key = f"template_parse:{template_id}:{hash(template_content[:100])}"
            cached_result = await self.get_cached_result(cache_key)
            if cached_result:
                return ServiceResult(
                    success=True,
                    data=cached_result,
                    metadata={"source": "cache", "template_id": template_id}
                ).to_dict()
            
            # 使用AI增强的模板解析
            result = await self.parse_template_with_ai(template_content, template_id)
            
            # 缓存结果
            await self.set_cached_result(cache_key, result, ttl=7200)  # 2小时缓存
            
            # 发布模板解析完成事件
            if self.service_communication:
                await self.service_communication.publish_template_event(
                    "parsed", template_id, {"status": "completed", "result": result}
                )
            
            return ServiceResult(
                success=True,
                data=result,
                metadata={"source": "ai_processing", "template_id": template_id}
            ).to_dict()
            
        except Exception as e:
            if self.service_communication:
                await self.service_communication.publish_template_event(
                    "parse_failed", input_data.get('template_id', 'unknown'), 
                    {"status": "failed", "error": str(e)}
                )
            raise
    
    async def parse_template_with_ai(self, template_content: str, template_id: str) -> Dict[str, Any]:
        """使用AI增强的模板解析（集成Phase 3并行处理能力 + LangChain 1.0 LCEL）"""
        try:
            # 使用LangChain 1.0 LCEL创建模板分析链
            template_analysis_chain = self.create_llm_chain(
                "分析以下模板内容并提取关键信息，包括结构、占位符、规则等：{template_content}"
            )
            
            # 使用Phase 3的EnhancedTemplateAIService进行并行处理
            parallel_result = await self.ai_service.parallel_process_template(template_content)
            
            # 使用LCEL链进行补充分析
            lcel_analysis = await self.invoke_chain_async(
                template_analysis_chain,
                {"template_content": template_content}
            )
            
            # 提取Phase 2数据模型所需的数据结构
            template_data = {
                "template_id": template_id,
                "template_structure": parallel_result.get("analysis", {}),
                "placeholders": await self._extract_placeholders(parallel_result.get("placeholders", "")),
                "rules": await self._extract_rules(parallel_result.get("rules", "")),
                "ai_suggestions": parallel_result.get("suggestions", []),
                "lcel_analysis": lcel_analysis,
                "processing_metadata": {
                    "ai_model": self.get_model_info()["provider"],
                    "processing_time": datetime.utcnow().isoformat(),
                    "confidence_score": parallel_result.get("confidence", 0.95)
                }
            }
            
            return template_data
            
        except Exception as e:
            self.logger.error(f"AI模板解析失败: {e}")
            from core.exceptions.base import LumoscribeException
            raise LumoscribeException(f"AI模板解析失败: {e}")
    
    async def _extract_placeholders(self, placeholder_text: str) -> List[Dict[str, Any]]:
        """从AI分析结果中提取占位符（集成Phase 2 Placeholder模型 + LangChain 1.0）"""
        if not placeholder_text.strip():
            return []
        
        try:
            # 使用LangChain 1.0 LCEL创建占位符提取链
            placeholder_chain = self.create_llm_chain(
                """从以下文本中提取占位符信息，返回JSON格式：
                {{
                  "placeholders": [
                    {{
                      "field_name": "字段名",
                      "field_type": "字段类型",
                      "constraints": "约束条件",
                      "default_value": "默认值",
                      "description": "描述"
                    }}
                  ]
                }}
                
                文本内容：{placeholder_text}"""
            )
            
            # 使用LCEL链进行占位符提取
            extracted_data = await self.invoke_chain_async(
                placeholder_chain,
                {"placeholder_text": placeholder_text}
            )
            
            # 解析AI生成的占位符信息
            try:
                placeholders_data = json.loads(extracted_data)
                placeholders = placeholders_data.get("placeholders", [])
            except json.JSONDecodeError:
                # 如果JSON解析失败，使用简单解析
                placeholders = self._parse_placeholders_simple(placeholder_text)
            
            # 验证和标准化占位符数据
            validated_placeholders = []
            for placeholder in placeholders:
                if isinstance(placeholder, dict) and 'field_name' in placeholder:
                    validated_placeholder = {
                        "field_name": placeholder.get("field_name", ""),
                        "field_type": placeholder.get("field_type", "string"),
                        "constraints": placeholder.get("constraints", ""),
                        "default_value": placeholder.get("default_value", ""),
                        "description": placeholder.get("description", ""),
                        "ai_suggestion_enabled": True,
                        "ai_context": placeholder.get("ai_context", "")
                    }
                    validated_placeholders.append(validated_placeholder)
            
            return validated_placeholders
            
        except Exception as e:
            self.logger.error(f"占位符提取失败: {e}")
            return []
    
    async def _extract_rules(self, rules_text: str) -> List[Dict[str, Any]]:
        """从AI分析结果中提取规则（集成Phase 2 RuleLibrary模型 + LangChain 1.0）"""
        if not rules_text.strip():
            return []
        
        try:
            # 使用LangChain 1.0 LCEL创建规则提取链
            rule_chain = self.create_llm_chain(
                """从以下文本中提取规则信息，返回JSON格式：
                {{
                  "rules": [
                    {{
                      "rule_type": "规则类型",
                      "rule_expression": "规则表达式",
                      "priority": "优先级",
                      "description": "描述"
                    }}
                  ]
                }}
                
                文本内容：{rules_text}"""
            )
            
            # 使用LCEL链进行规则提取
            extracted_rules = await self.invoke_chain_async(
                rule_chain,
                {"rules_text": rules_text}
            )
            
            # 解析AI生成的规则信息
            try:
                rules_data = json.loads(extracted_rules)
                rules = rules_data.get("rules", [])
            except json.JSONDecodeError:
                # 如果JSON解析失败，使用简单解析
                rules = self._parse_rules_simple(rules_text)
            
            # 验证和标准化规则数据
            validated_rules = []
            for rule in rules:
                if isinstance(rule, dict) and 'rule_type' in rule and 'rule_expression' in rule:
                    validated_rule = {
                        "rule_type": rule.get("rule_type", ""),
                        "rule_expression": rule.get("rule_expression", ""),
                        "priority": rule.get("priority", 5),
                        "description": rule.get("description", ""),
                        "ai_generated": True
                    }
                    validated_rules.append(validated_rule)
            
            return validated_rules
            
        except Exception as e:
            self.logger.error(f"规则提取失败: {e}")
            return []
    
    def _parse_placeholders_simple(self, placeholder_text: str) -> List[Dict[str, Any]]:
        """简单解析占位符（备用方案）"""
        placeholders = []
        lines = placeholder_text.split('\n')
        
        for line in lines:
            line = line.strip()
            if line and not line.startswith('#') and ':' in line:
                try:
                    field_name, field_info = line.split(':', 1)
                    placeholders.append({
                        "field_name": field_name.strip(),
                        "field_type": "string",
                        "constraints": field_info.strip(),
                        "default_value": "",
                        "description": "",
                        "ai_suggestion_enabled": False,
                        "ai_context": ""
                    })
                except:
                    continue
        
        return placeholders
    
    def _parse_rules_simple(self, rules_text: str) -> List[Dict[str, Any]]:
        """简单解析规则（备用方案）"""
        rules = []
        lines = rules_text.split('\n')
        
        for line in lines:
            line = line.strip()
            if line and not line.startswith('#') and ':' in line:
                try:
                    rule_type, rule_expression = line.split(':', 1)
                    rules.append({
                        "rule_type": rule_type.strip(),
                        "rule_expression": rule_expression.strip(),
                        "priority": 5,
                        "description": "",
                        "ai_generated": False
                    })
                except:
                    continue
        
        return rules
    
    async def create_template_processing_pipeline(self):
        """创建模板处理流水线（LangChain 1.0并行处理）"""
        # 使用LangChain 1.0 RunnableParallel创建并行处理流水线
        pipeline = self.create_parallel_chain({
            "analysis": self.create_llm_chain("分析模板结构和内容：{template_content}"),
            "placeholders": self.create_llm_chain("提取所有占位符信息：{template_content}"),
            "rules": self.create_llm_chain("提取格式和业务规则：{template_content}"),
            "suggestions": self.create_llm_chain("提供模板优化建议：{template_content}")
        })
        
        return pipeline
    
    async def validate_template_structure(self, template_data: Dict[str, Any]) -> Dict[str, Any]:
        """验证模板结构的完整性和一致性"""
        try:
            validation_results = []
            
            # 检查基本结构
            required_fields = ['template_id', 'template_structure']
            for field in required_fields:
                if field not in template_data:
                    validation_results.append({
                        "field": field,
                        "status": "error",
                        "message": f"缺少必需字段: {field}"
                    })
            
            # 检查占位符格式
            placeholders = template_data.get('placeholders', [])
            for i, placeholder in enumerate(placeholders):
                if not isinstance(placeholder, dict) or 'field_name' not in placeholder:
                    validation_results.append({
                        "field": f"placeholders[{i}]",
                        "status": "error",
                        "message": "占位符格式错误"
                    })
            
            # 检查规则格式
            rules = template_data.get('rules', [])
            for i, rule in enumerate(rules):
                if not isinstance(rule, dict) or 'rule_type' not in rule or 'rule_expression' not in rule:
                    validation_results.append({
                        "field": f"rules[{i}]",
                        "status": "error",
                        "message": "规则格式错误"
                    })
            
            # 返回验证结果
            return {
                "valid": len(validation_results) == 0,
                "errors": [r for r in validation_results if r["status"] == "error"],
                "warnings": [r for r in validation_results if r["status"] == "warning"],
                "total_fields": len(template_data),
                "validation_time": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "valid": False,
                "errors": [{"field": "general", "status": "error", "message": str(e)}],
                "warnings": [],
                "validation_time": datetime.utcnow().isoformat()
            }


class TemplateFormatProcessor(ABC):
    """模板格式处理器抽象基类"""
    
    @abstractmethod
    async def process(self, file_content: bytes) -> Dict[str, Any]:
        """处理特定格式的模板文件"""
        pass
    
    @abstractmethod
    def can_handle(self, file_format: str) -> bool:
        """判断是否能处理该格式"""
        pass


class DOCXProcessor(TemplateFormatProcessor):
    """DOCX格式处理器"""
    
    async def process(self, file_content: bytes) -> Dict[str, Any]:
        # TODO: 实现DOCX文件处理
        # 使用python-docx库解析DOCX文件
        return {
            "content": "DOCX content",
            "structure": {},
            "placeholders": [],
            "format": "docx"
        }
    
    def can_handle(self, file_format: str) -> bool:
        return file_format.lower() == 'docx'


class PDFProcessor(TemplateFormatProcessor):
    """PDF格式处理器"""
    
    async def process(self, file_content: bytes) -> Dict[str, Any]:
        # TODO: 实现PDF文件处理
        # 使用PyPDF2或pdfminer库解析PDF文件
        return {
            "content": "PDF content",
            "structure": {},
            "placeholders": [],
            "format": "pdf"
        }
    
    def can_handle(self, file_format: str) -> bool:
        return file_format.lower() == 'pdf'


class MarkdownProcessor(TemplateFormatProcessor):
    """Markdown格式处理器"""
    
    async def process(self, file_content: bytes) -> Dict[str, Any]:
        # TODO: 实现Markdown文件处理
        # 使用markdown库解析Markdown文件
        content = file_content.decode('utf-8')
        return {
            "content": content,
            "structure": {},
            "placeholders": [],
            "format": "md"
        }
    
    def can_handle(self, file_format: str) -> bool:
        return file_format.lower() in ['md', 'markdown']


class TextProcessor(TemplateFormatProcessor):
    """纯文本格式处理器"""
    
    async def process(self, file_content: bytes) -> Dict[str, Any]:
        content = file_content.decode('utf-8')
        return {
            "content": content,
            "structure": {},
            "placeholders": [],
            "format": "txt"
        }
    
    def can_handle(self, file_format: str) -> bool:
        return file_format.lower() == 'txt'
    
    async def _validate_required_fields(self, data: Dict[str, Any], required_fields: List[str]):
        """验证必需字段"""
        for field in required_fields:
            if field not in data:
                raise ValueError(f"缺少必需字段: {field}")