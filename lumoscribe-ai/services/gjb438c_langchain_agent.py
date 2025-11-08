#!/usr/bin/env python3
"""
GJB438C LangChain 1.0代理集成模块
实现多模型协作（GLM-4 + KAT）的智能分析系统
"""

import json
import logging
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
from enum import Enum

# LangChain 1.0核心组件
try:
    from langchain.agents import create_agent
    from langchain.tools import tool
    from langchain.messages import HumanMessage, AIMessage, SystemMessage
    LANGCHAIN_CORE_AVAILABLE = True
except ImportError as e:
    LANGCHAIN_CORE_AVAILABLE = False
    logging.warning(f"LangChain Core不可用，代理功能将受限: {e}")

# 模型集成
from core.integrations.langchain import DynamicModelRouter, create_chat_model
from core.config import settings

# 数据模型
from core.models.gjb438c_models import (
    TemplateField, DocumentElement, FieldType, ValidationRule,
    FieldConstraint, ConstraintType
)

# 异常处理
from core.exceptions.base import LumoscribeException


class AgentType(str, Enum):
    """代理类型枚举"""
    GENERAL_ANALYZER = "general_analyzer"  # 通用分析代理（GLM-4）
    CODE_ANALYZER = "code_analyzer"        # 代码分析代理（KAT）
    FIELD_EXTRACTOR = "field_extractor"    # 字段提取代理
    VALIDATION_CHECKER = "validation_checker"  # 验证检查代理
    COMPLIANCE_AUDITOR = "compliance_auditor"  # 合规性审计代理


class GJB438CLangChainAgent:
    """
    GJB438C LangChain 1.0代理集成
    
    功能特性：
    1. 多模型协作（GLM-4通用推理 + KAT代码解析）
    2. 专业化代理分工
    3. 结构化输出处理
    4. 中间件系统集成
    5. 错误处理和回退机制
    """
    
    def __init__(self):
        """初始化LangChain代理系统"""
        self.logger = logging.getLogger(__name__)
        
        if not LANGCHAIN_CORE_AVAILABLE:
            raise LumoscribeException("LangChain Core不可用，无法初始化代理系统")
        
        # 模型路由器
        self.model_router = DynamicModelRouter()
        
        # 代理配置
        self.agent_configs = {
            AgentType.GENERAL_ANALYZER: {
                "model_provider": "zhipu",  # GLM-4
                "model_name": settings.ZHIPU_MODEL,
                "system_prompt": """你是GJB438C标准文档分析专家，专门负责：
1. 分析文档结构和内容
2. 识别文档类型和用途
3. 评估文档完整性
4. 提供优化建议

请基于GJB438C标准进行分析，确保分析结果的准确性和专业性。"""
            },
            AgentType.CODE_ANALYZER: {
                "model_provider": "kat",  # KAT模型
                "model_name": settings.KAT_MODEL,
                "system_prompt": """你是代码和技术文档分析专家，专门负责：
1. 分析代码片段和技术规范
2. 识别技术术语和专业概念
3. 验证技术文档的准确性
4. 提取技术参数和约束条件

请基于技术标准进行分析，确保技术内容的准确性。"""
            },
            AgentType.FIELD_EXTRACTOR: {
                "model_provider": "zhipu",
                "model_name": settings.ZHIPU_MODEL,
                "system_prompt": """你是字段提取专家，专门负责：
1. 识别文档中的占位符和字段
2. 分析字段类型和约束条件
3. 提取字段验证规则
4. 确定字段之间的关系

请准确识别所有字段，并提供详细的字段信息。"""
            },
            AgentType.VALIDATION_CHECKER: {
                "model_provider": "zhipu",
                "model_name": settings.ZHIPU_MODEL,
                "system_prompt": """你是验证规则专家，专门负责：
1. 检查字段验证规则的完整性
2. 验证约束条件的合理性
3. 识别潜在的验证冲突
4. 提供验证规则优化建议

请确保所有验证规则都是有效和合理的。"""
            },
            AgentType.COMPLIANCE_AUDITOR: {
                "model_provider": "zhipu",
                "model_name": settings.ZHIPU_MODEL,
                "system_prompt": """你是GJB438C合规性审计专家，专门负责：
1. 检查文档是否符合GJB438C标准
2. 识别合规性问题和风险
3. 提供合规性改进建议
4. 生成合规性评估报告

请严格按照GJB438C标准进行审计。"""
            }
        }
        
        # 初始化代理
        self.agents = {}
        self._initialize_agents()
        
        # 创建工具
        self.tools = self._create_tools()
        
        self.logger.info("GJB438C LangChain代理系统初始化完成")
    
    def _initialize_agents(self):
        """初始化所有代理"""
        try:
            for agent_type, config in self.agent_configs.items():
                # 创建模型
                model = self._create_model_for_agent(config)
                
                # 创建代理 - LangChain 1.0简化了代理创建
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
            raise LumoscribeException(f"代理初始化失败: {e}")
    
    def _create_model_for_agent(self, config: Dict[str, Any]):
        """为特定代理创建模型"""
        provider = config["model_provider"]
        model_name = config["model_name"]
        
        if provider == "zhipu":
            # 创建GLM-4模型
            return create_chat_model(
                provider="openai",  # 使用OpenAI兼容接口
                model_config={
                    "model": model_name,
                    "api_key": settings.ZHIPU_API_KEY,
                    "api_base": settings.ZHIPU_API_BASE,
                    "temperature": 0.3,  # 较低温度确保准确性
                    "max_tokens": 4096
                }
            )
        elif provider == "kat":
            # 创建KAT模型
            return create_chat_model(
                provider="openai",  # 使用OpenAI兼容接口
                model_config={
                    "model": model_name,
                    "api_key": settings.KAT_API_KEY,
                    "api_base": settings.KAT_API_BASE,
                    "temperature": 0.2,  # 更低温度确保技术准确性
                    "max_tokens": 4096
                }
            )
        else:
            # 使用默认模型
            return self.model_router.get_current_model()
    
    def _get_tools_for_agent(self, agent_type: AgentType) -> List:
        """获取特定代理的工具"""
        all_tools = self._create_tools()
        
        # 根据代理类型返回相应工具
        if agent_type == AgentType.FIELD_EXTRACTOR:
            return [
                all_tools["extract_fields"],
                all_tools["validate_field_type"],
                all_tools["create_field_constraint"]
            ]
        elif agent_type == AgentType.VALIDATION_CHECKER:
            return [
                all_tools["check_validation_rule"],
                all_tools["validate_constraints"],
                all_tools["suggest_improvements"]
            ]
        elif agent_type == AgentType.CODE_ANALYZER:
            return [
                all_tools["analyze_code"],
                all_tools["extract_technical_terms"],
                all_tools["validate_technical_content"]
            ]
        elif agent_type == AgentType.COMPLIANCE_AUDITOR:
            return [
                all_tools["check_gjb438c_compliance"],
                all_tools["audit_document_structure"],
                all_tools["generate_compliance_report"]
            ]
        else:  # GENERAL_ANALYZER
            return [
                all_tools["analyze_document"],
                all_tools["extract_metadata"],
                all_tools["assess_quality"]
            ]
    
    def _create_tools(self) -> Dict[str, Any]:
        """创建代理工具"""
        tools = {}
        
        @tool
        def extract_fields(text: str) -> str:
            """从文本中提取字段信息"""
            try:
                import re
                
                # 常见字段模式
                patterns = [
                    r'\{([^}]+)\}',           # {字段}
                    r'\{\{([^}]+)\}\}',       # {{字段}}
                    r'\$([A-Za-z_][A-Za-z0-9_]*)\$',  # $字段$
                    r'[XX]+',                 # XXX
                    r'____+',                 # 下划线
                    r'【([^】]+)】',           # 【字段】
                ]
                
                fields = []
                for pattern in patterns:
                    matches = re.finditer(pattern, text)
                    for match in matches:
                        field_name = match.group(1) if match.groups() else match.group(0)
                        if field_name and len(field_name.strip()) > 0:
                            fields.append({
                                "name": field_name.strip(),
                                "pattern": pattern,
                                "position": match.span()
                            })
                
                return json.dumps({"fields": fields, "count": len(fields)}, ensure_ascii=False)
                
            except Exception as e:
                return json.dumps({"error": str(e)}, ensure_ascii=False)
        
        @tool
        def validate_field_type(field_name: str, field_value: str, suggested_type: str) -> str:
            """验证字段类型建议"""
            try:
                type_validators = {
                    "string": lambda x: isinstance(x, str),
                    "number": lambda x: isinstance(x, (int, float)) or (isinstance(x, str) and x.replace('.', '').isdigit()),
                    "date": lambda x: isinstance(x, str) and any(pattern in x for pattern in ["年", "月", "日", "-", "/"]),
                    "boolean": lambda x: isinstance(x, bool) or (isinstance(x, str) and x.lower() in ["true", "false", "是", "否", "1", "0"])
                }
                
                validator = type_validators.get(suggested_type.lower())
                is_valid = validator(field_value) if validator else False
                
                return json.dumps({
                    "field_name": field_name,
                    "suggested_type": suggested_type,
                    "is_valid": is_valid,
                    "confidence": 0.8 if is_valid else 0.3
                }, ensure_ascii=False)
                
            except Exception as e:
                return json.dumps({"error": str(e)}, ensure_ascii=False)
        
        @tool
        def create_field_constraint(field_name: str, constraint_type: str, constraint_value: str) -> str:
            """创建字段约束"""
            try:
                constraint = {
                    "field_name": field_name,
                    "constraint_type": constraint_type,
                    "constraint_value": constraint_value,
                    "created_at": datetime.utcnow().isoformat()
                }
                
                return json.dumps(constraint, ensure_ascii=False)
                
            except Exception as e:
                return json.dumps({"error": str(e)}, ensure_ascii=False)
        
        @tool
        def check_validation_rule(rule: str) -> str:
            """检查验证规则的有效性"""
            try:
                import re
                
                # 简单的验证规则检查
                if rule.startswith("regex:"):
                    pattern = rule[6:]  # 移除"regex:"前缀
                    try:
                        re.compile(pattern)
                        return json.dumps({"valid": True, "type": "regex"}, ensure_ascii=False)
                    except re.error:
                        return json.dumps({"valid": False, "error": "无效的正则表达式"}, ensure_ascii=False)
                elif rule.startswith("length:"):
                    parts = rule[7:].split(",")
                    if len(parts) == 2:
                        min_len, max_len = parts
                        return json.dumps({
                            "valid": True,
                            "type": "length",
                            "min_length": int(min_len),
                            "max_length": int(max_len)
                        }, ensure_ascii=False)
                
                return json.dumps({"valid": False, "error": "未知的验证规则格式"}, ensure_ascii=False)
                
            except Exception as e:
                return json.dumps({"error": str(e)}, ensure_ascii=False)
        
        @tool
        def validate_constraints(constraints: str) -> str:
            """验证约束条件的一致性"""
            try:
                constraint_list = json.loads(constraints)
                
                conflicts = []
                
                # 检查约束冲突
                for i, c1 in enumerate(constraint_list):
                    for j, c2 in enumerate(constraint_list[i+1:], i+1):
                        # 检查相互冲突的约束
                        if (c1.get("constraint_type") == "required" and 
                            c2.get("constraint_type") == "optional" and
                            c1.get("field_name") == c2.get("field_name")):
                            conflicts.append({
                                "field": c1.get("field_name"),
                                "conflict": "required vs optional",
                                "constraints": [c1, c2]
                            })
                
                return json.dumps({
                    "valid": len(conflicts) == 0,
                    "conflicts": conflicts,
                    "total_constraints": len(constraint_list)
                }, ensure_ascii=False)
                
            except Exception as e:
                return json.dumps({"error": str(e)}, ensure_ascii=False)
        
        @tool
        def suggest_improvements(field_info: str) -> str:
            """为字段提供改进建议"""
            try:
                field_data = json.loads(field_info)
                
                suggestions = []
                
                # 基于字段类型提供建议
                field_type = field_data.get("field_type", "string")
                
                if field_type == "string":
                    suggestions.extend([
                        "考虑添加长度限制",
                        "考虑添加字符集验证",
                        "考虑添加格式验证"
                    ])
                elif field_type == "number":
                    suggestions.extend([
                        "考虑添加数值范围限制",
                        "考虑添加精度要求",
                        "考虑添加单位信息"
                    ])
                elif field_type == "date":
                    suggestions.extend([
                        "考虑添加日期格式验证",
                        "考虑添加日期范围限制",
                        "考虑添加时区信息"
                    ])
                
                return json.dumps({
                    "field_name": field_data.get("field_name"),
                    "suggestions": suggestions,
                    "confidence": 0.7
                }, ensure_ascii=False)
                
            except Exception as e:
                return json.dumps({"error": str(e)}, ensure_ascii=False)
        
        @tool
        def analyze_code(code: str) -> str:
            """分析代码片段"""
            try:
                # 简单的代码分析
                analysis = {
                    "lines_count": len(code.split('\n')),
                    "has_functions": "def " in code or "function " in code,
                    "has_classes": "class " in code,
                    "has_imports": "import " in code or "#include" in code,
                    "language": "unknown"
                }
                
                # 简单的语言检测
                if "def " in code and ":" in code:
                    analysis["language"] = "python"
                elif "function " in code and "{" in code:
                    analysis["language"] = "javascript"
                elif "#include" in code:
                    analysis["language"] = "c/cpp"
                
                return json.dumps(analysis, ensure_ascii=False)
                
            except Exception as e:
                return json.dumps({"error": str(e)}, ensure_ascii=False)
        
        @tool
        def extract_technical_terms(text: str) -> str:
            """提取技术术语"""
            try:
                import re
                
                # 常见技术术语模式
                tech_patterns = [
                    r'[A-Z]{2,}',           # 缩写词
                    r'\w+\.\w+',            # 版本号
                    r'\d+\.\d+\.\d+',        # 版本号
                    r'[a-zA-Z]+\d+',         # 型号
                ]
                
                terms = []
                for pattern in tech_patterns:
                    matches = re.findall(pattern, text)
                    terms.extend(matches)
                
                # 去重并计数
                unique_terms = list(set(terms))
                
                return json.dumps({
                    "technical_terms": unique_terms,
                    "total_count": len(unique_terms),
                    "confidence": 0.6
                }, ensure_ascii=False)
                
            except Exception as e:
                return json.dumps({"error": str(e)}, ensure_ascii=False)
        
        @tool
        def validate_technical_content(content: str) -> str:
            """验证技术内容的准确性"""
            try:
                validation_result = {
                    "has_technical_terms": False,
                    "has_specifications": False,
                    "has_parameters": False,
                    "quality_score": 0.5
                }
                
                # 检查是否包含技术术语
                if any(term in content.lower() for term in ["规格", "参数", "技术", "标准", "规范"]):
                    validation_result["has_technical_terms"] = True
                    validation_result["quality_score"] += 0.2
                
                # 检查是否包含规格说明
                if any(pattern in content for pattern in ["≥", "≤", "±", "%", "mm", "kg"]):
                    validation_result["has_specifications"] = True
                    validation_result["quality_score"] += 0.2
                
                # 检查是否包含参数
                if re.search(r'\d+\.?\d*\s*[a-zA-Z%/]+', content):
                    validation_result["has_parameters"] = True
                    validation_result["quality_score"] += 0.1
                
                return json.dumps(validation_result, ensure_ascii=False)
                
            except Exception as e:
                return json.dumps({"error": str(e)}, ensure_ascii=False)
        
        @tool
        def check_gjb438c_compliance(document_content: str) -> str:
            """检查GJB438C合规性"""
            try:
                compliance_check = {
                    "has_title": False,
                    "has_version": False,
                    "has_document_id": False,
                    "has_approval_section": False,
                    "compliance_score": 0.0
                }
                
                # 检查基本要素
                if any(keyword in document_content for keyword in ["标题", "名称", "Title"]):
                    compliance_check["has_title"] = True
                    compliance_check["compliance_score"] += 0.25
                
                if re.search(r'版本|Version|v\d+\.\d+', document_content):
                    compliance_check["has_version"] = True
                    compliance_check["compliance_score"] += 0.25
                
                if re.search(r'编号|ID|标识', document_content):
                    compliance_check["has_document_id"] = True
                    compliance_check["compliance_score"] += 0.25
                
                if any(keyword in document_content for keyword in ["批准", "审核", "签名"]):
                    compliance_check["has_approval_section"] = True
                    compliance_check["compliance_score"] += 0.25
                
                return json.dumps(compliance_check, ensure_ascii=False)
                
            except Exception as e:
                return json.dumps({"error": str(e)}, ensure_ascii=False)
        
        @tool
        def audit_document_structure(structure: str) -> str:
            """审计文档结构"""
            try:
                structure_data = json.loads(structure)
                
                audit_result = {
                    "has_hierarchy": False,
                    "has_sections": False,
                    "has_tables": False,
                    "structure_score": 0.0
                }
                
                # 检查层次结构
                if structure_data.get("elements_count", 0) > 0:
                    audit_result["has_hierarchy"] = True
                    audit_result["structure_score"] += 0.3
                
                # 检查章节
                if structure_data.get("sections_count", 0) > 0:
                    audit_result["has_sections"] = True
                    audit_result["structure_score"] += 0.4
                
                # 检查表格
                if structure_data.get("tables_count", 0) > 0:
                    audit_result["has_tables"] = True
                    audit_result["structure_score"] += 0.3
                
                return json.dumps(audit_result, ensure_ascii=False)
                
            except Exception as e:
                return json.dumps({"error": str(e)}, ensure_ascii=False)
        
        @tool
        def generate_compliance_report(compliance_data: str) -> str:
            """生成合规性报告"""
            try:
                compliance = json.loads(compliance_data)
                
                report = {
                    "report_id": f"compliance_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}",
                    "overall_score": compliance.get("compliance_score", 0.0),
                    "issues": [],
                    "recommendations": []
                }
                
                # 生成问题和建议
                if not compliance.get("has_title", False):
                    report["issues"].append("缺少文档标题")
                    report["recommendations"].append("添加符合GJB438C标准的文档标题")
                
                if not compliance.get("has_version", False):
                    report["issues"].append("缺少版本信息")
                    report["recommendations"].append("添加文档版本号和修订历史")
                
                if not compliance.get("has_document_id", False):
                    report["issues"].append("缺少文档编号")
                    report["recommendations"].append("添加唯一文档标识符")
                
                if not compliance.get("has_approval_section", False):
                    report["issues"].append("缺少审批部分")
                    report["recommendations"].append("添加审批签名和日期字段")
                
                return json.dumps(report, ensure_ascii=False)
                
            except Exception as e:
                return json.dumps({"error": str(e)}, ensure_ascii=False)
        
        @tool
        def analyze_document(content: str) -> str:
            """分析文档内容"""
            try:
                analysis = {
                    "character_count": len(content),
                    "word_count": len(content.split()),
                    "line_count": len(content.split('\n')),
                    "has_tables": "表" in content or "Table" in content,
                    "has_figures": "图" in content or "Figure" in content,
                    "has_references": "参考" in content or "Reference" in content
                }
                
                return json.dumps(analysis, ensure_ascii=False)
                
            except Exception as e:
                return json.dumps({"error": str(e)}, ensure_ascii=False)
        
        @tool
        def extract_metadata(content: str) -> str:
            """提取文档元数据"""
            try:
                metadata = {
                    "extracted_at": datetime.utcnow().isoformat(),
                    "content_type": "unknown",
                    "language": "zh" if re.search(r'[\u4e00-\u9fff]', content) else "en",
                    "complexity": "medium"
                }
                
                # 简单的内容类型检测
                if any(keyword in content for keyword in ["技术", "规格", "参数"]):
                    metadata["content_type"] = "technical"
                elif any(keyword in content for keyword in ["报告", "总结", "分析"]):
                    metadata["content_type"] = "report"
                
                # 复杂度评估
                if len(content) > 5000:
                    metadata["complexity"] = "high"
                elif len(content) < 1000:
                    metadata["complexity"] = "low"
                
                return json.dumps(metadata, ensure_ascii=False)
                
            except Exception as e:
                return json.dumps({"error": str(e)}, ensure_ascii=False)
        
        @tool
        def assess_quality(content: str, fields: str) -> str:
            """评估文档质量"""
            try:
                field_data = json.loads(fields) if fields else []
                
                quality_assessment = {
                    "content_completeness": 0.5,
                    "field_completeness": len(field_data) / 10.0,  # 假设10个字段为完整
                    "structure_quality": 0.7,
                    "overall_score": 0.0
                }
                
                # 计算总分
                quality_assessment["overall_score"] = (
                    quality_assessment["content_completeness"] * 0.4 +
                    quality_assessment["field_completeness"] * 0.3 +
                    quality_assessment["structure_quality"] * 0.3
                )
                
                return json.dumps(quality_assessment, ensure_ascii=False)
                
            except Exception as e:
                return json.dumps({"error": str(e)}, ensure_ascii=False)
        
        # 注册所有工具
        tools.update({
            "extract_fields": extract_fields,
            "validate_field_type": validate_field_type,
            "create_field_constraint": create_field_constraint,
            "check_validation_rule": check_validation_rule,
            "validate_constraints": validate_constraints,
            "suggest_improvements": suggest_improvements,
            "analyze_code": analyze_code,
            "extract_technical_terms": extract_technical_terms,
            "validate_technical_content": validate_technical_content,
            "check_gjb438c_compliance": check_gjb438c_compliance,
            "audit_document_structure": audit_document_structure,
            "generate_compliance_report": generate_compliance_report,
            "analyze_document": analyze_document,
            "extract_metadata": extract_metadata,
            "assess_quality": assess_quality
        })
        
        return tools
    
    async def analyze_template_with_agents(self, template_content: str, fields: List[TemplateField], elements: List[DocumentElement]) -> Dict[str, Any]:
        """使用多代理协作分析模板"""
        try:
            results = {}
            
            # 准备共享数据
            shared_context = {
                "template_content": template_content[:2000],  # 限制长度
                "fields_count": len(fields),
                "elements_count": len(elements),
                "field_names": [field.field_name for field in fields[:10]]
            }
            
            # 并行执行多个代理
            tasks = []
            
            # 通用分析
            tasks.append(self._run_agent(AgentType.GENERAL_ANALYZER, shared_context))
            
            # 字段提取增强
            if fields:
                tasks.append(self._run_agent(AgentType.FIELD_EXTRACTOR, shared_context))
            
            # 验证检查
            if fields:
                tasks.append(self._run_agent(AgentType.VALIDATION_CHECKER, shared_context))
            
            # 合规性审计
            tasks.append(self._run_agent(AgentType.COMPLIANCE_AUDITOR, shared_context))
            
            # 代码分析（如果包含代码）
            if any("代码" in element.content or "code" in element.content.lower() for element in elements):
                tasks.append(self._run_agent(AgentType.CODE_ANALYZER, shared_context))
            
            # 等待所有任务完成
            import asyncio
            agent_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 处理结果
            agent_types = [AgentType.GENERAL_ANALYZER]
            if fields:
                agent_types.extend([AgentType.FIELD_EXTRACTOR, AgentType.VALIDATION_CHECKER])
            agent_types.append(AgentType.COMPLIANCE_AUDITOR)
            if any("代码" in element.content or "code" in element.content.lower() for element in elements):
                agent_types.append(AgentType.CODE_ANALYZER)
            
            for i, agent_type in enumerate(agent_types):
                if i < len(agent_results):
                    result = agent_results[i]
                    if isinstance(result, Exception):
                        results[agent_type.value] = {"error": str(result)}
                    else:
                        results[agent_type.value] = result
            
            # 综合分析结果
            consolidated_result = self._consolidate_agent_results(results, shared_context)
            
            return consolidated_result
            
        except Exception as e:
            self.logger.error(f"多代理分析失败: {e}")
            return {"error": str(e), "fallback_analysis": True}
    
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

模板内容：
{context.get('template_content', '')}

已识别字段数量：{context.get('fields_count', 0)}
已识别元素数量：{context.get('elements_count', 0)}
字段名称列表：{', '.join(context.get('field_names', []))}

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
    
    def _consolidate_agent_results(self, agent_results: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """综合多个代理的分析结果"""
        try:
            consolidated = {
                "analysis_summary": {
                    "total_agents": len(agent_results),
                    "successful_agents": sum(1 for r in agent_results.values() if r.get("success", False)),
                    "analysis_timestamp": datetime.utcnow().isoformat()
                },
                "general_analysis": {},
                "field_analysis": {},
                "validation_analysis": {},
                "compliance_analysis": {},
                "code_analysis": {},
                "recommendations": [],
                "confidence_scores": {}
            }
            
            # 处理各个代理的结果
            for agent_type, result in agent_results.items():
                if result.get("success"):
                    if agent_type == AgentType.GENERAL_ANALYZER.value:
                        consolidated["general_analysis"] = self._parse_agent_result(result.get("result", ""))
                    elif agent_type == AgentType.FIELD_EXTRACTOR.value:
                        consolidated["field_analysis"] = self._parse_agent_result(result.get("result", ""))
                    elif agent_type == AgentType.VALIDATION_CHECKER.value:
                        consolidated["validation_analysis"] = self._parse_agent_result(result.get("result", ""))
                    elif agent_type == AgentType.COMPLIANCE_AUDITOR.value:
                        consolidated["compliance_analysis"] = self._parse_agent_result(result.get("result", ""))
                    elif agent_type == AgentType.CODE_ANALYZER.value:
                        consolidated["code_analysis"] = self._parse_agent_result(result.get("result", ""))
            
            # 生成综合建议
            consolidated["recommendations"] = self._generate_recommendations(consolidated)
            
            # 计算整体置信度
            consolidated["overall_confidence"] = self._calculate_overall_confidence(consolidated)
            
            return consolidated
            
        except Exception as e:
            self.logger.error(f"结果综合失败: {e}")
            return {
                "error": str(e),
                "agent_results": agent_results,
                "fallback_summary": True
            }
    
    def _parse_agent_result(self, result_text: str) -> Dict[str, Any]:
        """解析代理结果"""
        try:
            # 尝试解析JSON
            if result_text.strip().startswith('{'):
                return json.loads(result_text)
            else:
                # 如果不是JSON，返回文本结果
                return {"text_result": result_text, "parsed": False}
        except json.JSONDecodeError:
            return {"text_result": result_text, "parsed": False}
    
    def _generate_recommendations(self, consolidated: Dict[str, Any]) -> List[str]:
        """生成综合建议"""
        recommendations = []
        
        # 基于合规性分析生成建议
        compliance = consolidated.get("compliance_analysis", {})
        if isinstance(compliance, dict):
            if compliance.get("compliance_score", 0) < 0.8:
                recommendations.append("建议提高文档的GJB438C合规性")
            
            if not compliance.get("has_approval_section", False):
                recommendations.append("建议添加审批签名部分")
        
        # 基于字段分析生成建议
        field_analysis = consolidated.get("field_analysis", {})
        if isinstance(field_analysis, dict):
            if field_analysis.get("fields_count", 0) < 5:
                recommendations.append("建议增加更多模板字段以提高完整性")
        
        # 基于验证分析生成建议
        validation = consolidated.get("validation_analysis", {})
        if isinstance(validation, dict):
            if validation.get("has_conflicts", False):
                recommendations.append("建议解决字段约束冲突")
        
        # 默认建议
        if not recommendations:
            recommendations.append("模板结构良好，建议继续使用当前格式")
        
        return recommendations[:5]  # 最多返回5个建议
    
    def _calculate_overall_confidence(self, consolidated: Dict[str, Any]) -> float:
        """计算整体置信度"""
        try:
            scores = []
            
            # 各个代理的置信度
            for analysis_type in ["general_analysis", "field_analysis", "validation_analysis", "compliance_analysis"]:
                analysis = consolidated.get(analysis_type, {})
                if isinstance(analysis, dict):
                    if "confidence" in analysis:
                        scores.append(analysis["confidence"])
                    elif "overall_score" in analysis:
                        scores.append(analysis["overall_score"])
                    else:
                        scores.append(0.7)  # 默认置信度
            
            # 计算平均置信度
            if scores:
                return sum(scores) / len(scores)
            else:
                return 0.7  # 默认置信度
                
        except Exception as e:
            self.logger.error(f"置信度计算失败: {e}")
            return 0.7  # 默认置信度
    
    async def enhance_fields_with_agent(self, fields: List[TemplateField], context: str) -> List[TemplateField]:
        """使用代理增强字段信息"""
        try:
            enhanced_fields = []
            
            for field in fields:
                # 使用字段提取代理增强单个字段
                agent_result = await self._run_agent(
                    AgentType.FIELD_EXTRACTOR,
                    {
                        "template_content": context,
                        "field_name": field.field_name,
                        "field_type": field.field_type.value,
                        "single_field_analysis": True
                    }
                )
                
                if agent_result.get("success"):
                    enhancement = self._parse_agent_result(agent_result.get("result", ""))
                    
                    # 应用增强信息
                    if isinstance(enhancement, dict):
                        if "suggested_type" in enhancement:
                            try:
                                field.field_type = FieldType(enhancement["suggested_type"])
                            except ValueError:
                                pass
                        
                        if "suggested_constraints" in enhancement:
                            for constraint_data in enhancement["suggested_constraints"]:
                                try:
                                    constraint = FieldConstraint(
                                        constraint_type=ConstraintType(constraint_data.get("type", "optional")),
                                        value=constraint_data.get("value"),
                                        description=constraint_data.get("description")
                                    )
                                    field.constraints.append(constraint)
                                except ValueError:
                                    pass
                        
                        if "suggested_validations" in enhancement:
                            for validation_data in enhancement["suggested_validations"]:
                                try:
                                    validation = FieldValidation(
                                        rule_type=ValidationRule(validation_data.get("rule", "none")),
                                        rule_value=validation_data.get("value"),
                                        rule_description=validation_data.get("description")
                                    )
                                    field.validations.append(validation)
                                except ValueError:
                                    pass
                        
                        field.ai_suggestions.append("代理增强字段信息")
                        field.confidence_score = min(field.confidence_score + 0.15, 1.0)
                
                enhanced_fields.append(field)
            
            return enhanced_fields
            
        except Exception as e:
            self.logger.error(f"字段增强失败: {e}")
            return fields  # 返回原始字段
    
    async def validate_template_compliance(self, template_content: str, template_structure: Dict[str, Any]) -> Dict[str, Any]:
        """验证模板合规性"""
        try:
            # 使用合规性审计代理
            agent_result = await self._run_agent(
                AgentType.COMPLIANCE_AUDITOR,
                {
                    "template_content": template_content,
                    "template_structure": json.dumps(template_structure, ensure_ascii=False),
                    "compliance_check": True
                }
            )
            
            if agent_result.get("success"):
                return self._parse_agent_result(agent_result.get("result", ""))
            else:
                return {"error": agent_result.get("error", "合规性检查失败")}
                
        except Exception as e:
            self.logger.error(f"合规性验证失败: {e}")
            return {"error": str(e)}
    
    def get_agent_status(self) -> Dict[str, Any]:
        """获取代理状态"""
        status = {
            "total_agents": len(self.agents),
            "available_agents": [],
            "unavailable_agents": [],
            "tools_count": len(self.tools)
        }
        
        for agent_type, agent_info in self.agents.items():
            if agent_info.get("model"):
                status["available_agents"].append(agent_type.value)
            else:
                status["unavailable_agents"].append(agent_type.value)
        
        return status