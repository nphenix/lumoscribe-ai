#!/usr/bin/env python3
"""
增强RAG系统演示
展示混合搜索、QueryFusionRetriever、MMR检索和元数据过滤功能的使用
"""

import os
import sys
from pathlib import Path

# 设置环境
current_dir = Path(__file__).parent
project_root = current_dir.parent
os.environ['PYTHONPATH'] = str(project_root)
sys.path.insert(0, str(project_root))

import logging
from services.index_management.enhanced_hybrid_query_processor import (
    HybridSearchConfig,
    create_hybrid_search_config,
    EnhancedHybridQueryProcessor,
    create_enhanced_hybrid_query_processor
)
from services.knowledge_base.enhanced_vector_store import (
    create_enhanced_vector_store,
    create_hybrid_vector_store_config
)
from core.pipeline.complete_processing_pipeline import CompleteProcessingPipeline

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def demo_hybrid_search():
    """演示混合搜索功能"""
    print("\n=== 混合搜索演示 ===")
    
    # 创建混合搜索配置
    config = create_hybrid_search_config(
        search_mode="hybrid",
        similarity_top_k=5,
        alpha=0.75  # 75%向量搜索 + 25%关键词搜索
    )
    
    # 创建处理器
    processor = create_enhanced_hybrid_query_processor(config=config)
    
    # 执行查询
    query = "什么是人工智能的发展历史？"
    result = processor.process_hybrid_query_sync(query)
    
    print(f"查询: {query}")
    print(f"搜索模式: {result['query_mode']}")
    print(f"Alpha值: {result['retrieval_config']['alpha']}")
    print(f"答案: {result['answer']}")
    print(f"置信度: {result['confidence']}")
    print(f"处理时间: {result['processing_time']:.3f}秒")

def demo_mmr_retrieval():
    """演示MMR检索功能"""
    print("\n=== MMR检索演示 ===")
    
    # 创建MMR配置
    config = create_hybrid_search_config(
        search_mode="mmr",
        similarity_top_k=5,
        mmr_threshold=0.5  # 控制多样性
    )
    
    # 创建处理器
    processor = create_enhanced_hybrid_query_processor(config=config)
    
    # 执行查询
    query = "机器学习算法有哪些类型？"
    result = processor.process_hybrid_query_sync(query)
    
    print(f"查询: {query}")
    print(f"搜索模式: {result['query_mode']}")
    print(f"MMR阈值: {result['retrieval_config']['mmr_threshold']}")
    print(f"答案: {result['answer']}")
    print(f"置信度: {result['confidence']}")
    print(f"处理时间: {result['processing_time']:.3f}秒")

def demo_query_fusion():
    """演示QueryFusion功能"""
    print("\n=== QueryFusion演示 ===")
    
    # 创建QueryFusion配置
    config = create_hybrid_search_config(
        search_mode="hybrid",
        query_fusion_enabled=True,
        query_fusion_num_queries=4,  # 生成4个查询变体
        query_fusion_mode="relative_score"
    )
    
    # 创建处理器
    processor = create_enhanced_hybrid_query_processor(config=config)
    
    # 执行查询
    query = "深度学习在自然语言处理中的应用"
    result = processor.process_hybrid_query_sync(query)
    
    print(f"查询: {query}")
    print(f"QueryFusion启用: {result['retrieval_config']['query_fusion_enabled']}")
    print(f"答案: {result['answer']}")
    print(f"置信度: {result['confidence']}")
    print(f"处理时间: {result['processing_time']:.3f}秒")

def demo_metadata_filtering():
    """演示元数据过滤功能"""
    print("\n=== 元数据过滤演示 ===")
    
    # 创建带元数据过滤的配置
    config = create_hybrid_search_config(
        search_mode="hybrid",
        similarity_top_k=5
    )
    
    # 添加元数据过滤器
    config.metadata_filters_enabled = True
    config.metadata_filters = {
        'file_type': 'pdf',
        'source': 'technical_docs',
        'category': 'ai'
    }
    
    # 创建处理器
    processor = create_enhanced_hybrid_query_processor(config=config)
    
    # 执行查询
    query = "神经网络的基本原理"
    result = processor.process_hybrid_query_sync(query)
    
    print(f"查询: {query}")
    print(f"元数据过滤器: {result['retrieval_config']['metadata_filters']}")
    print(f"答案: {result['answer']}")
    print(f"置信度: {result['confidence']}")
    print(f"处理时间: {result['processing_time']:.3f}秒")

def demo_vector_store_modes():
    """演示不同的VectorStoreQueryMode"""
    print("\n=== VectorStoreQueryMode演示 ===")
    
    modes = ["default", "sparse", "hybrid", "mmr"]
    query = "计算机视觉的主要技术有哪些？"
    
    for mode in modes:
        print(f"\n--- {mode.upper()} 模式 ---")
        
        # 创建特定模式的配置
        config = create_hybrid_search_config(
            search_mode=mode,
            similarity_top_k=5
        )
        
        # 创建处理器
        processor = create_enhanced_hybrid_query_processor(config=config)
        
        # 执行查询
        result = processor.process_hybrid_query_sync(query)
        
        print(f"查询: {query}")
        print(f"搜索模式: {result['query_mode']}")
        print(f"答案: {result['answer']}")
        print(f"置信度: {result['confidence']}")
        print(f"处理时间: {result['processing_time']:.3f}秒")

def demo_complete_pipeline():
    """演示完整的处理管道"""
    print("\n=== 完整处理管道演示 ===")
    
    try:
        # 创建处理管道
        pipeline = CompleteProcessingPipeline()
        
        # 执行查询
        query = "强化学习在游戏AI中的应用"
        result = pipeline.query_and_get_answer(query, top_k=5)
        
        print(f"查询: {query}")
        print(f"答案: {result['answer']}")
        print(f"置信度: {result['confidence']}")
        print(f"处理时间: {result['processing_time']:.3f}秒")
        print(f"来源数量: {len(result.get('sources', []))}")
        
    except Exception as e:
        print(f"完整处理管道演示失败: {e}")

def demo_configuration_options():
    """演示配置选项"""
    print("\n=== 配置选项演示 ===")
    
    # 创建高级配置
    config = HybridSearchConfig(
        search_mode="hybrid",
        similarity_top_k=10,
        sparse_top_k=10,
        alpha=0.8,  # 80%向量搜索
        hybrid_ranker="rrf",  # 倒数排名融合
        mmr_threshold=0.3,
        mmr_top_k=10,
        query_fusion_enabled=True,
        query_fusion_num_queries=6,
        query_fusion_mode="reciprocal_rank",
        metadata_filters_enabled=True,
        metadata_filters={
            'document_type': 'research_paper',
            'year': '2023',
            'topic': 'machine_learning'
        },
        response_mode="tree_summarize",
        use_async=True
    )
    
    # 创建处理器
    processor = create_enhanced_hybrid_query_processor(config=config)
    
    # 获取检索器统计信息
    stats = processor.get_retriever_stats()
    
    print("配置统计信息:")
    print(f"  搜索模式: {stats['config']['search_mode']}")
    print(f"  相似度Top-K: {stats['config']['similarity_top_k']}")
    print(f"  稀疏Top-K: {stats['config']['sparse_top_k']}")
    print(f"  Alpha值: {stats['config']['alpha']}")
    print(f"  混合排名器: {stats['config']['hybrid_ranker']}")
    print(f"  MMR阈值: {stats['config']['mmr_threshold']}")
    print(f"  QueryFusion启用: {stats['config']['query_fusion_enabled']}")
    print(f"  QueryFusion查询数: {stats['config']['query_fusion_num_queries']}")
    print(f"  响应模式: {stats['config']['response_mode']}")
    print(f"  异步处理: {stats['config']['use_async']}")
    
    print("\n组件状态:")
    for component, status in stats['components'].items():
        print(f"  {component}: {'✓' if status else '✗'}")

def main():
    """主函数"""
    print("🚀 增强RAG系统演示")
    print("=" * 50)
    
    # 运行各种演示
    demos = [
        demo_hybrid_search,
        demo_mmr_retrieval,
        demo_query_fusion,
        demo_metadata_filtering,
        demo_vector_store_modes,
        demo_complete_pipeline,
        demo_configuration_options
    ]
    
    for demo in demos:
        try:
            demo()
        except Exception as e:
            print(f"演示失败: {e}")
    
    print("\n" + "=" * 50)
    print("✅ 演示完成！")
    print("\n💡 提示:")
    print("- 混合搜索结合了向量和关键词搜索的优势")
    print("- MMR检索提高了结果的多样性")
    print("- QueryFusion通过多查询变体提升搜索质量")
    print("- 元数据过滤可以精确控制搜索范围")
    print("- 不同的查询模式适用于不同的场景")

if __name__ == "__main__":
    main()