#!/usr/bin/env python3
"""
测试增强的RAG实现
验证混合搜索、QueryFusionRetriever、MMR检索和元数据过滤功能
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

# 导入测试目标
try:
    from core.pipeline.complete_processing_pipeline import CompleteProcessingPipeline
    from services.index_management.enhanced_hybrid_query_processor import (
        HybridSearchConfig,
        create_hybrid_search_config
    )
    from services.knowledge_base.llamaindex_enhanced_retriever import (
        RetrievalConfig,
        create_enhanced_retriever
    )
    from services.knowledge_base.enhanced_vector_store import (
        create_enhanced_vector_store,
        create_hybrid_vector_store_config
    )
    IMPLEMENTATION_AVAILABLE = True
    print("所有模块导入成功")
except ImportError as e:
    print(f"导入失败: {e}")
    IMPLEMENTATION_AVAILABLE = False
except Exception as e:
    print(f"未知导入错误: {e}")
    IMPLEMENTATION_AVAILABLE = False

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EnhancedRAGTester:
    """增强的RAG测试器"""
    
    def __init__(self):
        """初始化测试器"""
        self.pipeline = None
        self.test_results = []
        
        if IMPLEMENTATION_AVAILABLE:
            try:
                # 初始化完整处理管道
                self.pipeline = CompleteProcessingPipeline()
                logger.info("CompleteProcessingPipeline 初始化成功")
            except Exception as e:
                logger.error(f"CompleteProcessingPipeline 初始化失败: {e}")
                self.pipeline = None
    
    def test_hybrid_search(self):
        """测试混合搜索功能"""
        logger.info("开始测试混合搜索功能...")
        
        if not self.pipeline:
            logger.error("管道未初始化，跳过测试")
            return
        
        test_queries = [
            "什么是人工智能？",
            "机器学习的基本原理",
            "深度学习的应用领域",
            "自然语言处理技术"
        ]
        
        results = []
        
        for query in test_queries:
            try:
                start_time = time.time()
                result = self.pipeline.query_and_get_answer(query, top_k=5)
                processing_time = time.time() - start_time
                
                test_result = {
                    'test_name': 'hybrid_search',
                    'query': query,
                    'status': result.get('status', 'unknown'),
                    'processing_time': processing_time,
                    'answer_length': len(result.get('answer', '')),
                    'sources_count': len(result.get('sources', [])),
                    'confidence': result.get('confidence', 0.0)
                }
                
                results.append(test_result)
                logger.info(f"查询 '{query}' 完成，状态: {result.get('status')}, 耗时: {processing_time:.3f}s")
                
            except Exception as e:
                logger.error(f"查询 '{query}' 失败: {e}")
                results.append({
                    'test_name': 'hybrid_search',
                    'query': query,
                    'status': 'error',
                    'error': str(e)
                })
        
        self.test_results.extend(results)
        logger.info("混合搜索功能测试完成")
    
    def test_mmr_retrieval(self):
        """测试MMR检索功能"""
        logger.info("开始测试MMR检索功能...")
        
        if not self.pipeline:
            logger.error("管道未初始化，跳过测试")
            return
        
        # 创建MMR配置
        try:
            from services.index_management.enhanced_hybrid_query_processor import (
                EnhancedHybridQueryProcessor,
                create_enhanced_hybrid_query_processor
            )
            
            # 创建MMR配置
            mmr_config = create_hybrid_search_config(
                search_mode="mmr",
                similarity_top_k=5,
                mmr_threshold=0.5
            )
            
            # 获取增强混合查询处理器
            enhanced_processor = self.pipeline._get_enhanced_hybrid_query_processor(mmr_config)
            
            if not enhanced_processor:
                logger.error("无法创建增强混合查询处理器，跳过MMR测试")
                return
            
            test_queries = [
                "人工智能的发展历史",
                "机器学习算法比较",
                "深度学习模型架构"
            ]
            
            results = []
            
            for query in test_queries:
                try:
                    start_time = time.time()
                    result = enhanced_processor.process_hybrid_query_sync(query)
                    processing_time = time.time() - start_time
                    
                    test_result = {
                        'test_name': 'mmr_retrieval',
                        'query': query,
                        'status': result.get('status', 'unknown'),
                        'processing_time': processing_time,
                        'answer_length': len(result.get('answer', '')),
                        'sources_count': len(result.get('sources', [])),
                        'confidence': result.get('confidence', 0.0),
                        'mmr_threshold': result.get('retrieval_config', {}).get('mmr_threshold')
                    }
                    
                    results.append(test_result)
                    logger.info(f"MMR查询 '{query}' 完成，状态: {result.get('status')}, 耗时: {processing_time:.3f}s")
                    
                except Exception as e:
                    logger.error(f"MMR查询 '{query}' 失败: {e}")
                    results.append({
                        'test_name': 'mmr_retrieval',
                        'query': query,
                        'status': 'error',
                        'error': str(e)
                    })
            
            self.test_results.extend(results)
            logger.info("MMR检索功能测试完成")
            
        except ImportError as e:
            logger.error(f"MMR测试导入失败: {e}")
        except Exception as e:
            logger.error(f"MMR测试失败: {e}")
    
    def test_metadata_filtering(self):
        """测试元数据过滤功能"""
        logger.info("开始测试元数据过滤功能...")
        
        if not self.pipeline:
            logger.error("管道未初始化，跳过测试")
            return
        
        try:
            from services.index_management.enhanced_hybrid_query_processor import (
                EnhancedHybridQueryProcessor,
                create_enhanced_hybrid_query_processor
            )
            
            # 创建带元数据过滤的配置
            metadata_config = create_hybrid_search_config(
                search_mode="hybrid",
                similarity_top_k=5,
                alpha=0.75
            )
            
            # 添加元数据过滤器
            metadata_config.metadata_filters = {
                'file_type': 'txt',
                'source': 'test'
            }
            
            # 获取增强混合查询处理器
            enhanced_processor = self.pipeline._get_enhanced_hybrid_query_processor(metadata_config)
            
            if not enhanced_processor:
                logger.error("无法创建增强混合查询处理器，跳过元数据过滤测试")
                return
            
            test_queries = [
                "文档处理技术",
                "数据分析方法"
            ]
            
            results = []
            
            for query in test_queries:
                try:
                    start_time = time.time()
                    result = enhanced_processor.process_hybrid_query_sync(query)
                    processing_time = time.time() - start_time
                    
                    test_result = {
                        'test_name': 'metadata_filtering',
                        'query': query,
                        'status': result.get('status', 'unknown'),
                        'processing_time': processing_time,
                        'answer_length': len(result.get('answer', '')),
                        'sources_count': len(result.get('sources', [])),
                        'confidence': result.get('confidence', 0.0),
                        'metadata_filters': result.get('retrieval_config', {}).get('metadata_filters')
                    }
                    
                    results.append(test_result)
                    logger.info(f"元数据过滤查询 '{query}' 完成，状态: {result.get('status')}, 耗时: {processing_time:.3f}s")
                    
                except Exception as e:
                    logger.error(f"元数据过滤查询 '{query}' 失败: {e}")
                    results.append({
                        'test_name': 'metadata_filtering',
                        'query': query,
                        'status': 'error',
                        'error': str(e)
                    })
            
            self.test_results.extend(results)
            logger.info("元数据过滤功能测试完成")
            
        except ImportError as e:
            logger.error(f"元数据过滤测试导入失败: {e}")
        except Exception as e:
            logger.error(f"元数据过滤测试失败: {e}")
    
    def test_query_fusion(self):
        """测试QueryFusion功能"""
        logger.info("开始测试QueryFusion功能...")
        
        if not self.pipeline:
            logger.error("管道未初始化，跳过测试")
            return
        
        try:
            from services.index_management.enhanced_hybrid_query_processor import (
                EnhancedHybridQueryProcessor,
                create_enhanced_hybrid_query_processor
            )
            
            # 创建QueryFusion配置
            fusion_config = create_hybrid_search_config(
                search_mode="hybrid",
                similarity_top_k=5,
                alpha=0.75,
                query_fusion_enabled=True,
                query_fusion_num_queries=4
            )
            
            # 获取增强混合查询处理器
            enhanced_processor = self.pipeline._get_enhanced_hybrid_query_processor(fusion_config)
            
            if not enhanced_processor:
                logger.error("无法创建增强混合查询处理器，跳过QueryFusion测试")
                return
            
            test_queries = [
                "人工智能的应用",
                "机器学习模型评估",
                "深度学习优化技术"
            ]
            
            results = []
            
            for query in test_queries:
                try:
                    start_time = time.time()
                    result = enhanced_processor.process_hybrid_query_sync(query)
                    processing_time = time.time() - start_time
                    
                    test_result = {
                        'test_name': 'query_fusion',
                        'query': query,
                        'status': result.get('status', 'unknown'),
                        'processing_time': processing_time,
                        'answer_length': len(result.get('answer', '')),
                        'sources_count': len(result.get('sources', [])),
                        'confidence': result.get('confidence', 0.0),
                        'query_fusion_enabled': result.get('retrieval_config', {}).get('query_fusion_enabled')
                    }
                    
                    results.append(test_result)
                    logger.info(f"QueryFusion查询 '{query}' 完成，状态: {result.get('status')}, 耗时: {processing_time:.3f}s")
                    
                except Exception as e:
                    logger.error(f"QueryFusion查询 '{query}' 失败: {e}")
                    results.append({
                        'test_name': 'query_fusion',
                        'query': query,
                        'status': 'error',
                        'error': str(e)
                    })
            
            self.test_results.extend(results)
            logger.info("QueryFusion功能测试完成")
            
        except ImportError as e:
            logger.error(f"QueryFusion测试导入失败: {e}")
        except Exception as e:
            logger.error(f"QueryFusion测试失败: {e}")
    
    def test_vector_store_modes(self):
        """测试不同的VectorStoreQueryMode"""
        logger.info("开始测试VectorStoreQueryMode...")
        
        if not self.pipeline:
            logger.error("管道未初始化，跳过测试")
            return
        
        modes = ["default", "sparse", "hybrid", "mmr"]
        test_query = "人工智能技术概述"
        
        results = []
        
        for mode in modes:
            try:
                from services.index_management.enhanced_hybrid_query_processor import (
                    EnhancedHybridQueryProcessor,
                    create_enhanced_hybrid_query_processor
                )
                
                # 创建特定模式的配置
                mode_config = create_hybrid_search_config(
                    search_mode=mode,
                    similarity_top_k=5
                )
                
                # 获取增强混合查询处理器
                enhanced_processor = self.pipeline._get_enhanced_hybrid_query_processor(mode_config)
                
                if not enhanced_processor:
                    logger.error(f"无法创建增强混合查询处理器，跳过{mode}模式测试")
                    continue
                
                start_time = time.time()
                result = enhanced_processor.process_hybrid_query_sync(test_query)
                processing_time = time.time() - start_time
                
                test_result = {
                    'test_name': 'vector_store_mode',
                    'mode': mode,
                    'query': test_query,
                    'status': result.get('status', 'unknown'),
                    'processing_time': processing_time,
                    'answer_length': len(result.get('answer', '')),
                    'sources_count': len(result.get('sources', [])),
                    'confidence': result.get('confidence', 0.0)
                }
                
                results.append(test_result)
                logger.info(f"{mode}模式查询完成，状态: {result.get('status')}, 耗时: {processing_time:.3f}s")
                
            except Exception as e:
                logger.error(f"{mode}模式查询失败: {e}")
                results.append({
                    'test_name': 'vector_store_mode',
                    'mode': mode,
                    'query': test_query,
                    'status': 'error',
                    'error': str(e)
                })
        
        self.test_results.extend(results)
        logger.info("VectorStoreQueryMode测试完成")
    
    def run_all_tests(self):
        """运行所有测试"""
        logger.info("开始运行所有增强RAG测试...")
        
        if not IMPLEMENTATION_AVAILABLE:
            logger.error("实现不可用，跳过所有测试")
            return
        
        # 运行各项测试
        self.test_hybrid_search()
        self.test_mmr_retrieval()
        self.test_metadata_filtering()
        self.test_query_fusion()
        self.test_vector_store_modes()
        
        # 保存测试结果
        self.save_test_results()
        
        # 生成测试报告
        self.generate_test_report()
        
        logger.info("所有增强RAG测试完成")
    
    def save_test_results(self):
        """保存测试结果"""
        try:
            # 创建测试结果目录
            results_dir = Path("./test_results")
            results_dir.mkdir(exist_ok=True)
            
            # 保存测试结果
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            results_file = results_dir / f"enhanced_rag_test_results_{timestamp}.json"
            
            with open(results_file, 'w', encoding='utf-8') as f:
                json.dump(self.test_results, f, ensure_ascii=False, indent=2)
            
            logger.info(f"测试结果已保存到: {results_file}")
            
        except Exception as e:
            logger.error(f"保存测试结果失败: {e}")
    
    def generate_test_report(self):
        """生成测试报告"""
        try:
            # 统计测试结果
            total_tests = len(self.test_results)
            successful_tests = len([r for r in self.test_results if r.get('status') == 'success'])
            failed_tests = total_tests - successful_tests
            
            # 按测试类型分组
            test_groups = {}
            for result in self.test_results:
                test_name = result.get('test_name', 'unknown')
                if test_name not in test_groups:
                    test_groups[test_name] = []
                test_groups[test_name].append(result)
            
            # 生成报告
            report = []
            report.append("# 增强RAG实现测试报告")
            report.append(f"测试时间: {time.strftime('%Y-%m-%d %H:%M:%S')}")
            report.append("")
            
            # 总体统计
            report.append("## 总体统计")
            report.append(f"- 总测试数: {total_tests}")
            report.append(f"- 成功测试数: {successful_tests}")
            report.append(f"- 失败测试数: {failed_tests}")
            report.append(f"- 成功率: {successful_tests/total_tests*100:.1f}%")
            report.append("")
            
            # 各测试类型详情
            for test_name, results in test_groups.items():
                report.append(f"## {test_name} 测试结果")
                
                successful = len([r for r in results if r.get('status') == 'success'])
                failed = len([r for r in results if r.get('status') == 'error'])
                
                report.append(f"- 成功: {successful}")
                report.append(f"- 失败: {failed}")
                
                if successful > 0:
                    avg_time = sum(r.get('processing_time', 0) for r in results if r.get('status') == 'success') / successful
                    avg_confidence = sum(r.get('confidence', 0) for r in results if r.get('status') == 'success') / successful
                    report.append(f"- 平均处理时间: {avg_time:.3f}s")
                    report.append(f"- 平均置信度: {avg_confidence:.3f}")
                
                report.append("")
            
            # 打印报告
            report_text = "\n".join(report)
            print(report_text)
            
            # 保存报告
            results_dir = Path("./test_results")
            results_dir.mkdir(exist_ok=True)
            
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            report_file = results_dir / f"enhanced_rag_test_report_{timestamp}.md"
            
            with open(report_file, 'w', encoding='utf-8') as f:
                f.write(report_text)
            
            logger.info(f"测试报告已保存到: {report_file}")
            
        except Exception as e:
            logger.error(f"生成测试报告失败: {e}")
    
    def close(self):
        """关闭测试器"""
        if self.pipeline:
            self.pipeline.close()


def main():
    """主函数"""
    print("开始增强RAG实现测试...")
    
    # 创建测试器
    tester = EnhancedRAGTester()
    
    try:
        # 运行所有测试
        tester.run_all_tests()
    except KeyboardInterrupt:
        logger.info("测试被用户中断")
    except Exception as e:
        logger.error(f"测试过程中发生错误: {e}")
    finally:
        # 清理资源
        tester.close()
    
    print("增强RAG实现测试完成")


if __name__ == "__main__":
    main()