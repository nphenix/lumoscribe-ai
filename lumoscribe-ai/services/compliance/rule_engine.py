#!/usr/bin/env python3
"""
GJB438C标准规则引擎
实现字段级、文档级、格式级、标准级四层验证
"""

import re
import json
import logging
from typing import Dict, List, Optional, Any, Union, Tuple, Callable
from datetime import datetime
from enum import Enum
from dataclasses import dataclass
import asyncio
from pathlib import Path

# 核心基础设施
from core.base_service import BaseService
from core.config import settings

# 数据模型
from .models import (
    ComplianceRule, ComplianceViolation, ComplianceCategory, ComplianceLevel,
    ViolationType, FixStrategy, ComplianceCheckRequest, ComplianceCheckResponse,
    ComplianceAnalysisResult, ComplianceScore
)
from core.models.gjb438c_models import (
    GJB438CTemplate, TemplateField, DocumentElement, TableInfo,
    FieldType, ValidationRule, ConstraintType
)

# 错误处理
from services.gjb438c_error_handler import get_error_handler, start_monitoring, end_monitoring, log_event


class RuleType(str, Enum):
    """规则类型枚举"""
    FIELD_VALIDATION = "field_validation"           # 字段验证规则
    DOCUMENT_STRUCTURE = "document_structure"        # 文档结构规则
    CONTENT_FORMAT = "content_format"               # 内容格式规则
    STANDARD_REQUIREMENT = "standard_requirement"    # 标准要求规则
    REFERENCE_VALIDATION = "reference_validation"   # 引用验证规则
    WORKFLOW_VALIDATION = "workflow_validation"     # 工作流验证规则


@dataclass
class RuleExecutionContext:
    """规则执行上下文"""
    template: GJB438CTemplate
    field: Optional[TemplateField] = None
    element: Optional[DocumentElement] = None
    table: Optional[TableInfo] = None
    variables: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.variables is None:
            self.variables = {}


class ComplianceRuleEngine(BaseService):
    """
    GJB438C标准规则引擎
    
    功能特性：
    1. 四层验证体系：字段级、文档级、格式级、标准级
    2. 动态规则配置和更新
    3. 高性能规则执行引擎
    4. 智能违规检测和分类
    5. 自动修复建议生成
    6. 规则依赖管理和冲突检测
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """初始化规则引擎"""
        super().__init__()
        
        self.config = config or {}
        self.error_handler = get_error_handler()
        
        # 规则存储
        self.rules: Dict[str, ComplianceRule] = {}
        self.field_rules: List[ComplianceRule] = []
        self.document_rules: List[ComplianceRule] = []
        self.format_rules: List[ComplianceRule] = []
        self.standard_rules: List[ComplianceRule] = []
        
        # 规则执行器
        self.rule_executors: Dict[RuleType, Callable] = {
            RuleType.FIELD_VALIDATION: self._execute_field_validation_rule,
            RuleType.DOCUMENT_STRUCTURE: self._execute_document_structure_rule,
            RuleType.CONTENT_FORMAT: self._execute_content_format_rule,
            RuleType.STANDARD_REQUIREMENT: self._execute_standard_requirement_rule,
            RuleType.REFERENCE_VALIDATION: self._execute_reference_validation_rule,
            RuleType.WORKFLOW_VALIDATION: self._execute_workflow_validation_rule
        }
        
        # 规则缓存
        self._rule_cache = {}
        self._cache_ttl = self.config.get("cache_ttl", 3600)
        
        # 初始化内置规则
        self._initialize_builtin_rules()
        
        # 加载自定义规则
        self._load_custom_rules()
        
        self.logger.info(f"GJB438C规则引擎初始化完成，共加载{len(self.rules)}条规则")
    
    def _initialize_builtin_rules(self):
        """初始化内置规则"""
        builtin_rules = [
            # 字段验证规则
            ComplianceRule(
                rule_id="field_required_check",
                rule_name="必填字段检查",
                rule_category=ComplianceCategory.FIELD_VALIDATION,
                compliance_level=ComplianceLevel.CRITICAL,
                title="检查必填字段是否存在",
                description="验证所有标记为必填的字段都已填写",
                conditions={
                    "field_constraints": ["required"],
                    "field_value": {"not_null": True, "not_empty": True}
                },
                violation_type=ViolationType.MISSING_REQUIRED_FIELD,
                auto_fixable=False
            ),
            
            ComplianceRule(
                rule_id="field_format_validation",
                rule_name="字段格式验证",
                rule_category=ComplianceCategory.FIELD_VALIDATION,
                compliance_level=ComplianceLevel.MAJOR,
                title="验证字段格式是否符合要求",
                description="检查字段值是否符合定义的格式要求",
                conditions={
                    "field_validations": ["pattern", "regex", "format"],
                    "validation_logic": "field_value matches validation_pattern"
                },
                violation_type=ViolationType.INVALID_FIELD_FORMAT,
                auto_fixable=True
            ),
            
            # 文档结构规则
            ComplianceRule(
                rule_id="document_title_required",
                rule_name="文档标题必填",
                rule_category=ComplianceCategory.DOCUMENT_STRUCTURE,
                compliance_level=ComplianceLevel.CRITICAL,
                title="检查文档是否包含标题",
                description="GJB438C标准要求文档必须包含标题",
                conditions={
                    "document_elements": [{"type": "heading", "level": 1}],
                    "min_count": 1
                },
                violation_type=ViolationType.MISSING_DOCUMENT_SECTION,
                auto_fixable=False
            ),
            
            ComplianceRule(
                rule_id="document_version_required",
                rule_name="版本信息必填",
                rule_category=ComplianceCategory.DOCUMENT_STRUCTURE,
                compliance_level=ComplianceLevel.MAJOR,
                title="检查文档是否包含版本信息",
                description="GJB438C标准要求文档必须包含版本号和修订历史",
                conditions={
                    "document_content": {"contains": ["版本", "Version", "v"]},
                    "version_pattern": r"v\d+\.\d+|版本\s*\d+"
                },
                violation_type=ViolationType.MISSING_DOCUMENT_SECTION,
                auto_fixable=True
            ),
            
            ComplianceRule(
                rule_id="approval_section_required",
                rule_name="审批章节必填",
                rule_category=ComplianceCategory.APPROVAL_WORKFLOW,
                compliance_level=ComplianceLevel.CRITICAL,
                title="检查文档是否包含审批章节",
                description="GJB438C标准要求文档必须包含审批签名部分",
                conditions={
                    "document_content": {"contains": ["批准", "审核", "签名", "Approval"]},
                    "section_pattern": r"(批准|审核|签名|Approval).*(签名|日期|Sign|Date)"
                },
                violation_type=ViolationType.MISSING_DOCUMENT_SECTION,
                auto_fixable=True
            ),
            
            # 内容格式规则
            ComplianceRule(
                rule_id="table_format_validation",
                rule_name="表格格式验证",
                rule_category=ComplianceCategory.CONTENT_FORMAT,
                compliance_level=ComplianceLevel.MAJOR,
                title="验证表格格式是否符合GJB438C标准",
                description="检查表格标题、表头、格式是否符合标准要求",
                conditions={
                    "table_requirements": {
                        "has_title": True,
                        "has_headers": True,
                        "consistent_format": True
                    }
                },
                violation_type=ViolationType.FORMAT_VIOLATION,
                auto_fixable=True
            ),
            
            ComplianceRule(
                rule_id="number_format_validation",
                rule_name="数字格式验证",
                rule_category=ComplianceCategory.CONTENT_FORMAT,
                compliance_level=ComplianceLevel.MINOR,
                title="验证数字格式是否符合标准",
                description="检查数字格式、单位、精度是否符合GJB438C要求",
                conditions={
                    "number_format": {
                        "decimal_places": {"max": 3},
                        "units": ["mm", "cm", "kg", "g", "%"],
                        "thousands_separator": True
                    }
                },
                violation_type=ViolationType.FORMAT_VIOLATION,
                auto_fixable=True
            ),
            
            # 标准要求规则
            ComplianceRule(
                rule_id="gjb438c_reference_validation",
                rule_name="GJB438C引用验证",
                rule_category=ComplianceCategory.REFERENCE_STANDARDS,
                compliance_level=ComplianceLevel.MAJOR,
                title="验证GJB438C标准引用是否正确",
                description="检查文档中引用的GJB438C标准是否准确和完整",
                conditions={
                    "reference_pattern": r"GJB\s*438C[-\s]\d{4}",
                    "valid_references": ["GJB438C-2022", "GJB438C-2021", "GJB438C-2020"]
                },
                violation_type=ViolationType.REFERENCE_VIOLATION,
                auto_fixable=True
            ),
            
            ComplianceRule(
                rule_id="technical_specification_completeness",
                rule_name="技术规格完整性检查",
                rule_category=ComplianceCategory.TECHNICAL_SPECIFICATIONS,
                compliance_level=ComplianceLevel.MAJOR,
                title="检查技术规格是否完整",
                description="验证技术文档中的规格参数、性能指标是否完整",
                conditions={
                    "required_sections": ["技术要求", "性能指标", "试验方法"],
                    "required_parameters": ["精度", "可靠性", "环境适应性"]
                },
                violation_type=ViolationType.STANDARD_VIOLATION,
                auto_fixable=False
            )
        ]
        
        # 添加内置规则
        for rule in builtin_rules:
            self.add_rule(rule)
    
    def _load_custom_rules(self):
        """加载自定义规则"""
        try:
            custom_rules_path = self.config.get("custom_rules_path", "config/compliance_rules.json")
            if Path(custom_rules_path).exists():
                with open(custom_rules_path, 'r', encoding='utf-8') as f:
                    custom_rules_data = json.load(f)
                
                for rule_data in custom_rules_data:
                    rule = ComplianceRule(**rule_data)
                    self.add_rule(rule)
                
                self.logger.info(f"加载了{len(custom_rules_data)}条自定义规则")
            
        except Exception as e:
            self.logger.error(f"加载自定义规则失败: {e}")
    
    def add_rule(self, rule: ComplianceRule):
        """添加规则"""
        self.rules[rule.rule_id] = rule
        
        # 按类别分类
        if rule.rule_category == ComplianceCategory.FIELD_VALIDATION:
            self.field_rules.append(rule)
        elif rule.rule_category == ComplianceCategory.DOCUMENT_STRUCTURE:
            self.document_rules.append(rule)
        elif rule.rule_category == ComplianceCategory.CONTENT_FORMAT:
            self.format_rules.append(rule)
        elif rule.rule_category in [ComplianceCategory.STANDARD_REQUIREMENTS, 
                                  ComplianceCategory.REFERENCE_STANDARDS,
                                  ComplianceCategory.TECHNICAL_SPECIFICATIONS]:
            self.standard_rules.append(rule)
        
        # 清除缓存
        self._rule_cache.clear()
        
        self.logger.debug(f"添加规则: {rule.rule_id} - {rule.rule_name}")
    
    def remove_rule(self, rule_id: str) -> bool:
        """移除规则"""
        if rule_id in self.rules:
            rule = self.rules[rule_id]
            
            # 从分类列表中移除
            if rule.rule_category == ComplianceCategory.FIELD_VALIDATION:
                self.field_rules = [r for r in self.field_rules if r.rule_id != rule_id]
            elif rule.rule_category == ComplianceCategory.DOCUMENT_STRUCTURE:
                self.document_rules = [r for r in self.document_rules if r.rule_id != rule_id]
            elif rule.rule_category == ComplianceCategory.CONTENT_FORMAT:
                self.format_rules = [r for r in self.format_rules if r.rule_id != rule_id]
            else:
                self.standard_rules = [r for r in self.standard_rules if r.rule_id != rule_id]
            
            del self.rules[rule_id]
            self._rule_cache.clear()
            
            self.logger.debug(f"移除规则: {rule_id}")
            return True
        
        return False
    
    def get_rule(self, rule_id: str) -> Optional[ComplianceRule]:
        """获取规则"""
        return self.rules.get(rule_id)
    
    def get_rules_by_category(self, category: ComplianceCategory) -> List[ComplianceRule]:
        """按类别获取规则"""
        if category == ComplianceCategory.FIELD_VALIDATION:
            return self.field_rules
        elif category == ComplianceCategory.DOCUMENT_STRUCTURE:
            return self.document_rules
        elif category == ComplianceCategory.CONTENT_FORMAT:
            return self.format_rules
        else:
            return [r for r in self.standard_rules if r.rule_category == category]
    
    async def check_compliance(self, request: ComplianceCheckRequest) -> ComplianceCheckResponse:
        """
        执行合规检查
        
        Args:
            request: 合规检查请求
            
        Returns:
            ComplianceCheckResponse: 检查响应
        """
        start_time = datetime.utcnow()
        request_id = f"check_{int(start_time.timestamp())}"
        
        # 开始性能监控
        monitor_id = start_monitoring("compliance_check", request_id)
        
        try:
            log_event("info", "compliance_check_start", f"开始合规检查，请求ID: {request_id}", {
                "template_id": request.template.metadata.template_id,
                "check_categories": [cat.value if hasattr(cat, 'value') else str(cat) for cat in request.check_categories],
                "enable_ai_analysis": request.enable_ai_analysis,
                "enable_knowledge_graph": request.enable_knowledge_graph
            })
            
            # 创建执行上下文
            context = RuleExecutionContext(template=request.template)
            
            # 确定要执行的规则
            rules_to_execute = self._get_rules_to_execute(request)
            
            # 执行规则检查
            violations = []
            total_checks = 0
            passed_checks = 0
            
            for rule in rules_to_execute:
                try:
                    rule_violations = await self._execute_rule(rule, context)
                    violations.extend(rule_violations)
                    total_checks += 1
                    
                    if not rule_violations:
                        passed_checks += 1
                        
                except Exception as e:
                    self.logger.error(f"规则 {rule.rule_id} 执行失败: {e}")
                    total_checks += 1
            
            # 计算合规评分
            compliance_score = self._calculate_compliance_score(violations, total_checks)
            
            # 创建分析结果
            analysis_result = ComplianceAnalysisResult(
                template_id=request.template.metadata.template_id,
                template_name=request.template.metadata.template_name,
                violations=violations,
                compliance_score=compliance_score,
                total_checks=total_checks,
                passed_checks=passed_checks,
                failed_checks=len(violations),
                analysis_time=(datetime.utcnow() - start_time).total_seconds()
            )
            
            # 生成修复建议（如果需要）
            if request.include_suggestions:
                await self._generate_fix_suggestions(analysis_result, context)
            
            # 构建响应
            response = ComplianceCheckResponse(
                success=True,
                analysis_result=analysis_result,
                message="合规检查完成",
                request_id=request_id,
                processing_time=(datetime.utcnow() - start_time).total_seconds()
            )
            
            log_event("info", "compliance_check_success", f"合规检查完成，请求ID: {request_id}", {
                "total_violations": len(violations),
                "compliance_score": compliance_score.overall_score,
                "processing_time": response.processing_time
            })
            
            end_monitoring(monitor_id, True)
            return response
            
        except Exception as e:
            error_msg = f"合规检查失败: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            end_monitoring(monitor_id, False)
            
            return ComplianceCheckResponse(
                success=False,
                analysis_result=None,
                message=error_msg,
                request_id=request_id,
                processing_time=processing_time,
                error_code="COMPLIANCE_CHECK_FAILED",
                error_details={"error": str(e), "type": type(e).__name__}
            )
    
    def _get_rules_to_execute(self, request: ComplianceCheckRequest) -> List[ComplianceRule]:
        """获取要执行的规则"""
        rules_to_execute = []
        
        # 按类别筛选
        if request.check_categories:
            for category in request.check_categories:
                rules_to_execute.extend(self.get_rules_by_category(category))
        else:
            rules_to_execute = list(self.rules.values())
        
        # 排除忽略的规则
        if request.ignore_rules:
            rules_to_execute = [r for r in rules_to_execute if r.rule_id not in request.ignore_rules]
        
        # 添加自定义规则
        if request.custom_rules:
            rules_to_execute.extend(request.custom_rules)
        
        # 按优先级排序
        rules_to_execute.sort(key=lambda r: r.priority, reverse=True)
        
        return rules_to_execute
    
    async def _execute_rule(self, rule: ComplianceRule, context: RuleExecutionContext) -> List[ComplianceViolation]:
        """执行单个规则"""
        try:
            # 检查缓存
            cache_key = self._get_cache_key(rule, context)
            if cache_key in self._rule_cache:
                cached_result = self._rule_cache[cache_key]
                if datetime.utcnow().timestamp() - cached_result["timestamp"] < self._cache_ttl:
                    return cached_result["violations"]
            
            # 确定规则类型并执行
            rule_type = self._determine_rule_type(rule)
            executor = self.rule_executors.get(rule_type)
            
            if not executor:
                self.logger.warning(f"未找到规则 {rule.rule_id} 的执行器")
                return []
            
            violations = await executor(rule, context)
            
            # 缓存结果
            self._rule_cache[cache_key] = {
                "violations": violations,
                "timestamp": datetime.utcnow().timestamp()
            }
            
            return violations
            
        except Exception as e:
            self.logger.error(f"执行规则 {rule.rule_id} 时发生错误: {e}")
            return []
    
    def _determine_rule_type(self, rule: ComplianceRule) -> RuleType:
        """确定规则类型"""
        if rule.rule_category == ComplianceCategory.FIELD_VALIDATION:
            return RuleType.FIELD_VALIDATION
        elif rule.rule_category == ComplianceCategory.DOCUMENT_STRUCTURE:
            return RuleType.DOCUMENT_STRUCTURE
        elif rule.rule_category == ComplianceCategory.CONTENT_FORMAT:
            return RuleType.CONTENT_FORMAT
        elif rule.rule_category in [ComplianceCategory.STANDARD_REQUIREMENTS, 
                                  ComplianceCategory.REFERENCE_STANDARDS]:
            return RuleType.STANDARD_REQUIREMENT
        elif rule.rule_category == ComplianceCategory.APPROVAL_WORKFLOW:
            return RuleType.WORKFLOW_VALIDATION
        else:
            return RuleType.REFERENCE_VALIDATION
    
    async def _execute_field_validation_rule(self, rule: ComplianceRule, context: RuleExecutionContext) -> List[ComplianceViolation]:
        """执行字段验证规则"""
        violations = []
        
        for field in context.template.fields:
            try:
                # 检查必填字段
                if "required" in rule.conditions.get("field_constraints", []):
                    if self._is_field_required(field) and self._is_field_empty(field):
                        violations.append(self._create_field_violation(rule, field, "必填字段未填写"))
                
                # 检查字段格式
                if "field_validations" in rule.conditions:
                    if not self._validate_field_format(field, rule.conditions):
                        violations.append(self._create_field_violation(rule, field, "字段格式不符合要求"))
                
                # 检查字段值
                if "field_value" in rule.conditions:
                    if not self._validate_field_value(field, rule.conditions["field_value"]):
                        violations.append(self._create_field_violation(rule, field, "字段值不正确"))
                        
            except Exception as e:
                self.logger.error(f"验证字段 {field.field_name} 时发生错误: {e}")
        
        return violations
    
    async def _execute_document_structure_rule(self, rule: ComplianceRule, context: RuleExecutionContext) -> List[ComplianceViolation]:
        """执行文档结构规则"""
        violations = []
        
        try:
            # 检查文档元素
            if "document_elements" in rule.conditions:
                required_elements = rule.conditions["document_elements"]
                for req_element in required_elements:
                    if not self._has_required_element(context.template, req_element):
                        violations.append(self._create_document_violation(rule, f"缺少必需的文档元素: {req_element}"))
            
            # 检查文档内容
            if "document_content" in rule.conditions:
                content_requirements = rule.conditions["document_content"]
                if not self._check_content_requirements(context.template, content_requirements):
                    violations.append(self._create_document_violation(rule, "文档内容不符合要求"))
            
            # 检查特定模式
            if "section_pattern" in rule.conditions:
                pattern = rule.conditions["section_pattern"]
                if not self._check_pattern_in_content(context.template.raw_content or "", pattern):
                    violations.append(self._create_document_violation(rule, "缺少必需的章节内容"))
                    
        except Exception as e:
            self.logger.error(f"验证文档结构时发生错误: {e}")
        
        return violations
    
    async def _execute_content_format_rule(self, rule: ComplianceRule, context: RuleExecutionContext) -> List[ComplianceViolation]:
        """执行内容格式规则"""
        violations = []
        
        try:
            # 检查表格格式
            if "table_requirements" in rule.conditions:
                for table in context.template.tables:
                    if not self._validate_table_format(table, rule.conditions["table_requirements"]):
                        violations.append(self._create_table_violation(rule, table, "表格格式不符合要求"))
            
            # 检查数字格式
            if "number_format" in rule.conditions:
                number_violations = self._validate_number_format(context.template, rule.conditions["number_format"])
                violations.extend(number_violations)
            
            # 检查其他格式要求
            if "format_requirements" in rule.conditions:
                format_violations = self._validate_format_requirements(context.template, rule.conditions["format_requirements"])
                violations.extend(format_violations)
                
        except Exception as e:
            self.logger.error(f"验证内容格式时发生错误: {e}")
        
        return violations
    
    async def _execute_standard_requirement_rule(self, rule: ComplianceRule, context: RuleExecutionContext) -> List[ComplianceViolation]:
        """执行标准要求规则"""
        violations = []
        
        try:
            # 检查引用标准
            if "reference_pattern" in rule.conditions:
                pattern = rule.conditions["reference_pattern"]
                references = re.findall(pattern, context.template.raw_content or "")
                
                if "valid_references" in rule.conditions:
                    valid_refs = rule.conditions["valid_references"]
                    for ref in references:
                        if ref not in valid_refs:
                            violations.append(self._create_standard_violation(rule, f"无效的标准引用: {ref}"))
            
            # 检查必需章节
            if "required_sections" in rule.conditions:
                required_sections = rule.conditions["required_sections"]
                for section in required_sections:
                    if not self._has_section(context.template, section):
                        violations.append(self._create_standard_violation(rule, f"缺少必需章节: {section}"))
            
            # 检查必需参数
            if "required_parameters" in rule.conditions:
                required_params = rule.conditions["required_parameters"]
                content = context.template.raw_content or ""
                for param in required_params:
                    if param not in content:
                        violations.append(self._create_standard_violation(rule, f"缺少必需参数: {param}"))
                        
        except Exception as e:
            self.logger.error(f"验证标准要求时发生错误: {e}")
        
        return violations
    
    async def _execute_reference_validation_rule(self, rule: ComplianceRule, context: RuleExecutionContext) -> List[ComplianceViolation]:
        """执行引用验证规则"""
        violations = []
        
        try:
            # 检查文档引用
            content = context.template.raw_content or ""
            
            # 查找所有引用
            reference_patterns = [
                r'GJB\s*438C[-\s]\d{4}',
                r'GB[/\s]\d+',
                r'ISO\s*\d+',
                r'IEC\s*\d+'
            ]
            
            all_references = []
            for pattern in reference_patterns:
                matches = re.findall(pattern, content, re.IGNORECASE)
                all_references.extend(matches)
            
            # 验证引用格式
            for ref in all_references:
                if not self._is_valid_reference_format(ref):
                    violations.append(self._create_reference_violation(rule, ref, "引用格式不正确"))
            
            # 检查引用完整性
            if not all_references and rule.compliance_level == ComplianceLevel.CRITICAL:
                violations.append(self._create_reference_violation(rule, "", "文档缺少标准引用"))
                
        except Exception as e:
            self.logger.error(f"验证引用时发生错误: {e}")
        
        return violations
    
    async def _execute_workflow_validation_rule(self, rule: ComplianceRule, context: RuleExecutionContext) -> List[ComplianceViolation]:
        """执行工作流验证规则"""
        violations = []
        
        try:
            content = context.template.raw_content or ""
            
            # 检查审批流程
            if rule.rule_id == "approval_section_required":
                approval_patterns = [
                    r'批准.*签名',
                    r'审核.*签名',
                    r'批准.*日期',
                    r'审核.*日期'
                ]
                
                has_approval = any(re.search(pattern, content, re.IGNORECASE) for pattern in approval_patterns)
                
                if not has_approval:
                    violations.append(self._create_workflow_violation(rule, "缺少审批签名部分"))
            
            # 检查版本控制
            if "version_pattern" in rule.conditions:
                pattern = rule.conditions["version_pattern"]
                if not re.search(pattern, content, re.IGNORECASE):
                    violations.append(self._create_workflow_violation(rule, "缺少版本信息"))
                    
        except Exception as e:
            self.logger.error(f"验证工作流时发生错误: {e}")
        
        return violations
    
    def _is_field_required(self, field: TemplateField) -> bool:
        """检查字段是否为必填"""
        return any(constraint.constraint_type == ConstraintType.REQUIRED for constraint in field.constraints)
    
    def _is_field_empty(self, field: TemplateField) -> bool:
        """检查字段是否为空"""
        return field.default_value is None or field.default_value == ""
    
    def _validate_field_format(self, field: TemplateField, conditions: Dict[str, Any]) -> bool:
        """验证字段格式"""
        validations = conditions.get("field_validations", [])
        content = str(field.default_value or "")
        
        for validation in validations:
            if validation == "pattern" and field.validations:
                for field_val in field.validations:
                    if field_val.rule_pattern:
                        if not re.match(field_val.rule_pattern, content):
                            return False
            elif validation == "regex":
                pattern = conditions.get("validation_pattern")
                if pattern and not re.match(pattern, content):
                    return False
        
        return True
    
    def _validate_field_value(self, field: TemplateField, value_conditions: Dict[str, Any]) -> bool:
        """验证字段值"""
        value = field.default_value
        
        if value_conditions.get("not_null") and value is None:
            return False
        
        if value_conditions.get("not_empty") and value == "":
            return False
        
        # 可以添加更多验证逻辑
        
        return True
    
    def _has_required_element(self, template: GJB438CTemplate, required_element: Dict[str, Any]) -> bool:
        """检查是否包含必需的文档元素"""
        element_type = required_element.get("type")
        level = required_element.get("level")
        
        for element in template.elements:
            # 兼容字符串和枚举类型
            element_type_value = element.element_type.value if hasattr(element.element_type, 'value') else str(element.element_type)
            if element_type_value == element_type:
                if level is None or element.level == level:
                    return True
        
        return False
    
    def _check_content_requirements(self, template: GJB438CTemplate, requirements: Dict[str, Any]) -> bool:
        """检查内容要求"""
        content = template.raw_content or ""
        
        if "contains" in requirements:
            required_keywords = requirements["contains"]
            for keyword in required_keywords:
                if keyword not in content:
                    return False
        
        return True
    
    def _check_pattern_in_content(self, content: str, pattern: str) -> bool:
        """检查内容中是否包含指定模式"""
        return bool(re.search(pattern, content, re.IGNORECASE))
    
    def _has_section(self, template: GJB438CTemplate, section_name: str) -> bool:
        """检查是否包含指定章节"""
        content = template.raw_content or ""
        return section_name in content
    
    def _validate_table_format(self, table: TableInfo, requirements: Dict[str, Any]) -> bool:
        """验证表格格式"""
        if requirements.get("has_title") and not table.title:
            return False
        
        if requirements.get("has_headers") and not table.headers:
            return False
        
        if requirements.get("consistent_format"):
            # 检查数据一致性
            if table.data:
                expected_cols = len(table.headers) if table.headers else len(table.data[0])
                for row in table.data:
                    if len(row) != expected_cols:
                        return False
        
        return True
    
    def _validate_number_format(self, template: GJB438CTemplate, format_requirements: Dict[str, Any]) -> List[ComplianceViolation]:
        """验证数字格式"""
        violations = []
        content = template.raw_content or ""
        
        # 查找所有数字
        number_pattern = r'\d+\.?\d*'
        numbers = re.findall(number_pattern, content)
        
        for number_str in numbers:
            try:
                number = float(number_str)
                
                # 检查小数位数
                if "decimal_places" in format_requirements:
                    max_decimal = format_requirements["decimal_places"]["max"]
                    if '.' in number_str:
                        decimal_places = len(number_str.split('.')[1])
                        if decimal_places > max_decimal:
                            violations.append(self._create_format_violation(
                                f"数字 {number_str} 小数位数超过限制 ({max_decimal})"
                            ))
                
                # 检查单位
                if "units" in format_requirements:
                    valid_units = format_requirements["units"]
                    # 检查数字后面是否有单位
                    unit_pattern = rf'{re.escape(number_str)}\s*({"|".join(valid_units)})'
                    if not re.search(unit_pattern, content):
                        violations.append(self._create_format_violation(
                            f"数字 {number_str} 缺少有效单位或单位无效"
                        ))
                        
            except ValueError:
                continue
        
        return violations
    
    def _validate_format_requirements(self, template: GJB438CTemplate, requirements: Dict[str, Any]) -> List[ComplianceViolation]:
        """验证格式要求"""
        violations = []
        
        # 可以添加更多格式验证逻辑
        
        return violations
    
    def _is_valid_reference_format(self, reference: str) -> bool:
        """检查引用格式是否有效"""
        # 基本格式验证
        reference_patterns = [
            r'GJB\s*438C[-\s]\d{4}',
            r'GB[/\s]\d+',
            r'ISO\s*\d+',
            r'IEC\s*\d+'
        ]
        
        return any(re.match(pattern, reference, re.IGNORECASE) for pattern in reference_patterns)
    
    def _create_field_violation(self, rule: ComplianceRule, field: TemplateField, message: str) -> ComplianceViolation:
        """创建字段违规"""
        return ComplianceViolation(
            category=rule.rule_category,
            level=rule.compliance_level,
            violation_type=ViolationType.INVALID_FIELD_FORMAT,
            title=f"字段违规: {field.field_name}",
            description=message,
            field_id=field.field_id,
            standard_reference=rule.standard_reference,
            rule_id=rule.rule_id,
            auto_fixable=rule.auto_fixable
        )
    
    def _create_document_violation(self, rule: ComplianceRule, message: str) -> ComplianceViolation:
        """创建文档违规"""
        return ComplianceViolation(
            category=rule.rule_category,
            level=rule.compliance_level,
            violation_type=ViolationType.INVALID_DOCUMENT_STRUCTURE,
            title="文档结构违规",
            description=message,
            standard_reference=rule.standard_reference,
            rule_id=rule.rule_id,
            auto_fixable=rule.auto_fixable
        )
    
    def _create_table_violation(self, rule: ComplianceRule, table: TableInfo, message: str) -> ComplianceViolation:
        """创建表格违规"""
        return ComplianceViolation(
            category=rule.rule_category,
            level=rule.compliance_level,
            violation_type=ViolationType.FORMAT_VIOLATION,
            title=f"表格违规: {table.table_id}",
            description=message,
            element_id=table.table_id,
            standard_reference=rule.standard_reference,
            rule_id=rule.rule_id,
            auto_fixable=rule.auto_fixable
        )
    
    def _create_standard_violation(self, rule: ComplianceRule, message: str) -> ComplianceViolation:
        """创建标准违规"""
        return ComplianceViolation(
            category=rule.rule_category,
            level=rule.compliance_level,
            violation_type=ViolationType.STANDARD_VIOLATION,
            title="标准要求违规",
            description=message,
            standard_reference=rule.standard_reference,
            rule_id=rule.rule_id,
            auto_fixable=rule.auto_fixable
        )
    
    def _create_reference_violation(self, rule: ComplianceRule, reference: str, message: str) -> ComplianceViolation:
        """创建引用违规"""
        return ComplianceViolation(
            category=rule.rule_category,
            level=rule.compliance_level,
            violation_type=ViolationType.REFERENCE_VIOLATION,
            title="引用违规",
            description=f"{message}: {reference}" if reference else message,
            standard_reference=rule.standard_reference,
            rule_id=rule.rule_id,
            auto_fixable=rule.auto_fixable
        )
    
    def _create_workflow_violation(self, rule: ComplianceRule, message: str) -> ComplianceViolation:
        """创建工作流违规"""
        return ComplianceViolation(
            category=rule.rule_category,
            level=rule.compliance_level,
            violation_type=ViolationType.STANDARD_VIOLATION,
            title="工作流违规",
            description=message,
            standard_reference=rule.standard_reference,
            rule_id=rule.rule_id,
            auto_fixable=rule.auto_fixable
        )
    
    def _create_format_violation(self, message: str) -> ComplianceViolation:
        """创建格式违规"""
        return ComplianceViolation(
            category=ComplianceCategory.CONTENT_FORMAT,
            level=ComplianceLevel.MINOR,
            violation_type=ViolationType.FORMAT_VIOLATION,
            title="格式违规",
            description=message,
            auto_fixable=True
        )
    
    def _calculate_compliance_score(self, violations: List[ComplianceViolation], total_checks: int) -> ComplianceScore:
        """计算合规评分"""
        if total_checks == 0:
            overall_score = 100.0
        else:
            # 根据违规严重程度计算扣分
            penalty = 0
            for violation in violations:
                if violation.level == ComplianceLevel.CRITICAL:
                    penalty += 10
                elif violation.level == ComplianceLevel.MAJOR:
                    penalty += 5
                elif violation.level == ComplianceLevel.MINOR:
                    penalty += 2
                elif violation.level == ComplianceLevel.INFO:
                    penalty += 1
            
            # 计算总分
            overall_score = max(0, 100 - (penalty * 100 / total_checks))
        
        # 统计各类违规数量
        critical_count = sum(1 for v in violations if v.level == ComplianceLevel.CRITICAL)
        major_count = sum(1 for v in violations if v.level == ComplianceLevel.MAJOR)
        minor_count = sum(1 for v in violations if v.level == ComplianceLevel.MINOR)
        
        # 确定合规级别
        if overall_score >= 95:
            compliance_level = ComplianceLevel.COMPLIANT
        elif overall_score >= 80:
            compliance_level = ComplianceLevel.MINOR
        elif overall_score >= 60:
            compliance_level = ComplianceLevel.MAJOR
        else:
            compliance_level = ComplianceLevel.CRITICAL
        
        # 计算分类评分
        category_scores = {}
        for category in ComplianceCategory:
            category_violations = [v for v in violations if v.category == category]
            category_penalty = sum(
                10 if v.level == ComplianceLevel.CRITICAL else
                5 if v.level == ComplianceLevel.MAJOR else
                2 if v.level == ComplianceLevel.MINOR else
                1 for v in category_violations
            )
            category_scores[category] = max(0, 100 - category_penalty)
        
        return ComplianceScore(
            overall_score=overall_score,
            category_scores=category_scores,
            total_violations=len(violations),
            critical_violations=critical_count,
            major_violations=major_count,
            minor_violations=minor_count,
            compliance_level=compliance_level
        )
    
    def _get_cache_key(self, rule: ComplianceRule, context: RuleExecutionContext) -> str:
        """获取缓存键"""
        template_id = context.template.metadata.template_id
        field_id = context.field.field_id if context.field else ""
        element_id = context.element.element_id if context.element else ""
        
        return f"{rule.rule_id}:{template_id}:{field_id}:{element_id}"
    
    async def _generate_fix_suggestions(self, analysis_result: ComplianceAnalysisResult, context: RuleExecutionContext):
        """生成修复建议"""
        # 这里可以集成智能修复建议器
        # 暂时留空，后续在SmartFixSuggester中实现
        pass
    
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """实现BaseService的抽象方法"""
        # 转换输入数据为请求对象
        request = ComplianceCheckRequest(**input_data)
        
        # 执行合规检查
        response = await self.check_compliance(request)
        
        # 返回标准响应格式
        return response.model_dump()
    
    async def analyze_compliance(self, request: ComplianceCheckRequest) -> ComplianceCheckResponse:
        """
        分析合规性（兼容方法，调用check_compliance）
        
        Args:
            request: 合规检查请求
            
        Returns:
            ComplianceCheckResponse: 检查响应
        """
        return await self.check_compliance(request)
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        base_health = await super().health_check()
        
        # 添加规则引擎特定的健康检查
        engine_health = {
            "total_rules": len(self.rules),
            "field_rules": len(self.field_rules),
            "document_rules": len(self.document_rules),
            "format_rules": len(self.format_rules),
            "standard_rules": len(self.standard_rules),
            "cache_size": len(self._rule_cache),
            "cache_ttl": self._cache_ttl
        }
        
        base_health.update(engine_health)
        return base_health