"""
格式规则管理服务 - 基于Phase 2 RuleLibrary模型
提供行业标准规则库管理、规则优先级管理、规则冲突解决等核心功能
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
from core.models.template_models import RuleLibrary

# LangChain 1.0 LCEL集成
from langchain_core.runnables import RunnableParallel, RunnableLambda, RunnablePassthrough


class FormatRuleService(BaseService):
    """格式规则管理服务 - 基于Phase 2 RuleLibrary模型"""
    
    def __init__(self, service_communication: ServiceCommunication = None):
        super().__init__()
        
        # Phase 2 RuleLibrary模型
        self.rule_model = RuleLibrary
        
        # 服务通信
        self.service_communication = service_communication
        
        # 规则引擎
        self.rule_engine = RuleExecutionEngine()
        
        # 规则库
        self.industry_rules = self._load_industry_rules()
    
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理规则管理的核心业务逻辑"""
        try:
            # 验证操作类型
            operation = input_data.get('operation', 'create')
            
            if operation == 'create':
                return await self._handle_create_rule(input_data)
            elif operation == 'execute':
                return await self._handle_execute_rule(input_data)
            elif operation == 'validate':
                return await self._handle_validate_rules(input_data)
            elif operation == 'import':
                return await self._handle_import_rules(input_data)
            elif operation == 'export':
                return await self._handle_export_rules(input_data)
            else:
                raise LumoscribeException(f"不支持的操作类型: {operation}")
                
        except Exception as e:
            if self.service_communication:
                await self.service_communication.publish_template_event(
                    "rule_operation_failed", 
                    input_data.get('template_id', 'unknown'), 
                    {"operation": operation, "error": str(e)}
                )
            raise
    
    async def _handle_create_rule(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理创建规则操作"""
        try:
            # 验证必需字段
            await self._validate_required_fields(input_data, [
                "template_id", "rule_type", "rule_expression", "priority", "description"
            ])
            
            # 检查缓存
            cache_key = f"rule_create:{input_data['template_id']}:{input_data['rule_type']}"
            cached_result = await self.get_cached_result(cache_key)
            if cached_result:
                return ServiceResult(
                    success=True,
                    data=cached_result,
                    metadata={"source": "cache", "operation": "create"}
                ).to_dict()
            
            # 创建规则
            rule_data = {
                "rule_id": input_data.get("rule_id"),
                "template_id": input_data["template_id"],
                "rule_type": input_data["rule_type"],
                "rule_expression": input_data["rule_expression"],
                "priority": input_data["priority"],
                "description": input_data["description"],
                "is_active": input_data.get("is_active", True),
                "ai_generated": input_data.get("ai_generated", False),
                "created_at": datetime.utcnow().isoformat(),
                "updated_at": datetime.utcnow().isoformat()
            }
            
            # 保存到Phase 2 RuleLibrary模型
            rule = await self._save_rule_to_db(rule_data)
            
            # 缓存结果
            await self.set_cached_result(cache_key, rule, ttl=3600)
            
            # 发布规则创建事件
            if self.service_communication:
                await self.service_communication.publish_template_event(
                    "rule_created", input_data["template_id"], 
                    {"rule_id": rule.rule_id, "rule_type": rule.rule_type}
                )
            
            return ServiceResult(
                success=True,
                data=rule,
                metadata={"operation": "create", "rule_id": rule.rule_id}
            ).to_dict()
            
        except Exception as e:
            self.logger.error(f"规则创建失败: {e}")
            raise
    
    async def _handle_execute_rule(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理执行规则操作"""
        try:
            rule_id = input_data.get('rule_id')
            input_data_value = input_data.get('input_data', {})
            
            if not rule_id:
                raise LumoscribeException("缺少rule_id参数")
            
            # 检查缓存
            cache_key = f"rule_execute:{rule_id}:{hash(str(input_data_value)[:50])}"
            cached_result = await self.get_cached_result(cache_key)
            if cached_result:
                return ServiceResult(
                    success=True,
                    data=cached_result,
                    metadata={"source": "cache", "operation": "execute"}
                ).to_dict()
            
            # 获取规则
            rule = await self._get_rule_from_db(rule_id)
            if not rule:
                raise LumoscribeException(f"规则不存在: {rule_id}")
            
            # 执行规则
            result = await self.execute_rule(rule_id, input_data_value)
            
            # 缓存结果
            await self.set_cached_result(cache_key, result, ttl=1800)
            
            return ServiceResult(
                success=True,
                data=result,
                metadata={"operation": "execute", "rule_id": rule_id}
            ).to_dict()
            
        except Exception as e:
            self.logger.error(f"规则执行失败: {e}")
            raise
    
    async def _handle_validate_rules(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理验证规则操作"""
        try:
            rules = input_data.get('rules', [])
            
            if not rules:
                raise LumoscribeException("缺少rules参数")
            
            # 执行规则验证
            validation_result = await self.rule_engine.validate_rules(rules)
            
            return ServiceResult(
                success=True,
                data=validation_result,
                metadata={"operation": "validate", "rule_count": len(rules)}
            ).to_dict()
            
        except Exception as e:
            self.logger.error(f"规则验证失败: {e}")
            raise
    
    async def _handle_import_rules(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理导入规则操作"""
        try:
            rules_data = input_data.get('rules_data')
            template_id = input_data.get('template_id')
            
            if not rules_data:
                raise LumoscribeException("缺少rules_data参数")
            
            # 解析规则数据
            if isinstance(rules_data, str):
                try:
                    rules_data = json.loads(rules_data)
                except json.JSONDecodeError:
                    raise LumoscribeException("规则数据格式错误")
            
            imported_count = 0
            errors = []
            
            # 批量导入规则
            for rule_data in rules_data:
                try:
                    rule_data['template_id'] = template_id
                    rule_data['ai_generated'] = False  # 导入的规则标记为非AI生成
                    result = await self._handle_create_rule(rule_data)
                    if result['success']:
                        imported_count += 1
                except Exception as e:
                    errors.append(f"规则导入失败: {e}")
            
            result_data = {
                "imported_count": imported_count,
                "total_count": len(rules_data),
                "errors": errors,
                "success_rate": imported_count / len(rules_data) if rules_data else 0
            }
            
            return ServiceResult(
                success=len(errors) == 0,
                data=result_data,
                metadata={"operation": "import", "template_id": template_id}
            ).to_dict()
            
        except Exception as e:
            self.logger.error(f"规则导入失败: {e}")
            raise
    
    async def _handle_export_rules(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理导出规则操作"""
        try:
            template_id = input_data.get('template_id')
            rule_ids = input_data.get('rule_ids', [])
            
            if not template_id and not rule_ids:
                raise LumoscribeException("缺少template_id或rule_ids参数")
            
            # 获取规则
            if rule_ids:
                rules = await self._get_rules_by_ids(rule_ids)
            else:
                rules = await self._get_rules_by_template(template_id)
            
            # 转换为导出格式
            export_data = []
            for rule in rules:
                export_data.append({
                    "rule_id": rule.rule_id,
                    "rule_type": rule.rule_type,
                    "rule_expression": rule.rule_expression,
                    "priority": rule.priority,
                    "description": rule.description,
                    "is_active": rule.is_active,
                    "created_at": rule.created_at,
                    "updated_at": rule.updated_at
                })
            
            result_data = {
                "template_id": template_id,
                "rule_count": len(export_data),
                "rules": export_data,
                "export_time": datetime.utcnow().isoformat()
            }
            
            return ServiceResult(
                success=True,
                data=result_data,
                metadata={"operation": "export", "template_id": template_id}
            ).to_dict()
            
        except Exception as e:
            self.logger.error(f"规则导出失败: {e}")
            raise
    
    async def create_rule(self, rule_data: Dict[str, Any]) -> Dict[str, Any]:
        """创建规则（集成Phase 2 RuleLibrary模型）"""
        # 验证必需字段
        await self._validate_required_fields(rule_data, [
            "template_id", "rule_type", "rule_expression", "priority", "description"
        ])
        
        # 创建Phase 2 RuleLibrary模型实例
        rule = self.rule_model(
            rule_id=rule_data.get("rule_id"),
            template_id=rule_data["template_id"],
            rule_type=rule_data["rule_type"],
            rule_expression=rule_data["rule_expression"],
            priority=rule_data["priority"],
            description=rule_data["description"],
            is_active=rule_data.get("is_active", True),
            ai_generated=rule_data.get("ai_generated", False)
        )
        
        # 保存到数据库
        saved_rule = await self._save_rule_to_db(rule)
        
        return {
            "rule_id": saved_rule.rule_id,
            "message": "规则创建成功",
            "rule": saved_rule
        }
    
    async def execute_rule(self, rule_id: str, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """执行规则（集成Phase 2规则引擎）"""
        try:
            # TODO: 从Phase 2 RuleLibrary获取规则
            rule = await self._get_rule_from_db(rule_id)
            if not rule:
                raise LumoscribeException(f"规则不存在: {rule_id}")
            
            # TODO: 解析规则表达式
            # TODO: 执行规则并返回结果
            # TODO: 集成Phase 2的规则优先级和冲突解决
            
            # 暂时返回模拟结果
            result = {
                "rule_id": rule_id,
                "rule_type": rule.rule_type,
                "input_data": input_data,
                "result": "规则执行成功",
                "output_data": input_data,
                "execution_time": datetime.utcnow().isoformat()
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"规则执行失败: {e}")
            raise LumoscribeException(f"规则执行失败: {e}")
    
    async def get_industry_rules(self, industry_type: str) -> List[Dict[str, Any]]:
        """获取行业标准规则"""
        return self.industry_rules.get(industry_type, [])
    
    def _load_industry_rules(self) -> Dict[str, List[Dict[str, Any]]]:
        """加载行业标准规则库"""
        return {
            "software": [
                {
                    "rule_type": "naming_convention",
                    "rule_expression": "class_names_camel_case",
                    "priority": 10,
                    "description": "类名必须使用驼峰命名法"
                },
                {
                    "rule_type": "code_style",
                    "rule_expression": "indentation_4_spaces",
                    "priority": 9,
                    "description": "缩进必须使用4个空格"
                }
            ],
            "documentation": [
                {
                    "rule_type": "format",
                    "rule_expression": "markdown_headers",
                    "priority": 8,
                    "description": "文档必须使用Markdown标题格式"
                },
                {
                    "rule_type": "content",
                    "rule_expression": "no_first_person",
                    "priority": 7,
                    "description": "文档中避免使用第一人称"
                }
            ],
            "legal": [
                {
                    "rule_type": "format",
                    "rule_expression": "clause_numbering",
                    "priority": 10,
                    "description": "条款必须有序号"
                },
                {
                    "rule_type": "content",
                    "rule_expression": "mandatory_clauses",
                    "priority": 10,
                    "description": "必须包含法定条款"
                }
            ]
        }
    
    async def _save_rule_to_db(self, rule_data: Dict[str, Any]) -> Any:
        """保存规则到数据库（Phase 2集成）"""
        # TODO: 实现Phase 2 RuleLibrary模型的保存逻辑
        # 暂时返回模拟对象
        class MockRule:
            def __init__(self, data):
                for key, value in data.items():
                    setattr(self, key, value)
        
        return MockRule(rule_data)
    
    async def _get_rule_from_db(self, rule_id: str) -> Optional[Any]:
        """从数据库获取规则（Phase 2集成）"""
        # TODO: 实现Phase 2 RuleLibrary模型的查询逻辑
        # 暂时返回模拟对象
        rule_data = {
            "rule_id": rule_id,
            "rule_type": "test",
            "rule_expression": "test_expression",
            "priority": 5,
            "description": "测试规则",
            "is_active": True,
            "ai_generated": False,
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }
        
        class MockRule:
            def __init__(self, data):
                for key, value in data.items():
                    setattr(self, key, value)
        
        return MockRule(rule_data)
    
    async def _get_rules_by_ids(self, rule_ids: List[str]) -> List[Any]:
        """根据ID列表获取规则"""
        rules = []
        for rule_id in rule_ids:
            rule = await self._get_rule_from_db(rule_id)
            if rule:
                rules.append(rule)
        return rules
    
    async def _get_rules_by_template(self, template_id: str) -> List[Any]:
        """根据模板ID获取规则"""
        # TODO: 实现Phase 2 RuleLibrary模型的查询逻辑
        # 暂时返回模拟数据
        return []


class RuleExecutionEngine:
    """规则执行引擎"""
    
    def __init__(self):
        self.rule_validators = {
            "naming_convention": self._validate_naming_convention,
            "format": self._validate_format,
            "content": self._validate_content,
            "code_style": self._validate_code_style
        }
    
    async def validate_rules(self, rules: List[Dict[str, Any]]) -> Dict[str, Any]:
        """验证规则的完整性和一致性"""
        validation_results = []
        
        for i, rule in enumerate(rules):
            # 检查基本结构
            required_fields = ['rule_type', 'rule_expression', 'priority', 'description']
            for field in required_fields:
                if field not in rule:
                    validation_results.append({
                        "rule_index": i,
                        "field": field,
                        "status": "error",
                        "message": f"缺少必需字段: {field}"
                    })
            
            # 检查优先级范围
            if 'priority' in rule and not (1 <= rule['priority'] <= 10):
                validation_results.append({
                    "rule_index": i,
                    "field": "priority",
                    "status": "warning",
                    "message": "优先级应在1-10之间"
                })
            
            # 检查规则类型
            if 'rule_type' in rule and rule['rule_type'] not in self.rule_validators:
                validation_results.append({
                    "rule_index": i,
                    "field": "rule_type",
                    "status": "warning",
                    "message": f"未知的规则类型: {rule['rule_type']}"
                })
        
        return {
            "valid": len([r for r in validation_results if r["status"] == "error"]) == 0,
            "errors": [r for r in validation_results if r["status"] == "error"],
            "warnings": [r for r in validation_results if r["status"] == "warning"],
            "total_rules": len(rules),
            "validation_time": datetime.utcnow().isoformat()
        }
    
    def _validate_naming_convention(self, rule_expression: str, input_data: Dict[str, Any]) -> bool:
        """验证命名约定规则"""
        # TODO: 实现具体的命名约定验证逻辑
        return True
    
    def _validate_format(self, rule_expression: str, input_data: Dict[str, Any]) -> bool:
        """验证格式规则"""
        # TODO: 实现具体的格式验证逻辑
        return True
    
    def _validate_content(self, rule_expression: str, input_data: Dict[str, Any]) -> bool:
        """验证内容规则"""
        # TODO: 实现具体的内容验证逻辑
        return True
    
    def _validate_code_style(self, rule_expression: str, input_data: Dict[str, Any]) -> bool:
        """验证代码风格规则"""
        # TODO: 实现具体的代码风格验证逻辑
        return True


class RuleConflictResolver:
    """规则冲突解决器"""
    
    def __init__(self):
        self.conflict_strategies = {
            "priority_based": self._resolve_by_priority,
            "latest_wins": self._resolve_latest_wins,
            "consensus": self._resolve_consensus
        }
    
    def resolve_conflicts(self, rules: List[Dict[str, Any]], strategy: str = "priority_based") -> List[Dict[str, Any]]:
        """解决规则冲突"""
        if strategy in self.conflict_strategies:
            return self.conflict_strategies[strategy](rules)
        else:
            return self._resolve_by_priority(rules)
    
    def _resolve_by_priority(self, rules: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """基于优先级解决冲突"""
        # 按优先级排序，保留高优先级规则
        return sorted(rules, key=lambda x: x.get('priority', 0), reverse=True)
    
    def _resolve_latest_wins(self, rules: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """最新规则优先"""
        # 按更新时间排序，保留最新规则
        return sorted(rules, key=lambda x: x.get('updated_at', ''), reverse=True)
    
    def _resolve_consensus(self, rules: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """共识解决"""
        # TODO: 实现共识算法
        return rules


class RuleTester:
    """规则测试框架"""
    
    def __init__(self):
        self.test_results = []
    
    async def test_rule(self, rule: Dict[str, Any], test_cases: List[Dict[str, Any]]) -> Dict[str, Any]:
        """测试单个规则"""
        passed = 0
        failed = 0
        errors = []
        
        for test_case in test_cases:
            try:
                # TODO: 执行规则测试
                # result = await self._execute_rule_test(rule, test_case)
                result = True  # 暂时模拟
                
                if result:
                    passed += 1
                else:
                    failed += 1
            except Exception as e:
                failed += 1
                errors.append(str(e))
        
        return {
            "rule_id": rule.get('rule_id'),
            "total_tests": len(test_cases),
            "passed": passed,
            "failed": failed,
            "success_rate": passed / len(test_cases) if test_cases else 0,
            "errors": errors,
            "test_time": datetime.utcnow().isoformat()
        }
    
    def generate_test_report(self) -> Dict[str, Any]:
        """生成测试报告"""
        total_tests = sum(result['total_tests'] for result in self.test_results)
        total_passed = sum(result['passed'] for result in self.test_results)
        total_failed = sum(result['failed'] for result in self.test_results)
        
        return {
            "total_rules": len(self.test_results),
            "total_tests": total_tests,
            "total_passed": total_passed,
            "total_failed": total_failed,
            "overall_success_rate": total_passed / total_tests if total_tests > 0 else 0,
            "detailed_results": self.test_results,
            "report_time": datetime.utcnow().isoformat()
        }