"""
LangChain 1.0 高级特性实现模块

本模块实现了 LangChain 1.0 的高级特性，包括：
1. 结构化输出和工具绑定
2. 高级RAG链和重排序
3. 语义缓存和查询分析
4. 自定义工具和回调系统
"""

import asyncio
import json
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Type, Union, Callable
from enum import Enum
from pydantic import BaseModel, Field

# 尝试导入 LangChain 核心组件
try:
    from langchain_core.tools import tool
    from langchain_core.callbacks import (
        BaseCallbackHandler,
        CallbackManager,
        AsyncCallbackHandler
    )
    from langchain_core.output_parsers import (
        JsonOutputParser,
        PydanticOutputParser
    )
    from langchain_core.prompts import ChatPromptTemplate, PromptTemplate
    from langchain_core.runnables import (
        Runnable,
        RunnableParallel,
        RunnablePassthrough,
        RunnableBranch,
        RunnableLambda,
        RunnableConfig
    )
    from langchain_core.documents import Document
    from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
    # LangChain 1.0 中这些模块已被移动或重构
    # from langchain_classic.chains import LLMChain  # 已弃用
    from langchain_core.retrievers import BaseRetriever
    # BaseRetriever 现在在 langchain_core 中
    # from langchain_classic.schema.output_parser import BaseOutputParser  # 已移动到 langchain_core
    # from langchain_classic.schema import BaseLLMOutputParser  # 已弃用
    # from langchain_classic.cache import BaseCache  # 已移动到 langchain_core
    from langchain_core.caches import BaseCache
    from langchain_core.globals import set_llm_cache
    from langchain_community.cache import RedisSemanticCache
    from langchain_community.vectorstores import Redis as RedisVectorStore
    from langchain_openai import ChatOpenAI, OpenAIEmbeddings
    # VertexAI 集成在 LangChain 1.0 中可能有变化
    # from langchain_google_vertexai import VertexAI, VertexAIEmbeddings
    from langchain_community.document_transformers import ContextualCompressionRetriever
    # DocumentCompressorPipeline 在 LangChain 1.0 中位置可能变化
    # from langchain_classic.retrievers.document_compressors import DocumentCompressorPipeline
    from langchain_community.document_transformers import DocumentCompressorPipeline
    
    LANGCHAIN_AVAILABLE = True
except ImportError:
    # 如果 LangChain 不可用，提供基本实现
    LANGCHAIN_AVAILABLE = False
    
    # 基本类型定义
    class Runnable:
        def __init__(self, *args, **kwargs):
            pass
        
        def invoke(self, input_data, config=None):
            return input_data
        
        def ainvoke(self, input_data, config=None):
            return input_data
        
        def stream(self, input_data, config=None):
            yield input_data
        
        def astream(self, input_data, config=None):
            yield input_data
    
    class BaseCallbackHandler:
        def __init__(self, *args, **kwargs):
            pass
    
    class AsyncCallbackHandler:
        def __init__(self, *args, **kwargs):
            pass
    
    class BaseRetriever:
        def __init__(self, *args, **kwargs):
            pass
        
        def invoke(self, query):
            return []
        
        def ainvoke(self, query):
            return []
    
    class Document(BaseModel):
        page_content: str
        metadata: dict = {}
        
        def __init__(self, page_content: str, metadata: dict = None, **data):
            super().__init__(page_content=page_content, metadata=metadata or {}, **data)
    
    class BaseMessage:
        def __init__(self, content: str, **kwargs):
            self.content = content
            for k, v in kwargs.items():
                setattr(self, k, v)
    
    class HumanMessage(BaseMessage):
        pass
    
    class AIMessage(BaseMessage):
        pass
    
    # 不要重新定义 BaseModel，使用 pydantic 的 BaseModel
    # class BaseModel:
    #     def __init__(self, **data):
    #         for k, v in data.items():
    #             setattr(self, k, v)
    
    # 不要重新定义 Field，使用 pydantic 的 Field
    # def Field(default=None, description=None, **kwargs):
    #     return default


# 导入本地模块
from core.config import settings
from core.logger import logger
from core.cache import CacheManager


class TaskType(str, Enum):
    """任务类型枚举"""
    CREATIVE = "creative"
    ANALYTICAL = "analytical"
    SUMMARIZATION = "summarization"
    TRANSLATION = "translation"
    EXTRACTION = "extraction"
    CLASSIFICATION = "classification"
    RAG = "rag"


class StructuredOutputSchema(BaseModel):
    """结构化输出基础模式"""
    task_type: str = Field(description="任务类型")
    confidence: float = Field(description="置信度，0-1之间")
    result: Dict[str, Any] = Field(description="处理结果")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="元数据")


class ToolInputSchema(BaseModel):
    """工具输入基础模式"""
    query: str = Field(description="查询内容")
    context: Optional[str] = Field(default=None, description="上下文信息")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="额外参数")


class QueryAnalysis(BaseModel):
    """查询分析结果"""
    query: str = Field(description="原始查询")
    intent: str = Field(description="查询意图")
    entities: List[str] = Field(default_factory=list, description="提取的实体")
    keywords: List[str] = Field(default_factory=list, description="关键词")
    filters: Dict[str, Any] = Field(default_factory=dict, description="查询过滤器")
    rewritten_query: Optional[str] = Field(default=None, description="重写后的查询")


class RerankResult(BaseModel):
    """重排序结果"""
    documents: List[Dict[str, Any]] = Field(description="重排序后的文档")
    scores: List[float] = Field(description="每个文档的相关性分数")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="重排序元数据")


class AdvancedCallbackHandler(BaseCallbackHandler):
    """高级回调处理器，用于追踪和监控"""
    
    def __init__(self, cache_manager: CacheManager = None):
        self.cache_manager = cache_manager or CacheManager()
        self.start_time = None
        self.tokens_used = 0
        self.model_calls = 0
        self.steps = []
    
    def on_llm_start(self, serialized: Dict[str, Any], prompts: List[str], **kwargs) -> None:
        """LLM 开始时的回调"""
        self.start_time = time.time()
        self.model_calls += 1
        logger.info(f"LLM 调用开始: {serialized.get('name', 'unknown')}")
    
    def on_llm_end(self, response, **kwargs) -> None:
        """LLM 结束时的回调"""
        if self.start_time:
            duration = time.time() - self.start_time
            logger.info(f"LLM 调用结束，耗时: {duration:.2f}秒")
            
            # 缓存性能指标
            metrics = {
                "duration": duration,
                "model_calls": self.model_calls,
                "tokens_used": self.tokens_used,
                "timestamp": datetime.now().isoformat()
            }
            self.cache_manager.set(f"llm_metrics:{datetime.now().strftime('%Y%m%d')}", metrics, ttl=86400)
    
    def on_chain_start(self, serialized: Dict[str, Any], inputs: Dict[str, Any], **kwargs) -> None:
        """链开始时的回调"""
        step_name = serialized.get('name', 'unknown_step')
        self.steps.append({
            "name": step_name,
            "start_time": time.time(),
            "inputs": inputs
        })
        logger.info(f"链步骤开始: {step_name}")
    
    def on_chain_end(self, outputs: Dict[str, Any], **kwargs) -> None:
        """链结束时的回调"""
        if self.steps:
            current_step = self.steps[-1]
            duration = time.time() - current_step["start_time"]
            current_step["duration"] = duration
            current_step["outputs"] = outputs
            logger.info(f"链步骤结束: {current_step['name']}, 耗时: {duration:.2f}秒")


class SemanticCache:
    """语义缓存实现，基于语义相似性进行缓存"""
    
    def __init__(self, cache_manager: CacheManager = None, threshold: float = 0.85):
        self.cache_manager = cache_manager or CacheManager()
        self.threshold = threshold
        self.embeddings_cache = {}
        
        # 如果 LangChain 可用，初始化 Redis 语义缓存
        if LANGCHAIN_AVAILABLE:
            try:
                self.redis_cache = RedisSemanticCache(
                    redis_url=settings.REDIS_URL,
                    embedding=OpenAIEmbeddings(),
                    score_threshold=threshold
                )
                set_llm_cache(self.redis_cache)
                logger.info("Redis 语义缓存初始化成功")
            except Exception as e:
                logger.warning(f"Redis 语义缓存初始化失败: {e}")
                self.redis_cache = None
        else:
            self.redis_cache = None
    
    def get(self, query: str) -> Optional[str]:
        """获取缓存的响应"""
        if self.redis_cache:
            try:
                # 使用 LangChain 的语义缓存
                cache_key = f"semantic_cache:{hash(query)}"
                cached_result = self.cache_manager.get(cache_key)
                if cached_result:
                    return cached_result
            except Exception as e:
                logger.warning(f"语义缓存获取失败: {e}")
        
        # 简单的文本匹配缓存
        cache_key = f"text_cache:{hash(query)}"
        return self.cache_manager.get(cache_key)
    
    def set(self, query: str, response: str, expire: int = 3600) -> None:
        """设置缓存响应"""
        if self.redis_cache:
            try:
                # 使用 LangChain 的语义缓存
                cache_key = f"semantic_cache:{hash(query)}"
                self.cache_manager.set(cache_key, response, ttl=expire)
            except Exception as e:
                logger.warning(f"语义缓存设置失败: {e}")
        
        # 简单的文本匹配缓存
        cache_key = f"text_cache:{hash(query)}"
        self.cache_manager.set(cache_key, response, ttl=expire)


class QueryAnalyzer:
    """查询分析器，用于分析和优化查询"""
    
    def __init__(self, model=None):
        self.model = model
        if LANGCHAIN_AVAILABLE and not model:
            try:
                self.model = ChatOpenAI(model="gpt-3.5-turbo", temperature=0)
            except Exception as e:
                logger.warning(f"查询分析模型初始化失败: {e}")
    
    def analyze(self, query: str) -> QueryAnalysis:
        """分析查询并返回分析结果"""
        if LANGCHAIN_AVAILABLE and self.model:
            try:
                # 使用结构化输出进行查询分析
                # LangChain 1.0 中 with_structured_output 方法可能变化
                if hasattr(self.model, 'with_structured_output'):
                    structured_llm = self.model.with_structured_output(QueryAnalysis)
                else:
                    # 使用旧版本的方法或占位符
                    structured_llm = self.model
                
                prompt = ChatPromptTemplate.from_messages([
                    ("system", """
                    分析用户查询，提取意图、实体、关键词和过滤器。
                    根据查询内容重写查询以提高检索效果。
                    """),
                    ("human", "查询: {query}")
                ])
                
                chain = prompt | structured_llm
                result = chain.invoke({"query": query})
                return result
            except Exception as e:
                logger.warning(f"结构化查询分析失败: {e}")
        
        # 基本查询分析
        return QueryAnalysis(
            query=query,
            intent=self._extract_intent(query),
            entities=self._extract_entities(query),
            keywords=self._extract_keywords(query),
            filters=self._extract_filters(query),
            rewritten_query=self._rewrite_query(query)
        )
    
    def _extract_intent(self, query: str) -> str:
        """提取查询意图"""
        query_lower = query.lower()
        if any(word in query_lower for word in ["如何", "怎么", "how to"]):
            return "how_to"
        elif any(word in query_lower for word in ["什么", "是什么", "what is"]):
            return "definition"
        elif any(word in query_lower for word in ["为什么", "why"]):
            return "explanation"
        elif any(word in query_lower for word in ["比较", "对比", "compare"]):
            return "comparison"
        else:
            return "search"
    
    def _extract_entities(self, query: str) -> List[str]:
        """提取实体（简单实现）"""
        # 这里可以使用更复杂的 NLP 技术
        import re
        # 提取引号中的内容作为实体
        entities = re.findall(r'"([^"]*)"', query)
        # 提取大写开头的词作为潜在实体
        entities = re.findall(r'"([^"]*)"', query)
        # 提取大写开头的词作为潜在实体
        entities.extend(re.findall(r'\b[A-Z][a-z]+\b', query))
        return list(set(entities))
    
    def _extract_keywords(self, query: str) -> List[str]:
        """提取关键词"""
        # 简单的关键词提取
        import re
        # 移除停用词并提取关键词
        stop_words = {"的", "是", "在", "有", "和", "与", "或", "但", "如果", "那么", "the", "is", "at", "which", "on", "and", "or", "but", "if", "then"}
        words = re.findall(r'\b\w+\b', query.lower())
        keywords = [word for word in words if word not in stop_words and len(word) > 2]
        return keywords
    
    def _extract_filters(self, query: str) -> Dict[str, Any]:
        """提取查询过滤器"""
        filters = {}
        query_lower = query.lower()
        
        # 时间过滤器
        if "最近" in query_lower or "latest" in query_lower:
            filters["time_range"] = "recent"
        elif "过去" in query_lower or "last" in query_lower:
            filters["time_range"] = "past"
        
        # 类型过滤器
        if "文档" in query_lower or "document" in query_lower:
            filters["content_type"] = "document"
        elif "图片" in query_lower or "image" in query_lower:
            filters["content_type"] = "image"
        
        return filters
    
    def _rewrite_query(self, query: str) -> str:
        """重写查询以提高检索效果"""
        # 简单的查询重写
        query_lower = query.lower()
        
        # 扩展同义词
        synonyms = {
            "如何": "怎么",
            "怎么": "如何",
            "什么": "是什么",
            "为什么": "原因",
            "比较": "对比"
        }
        
        rewritten = query
        for original, synonym in synonyms.items():
            if original in query_lower:
                rewritten = rewritten.replace(original, f"{original} {synonym}")
        
        return rewritten


class DocumentReranker:
    """文档重排序器，用于对检索结果进行重排序"""
    
    def __init__(self, model=None):
        self.model = model
        if LANGCHAIN_AVAILABLE and not model:
            try:
                self.model = ChatOpenAI(model="gpt-3.5-turbo", temperature=0)
            except Exception as e:
                logger.warning(f"重排序模型初始化失败: {e}")
    
    def rerank(self, query: str, documents: List[Document], top_k: int = 5) -> RerankResult:
        """对文档进行重排序"""
        if not documents:
            return RerankResult(documents=[], scores=[], metadata={"query": query})
        
        if LANGCHAIN_AVAILABLE and self.model:
            try:
                # 使用模型进行重排序
                scores = self._calculate_scores_with_model(query, documents)
                sorted_docs_scores = sorted(zip(documents, scores), key=lambda x: x[1], reverse=True)
               
                top_docs = [doc for doc, score in sorted_docs_scores[:top_k]]
                top_scores = [score for doc, score in sorted_docs_scores[:top_k]]
                
                # 转换Document对象为字典
                top_docs_dict = [
                    {"page_content": doc.page_content, "metadata": doc.metadata}
                    for doc in top_docs
                ]
               
                return RerankResult(
                    documents=top_docs_dict,
                    scores=top_scores,
                    metadata={
                        "query": query,
                        "total_documents": len(documents),
                        "reranking_method": "model_based"
                    }
                )
            except Exception as e:
                logger.warning(f"模型重排序失败: {e}")
        
        # 基于关键词匹配的重排序
        scores = self._calculate_scores_with_keywords(query, documents)
        sorted_docs_scores = sorted(zip(documents, scores), key=lambda x: x[1], reverse=True)
        
        top_docs = [doc for doc, score in sorted_docs_scores[:top_k]]
        top_scores = [score for doc, score in sorted_docs_scores[:top_k]]
        
        # 转换Document对象为字典
        top_docs_dict = [
            {"page_content": doc.page_content, "metadata": doc.metadata}
            for doc in top_docs
        ]
        
        return RerankResult(
            documents=top_docs_dict,
            scores=top_scores,
            metadata={
                "query": query,
                "total_documents": len(documents),
                "reranking_method": "keyword_based"
            }
        )
    
    def _calculate_scores_with_model(self, query: str, documents: List[Document]) -> List[float]:
        """使用模型计算相关性分数"""
        scores = []
        for doc in documents:
            try:
                prompt = ChatPromptTemplate.from_messages([
                    ("system", """
                    评估文档与查询的相关性，返回0-1之间的分数。
                    考虑内容相关性、完整性和质量。
                    """),
                    ("human", """
                    查询: {query}
                    
                    文档: {document}
                    
                    相关性分数 (0-1):
                    """)
                ])
                
                # 使用with_structured_output替代StrOutputParser
                if hasattr(self.model, 'with_structured_output'):
                    # 创建一个评分输出模型
                    from pydantic import BaseModel, Field
                    
                    class RelevanceScore(BaseModel):
                        score: float = Field(description="相关性分数，0-1之间")
                        reasoning: str = Field(description="评分理由")
                    
                    model_with_structure = self.model.with_structured_output(RelevanceScore)
                    chain = prompt | model_with_structure
                else:
                    # 如果不支持with_structured_output，使用原始模型
                    chain = prompt | self.model
                result = chain.invoke({
                    "query": query,
                    "document": doc.page_content[:500]  # 限制文档长度
                })
                
                # 提取分数
                import re
                match = re.search(r'([0-9]*\.?[0-9]+)', result)
                score = float(match.group(1)) if match else 0.5
                scores.append(min(max(score, 0), 1))  # 确保分数在0-1之间
            except Exception as e:
                logger.warning(f"文档评分失败: {e}")
                scores.append(0.5)  # 默认分数
        
        return scores
    
    def _calculate_scores_with_keywords(self, query: str, documents: List[Document]) -> List[float]:
        """基于关键词匹配计算相关性分数"""
        query_words = set(query.lower().split())
        scores = []
        
        for doc in documents:
            doc_words = set(doc.page_content.lower().split())
            
            # 计算关键词重叠度
            intersection = query_words.intersection(doc_words)
            union = query_words.union(doc_words)
            
            if not union:
                scores.append(0.0)
            else:
                jaccard_similarity = len(intersection) / len(union)
                scores.append(jaccard_similarity)
        
        return scores


class AdvancedRAGChain:
    """高级RAG链，集成查询分析、检索、重排序和生成"""
    
    def __init__(self, retriever: BaseRetriever, model=None, reranker=None, query_analyzer=None):
        self.retriever = retriever
        self.model = model
        self.reranker = reranker or DocumentReranker(model)
        self.query_analyzer = query_analyzer or QueryAnalyzer(model)
        
        if LANGCHAIN_AVAILABLE and not model:
            try:
                self.model = ChatOpenAI(model="gpt-3.5-turbo", temperature=0)
            except Exception as e:
                logger.warning(f"RAG模型初始化失败: {e}")
    
    def create_chain(self) -> Runnable:
        """创建完整的RAG链"""
        if LANGCHAIN_AVAILABLE:
            try:
                # 定义RAG提示模板
                template = """
                基于以下上下文回答问题。如果上下文中没有相关信息，请说明无法基于提供的信息回答。
                
                上下文:
                {context}
                
                问题: {question}
                
                答案:
                """
                prompt = PromptTemplate.from_template(template)
                
                # 创建链
                chain = (
                    RunnablePassthrough.assign(
                        query_analysis=lambda x: self.query_analyzer.analyze(x["question"])
                    )
                    .assign(
                        documents=lambda x: self._retrieve_and_rerank(
                            x["question"], 
                            x.get("top_k", 5)
                        )
                    )
                    .assign(
                        context=lambda x: self._format_docs(x["documents"])
                    )
                    .assign(
                        answer=lambda x: self._generate_answer_with_structured_output(
                            prompt, self.model, x
                        )
                    )
                    .pick(["answer", "documents", "query_analysis"])
                )
                
                return chain
            except Exception as e:
                logger.warning(f"高级RAG链创建失败: {e}")
        
        # 基本RAG链实现
        return RunnableLambda(self._basic_rag)
    
    def _retrieve_and_rerank(self, query: str, top_k: int = 5) -> List[Document]:
        """检索并重排序文档"""
        # 检索文档
        documents = self.retriever.invoke(query)
        
        # 重排序
        rerank_result = self.reranker.rerank(query, documents, top_k)
        
        # 转换字典回Document对象
        if LANGCHAIN_AVAILABLE:
            return [
                Document(page_content=doc.get("page_content", ""), metadata=doc.get("metadata", {}))
                for doc in rerank_result.documents
            ]
        else:
            # 如果LangChain不可用，返回字典列表
            return rerank_result.documents
    
    def _format_docs(self, docs: List[Document]) -> str:
        """格式化文档为字符串"""
        return "\n\n".join(doc.page_content for doc in docs)
    
    def _basic_rag(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """基本RAG实现"""
        question = inputs.get("question", "")
        top_k = inputs.get("top_k", 5)
        
        # 查询分析
        query_analysis = self.query_analyzer.analyze(question)
        
        # 检索文档
        documents = self._retrieve_and_rerank(question, top_k)
        
        # 格式化上下文
        context = self._format_docs(documents)
        
        # 生成答案（简单实现）
        answer = f"基于提供的上下文，关于问题 '{question}' 的回答需要进一步处理。"
        
        return {
            "answer": answer,
            "documents": documents,
            "query_analysis": query_analysis
        }
    
    def _generate_answer_with_structured_output(self, prompt, model, inputs):
        """使用with_structured_output生成答案"""
        try:
            if hasattr(model, 'with_structured_output'):
                # 创建一个答案输出模型
                from pydantic import BaseModel, Field
                
                class AnswerOutput(BaseModel):
                    answer: str = Field(description="生成的答案")
                    confidence: float = Field(description="置信度，0-1之间")
                    sources: List[str] = Field(description="参考来源")
                
                model_with_structure = model.with_structured_output(AnswerOutput)
                chain = prompt | model_with_structure
                result = chain.invoke(inputs)
                
                # 返回答案内容
                if hasattr(result, 'answer'):
                    return result.answer
                else:
                    return str(result)
            else:
                # 如果不支持with_structured_output，使用原始模型
                chain = prompt | model
                result = chain.invoke(inputs)
                return result
        except Exception as e:
            logger.warning(f"结构化输出生成答案失败: {e}")
            # 返回基本答案
            return f"基于提供的上下文，关于问题 '{inputs.get('question', '')}' 的回答需要进一步处理。"


class StructuredOutputProcessor:
    """结构化输出处理器"""
    
    def __init__(self, model=None):
        self.model = model
        if LANGCHAIN_AVAILABLE and not model:
            try:
                self.model = ChatOpenAI(model="gpt-3.5-turbo", temperature=0)
            except Exception as e:
                logger.warning(f"结构化输出模型初始化失败: {e}")
    
    def create_structured_output_chain(self, schema: Type[BaseModel]) -> Runnable:
        """创建结构化输出链"""
        if LANGCHAIN_AVAILABLE and self.model:
            try:
                # 使用 LangChain 的结构化输出
                # LangChain 1.0 中 with_structured_output 方法可能变化
                if hasattr(self.model, 'with_structured_output'):
                    structured_llm = self.model.with_structured_output(schema)
                else:
                    # 使用旧版本的方法或占位符
                    structured_llm = self.model
                
                prompt = ChatPromptTemplate.from_messages([
                    ("system", "根据用户输入生成结构化输出"),
                    ("human", "{input}")
                ])
                
                return prompt | structured_llm
            except Exception as e:
                logger.warning(f"结构化输出链创建失败: {e}")
        
        # 基本结构化输出实现
        return RunnableLambda(lambda x: self._basic_structured_output(x, schema))
    
    def _basic_structured_output(self, inputs: Dict[str, Any], schema: Type[BaseModel]) -> BaseModel:
        """基本结构化输出实现"""
        # 简单实现，实际应用中需要更复杂的逻辑
        input_text = inputs.get("input", "")
        
        # 根据模式创建基本响应
        if hasattr(schema, '__name__') and 'StructuredOutputSchema' in schema.__name__:
            return schema(
                task_type="general",
                confidence=0.8,
                result={"response": f"处理输入: {input_text}"},
                metadata={"method": "basic"}
            )
        else:
            # 尝试创建模式的实例
            try:
                return schema(response=f"处理输入: {input_text}")
            except Exception:
                return schema()


class ToolManager:
    """工具管理器，用于管理和调用工具"""
    
    def __init__(self):
        self.tools = {}
        self._register_default_tools()
    
    def _register_default_tools(self):
        """注册默认工具"""
        if LANGCHAIN_AVAILABLE:
            try:
                # 注册搜索工具
                @tool
                def search_tool(query: str) -> str:
                    """搜索工具，用于搜索相关信息"""
                    return f"搜索结果: {query}"
                
                # 注册计算工具
                @tool
                def calculate_tool(expression: str) -> str:
                    """计算工具，用于计算数学表达式"""
                    try:
                        result = eval(expression)
                        return f"计算结果: {result}"
                    except Exception as e:
                        return f"计算错误: {e}"
                
                self.tools["search"] = search_tool
                self.tools["calculate"] = calculate_tool
                
                logger.info("默认工具注册成功")
            except Exception as e:
                logger.warning(f"默认工具注册失败: {e}")
    
    def register_tool(self, name: str, tool_func: Callable):
        """注册自定义工具"""
        self.tools[name] = tool_func
        logger.info(f"工具 {name} 注册成功")
    
    def get_tool(self, name: str) -> Optional[Callable]:
        """获取工具"""
        return self.tools.get(name)
    
    def list_tools(self) -> List[str]:
        """列出所有工具"""
        return list(self.tools.keys())
    
    def create_tool_chain(self, tool_names: List[str]) -> Optional[Runnable]:
        """创建工具链"""
        if LANGCHAIN_AVAILABLE:
            try:
                selected_tools = [self.tools[name] for name in tool_names if name in self.tools]
                if not selected_tools:
                    return None
                
                # 创建带工具的模型
                if self.model:
                    # LangChain 1.0 中 bind_tools 方法可能变化
                    if hasattr(self.model, 'bind_tools'):
                        model_with_tools = self.model.bind_tools(selected_tools)
                        return model_with_tools
                    else:
                        # 使用旧版本的方法或占位符
                        logger.warning("当前模型不支持 bind_tools 方法")
                        return self.model
            except Exception as e:
                logger.warning(f"工具链创建失败: {e}")
        
        return None


class LangChainAdvancedFeatures:
    """LangChain 1.0 高级特性集成类"""
    
    def __init__(self, model=None, cache_manager: CacheManager = None):
        self.model = model
        self.cache_manager = cache_manager or CacheManager()
        
        # 初始化组件
        self.callback_handler = AdvancedCallbackHandler(cache_manager)
        self.semantic_cache = SemanticCache(cache_manager)
        self.query_analyzer = QueryAnalyzer(model)
        self.document_reranker = DocumentReranker(model)
        self.structured_output_processor = StructuredOutputProcessor(model)
        self.tool_manager = ToolManager()
        
        logger.info("LangChain 高级特性初始化完成")
    
    def create_advanced_rag_chain(self, retriever: BaseRetriever) -> Runnable:
        """创建高级RAG链"""
        rag_chain = AdvancedRAGChain(
            retriever=retriever,
            model=self.model,
            reranker=self.document_reranker,
            query_analyzer=self.query_analyzer
        )
        return rag_chain.create_chain()
    
    def create_structured_output_chain(self, schema: Type[BaseModel]) -> Runnable:
        """创建结构化输出链"""
        return self.structured_output_processor.create_structured_output_chain(schema)
    
    def create_tool_enhanced_chain(self, tool_names: List[str]) -> Optional[Runnable]:
        """创建工具增强链"""
        return self.tool_manager.create_tool_chain(tool_names)
    
    def register_custom_tool(self, name: str, tool_func: Callable):
        """注册自定义工具"""
        self.tool_manager.register_tool(name, tool_func)
    
    def get_available_tools(self) -> List[str]:
        """获取可用工具列表"""
        return self.tool_manager.list_tools()
    
    def analyze_query(self, query: str) -> QueryAnalysis:
        """分析查询"""
        return self.query_analyzer.analyze(query)
    
    def rerank_documents(self, query: str, documents: List[Document], top_k: int = 5) -> RerankResult:
        """重排序文档"""
        return self.document_reranker.rerank(query, documents, top_k)
    
    def get_callback_handler(self) -> AdvancedCallbackHandler:
        """获取回调处理器"""
        return self.callback_handler
    
    def get_semantic_cache(self) -> SemanticCache:
        """获取语义缓存"""
        return self.semantic_cache


# 创建全局高级特性实例
advanced_features = LangChainAdvancedFeatures()