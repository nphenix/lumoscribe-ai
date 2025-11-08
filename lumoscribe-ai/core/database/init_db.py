#!/usr/bin/env python3
"""
Lumoscribe AI - 数据库初始化脚本
基于Phase 2数据模型的数据库初始化
"""

from ..database.connection import engine
from ..models.template_models import TemplateLibrary, TemplateSet, TemplateMeta, Placeholder, RuleLibrary, AIRecommendation, Base
import logging

logger = logging.getLogger(__name__)

def init_database():
    """初始化数据库表"""
    try:
        # 创建所有表
        Base.metadata.create_all(bind=engine)
        logger.info("✅ Phase 2 数据库表初始化成功")
        logger.info("   - template_library (模板库)")
        logger.info("   - template_set (模板集合)")
        logger.info("   - template_meta (模板元数据)")
        logger.info("   - placeholder (占位符)")
        logger.info("   - rule_library (规则库)")
        logger.info("   - ai_recommendation (AI推荐)")
        
        return True
    except Exception as e:
        logger.error(f"❌ Phase 2 数据库初始化失败: {e}")
        return False

def test_connection():
    """测试数据库连接"""
    try:
        with engine.connect() as conn:
            conn.execute("SELECT 1")
        logger.info("✅ Phase 2 数据库连接测试通过")
        return True
    except Exception as e:
        logger.error(f"❌ Phase 2 数据库连接测试失败: {e}")
        return False

def get_model_info():
    """获取Phase 2模型信息"""
    models = [
        TemplateLibrary,
        TemplateSet,
        TemplateMeta,
        Placeholder,
        RuleLibrary,
        AIRecommendation
    ]
    
    model_info = []
    for model in models:
        model_info.append({
            "table_name": model.__tablename__,
            "model_name": model.__name__,
            "columns": [column.name for column in model.__table__.columns]
        })
    
    return model_info

def create_indexes():
    """创建数据库索引以提高查询性能"""
    try:
        # TemplateLibrary索引
        from sqlalchemy import Index
        
        Index("idx_template_library_name", TemplateLibrary.library_name).create(engine)
        Index("idx_template_library_created_at", TemplateLibrary.created_at).create(engine)
        
        # TemplateSet索引
        Index("idx_template_set_library_id", TemplateSet.library_id).create(engine)
        Index("idx_template_set_name", TemplateSet.set_name).create(engine)
        Index("idx_template_set_created_at", TemplateSet.created_at).create(engine)
        
        # TemplateMeta索引
        Index("idx_template_meta_set_id", TemplateMeta.set_id).create(engine)
        Index("idx_template_meta_type", TemplateMeta.template_type).create(engine)
        Index("idx_template_meta_version", TemplateMeta.version).create(engine)
        Index("idx_template_meta_created_at", TemplateMeta.created_at).create(engine)
        Index("idx_template_meta_updated_at", TemplateMeta.updated_at).create(engine)
        
        # Placeholder索引
        Index("idx_placeholder_template_id", Placeholder.template_id).create(engine)
        Index("idx_placeholder_field_name", Placeholder.field_name).create(engine)
        Index("idx_placeholder_field_type", Placeholder.field_type).create(engine)
        
        # RuleLibrary索引
        Index("idx_rule_library_template_id", RuleLibrary.template_id).create(engine)
        Index("idx_rule_library_type", RuleLibrary.rule_type).create(engine)
        Index("idx_rule_library_priority", RuleLibrary.priority).create(engine)
        Index("idx_rule_library_active", RuleLibrary.is_active).create(engine)
        
        # AIRecommendation索引
        Index("idx_ai_recommendation_template_id", AIRecommendation.template_id).create(engine)
        Index("idx_ai_recommendation_placeholder_id", AIRecommendation.placeholder_id).create(engine)
        Index("idx_ai_recommendation_model_source", AIRecommendation.model_source).create(engine)
        Index("idx_ai_recommendation_generated_at", AIRecommendation.generated_at).create(engine)
        Index("idx_ai_recommendation_is_applied", AIRecommendation.is_applied).create(engine)
        
        logger.info("✅ Phase 2 数据库索引创建成功")
        return True
    except Exception as e:
        logger.error(f"❌ Phase 2 数据库索引创建失败: {e}")
        return False

if __name__ == "__main__":
    print("🔧 Phase 2 数据库初始化...")
    
    if test_connection():
        if init_database():
            print("🎉 Phase 2 数据库初始化完成")
            
            # 显示模型信息
            print("\n📋 Phase 2 数据模型信息:")
            for info in get_model_info():
                print(f"   {info['table_name']} -> {info['model_name']}")
                print(f"      字段: {', '.join(info['columns'])}")
        else:
            print("❌ Phase 2 数据库初始化失败")
    else:
        print("❌ Phase 2 数据库连接失败")