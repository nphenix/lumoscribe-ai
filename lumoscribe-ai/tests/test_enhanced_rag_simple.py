#!/usr/bin/env python3
"""
简化的增强RAG实现测试
专注于测试混合搜索、QueryFusionRetriever、MMR检索和元数据过滤功能
"""

import logging
import time
import json
import os
import sys
from pathlib import Path

# 设置测试环境
current_dir = Path(__file__).parent
project_root = current_dir.parent
os.environ['PYTHONPATH'] = str(project_root)
sys.path.insert(0, str(project_root))

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_basic_functionality():
    """测试基本功能"""
    logger.info("开始测试基本功能...")
    
    try:
        # 测试导入
        from services.index_management.enhanced_hybrid_query_processor import (
            HybridSearchConfig,
            create_hybrid_search_config
        )
        logger.info("✓ enhanced_hybrid_query_processor 导入成功")
        
        from services.knowledge_base.enhanced_vector_store import (
            create_enhanced_vector_store,
            create_hybrid_vector_store_config
        )
        logger.info("✓ enhanced_vector_store 导入成功")
        
        # 测试配置创建
        hybrid_config = create_hybrid_search_config(
            search_mode="hybrid",
            similarity_top_k=5,
            alpha=0.75
        )
        logger.info("✓ 混合搜索配置创建成功")
        
        mmr_config = create_hybrid_search_config(
            search_mode="mmr",
            similarity_top_k=5,
            mmr_threshold=0.5
        )
        logger.info("✓ MMR配置创建成功")
        
        # 测试向量存储配置
        vector_config = create_hybrid_vector_store_config(
            database_path='./test_vector_store',
            collection_name='test_collection',
            hybrid_search_enabled=True,
            mmr_enabled=True
        )
        logger.info("✓ 向量存储配置创建成功")
        
        # 测试配置验证
        assert hybrid_config.search_mode == "hybrid"
        assert hybrid_config.alpha == 0.75
        assert mmr_config.search_mode == "mmr"
        assert mmr_config.mmr_threshold == 0.5
        # vector_config是字典，使用键访问
        assert vector_config['hybrid_search_enabled'] == True
        assert vector_config['mmr_enabled'] == True
        
        logger.info("✓ 基本功能测试通过")
        return True
        
    except Exception as e:
        logger.error(f"✗ 基本功能测试失败: {e}")
        return False

def test_hybrid_search():
    """测试混合搜索功能"""
    logger.info("开始测试混合搜索功能...")
    
    try:
        from services.index_management.enhanced_hybrid_query_processor import (
            HybridSearchConfig,
            create_hybrid_search_config,
            EnhancedHybridQueryProcessor,
            create_enhanced_hybrid_query_processor
        )
        
        # 创建混合搜索配置
        config = create_hybrid_search_config(
            search_mode="hybrid",
            similarity_top_k=5,
            alpha=0.75
        )
        
        # 创建处理器
        processor = create_enhanced_hybrid_query_processor(config=config)
        
        if processor:
            logger.info("✓ 增强混合查询处理器创建成功")
            
            # 测试查询处理
            test_query = "什么是人工智能？"
            result = processor.process_hybrid_query_sync(test_query)
            
            # 验证结果
            assert result is not None
            assert 'status' in result
            assert 'query_mode' in result
            assert result['query_mode'] == "hybrid"
            assert 'alpha' in result['retrieval_config']
            assert result['retrieval_config']['alpha'] == 0.75
            
            logger.info(f"✓ 混合搜索测试通过: {result.get('status', 'unknown')}")
            return True
        else:
            logger.error("✗ 增强混合查询处理器创建失败")
            return False
            
    except Exception as e:
        logger.error(f"✗ 混合搜索测试失败: {e}")
        return False

def test_mmr_retrieval():
    """测试MMR检索功能"""
    logger.info("开始测试MMR检索功能...")
    
    try:
        from services.index_management.enhanced_hybrid_query_processor import (
            HybridSearchConfig,
            create_hybrid_search_config,
            EnhancedHybridQueryProcessor,
            create_enhanced_hybrid_query_processor
        )
        
        # 创建MMR配置
        config = create_hybrid_search_config(
            search_mode="mmr",
            similarity_top_k=5,
            mmr_threshold=0.5
        )
        
        # 创建处理器
        processor = create_enhanced_hybrid_query_processor(config=config)
        
        if processor:
            logger.info("✓ 增强混合查询处理器创建成功")
            
            # 测试查询处理
            test_query = "人工智能的发展历史"
            result = processor.process_hybrid_query_sync(test_query)
            
            # 验证结果
            assert result is not None
            assert 'status' in result
            assert 'query_mode' in result
            assert result['query_mode'] == "mmr"
            assert 'mmr_threshold' in result['retrieval_config']
            assert result['retrieval_config']['mmr_threshold'] == 0.5
            
            logger.info(f"✓ MMR检索测试通过: {result.get('status', 'unknown')}")
            return True
        else:
            logger.error("✗ 增强混合查询处理器创建失败")
            return False
            
    except Exception as e:
        logger.error(f"✗ MMR检索测试失败: {e}")
        return False

def test_metadata_filtering():
    """测试元数据过滤功能"""
    logger.info("开始测试元数据过滤功能...")
    
    try:
        from services.index_management.enhanced_hybrid_query_processor import (
            HybridSearchConfig,
            create_hybrid_search_config,
            EnhancedHybridQueryProcessor,
            create_enhanced_hybrid_query_processor
        )
        
        # 创建带元数据过滤的配置
        config = create_hybrid_search_config(
            search_mode="hybrid",
            similarity_top_k=5
        )
        # 手动添加元数据过滤配置
        config.metadata_filters_enabled = True
        config.metadata_filters = {
            'file_type': 'txt',
            'source': 'test'
        }
        
        # 创建处理器
        processor = create_enhanced_hybrid_query_processor(config=config)
        
        if processor:
            logger.info("✓ 增强混合查询处理器创建成功")
            
            # 测试查询处理
            test_query = "文档处理技术"
            result = processor.process_hybrid_query_sync(test_query)
            
            # 验证结果
            assert result is not None
            assert 'status' in result
            assert 'metadata_filters' in result['retrieval_config']
            assert result['retrieval_config']['metadata_filters'] is not None
            
            logger.info(f"✓ 元数据过滤测试通过: {result.get('status', 'unknown')}")
            return True
        else:
            logger.error("✗ 增强混合查询处理器创建失败")
            return False
            
    except Exception as e:
        logger.error(f"✗ 元数据过滤测试失败: {e}")
        return False

def test_query_fusion():
    """测试QueryFusion功能"""
    logger.info("开始测试QueryFusion功能...")
    
    try:
        from services.index_management.enhanced_hybrid_query_processor import (
            HybridSearchConfig,
            create_hybrid_search_config,
            EnhancedHybridQueryProcessor,
            create_enhanced_hybrid_query_processor
        )
        
        # 创建QueryFusion配置
        config = create_hybrid_search_config(
            search_mode="hybrid",
            query_fusion_enabled=True
        )
        
        # 创建处理器
        processor = create_enhanced_hybrid_query_processor(config=config)
        
        if processor:
            logger.info("✓ 增强混合查询处理器创建成功")
            
            # 测试查询处理
            test_query = "机器学习模型评估"
            result = processor.process_hybrid_query_sync(test_query)
            
            # 验证结果
            assert result is not None
            assert 'status' in result
            assert 'query_fusion_enabled' in result['retrieval_config']
            assert result['retrieval_config']['query_fusion_enabled'] == True
            
            logger.info(f"✓ QueryFusion测试通过: {result.get('status', 'unknown')}")
            return True
        else:
            logger.error("✗ 增强混合查询处理器创建失败")
            return False
            
    except Exception as e:
        logger.error(f"✗ QueryFusion测试失败: {e}")
        return False

def test_vector_store_modes():
    """测试不同的VectorStoreQueryMode"""
    logger.info("开始测试VectorStoreQueryMode...")
    
    try:
        from services.index_management.enhanced_hybrid_query_processor import (
            HybridSearchConfig,
            create_hybrid_search_config,
            EnhancedHybridQueryProcessor,
            create_enhanced_hybrid_query_processor
        )
        
        modes = ["default", "sparse", "hybrid", "mmr"]
        test_query = "人工智能技术概述"
        
        for mode in modes:
            # 创建特定模式的配置
            config = create_hybrid_search_config(
                search_mode=mode,
                similarity_top_k=5
            )
            
            # 创建处理器
            processor = create_enhanced_hybrid_query_processor(config=config)
            
            if processor:
                # 测试查询处理
                result = processor.process_hybrid_query_sync(test_query)
                
                # 验证结果
                assert result is not None
                assert 'status' in result
                assert result['query_mode'] == mode
                
                logger.info(f"✓ {mode}模式测试通过: {result.get('status', 'unknown')}")
            else:
                logger.error(f"✗ {mode}模式处理器创建失败")
                return False
        
        logger.info("✓ VectorStoreQueryMode测试通过")
        return True
        
    except Exception as e:
        logger.error(f"✗ VectorStoreQueryMode测试失败: {e}")
        return False

def main():
    """主函数"""
    print("开始增强RAG实现测试...")
    
    # 运行所有测试
    tests = [
        ("基本功能测试", test_basic_functionality),
        ("混合搜索功能测试", test_hybrid_search),
        ("MMR检索功能测试", test_mmr_retrieval),
        ("元数据过滤功能测试", test_metadata_filtering),
        ("QueryFusion功能测试", test_query_fusion),
        ("VectorStoreQueryMode测试", test_vector_store_modes)
    ]
    
    passed_tests = 0
    total_tests = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n运行测试: {test_name}")
        try:
            if test_func():
                passed_tests += 1
                print(f"✓ {test_name} 通过")
            else:
                print(f"✗ {test_name} 失败")
        except Exception as e:
            print(f"✗ {test_name} 异常: {e}")
    
    # 输出测试结果
    print(f"\n测试结果: {passed_tests}/{total_tests} 通过")
    
    if passed_tests == total_tests:
        print("\n🎉 所有测试通过！增强RAG实现功能正常工作。")
        return True
    else:
        print("\n❌ 部分测试失败，请检查实现。")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)