#!/usr/bin/env python3
"""
GJB438C合规检查模块
Phase 3核心组件 - 企业级合规检查系统
"""

# 核心组件导入
from .rule_engine import ComplianceRuleEngine, ComplianceRule, ComplianceLevel
from .knowledge_graph import KnowledgeGraphEngine, KnowledgeNode, KnowledgeRelation
from .ai_agent import AIComplianceAgent, ComplianceAnalysisResult
from .batch_checker import BatchComplianceChecker
from .fix_suggester import SmartFixSuggester, FixSuggestion, FixStrategy
from .report_generator import ComplianceReportGenerator, ComplianceReport

# 数据模型导入
from .models import (
    ComplianceCheckRequest, ComplianceCheckResponse,
    ComplianceViolation, ComplianceScore, ComplianceCategory,
    KnowledgeGraphQuery, FixSuggestionRequest, FixSuggestionResponse,
    BatchComplianceRequest, BatchComplianceResponse, ComplianceReportRequest
)

__all__ = [
    # 核心组件
    'ComplianceRuleEngine',
    'KnowledgeGraphEngine', 
    'AIComplianceAgent',
    'BatchComplianceChecker',
    'SmartFixSuggester',
    'ComplianceReportGenerator',
    
    # 数据模型
    'ComplianceRule',
    'ComplianceLevel',
    'KnowledgeNode',
    'KnowledgeRelation',
    'ComplianceAnalysisResult',
    'FixSuggestion',
    'FixStrategy',
    'ComplianceReport',
    
    # 请求响应模型
    'ComplianceCheckRequest',
    'ComplianceCheckResponse',
    'ComplianceViolation',
    'ComplianceScore',
    'ComplianceCategory',
    'KnowledgeGraphQuery',
    'FixSuggestionRequest',
    'FixSuggestionResponse',
    'BatchComplianceRequest',
    'BatchComplianceResponse',
    'ComplianceReportRequest'
]

# 版本信息
__version__ = "3.0.0"
__author__ = "Lumoscribe AI Team"
__description__ = "GJB438C企业级合规检查系统"