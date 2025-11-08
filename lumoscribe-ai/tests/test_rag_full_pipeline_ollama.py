#!/usr/bin/env python3
"""
全流程RAG知识库构建测试脚本（使用项目内置管道）
通过项目的 CompleteProcessingPipeline 完成：
- Unstructured 文档解析与分块
- LlamaIndex 向量化与存储
- LangChain/LlamaIndex 混合检索与问答
"""

import sys
import time
import json
import logging
from pathlib import Path
from typing import List, Dict, Any

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 使用项目的完整处理管道
from core.pipeline.complete_processing_pipeline import CompleteProcessingPipeline

# 确保使用 Ollama 配置
def init_ollama_settings():
    """初始化 Ollama 设置"""
    try:
        from core.config.llamaindex_settings import init_llamaindex_settings
        # 初始化 Ollama 配置
        ollama_config = {
            "embed_model_name": "bge-m3:latest",
            "embed_model_base_url": "http://localhost:11434",
            "llm_model_name": "qwen3:4b",
            "llm_base_url": "http://localhost:11434",
            "llm_temperature": 0.7,
            "llm_max_tokens": 2048,
            "chunk_size": 1000,
            "chunk_overlap": 200,
            "cache_enabled": True,
            "token_counter_enabled": True,
            "rerank_enabled": True,
            "rerank_model_name": "qllama/bge-reranker-large:latest",
            "rerank_base_url": "http://localhost:11434",
            "rerank_top_k": 5
        }
        init_llamaindex_settings(ollama_config)
        print("Ollama 配置已初始化")
        return True
    except Exception as e:
        print(f"Ollama 配置初始化失败: {e}")
        return False


def discover_test_files(testdata_dir: Path) -> List[Path]:
    """递归发现 tests/testdata 下可处理的文件"""
    if not testdata_dir.exists():
        logger.error(f"测试数据目录不存在: {testdata_dir}")
        return []
    supported_ext = {'.txt', '.pdf', '.docx', '.xlsx', '.csv', '.pptx', '.md', '.html', '.png', '.jpg', '.jpeg'}
    files: List[Path] = [p for p in testdata_dir.rglob('*') if p.is_file() and p.suffix.lower() in supported_ext]
    logger.info(f"发现 {len(files)} 个测试文件(含子目录): {[str(f) for f in files]}")
    return files


def run_pipeline_with_project_services() -> Dict[str, Any]:
    """使用项目内置的 CompleteProcessingPipeline 执行端到端流程"""
    start_ts = time.time()
    
    # 初始化 Ollama 设置
    if not init_ollama_settings():
        return {"status": "error", "message": "Ollama 配置初始化失败"}
    
    pipeline = CompleteProcessingPipeline()

    testdata_dir = project_root / "tests" / "testdata"
    files = discover_test_files(testdata_dir)
    if not files:
        return {"status": "error", "message": "未找到测试文件"}

    processed: List[Dict[str, Any]] = []
    for fp in files:
        res = pipeline.process_document_to_knowledge_base(str(fp))
        processed.append(res)

    # 运行若干查询以验证检索与问答
    queries = [
        "测试文档内容",
        "文件信息",
        "文档摘要",
        "关键词搜索",
        "内容分析"
    ]

    qa_outputs: Dict[str, Any] = {}
    for q in queries:
        qa_outputs[q] = pipeline.query_and_get_answer(q, top_k=5)

    # 汇总统计
    stats = pipeline.get_pipeline_stats()

    result: Dict[str, Any] = {
        "status": "success",
        "files": [str(f) for f in files],
        "processed": processed,
        "qa": qa_outputs,
        "stats": stats,
        "processing_time": round(time.time() - start_ts, 2)
    }

    # 保存精简报告
    output_dir = project_root / "data" / "rag_output"
    output_dir.mkdir(parents=True, exist_ok=True)
    report_file = output_dir / f"rag_full_pipeline_report_{int(time.time())}.json"
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    logger.info(f"测试报告已保存到: {report_file}")

    # 关闭资源
    pipeline.close()
    return result


def main():
    print("基于项目内置CompleteProcessingPipeline的全流程RAG测试")
    print("=" * 50)

    result = run_pipeline_with_project_services()
    if result.get("status") == "success":
        print("\n[SUCCESS] 全流程RAG测试成功完成！")
        return 0
    else:
        print("\n[FAILED] 全流程RAG测试失败！", result.get("message"))
        return 1


if __name__ == "__main__":
    sys.exit(main())