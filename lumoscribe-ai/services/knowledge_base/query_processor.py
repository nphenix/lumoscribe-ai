"""
简化版LangChain查询处理器
基于Unstructured + LlamaIndex + LangChain 1.0三层架构
实现智能查询处理和结果整合
"""

import logging
import json
import asyncio
from typing import List, Dict, Any, Optional, Union, AsyncGenerator
from dataclasses import dataclass, asdict
from pathlib import Path
from datetime import datetime

# LangChain相关导入（当前版本不需要）
LANGCHAIN_AVAILABLE = False

# LlamaIndex相关导入
VectorStoreIndex = None  # 设置默认值
RetrieverQueryEngine = None  # 设置默认值
VectorIndexRetriever = None  # 设置默认值
Settings = None  # 设置默认值

try:
    from llama_index.core import VectorStoreIndex, Settings
    from llama_index.core.query_engine import RetrieverQueryEngine
    from llama_index.core.retrievers import VectorIndexRetriever
    LLAMA_INDEX_AVAILABLE = True
except ImportError:
    LLAMA_INDEX_AVAILABLE = False
    Settings = None
    try:
        print("⚠️  LlamaIndex库不可用，部分功能将受限")
    except UnicodeEncodeError:
        print("[WARNING] LlamaIndex库不可用，部分功能将受限")

# 导入全局配置
try:
    from core.config.llamaindex_settings import get_llamaindex_config
    LLAMAINDEX_CONFIG_AVAILABLE = True
except ImportError:
    LLAMAINDEX_CONFIG_AVAILABLE = False


@dataclass
class QueryConfig:
    """查询配置"""
    # 检索配置
    top_k: int = 5
    similarity_threshold: float = 0.7
    rerank_enabled: bool = True  # 启用本地rerank模型
    rerank_model: str = "qllama/bge-reranker-large:latest"
    rerank_base_url: str = "http://localhost:11434"
    rerank_top_k: int = 5
    
    # 生成配置
    generation_model: str = "gpt-3.5-turbo"
    temperature: float = 0.7
    max_tokens: int = 1000
    stream_enabled: bool = True
    
    # 查询优化配置
    query_expansion_enabled: bool = True
    query_expansion_count: int = 3
    hybrid_search_enabled: bool = True
    metadata_filtering_enabled: bool = True
    
    # 缓存配置
    cache_enabled: bool = True
    cache_ttl: int = 3600  # 秒


@dataclass
class QueryResult:
    """查询结果"""
    query: str
    answer: str
    sources: List[Dict[str, Any]]
    confidence: float
    processing_time: float
    query_id: str
    timestamp: str
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class QueryContext:
    """查询上下文"""
    conversation_history: List[Dict[str, str]] = None
    user_preferences: Dict[str, Any] = None
    session_id: str = ""
    user_id: str = ""
    
    def __post_init__(self):
        if self.conversation_history is None:
            self.conversation_history = []
        if self.user_preferences is None:
            self.user_preferences = {}


class QueryProcessor:
    """
    简化版LangChain查询处理器
    实现智能查询处理、结果生成和上下文管理
    """
    
    def __init__(self, config: QueryConfig = None, index: VectorStoreIndex = None):
        """初始化查询处理器"""
        self.config = config or QueryConfig()
        self.index = index
        self.logger = logging.getLogger(__name__)
        
        # 验证依赖
        if not LLAMA_INDEX_AVAILABLE:
            raise ImportError("LlamaIndex库不可用，请安装llama-index依赖")
        
        # 应用全局配置
        self._apply_global_config()
            
        self.logger.info(f"初始化SimplifiedLangChainQueryProcessor，配置: {self.config}")
        
        # 初始化组件
        self._init_components()
    
    def _init_components(self):
        """初始化查询组件（简化实现）"""
        self.logger.info("初始化查询组件...")
        
        # 初始化对话记忆（使用简化实现）
        self.memory = type('Memory', (), {
            'chat_memory': type('ChatMemory', (), {
                'messages': []
            })()
        })()
        
        # 初始化提示模板
        self._init_prompt_templates()
        
        # 初始化缓存（简化实现）
        self._init_cache()
        
        self.logger.info("查询组件初始化完成")
    
    def _apply_global_config(self):
        """应用全局配置"""
        if LLAMAINDEX_CONFIG_AVAILABLE:
            global_config = get_llamaindex_config()
            if global_config:
                # 更新本地配置
                if not self.config.top_k or self.config.top_k == 5:  # 默认值
                    self.config.top_k = global_config.similarity_top_k
                
                # 使用全局嵌入模型
                if Settings and Settings.embed_model:
                    self.embed_model = Settings.embed_model
                    self.logger.info("使用全局嵌入模型")
                
                # 使用全局LLM
                if Settings and Settings.llm:
                    self.llm = Settings.llm
                    self.logger.info("使用全局LLM")
    
    def _init_prompt_templates(self):
        """初始化提示模板（简化实现）"""
        # 存储模板信息
        self.basic_qa_template = {
            'input_variables': ["context", "question"],
            'template': """
            你是一个专业的知识库助手。请根据以下上下文信息回答问题。

            上下文信息:
            {context}

            问题: {question}

            请提供准确、详细的回答，并引用相关的上下文信息。
            """
        }
        
        self.conversational_template = {
            'input_variables': ["context", "question", "chat_history"],
            'template': """
            你是一个专业的知识库助手。请根据以下上下文信息和对话历史回答问题。

            上下文信息:
            {context}

            对话历史:
            {chat_history}

            问题: {question}

            请提供准确、详细的回答，并引用相关的上下文信息。
            """
        }
        
        self.summary_template = {
            'input_variables': ["context"],
            'template': """
            请根据以下内容生成一个简洁的摘要:

            {context}

            摘要应该包含主要观点和关键信息。
            """
        }
    
    def _init_cache(self):
        """初始化缓存（简化实现）"""
        self.cache = None
        self.cache_enabled = self.config.cache_enabled
        
        # 检查全局配置
        if LLAMAINDEX_CONFIG_AVAILABLE:
            global_config = get_llamaindex_config()
            if global_config:
                self.cache_enabled = global_config.cache_enabled
        
        if self.cache_enabled:
            self.logger.info("缓存功能已启用")
        else:
            self.logger.info("缓存功能已禁用")
    
    def _generate_query_id(self, query: str, context: QueryContext) -> str:
        """生成查询ID"""
        import hashlib
        query_hash = hashlib.md5(query.encode()).hexdigest()
        context_hash = hashlib.md5(str(context).encode()).hexdigest()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"query_{timestamp}_{query_hash[:8]}_{context_hash[:8]}"
    
    def _get_cache_key(self, query: str, context: QueryContext) -> str:
        """生成缓存键"""
        if not self.cache_enabled:
            return None
            
        import hashlib
        cache_data = {
            'query': query,
            'session_id': context.session_id,
            'top_k': self.config.top_k,
            'model': self.config.generation_model
        }
        cache_str = json.dumps(cache_data, sort_keys=True)
        return hashlib.md5(cache_str.encode()).hexdigest()
    
    def _check_cache(self, cache_key: str) -> Optional[QueryResult]:
        """检查缓存"""
        if not self.cache_enabled or not cache_key:
            return None
            
        try:
            cached_result = self.cache.get(cache_key)
            if cached_result:
                self.logger.info("从缓存中获取查询结果")
                return QueryResult(**cached_result)
        except Exception as e:
            self.logger.warning(f"缓存读取失败: {e}")
        
        return None
    
    def _store_cache(self, cache_key: str, result: QueryResult):
        """存储缓存"""
        if not self.cache_enabled or not cache_key:
            return
            
        try:
            cache_data = result.to_dict()
            self.cache.set(cache_key, cache_data, expire=self.config.cache_ttl)
            self.logger.info("查询结果已缓存")
        except Exception as e:
            self.logger.warning(f"缓存存储失败: {e}")
    
    def _expand_query(self, query: str) -> List[str]:
        """查询扩展"""
        if not self.config.query_expansion_enabled:
            return [query]
            
        # 这里可以集成查询扩展逻辑
        # 例如使用同义词、相关术语等
        
        expanded_queries = [query]
        
        # 简单的关键词扩展示例
        keywords = query.split()
        if len(keywords) > 1:
            # 添加关键词组合
            for i in range(len(keywords)):
                for j in range(i + 1, len(keywords) + 1):
                    if j - i > 1:
                        expanded_queries.append(" ".join(keywords[i:j]))
        
        return expanded_queries[:self.config.query_expansion_count]
    
    def _create_retriever(self) -> VectorIndexRetriever:
        """创建检索器"""
        if not self.index:
            raise ValueError("索引未设置")
        
        # 使用全局配置中的top_k
        top_k = self.config.top_k
        if LLAMAINDEX_CONFIG_AVAILABLE:
            global_config = get_llamaindex_config()
            if global_config:
                top_k = global_config.similarity_top_k
            
        return VectorIndexRetriever(
            index=self.index,
            similarity_top_k=top_k,
            vector_store_query_mode="default"
        )
    
    def _create_query_engine(self) -> RetrieverQueryEngine:
        """创建查询引擎"""
        retriever = self._create_retriever()
        
        # 创建基本的查询引擎
        query_engine = RetrieverQueryEngine.from_args(
            retriever=retriever,
            response_mode="compact",
            verbose=True
        )
        
        # 添加rerank后处理
        if self.config.rerank_enabled:
            try:
                from .ollama_rerank import OllamaRerank, OllamaRerankConfig
                
                rerank_config = OllamaRerankConfig(
                    model_name=self.config.rerank_model,
                    base_url=self.config.rerank_base_url,
                    top_k=self.config.rerank_top_k
                )
                
                rerank = OllamaRerank(rerank_config)
                
                # 创建node postprocessor
                from llama_index.core.postprocessor import NodePostprocessor
                
                class OllamaRerankPostprocessor(NodePostprocessor):
                    def __init__(self, rerank_instance):
                        self.rerank = rerank_instance
                    
                    def postprocess_nodes(self, nodes, query_bundle):
                        return self.rerank.postprocess_nodes(nodes, query_bundle)
                
                rerank_postprocessor = OllamaRerankPostprocessor(rerank)
                
                # 添加到查询引擎
                query_engine.node_postprocessors = [rerank_postprocessor]
                
                self.logger.info(f"已启用Ollama Rerank: {self.config.rerank_model}")
                
            except Exception as e:
                self.logger.warning(f"Rerank初始化失败，跳过rerank: {e}")
        
        return query_engine
    
    def _format_sources(self, nodes) -> List[Dict[str, Any]]:
        """格式化来源信息"""
        sources = []
        
        for node in nodes:
            source_info = {
                'document_id': node.node.id_,
                'score': node.score,
                'content': node.node.text[:200] + "..." if len(node.node.text) > 200 else node.node.text,
                'metadata': node.node.metadata
            }
            sources.append(source_info)
        
        return sources
    
    def _calculate_confidence(self, nodes) -> float:
        """计算置信度"""
        if not nodes:
            return 0.0
            
        # 基于相似度分数计算置信度
        scores = [node.score for node in nodes]
        avg_score = sum(scores) / len(scores)
        
        # 将相似度分数转换为0-1的置信度
        confidence = min(1.0, max(0.0, avg_score / self.config.similarity_threshold))
        
        return confidence
    
    def process_query_sync(self, query: str, context: QueryContext = None) -> QueryResult:
        """同步处理查询"""
        import time
        
        start_time = time.time()
        context = context or QueryContext()
        
        # 生成查询ID
        query_id = self._generate_query_id(query, context)
        
        # 检查缓存
        cache_key = self._get_cache_key(query, context)
        cached_result = self._check_cache(cache_key)
        if cached_result:
            return cached_result
        
        try:
            # 创建查询引擎
            query_engine = self._create_query_engine()
            
            # 扩展查询（如果启用）
            if self.config.query_expansion_enabled:
                expanded_queries = self._expand_query(query)
                # 这里可以实现多查询融合逻辑
            else:
                expanded_queries = [query]
            
            # 执行查询
            response = query_engine.query(query)
            
            # 格式化结果
            sources = self._format_sources(response.source_nodes)
            confidence = self._calculate_confidence(response.source_nodes)
            processing_time = time.time() - start_time
            
            # 创建查询结果
            result = QueryResult(
                query=query,
                answer=response.response,
                sources=sources,
                confidence=confidence,
                processing_time=processing_time,
                query_id=query_id,
                timestamp=datetime.now().isoformat()
            )
            
            # 存储缓存
            self._store_cache(cache_key, result)
            
            self.logger.info(f"查询处理完成: {query_id}, 耗时: {processing_time:.2f}s")
            return result
            
        except Exception as e:
            self.logger.error(f"查询处理失败: {e}")
            raise
    
    async def process_query_async(self, query: str, context: QueryContext = None) -> QueryResult:
        """异步处理查询"""
        # 在实际实现中，这里会使用异步API
        # 由于版本兼容性问题，这里调用同步版本
        
        return self.process_query_sync(query, context)
    
    def query(self, query_text: str, top_k: int = 5, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """执行查询（实现QueryInterface抽象方法）"""
        try:
            # 使用同步查询处理
            context = QueryContext()
            result = self.process_query_sync(query_text, context)
            
            return {
                'status': 'success',
                'results': result.sources,
                'query_id': result.query_id,
                'processing_time': result.processing_time,
                'confidence': result.confidence
            }
        except Exception as e:
            return {
                'status': 'error',
                'error_message': str(e),
                'results': []
            }
    
    def generate_answer(self, query: str, context: List[Dict[str, Any]]) -> str:
        """基于上下文生成答案（实现QueryInterface抽象方法）"""
        try:
            # 使用同步查询处理
            query_context = QueryContext()
            result = self.process_query_sync(query, query_context)
            
            return result.answer
        except Exception as e:
            return f"生成答案时出错: {str(e)}"
        
    
    def stream_query(self, query: str, context: QueryContext = None) -> AsyncGenerator[str, None]:
        """流式查询处理"""
        if not self.config.stream_enabled:
            # 如果不支持流式，返回完整结果
            result = self.process_query_sync(query, context)
            yield json.dumps(result.to_dict(), ensure_ascii=False)
            return
        
        # 这里可以实现真正的流式处理
        # 例如使用LangChain的流式API
        
        result = self.process_query_sync(query, context)
        yield json.dumps(result.to_dict(), ensure_ascii=False)
    
    def process_conversational_query(self, query: str, context: QueryContext) -> QueryResult:
        """处理对话式查询"""
        # 更新对话历史
        if context and context.conversation_history:
            for message in context.conversation_history:
                self.memory.save_context(
                    {"input": message["question"]},
                    {"output": message["answer"]}
                )
        
        # 使用对话式模板
        query_engine = self._create_query_engine()
        
        # 这里可以集成ConversationalRetrievalChain
        # 由于版本兼容性问题，使用基本查询
        
        return self.process_query_sync(query, context)
    
    def generate_summary(self, content: str) -> str:
        """生成内容摘要（简化实现）"""
        try:
            # 简单的摘要生成逻辑
            sentences = content.split('。')
            summary_sentences = sentences[:3]  # 取前3个句子作为摘要
            return '。'.join(summary_sentences)
            
        except Exception as e:
            self.logger.error(f"摘要生成失败: {e}")
            return content[:200] + "..." if len(content) > 200 else content
    
    def get_query_suggestions(self, query: str, context: QueryContext = None) -> List[str]:
        """获取查询建议"""
        # 基于查询内容生成相关建议
        suggestions = []
        
        # 简单的相关查询生成逻辑
        keywords = query.split()
        if len(keywords) > 0:
            base_keyword = keywords[0]
            suggestions.extend([
                f"{base_keyword} 相关信息",
                f"{base_keyword} 最新进展",
                f"{base_keyword} 详细说明"
            ])
        
        return suggestions[:5]  # 限制建议数量
    
    def update_index(self, index: VectorStoreIndex):
        """更新索引"""
        self.index = index
        self.logger.info("查询索引已更新")
    
    def get_query_stats(self) -> Dict[str, Any]:
        """获取查询统计"""
        stats = {
            'config': asdict(self.config),
            'cache_enabled': self.cache is not None,
            'memory_size': len(self.memory.chat_memory.messages) if self.memory else 0
        }
        
        return stats
    
    def close(self):
        """关闭查询处理器"""
        try:
            if hasattr(self, 'cache') and self.cache:
                self.cache.close()
                
            self.logger.info("查询处理器已关闭")
            
        except Exception as e:
            self.logger.warning(f"关闭查询处理器时出错: {e}")


# 使用示例
if __name__ == "__main__":
    import logging
    
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建配置
    config = QueryConfig(
        top_k=5,
        generation_model="gpt-3.5-turbo",
        stream_enabled=True
    )
    
    # 创建查询处理器
    query_processor = QueryProcessor(config)
    
    print("SimplifiedLangChainQueryProcessor 初始化完成")
    print(f"配置: top_k={config.top_k}, model={config.generation_model}")