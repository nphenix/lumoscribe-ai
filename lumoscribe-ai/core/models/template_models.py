#!/usr/bin/env python3
"""
Lumoscribe AI - Phase 2 核心数据模型
基于Phase 2架构设计的模板驱动数据模型
"""

from sqlalchemy import Column, String, Text, JSON, DateTime, Boolean, Integer, Float, ForeignKey, Index
from sqlalchemy.orm import DeclarativeBase, relationship
from datetime import datetime
import uuid

# 创建自定义的DeclarativeBase类
class Base(DeclarativeBase):
    pass

def generate_uuid():
    """生成UUID"""
    return str(uuid.uuid4())

class TemplateLibrary(Base):
    """Phase 2: TemplateLibrary模型 - 模板库存储"""
    __tablename__ = "template_library"
    
    # 基础字段
    library_id = Column(String, primary_key=True, default=generate_uuid)
    library_name = Column(String, nullable=False)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Phase 2 AI功能字段
    ai_enabled = Column(Boolean, default=False)
    
    # 关系
    template_sets = relationship("TemplateSet", back_populates="library", cascade="all, delete-orphan")

class TemplateSet(Base):
    """Phase 2: TemplateSet模型 - 模板集合"""
    __tablename__ = "template_set"
    
    # 基础字段
    id = Column(String, primary_key=True, default=generate_uuid)
    library_id = Column(String, ForeignKey("template_library.library_id"), nullable=False)
    name = Column(String, nullable=False)  # 重命名 set_name 为 name
    directory_path = Column(String, nullable=False)
    description = Column(Text)
    content = Column(Text)  # 添加 content 字段
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Phase 2 AI辅助字段
    ai_assist_enabled = Column(Boolean, default=False)
    
    # Phase 2版本控制字段
    version = Column(String, default="1.0.0")
    
    # Phase 2状态管理字段
    status = Column(String, default="active")  # active, inactive, archived
    
    # 添加测试要求的字段
    is_active = Column(Boolean, default=True)
    priority = Column(Integer, default=0)
    
    # 关系
    library = relationship("TemplateLibrary", back_populates="template_sets")
    templates = relationship("TemplateMeta", back_populates="template_set", cascade="all, delete-orphan")

class TemplateMeta(Base):
    """Phase 2: TemplateMeta模型 - 模板元数据"""
    __tablename__ = "template_meta"
    
    # 基础字段
    template_id = Column(String, primary_key=True, default=generate_uuid)
    template_set_id = Column(String, ForeignKey("template_set.id"), nullable=False)
    template_name = Column(String, nullable=False)
    template_type = Column(String, nullable=False)  # GJB438C文档类型
    version = Column(String, nullable=False)  # 语义化版本号
    description = Column(Text)
    
    # Phase 2核心字段
    template_structure = Column(JSON)  # 模板结构（JSON格式）
    ai_prompt_templates = Column(JSON)  # AI提示词模板（JSON数组）
    ai_suggestions = Column(JSON)  # AI建议配置（JSON）
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Phase 2 AI训练时间字段
    ai_last_trained = Column(DateTime)
    
    # 关系
    template_set = relationship("TemplateSet", back_populates="templates")
    placeholders = relationship("Placeholder", back_populates="template", cascade="all, delete-orphan")
    rules = relationship("RuleLibrary", back_populates="template", cascade="all, delete-orphan")

class Placeholder(Base):
    """Phase 2: Placeholder模型 - 占位符管理"""
    __tablename__ = "placeholder"
    
    # 基础字段
    placeholder_id = Column(String, primary_key=True, default=generate_uuid)
    template_id = Column(String, ForeignKey("template_meta.template_id"), nullable=False)
    field_name = Column(String, nullable=False)  # 字段名称（唯一标识）
    field_type = Column(String, nullable=False)  # text, number, date, enum, table, calculated
    
    # Phase 2约束条件字段
    constraints = Column(JSON)  # 约束条件（JSON格式）
    default_value = Column(String)
    
    # Phase 2验证规则字段
    validation_rules = Column(JSON)  # 验证规则（JSON格式）
    
    # Phase 2 AI建议字段
    ai_suggestion_enabled = Column(Boolean, default=False)
    
    # Phase 2 AI上下文字段
    ai_context = Column(JSON)  # AI上下文信息（JSON）
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow)
    last_modified = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    template = relationship("TemplateMeta", back_populates="placeholders")

class RuleLibrary(Base):
    """Phase 2: RuleLibrary模型 - 规则库"""
    __tablename__ = "rule_library"
    
    # 基础字段
    id = Column(String, primary_key=True, default=generate_uuid)
    template_id = Column(String, ForeignKey("template_meta.template_id"), nullable=False)
    rule_type = Column(String, nullable=False)  # filling, validation, dependency, business
    rule_expression = Column(String, nullable=False)  # Phase 2规则表达式字段
    priority = Column(Integer)  # Phase 2优先级字段 (1-10)
    description = Column(Text)
    is_active = Column(Boolean, default=True)  # Phase 2激活状态字段
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Phase 2 AI生成字段
    ai_generated = Column(Boolean, default=False)
    
    # 关系
    template = relationship("TemplateMeta", back_populates="rules")

class AIRecommendation(Base):
    """Phase 2: AIRecommendation模型 - AI推荐"""
    __tablename__ = "ai_recommendation"
    
    # 基础字段
    recommendation_id = Column(String, primary_key=True, default=generate_uuid)
    template_id = Column(String, ForeignKey("template_meta.template_id"), nullable=False)
    placeholder_id = Column(String, ForeignKey("placeholder.placeholder_id"))
    
    # Phase 2推荐内容字段
    recommendation_text = Column(Text)
    
    # Phase 2置信度字段 (0.0-1.0)
    confidence_score = Column(Float)
    
    # Phase 2模型来源字段 (model1, model2, consensus)
    model_source = Column(String)
    
    # 时间戳
    generated_at = Column(DateTime, default=datetime.utcnow)
    
    # Phase 2应用状态字段
    is_applied = Column(Boolean, default=False)
    applied_at = Column(DateTime)
    
    # Phase 2反馈评分字段 (1-5星)
    feedback_score = Column(Integer)
    
    # Phase 2上下文数据字段
    context_data = Column(JSON)
    
    # 关系
    template = relationship("TemplateMeta")
    placeholder = relationship("Placeholder")

# 统一的表参数配置
__table_args__ = {"schema": "public"}

# 为常用查询字段添加索引
Index('idx_template_library_name', TemplateLibrary.library_name)
Index('idx_template_set_library_id', TemplateSet.library_id)
Index('idx_template_set_name', TemplateSet.name)
Index('idx_template_meta_set_id', TemplateMeta.template_set_id)
Index('idx_template_meta_type', TemplateMeta.template_type)
Index('idx_placeholder_template_id', Placeholder.template_id)
Index('idx_rule_library_template_id', RuleLibrary.template_id)
Index('idx_rule_library_type', RuleLibrary.rule_type)
Index('idx_ai_recommendation_template_id', AIRecommendation.template_id)