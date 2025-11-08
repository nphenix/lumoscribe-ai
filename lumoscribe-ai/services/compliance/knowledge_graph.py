#!/usr/bin/env python3
"""
GJB438C知识图谱引擎
构建GJB438C标准知识图谱，实现语义关系分析和依赖检查
"""

import json
import logging
import asyncio
from typing import Dict, List, Optional, Any, Union, Tuple, Set
from datetime import datetime
from enum import Enum
from dataclasses import dataclass
import uuid
import networkx as nx
import numpy as np
from pathlib import Path

# 核心基础设施
from core.base_service import BaseService
from core.config import settings
import os

# 数据模型
from .models import (
    KnowledgeNode, KnowledgeRelation, KnowledgeNodeType, KnowledgeRelationType,
    KnowledgeGraphQuery
)
from core.models.gjb438c_models import (
    GJB438CTemplate, TemplateField, DocumentElement, TableInfo
)

# 错误处理
from services.gjb438c_error_handler import get_error_handler, start_monitoring, end_monitoring, log_event

# LangChain 1.0核心组件 - 多层导入策略
LANGCHAIN_AVAILABLE = False
NEO4J_AVAILABLE = False

try:
    # 第一层：尝试导入langchain-core（最稳定的核心组件）
    from langchain_core.prompts import PromptTemplate
    from langchain_core.output_parsers import PydanticOutputParser
    from langchain_core.language_models import BaseChatModel
    from langchain_core.embeddings import Embeddings
    from langchain_core.documents import Document as LangChainDocument
    from langchain_core.vectorstores import InMemoryVectorStore
    
    # 第二层：尝试导入langchain-community（社区组件）
    try:
        from langchain_community.graphs import Neo4jGraph
        from langchain_community.vectorstores import Neo4jVector
        from langchain_community.graphs.graph_document import GraphDocument
        from langchain_community.graphs.node import Node
        from langchain_community.graphs.relationship import Relationship
        NEO4J_AVAILABLE = True
        print("✅ Neo4j组件可用")
    except ImportError:
        NEO4J_AVAILABLE = False
        print("⚠️  Neo4j组件不可用，将使用简化版知识图谱")
    
    # 第三层：尝试导入langchain经典组件
    try:
        from langchain.chains import GraphCypherQAChain, create_graph_cypher_chain
        from langchain.chat_models import ChatOpenAI
        from langchain.embeddings import OpenAIEmbeddings
        from langchain.text_splitter import TokenTextSplitter
        from langchain_community.chains.graph_qa.cypher import GraphCypherQueryOutputParser
    except ImportError:
        # 备选导入路径
        try:
            from langchain_openai import ChatOpenAI, OpenAIEmbeddings
            from langchain_text_splitters import TokenTextSplitter
        except ImportError:
            print("⚠️  部分LangChain组件不可用，将使用简化功能")
    
    LANGCHAIN_AVAILABLE = True
    print("✅ LangChain 1.0多层导入成功")
    
except ImportError as e:
    LANGCHAIN_AVAILABLE = False
    print(f"❌ LangChain导入失败: {e}")
    print("⚠️  将跳过知识图谱功能，系统将继续运行")

try:
    import chromadb
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    logging.warning("ChromaDB不可用，向量存储功能将受限")

# Ollama嵌入模型配置
OLLAMA_AVAILABLE = False
try:
    from langchain_ollama import OllamaEmbeddings
    OLLAMA_AVAILABLE = True
    print("✅ Ollama嵌入模型可用")
except ImportError as e:
    OLLAMA_AVAILABLE = False
    print(f"⚠️ Ollama嵌入模型不可用: {e}")
    logging.warning(f"Ollama嵌入模型不可用，将使用简化功能: {e}")


class GraphQueryType(str, Enum):
    """图谱查询类型枚举"""
    NODE_QUERY = "node_query"           # 节点查询
    RELATION_QUERY = "relation_query"   # 关系查询
    PATH_QUERY = "path_query"           # 路径查询
    SIMILARITY_QUERY = "similarity_query" # 相似性查询
    NEIGHBORHOOD_QUERY = "neighborhood_query" # 邻域查询
    DEPENDENCY_QUERY = "dependency_query"   # 依赖查询


class KnowledgeGraphEngine(BaseService):
    """
    GJB438C知识图谱引擎
    
    功能特性：
    1. 构建GJB438C标准知识图谱
    2. 语义关系分析和依赖检查
    3. 智能推理和关联分析
    4. 向量化和相似性搜索
    5. 图谱可视化和分析
    6. 动态知识更新和扩展
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """初始化知识图谱引擎"""
        super().__init__()
        
        self.config = config or {}
        self.error_handler = get_error_handler()
        
        # 图谱存储
        self.graph = nx.MultiDiGraph()
        self.nodes: Dict[str, KnowledgeNode] = {}
        self.relations: Dict[str, KnowledgeRelation] = {}
        
        # 向量存储
        self.vector_index = None
        self.vector_store = None
        self.embed_model = None
        
        # 知识图谱配置
        self.enable_vector_search = self.config.get("enable_vector_search", True)
        self.enable_semantic_analysis = self.config.get("enable_semantic_analysis", True)
        self.similarity_threshold = self.config.get("similarity_threshold", 0.7)
        
        # 初始化向量存储
        if self.enable_vector_search and LANGCHAIN_AVAILABLE:
            try:
                self._initialize_vector_storage()
            except Exception as e:
                self.logger.warning(f"向量存储初始化失败，跳过向量搜索功能: {e}")
                self.enable_vector_search = False
        
        # 初始化GJB438C知识库
        self._initialize_gjb438c_knowledge()
        
        # 加载自定义知识
        self._load_custom_knowledge()
        
        self.logger.info(f"GJB438C知识图谱引擎初始化完成，共加载{len(self.nodes)}个节点，{len(self.relations)}个关系")
    
    def _initialize_vector_storage(self):
        """初始化向量存储"""
        try:
            # 首先初始化嵌入模型 - 使用项目统一配置
            try:
                # 优先使用Ollama嵌入模型（项目统一配置）
                if OLLAMA_AVAILABLE and hasattr(settings, 'OLLAMA_EMBEDDING_MODEL') and settings.OLLAMA_EMBEDDING_MODEL:
                    try:
                        self.embed_model = OllamaEmbeddings(
                            model=settings.OLLAMA_EMBEDDING_MODEL,
                            base_url=settings.OLLAMA_API_BASE
                        )
                        self.logger.info(f"使用Ollama嵌入模型: {settings.OLLAMA_EMBEDDING_MODEL}")
                    except Exception as ollama_error:
                        self.logger.warning(f"Ollama嵌入模型初始化失败: {ollama_error}，尝试其他选项")
                        self.embed_model = None
                else:
                    self.embed_model = None
                    self.logger.warning("Ollama嵌入模型不可用")
                
                # 如果Ollama不可用，尝试OpenAI嵌入
                if not self.embed_model and hasattr(settings, 'OPENAI_API_KEY') and settings.OPENAI_API_KEY:
                    try:
                        self.embed_model = OpenAIEmbeddings(
                            model="text-embedding-3-small",
                            api_key=settings.OPENAI_API_KEY
                        )
                        self.logger.info("使用OpenAI嵌入模型")
                    except Exception as openai_error:
                        self.logger.warning(f"OpenAI嵌入模型初始化失败: {openai_error}，尝试其他选项")
                        self.embed_model = None
                
                # 最后备选：使用本地HuggingFace嵌入
                if not self.embed_model:
                    try:
                        from langchain_community.embeddings import HuggingFaceEmbeddings
                        self.embed_model = HuggingFaceEmbeddings(
                            model_name="sentence-transformers/all-MiniLM-L6-v2",
                            model_kwargs={'device': 'cpu'}
                        )
                        self.logger.info("使用HuggingFace本地嵌入模型")
                    except Exception as hf_error:
                        self.logger.error(f"HuggingFace嵌入模型初始化失败: {hf_error}")
                        self.embed_model = None
                
                # 如果所有嵌入模型都失败，禁用向量搜索
                if not self.embed_model:
                    self.logger.warning("所有嵌入模型初始化失败，禁用向量搜索功能")
                    self.enable_vector_search = False
                    return
                    
            except Exception as embed_error:
                self.logger.error(f"嵌入模型初始化失败: {embed_error}")
                self.enable_vector_search = False
                return
            
            # 只有在嵌入模型可用时才初始化向量存储
            if self.embed_model:
                self.vector_store = InMemoryVectorStore(embedding=self.embed_model)
                self.logger.info("向量存储初始化成功（使用InMemoryVectorStore）")
            else:
                self.logger.warning("嵌入模型不可用，跳过向量存储初始化")
                self.enable_vector_search = False
                
        except Exception as e:
            self.logger.error(f"向量存储初始化失败: {e}")
            self.enable_vector_search = False
    
    def _initialize_gjb438c_knowledge(self):
        """初始化GJB438C标准知识库"""
        # GJB438C标准节点
        standard_node = KnowledgeNode(
            node_type=KnowledgeNodeType.STANDARD,
            name="GJB438C-2022",
            description="军用软件开发文档通用要求国家标准",
            content="GJB438C-2022是中国军用软件开发文档的通用要求标准，规定了军用软件文档的编制要求、内容要求和格式要求。",
            properties={
                "version": "2022",
                "title": "军用软件开发文档通用要求",
                "category": "军用标准",
                "applicability": "军用软件开发项目"
            }
        )
        self.add_node(standard_node)
        
        # 文档类型节点
        doc_types = [
            {
                "name": "软件需求规格说明",
                "description": "描述软件功能需求和非功能需求的文档",
                "category": "需求文档"
            },
            {
                "name": "软件设计说明",
                "description": "描述软件架构设计和详细设计的文档",
                "category": "设计文档"
            },
            {
                "name": "软件测试计划",
                "description": "描述软件测试策略和测试计划的文档",
                "category": "测试文档"
            },
            {
                "name": "软件测试报告",
                "description": "记录软件测试过程和测试结果的文档",
                "category": "测试文档"
            },
            {
                "name": "软件用户手册",
                "description": "指导用户使用软件的操作手册",
                "category": "用户文档"
            },
            {
                "name": "软件维护手册",
                "description": "指导软件维护和升级的技术手册",
                "category": "维护文档"
            }
        ]
        
        for doc_type in doc_types:
            doc_node = KnowledgeNode(
                node_type=KnowledgeNodeType.DOCUMENT,
                name=doc_type["name"],
                description=doc_type["description"],
                properties={
                    "category": doc_type["category"],
                    "gjb438c_required": True
                }
            )
            self.add_node(doc_node)
            
            # 创建标准到文档的关系
            relation = KnowledgeRelation(
                relation_type=KnowledgeRelationType.REQUIRES,
                source_node_id=standard_node.node_id,
                target_node_id=doc_node.node_id,
                properties={
                    "requirement_type": "mandatory",
                    "standard_reference": "GJB438C-2022"
                }
            )
            self.add_relation(relation)
        
        # 字段类型节点
        field_types = [
            {
                "name": "文档编号",
                "description": "文档的唯一标识编号",
                "validation_rules": ["required", "format_check"]
            },
            {
                "name": "版本号",
                "description": "文档的版本标识",
                "validation_rules": ["required", "format_check"]
            },
            {
                "name": "发布日期",
                "description": "文档的发布日期",
                "validation_rules": ["required", "date_format"]
            },
            {
                "name": "编制单位",
                "description": "文档的编制单位",
                "validation_rules": ["required"]
            },
            {
                "name": "审核人",
                "description": "文档的审核人员",
                "validation_rules": ["required"]
            },
            {
                "name": "批准人",
                "description": "文档的批准人员",
                "validation_rules": ["required"]
            }
        ]
        
        for field_type in field_types:
            field_node = KnowledgeNode(
                node_type=KnowledgeNodeType.FIELD,
                name=field_type["name"],
                description=field_type["description"],
                properties={
                    "validation_rules": field_type["validation_rules"],
                    "gjb438c_required": True
                }
            )
            self.add_node(field_node)
        
        # 章节结构节点
        sections = [
            {
                "name": "封面",
                "description": "文档封面，包含标题、编号、版本等信息",
                "required": True
            },
            {
                "name": "修订历史",
                "description": "文档修订记录",
                "required": True
            },
            {
                "name": "目录",
                "description": "文档目录",
                "required": True
            },
            {
                "name": "范围",
                "description": "文档适用范围",
                "required": True
            },
            {
                "name": "规范性引用文件",
                "description": "文档引用的标准和规范",
                "required": True
            },
            {
                "name": "术语和定义",
                "description": "文档中使用的术语和定义",
                "required": False
            },
            {
                "name": "概述",
                "description": "文档概述信息",
                "required": True
            }
        ]
        
        for section in sections:
            section_node = KnowledgeNode(
                node_type=KnowledgeNodeType.SECTION,
                name=section["name"],
                description=section["description"],
                properties={
                    "required": section["required"],
                    "gjb438c_section": True
                }
            )
            self.add_node(section_node)
            
            # 创建标准到章节的关系
            relation = KnowledgeRelation(
                relation_type=KnowledgeRelationType.REQUIRES,
                source_node_id=standard_node.node_id,
                target_node_id=section_node.node_id,
                properties={
                    "requirement_type": "mandatory" if section["required"] else "optional",
                    "standard_reference": "GJB438C-2022"
                }
            )
            self.add_relation(relation)
    
    def _load_custom_knowledge(self):
        """加载自定义知识"""
        try:
            custom_knowledge_path = self.config.get("custom_knowledge_path", "config/gjb438c_knowledge.json")
            if Path(custom_knowledge_path).exists():
                with open(custom_knowledge_path, 'r', encoding='utf-8') as f:
                    knowledge_data = json.load(f)
                
                # 加载自定义节点
                if "nodes" in knowledge_data:
                    for node_data in knowledge_data["nodes"]:
                        node = KnowledgeNode(**node_data)
                        self.add_node(node)
                
                # 加载自定义关系
                if "relations" in knowledge_data:
                    for relation_data in knowledge_data["relations"]:
                        relation = KnowledgeRelation(**relation_data)
                        self.add_relation(relation)
                
                self.logger.info(f"加载了{len(knowledge_data.get('nodes', []))}个自定义节点和{len(knowledge_data.get('relations', []))}个自定义关系")
            
        except Exception as e:
            self.logger.error(f"加载自定义知识失败: {e}")
    
    def add_node(self, node: KnowledgeNode) -> bool:
        """添加知识节点"""
        try:
            self.nodes[node.node_id] = node
            self.graph.add_node(node.node_id, **node.properties)
            
            # 如果启用向量搜索，添加到向量索引
            if self.enable_vector_search and self.vector_index:
                self._add_node_to_vector_index(node)
            
            self.logger.debug(f"添加知识节点: {node.name}")
            return True
            
        except Exception as e:
            self.logger.error(f"添加节点失败: {e}")
            return False
    
    def add_relation(self, relation: KnowledgeRelation) -> bool:
        """添加知识关系"""
        try:
            self.relations[relation.relation_id] = relation
            self.graph.add_edge(
                relation.source_node_id,
                relation.target_node_id,
                relation_type=relation.relation_type,
                weight=relation.weight,
                **relation.properties
            )
            
            self.logger.debug(f"添加知识关系: {relation.relation_type}")
            return True
            
        except Exception as e:
            self.logger.error(f"添加关系失败: {e}")
            return False
    
    def _add_node_to_vector_index(self, node: KnowledgeNode):
        """将节点添加到向量索引"""
        try:
            # 创建节点文本内容
            node_text = f"{node.name} {node.description or ''} {node.content or ''}"
            
            # 添加到内存向量存储 - 使用LangChain的API
            if self.vector_store and self.embed_model:
                from langchain_core.documents import Document
                
                # 创建文档对象
                doc = Document(
                    page_content=node_text,
                    metadata={
                        "id": node.node_id,
                        "node_type": node.node_type,
                        "name": node.name,
                        "properties": node.properties
                    }
                )
                
                # 添加到向量存储
                self.vector_store.add_documents([doc])
            
        except Exception as e:
            self.logger.error(f"添加节点到向量索引失败: {e}")
    
    async def query_knowledge_graph(self, query: KnowledgeGraphQuery) -> Dict[str, Any]:
        """
        查询知识图谱
        
        Args:
            query: 知识图谱查询
            
        Returns:
            Dict[str, Any]: 查询结果
        """
        start_time = datetime.utcnow()
        
        try:
            self.logger.info(f"执行知识图谱查询: {query.query_type}")
            
            results = {}
            
            if query.query_type == "node":
                results = await self._query_nodes(query)
            elif query.query_type == "relation":
                results = await self._query_relations(query)
            elif query.query_type == "path":
                results = await self._query_paths(query)
            elif query.query_type == "similarity":
                results = await self._query_similarity(query)
            elif query.query_type == "neighborhood":
                results = await self._query_neighborhood(query)
            elif query.query_type == "dependency":
                results = await self._query_dependencies(query)
            else:
                results = {"error": f"不支持的查询类型: {query.query_type}"}
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            return {
                "query_id": query.query_id,
                "query_type": query.query_type,
                "results": results,
                "processing_time": processing_time,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"知识图谱查询失败: {e}")
            return {
                "query_id": query.query_id,
                "error": str(e),
                "processing_time": (datetime.utcnow() - start_time).total_seconds()
            }
    
    async def _query_nodes(self, query: KnowledgeGraphQuery) -> List[Dict[str, Any]]:
        """查询节点"""
        try:
            params = query.query_parameters
            node_type = params.get("node_type")
            name_pattern = params.get("name_pattern")
            properties_filter = params.get("properties_filter", {})
            
            results = []
            
            for node_id, node in self.nodes.items():
                # 节点类型过滤
                if node_type and node.node_type != node_type:
                    continue
                
                # 名称模式匹配
                if name_pattern and not re.search(name_pattern, node.name, re.IGNORECASE):
                    continue
                
                # 属性过滤
                if properties_filter:
                    match = True
                    for key, value in properties_filter.items():
                        if node.properties.get(key) != value:
                            match = False
                            break
                    if not match:
                        continue
                
                results.append({
                    "node_id": node.node_id,
                    "node_type": node.node_type,
                    "name": node.name,
                    "description": node.description,
                    "properties": node.properties,
                    "confidence_score": node.confidence_score
                })
            
            # 限制结果数量
            max_results = query.max_results
            if max_results and len(results) > max_results:
                results = results[:max_results]
            
            return results
            
        except Exception as e:
            self.logger.error(f"节点查询失败: {e}")
            return []
    
    async def _query_relations(self, query: KnowledgeGraphQuery) -> List[Dict[str, Any]]:
        """查询关系"""
        try:
            params = query.query_parameters
            relation_type = params.get("relation_type")
            source_node_id = params.get("source_node_id")
            target_node_id = params.get("target_node_id")
            
            results = []
            
            for relation_id, relation in self.relations.items():
                # 关系类型过滤
                if relation_type and relation.relation_type != relation_type:
                    continue
                
                # 源节点过滤
                if source_node_id and relation.source_node_id != source_node_id:
                    continue
                
                # 目标节点过滤
                if target_node_id and relation.target_node_id != target_node_id:
                    continue
                
                # 获取节点信息
                source_node = self.nodes.get(relation.source_node_id)
                target_node = self.nodes.get(relation.target_node_id)
                
                results.append({
                    "relation_id": relation.relation_id,
                    "relation_type": relation.relation_type,
                    "source_node": {
                        "node_id": source_node.node_id if source_node else relation.source_node_id,
                        "name": source_node.name if source_node else "Unknown",
                        "type": source_node.node_type if source_node else "Unknown"
                    },
                    "target_node": {
                        "node_id": target_node.node_id if target_node else relation.target_node_id,
                        "name": target_node.name if target_node else "Unknown",
                        "type": target_node.node_type if target_node else "Unknown"
                    },
                    "properties": relation.properties,
                    "weight": relation.weight,
                    "confidence_score": relation.confidence_score
                })
            
            # 限制结果数量
            max_results = query.max_results
            if max_results and len(results) > max_results:
                results = results[:max_results]
            
            return results
            
        except Exception as e:
            self.logger.error(f"关系查询失败: {e}")
            return []
    
    async def _query_paths(self, query: KnowledgeGraphQuery) -> List[Dict[str, Any]]:
        """查询路径"""
        try:
            params = query.query_parameters
            source_node_id = params.get("source_node_id")
            target_node_id = params.get("target_node_id")
            max_path_length = params.get("max_path_length", 5)
            
            if not source_node_id or not target_node_id:
                return []
            
            # 查找所有路径
            try:
                paths = list(nx.all_simple_paths(
                    self.graph,
                    source=source_node_id,
                    target=target_node_id,
                    cutoff=max_path_length
                ))
            except nx.NetworkXNoPath:
                return []
            
            results = []
            for path in paths:
                if len(path) > max_path_length:
                    continue
                
                # 构建路径信息
                path_nodes = []
                path_relations = []
                
                for i in range(len(path)):
                    node_id = path[i]
                    node = self.nodes.get(node_id)
                    path_nodes.append({
                        "node_id": node_id,
                        "name": node.name if node else "Unknown",
                        "type": node.node_type if node else "Unknown"
                    })
                    
                    if i < len(path) - 1:
                        # 查找关系
                        edge_data = self.graph.get_edge_data(path[i], path[i + 1])
                        if edge_data:
                            path_relations.append({
                                "relation_type": edge_data.get("relation_type"),
                                "weight": edge_data.get("weight", 1.0),
                                "properties": edge_data
                            })
                
                results.append({
                    "path_length": len(path) - 1,
                    "nodes": path_nodes,
                    "relations": path_relations,
                    "total_weight": sum(r.get("weight", 1.0) for r in path_relations)
                })
            
            # 按权重排序
            results.sort(key=lambda x: x["total_weight"])
            
            # 限制结果数量
            max_results = query.max_results
            if max_results and len(results) > max_results:
                results = results[:max_results]
            
            return results
            
        except Exception as e:
            self.logger.error(f"路径查询失败: {e}")
            return []
    
    async def _query_similarity(self, query: KnowledgeGraphQuery) -> List[Dict[str, Any]]:
        """查询相似节点"""
        try:
            if not self.enable_vector_search or not self.vector_store:
                return []
            
            params = query.query_parameters
            query_text = params.get("query_text")
            node_type = params.get("node_type")
            
            if not query_text:
                return []
            
            # 执行向量搜索 - 使用LangChain的向量存储
            results = []
            
            # 检查向量存储是否有内容
            if hasattr(self.vector_store, '_store') and len(self.vector_store._store) == 0:
                self.logger.warning("向量存储为空，无法执行相似性搜索")
                return []
            
            # 使用嵌入模型创建查询向量
            if self.embed_model:
                try:
                    # 创建查询嵌入
                    query_embedding = self.embed_model.embed_query(query_text)
                    
                    # 执行相似性搜索
                    search_results = self.vector_store.similarity_search_with_score(
                        query_text,
                        k=query.max_results or 5
                    )
                    
                    for doc, score in search_results:
                        # 获取文档元数据
                        metadata = doc.metadata or {}
                        
                        node_info = {
                            "node_id": metadata.get("id", ""),
                            "name": metadata.get("name", ""),
                            "type": metadata.get("node_type", ""),
                            "score": float(score),
                            "text": doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content
                        }
                        
                        # 节点类型过滤
                        if node_type and node_info["type"] != node_type:
                            continue
                        
                        # 置信度过滤
                        if score < query.confidence_threshold:
                            continue
                        
                        results.append(node_info)
                    
                except Exception as embed_error:
                    self.logger.error(f"向量嵌入或搜索失败: {embed_error}")
                    return []
            
            return results
            
        except Exception as e:
            self.logger.error(f"相似性查询失败: {e}")
            return []
    
    async def _query_neighborhood(self, query: KnowledgeGraphQuery) -> List[Dict[str, Any]]:
        """查询邻域"""
        try:
            params = query.query_parameters
            center_node_id = params.get("center_node_id")
            depth = params.get("depth", 1)
            direction = params.get("direction", "both")  # in, out, both
            
            if not center_node_id:
                return []
            
            # 获取邻域节点
            if direction == "out":
                neighbors = nx.single_source_shortest_path_length(
                    self.graph, center_node_id, cutoff=depth
                )
            elif direction == "in":
                neighbors = nx.single_source_shortest_path_length(
                    self.graph.reverse(), center_node_id, cutoff=depth
                )
            else:  # both
                neighbors = nx.single_source_shortest_path_length(
                    self.graph, center_node_id, cutoff=depth
                )
            
            results = []
            for node_id, distance in neighbors.items():
                if node_id == center_node_id:
                    continue
                
                node = self.nodes.get(node_id)
                if not node:
                    continue
                
                # 获取关系信息
                edge_data = None
                if direction in ["out", "both"]:
                    edge_data = self.graph.get_edge_data(center_node_id, node_id)
                if not edge_data and direction in ["in", "both"]:
                    edge_data = self.graph.get_edge_data(node_id, center_node_id)
                
                results.append({
                    "node_id": node_id,
                    "name": node.name,
                    "type": node.node_type,
                    "distance": distance,
                    "relation": edge_data,
                    "properties": node.properties
                })
            
            # 按距离排序
            results.sort(key=lambda x: x["distance"])
            
            # 限制结果数量
            max_results = query.max_results
            if max_results and len(results) > max_results:
                results = results[:max_results]
            
            return results
            
        except Exception as e:
            self.logger.error(f"邻域查询失败: {e}")
            return []
    
    async def _query_dependencies(self, query: KnowledgeGraphQuery) -> List[Dict[str, Any]]:
        """查询依赖关系"""
        try:
            params = query.query_parameters
            node_id = params.get("node_id")
            dependency_type = params.get("dependency_type", "requires")
            
            if not node_id:
                return []
            
            # 查找依赖关系
            dependencies = []
            
            # 查找出边依赖
            if dependency_type in ["requires", "both"]:
                for target_id, edge_data in self.graph[node_id].items():
                    relation_type = edge_data.get("relation_type")
                    if relation_type == KnowledgeRelationType.REQUIRES:
                        target_node = self.nodes.get(target_id)
                        if target_node:
                            dependencies.append({
                                "dependency_type": "outgoing",
                                "target_node": {
                                    "node_id": target_id,
                                    "name": target_node.name,
                                    "type": target_node.node_type
                                },
                                "relation": edge_data
                            })
            
            # 查找入边依赖
            if dependency_type in ["depends_on", "both"]:
                for source_id, edge_data in self.graph.pred[node_id].items():
                    relation_type = edge_data.get("relation_type")
                    if relation_type == KnowledgeRelationType.REQUIRES:
                        source_node = self.nodes.get(source_id)
                        if source_node:
                            dependencies.append({
                                "dependency_type": "incoming",
                                "source_node": {
                                    "node_id": source_id,
                                    "name": source_node.name,
                                    "type": source_node.node_type
                                },
                                "relation": edge_data
                            })
            
            return dependencies
            
        except Exception as e:
            self.logger.error(f"依赖查询失败: {e}")
            return []
    
    async def analyze_template_compliance(self, template: GJB438CTemplate) -> Dict[str, Any]:
        """
        分析模板合规性
        
        Args:
            template: GJB438C模板
            
        Returns:
            Dict[str, Any]: 合规性分析结果
        """
        start_time = datetime.utcnow()
        
        try:
            self.logger.info(f"开始分析模板合规性: {template.metadata.template_id}")
            
            analysis_results = {
                "template_id": template.metadata.template_id,
                "template_name": template.metadata.template_name,
                "compliance_analysis": {},
                "missing_elements": [],
                "extra_elements": [],
                "structure_analysis": {},
                "field_analysis": {},
                "recommendations": []
            }
            
            # 分析文档结构
            structure_analysis = await self._analyze_document_structure(template)
            analysis_results["structure_analysis"] = structure_analysis
            
            # 分析字段合规性
            field_analysis = await self._analyze_field_compliance(template)
            analysis_results["field_analysis"] = field_analysis
            
            # 分析章节完整性
            section_analysis = await self._analyze_section_completeness(template)
            analysis_results["section_analysis"] = section_analysis
            
            # 生成合规性评分
            compliance_score = self._calculate_template_compliance_score(analysis_results)
            analysis_results["compliance_score"] = compliance_score
            
            # 生成改进建议
            recommendations = await self._generate_compliance_recommendations(analysis_results)
            analysis_results["recommendations"] = recommendations
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            analysis_results["processing_time"] = processing_time
            analysis_results["analysis_timestamp"] = datetime.utcnow().isoformat()
            
            self.logger.info(f"模板合规性分析完成，评分: {compliance_score}")
            
            return analysis_results
            
        except Exception as e:
            self.logger.error(f"模板合规性分析失败: {e}")
            return {
                "template_id": template.metadata.template_id,
                "error": str(e),
                "processing_time": (datetime.utcnow() - start_time).total_seconds()
            }
    
    async def _analyze_document_structure(self, template: GJB438CTemplate) -> Dict[str, Any]:
        """分析文档结构"""
        try:
            structure_analysis = {
                "total_elements": len(template.elements),
                "element_types": {},
                "hierarchy_depth": 0,
                "has_title": False,
                "has_version": False,
                "has_approval": False
            }
            
            # 统计元素类型
            for element in template.elements:
                element_type = element.element_type.value
                structure_analysis["element_types"][element_type] = \
                    structure_analysis["element_types"].get(element_type, 0) + 1
                
                # 检查关键元素
                if element.element_type.value == "heading" and element.level == 1:
                    structure_analysis["has_title"] = True
                
                # 检查版本信息
                if "版本" in element.content or "version" in element.content.lower():
                    structure_analysis["has_version"] = True
                
                # 检查审批信息
                if any(keyword in element.content for keyword in ["批准", "审核", "签名"]):
                    structure_analysis["has_approval"] = True
            
            # 计算层次深度
            if template.elements:
                levels = [e.level for e in template.elements if e.level is not None]
                if levels:
                    structure_analysis["hierarchy_depth"] = max(levels)
            
            return structure_analysis
            
        except Exception as e:
            self.logger.error(f"文档结构分析失败: {e}")
            return {}
    
    async def _analyze_field_compliance(self, template: GJB438CTemplate) -> Dict[str, Any]:
        """分析字段合规性"""
        try:
            field_analysis = {
                "total_fields": len(template.fields),
                "required_fields": 0,
                "optional_fields": 0,
                "missing_required_fields": [],
                "field_types": {},
                "validation_compliance": {}
            }
            
            # 获取GJB438C必需字段
            required_fields = []
            for node in self.nodes.values():
                if (node.node_type == KnowledgeNodeType.FIELD and 
                    node.properties.get("gjb438c_required")):
                    required_fields.append(node.name)
            
            # 分析模板字段
            template_field_names = [field.field_name for field in template.fields]
            
            for field in template.fields:
                # 统计字段类型
                field_type = field.field_type.value
                field_analysis["field_types"][field_type] = \
                    field_analysis["field_types"].get(field_type, 0) + 1
                
                # 检查是否为必填字段
                is_required = any(
                    constraint.constraint_type == ConstraintType.REQUIRED 
                    for constraint in field.constraints
                )
                
                if is_required:
                    field_analysis["required_fields"] += 1
                else:
                    field_analysis["optional_fields"] += 1
                
                # 检查验证规则
                validation_compliance = self._check_field_validation_compliance(field)
                field_analysis["validation_compliance"][field.field_id] = validation_compliance
            
            # 检查缺失的必填字段
            for required_field in required_fields:
                if required_field not in template_field_names:
                    field_analysis["missing_required_fields"].append(required_field)
            
            return field_analysis
            
        except Exception as e:
            self.logger.error(f"字段合规性分析失败: {e}")
            return {}
    
    async def _analyze_section_completeness(self, template: GJB438CTemplate) -> Dict[str, Any]:
        """分析章节完整性"""
        try:
            section_analysis = {
                "total_sections": 0,
                "required_sections": [],
                "optional_sections": [],
                "missing_sections": [],
                "extra_sections": []
            }
            
            # 获取GJB438C必需章节
            required_sections = []
            optional_sections = []
            
            for node in self.nodes.values():
                if node.node_type == KnowledgeNodeType.SECTION:
                    if node.properties.get("required", False):
                        required_sections.append(node.name)
                    else:
                        optional_sections.append(node.name)
            
            # 从模板内容中提取章节
            template_sections = []
            content = template.raw_content or ""
            
            for section_name in required_sections + optional_sections:
                if section_name in content:
                    template_sections.append(section_name)
            
            # 分析章节完整性
            section_analysis["required_sections"] = required_sections
            section_analysis["optional_sections"] = optional_sections
            section_analysis["total_sections"] = len(template_sections)
            
            # 检查缺失的必需章节
            for required_section in required_sections:
                if required_section not in template_sections:
                    section_analysis["missing_sections"].append(required_section)
            
            # 检查额外的章节
            for section in template_sections:
                if section not in required_sections + optional_sections:
                    section_analysis["extra_sections"].append(section)
            
            return section_analysis
            
        except Exception as e:
            self.logger.error(f"章节完整性分析失败: {e}")
            return {}
    
    def _check_field_validation_compliance(self, field: TemplateField) -> Dict[str, Any]:
        """检查字段验证合规性"""
        try:
            compliance = {
                "has_validation": len(field.validations) > 0,
                "validation_count": len(field.validations),
                "validation_types": [],
                "has_constraints": len(field.constraints) > 0,
                "constraint_count": len(field.constraints),
                "constraint_types": [],
                "compliance_score": 0.0
            }
            
            # 统计验证类型
            for validation in field.validations:
                compliance["validation_types"].append(validation.rule_type.value)
            
            # 统计约束类型
            for constraint in field.constraints:
                compliance["constraint_types"].append(constraint.constraint_type.value)
            
            # 计算合规性评分
            score = 0.0
            
            # 验证规则评分 (40%)
            if compliance["has_validation"]:
                score += 0.4
            
            # 约束条件评分 (40%)
            if compliance["has_constraints"]:
                score += 0.4
            
            # 字段类型匹配评分 (20%)
            field_node = None
            for node in self.nodes.values():
                if (node.node_type == KnowledgeNodeType.FIELD and 
                    node.name == field.field_name):
                    field_node = node
                    break
            
            if field_node:
                score += 0.2
            
            compliance["compliance_score"] = score
            
            return compliance
            
        except Exception as e:
            self.logger.error(f"字段验证合规性检查失败: {e}")
            return {"compliance_score": 0.0}
    
    def _calculate_template_compliance_score(self, analysis_results: Dict[str, Any]) -> float:
        """计算模板合规性评分"""
        try:
            scores = []
            
            # 文档结构评分 (25%)
            structure_score = 0.0
            structure_analysis = analysis_results.get("structure_analysis", {})
            
            if structure_analysis.get("has_title"):
                structure_score += 0.3
            if structure_analysis.get("has_version"):
                structure_score += 0.3
            if structure_analysis.get("has_approval"):
                structure_score += 0.4
            
            scores.append(("structure", structure_score * 0.25))
            
            # 字段合规性评分 (35%)
            field_score = 0.0
            field_analysis = analysis_results.get("field_analysis", {})
            
            # 必填字段完整性
            missing_required = len(field_analysis.get("missing_required_fields", []))
            if missing_required == 0:
                field_score += 0.5
            else:
                field_score += 0.5 * (1 - missing_required / 10)  # 假设最多10个必填字段
            
            # 验证规则合规性
            validation_compliance = field_analysis.get("validation_compliance", {})
            if validation_compliance:
                avg_validation_score = sum(
                    v.get("compliance_score", 0) 
                    for v in validation_compliance.values()
                ) / len(validation_compliance)
                field_score += 0.5 * avg_validation_score
            
            scores.append(("field", field_score * 0.35))
            
            # 章节完整性评分 (25%)
            section_score = 0.0
            section_analysis = analysis_results.get("section_analysis", {})
            
            missing_sections = len(section_analysis.get("missing_sections", []))
            required_sections = len(section_analysis.get("required_sections", []))
            
            if required_sections > 0:
                section_score = 1.0 - (missing_sections / required_sections)
            else:
                section_score = 1.0
            
            scores.append(("section", section_score * 0.25))
            
            # 内容质量评分 (15%)
            content_score = 0.7  # 基础分数
            # 可以根据内容质量指标调整
            
            scores.append(("content", content_score * 0.15))
            
            # 计算总分
            total_score = sum(score for _, score in scores)
            
            return round(total_score, 2)
            
        except Exception as e:
            self.logger.error(f"合规性评分计算失败: {e}")
            return 0.0
    
    async def _generate_compliance_recommendations(self, analysis_results: Dict[str, Any]) -> List[str]:
        """生成合规性改进建议"""
        try:
            recommendations = []
            
            # 基于结构分析的建议
            structure_analysis = analysis_results.get("structure_analysis", {})
            
            if not structure_analysis.get("has_title"):
                recommendations.append("建议添加文档标题，确保符合GJB438C标准要求")
            
            if not structure_analysis.get("has_version"):
                recommendations.append("建议添加版本信息，包括版本号和修订历史")
            
            if not structure_analysis.get("has_approval"):
                recommendations.append("建议添加审批部分，包括编制、审核、批准人员信息")
            
            # 基于字段分析的建议
            field_analysis = analysis_results.get("field_analysis", {})
            missing_fields = field_analysis.get("missing_required_fields", [])
            
            if missing_fields:
                recommendations.append(f"建议添加缺失的必填字段: {', '.join(missing_fields)}")
            
            # 基于章节分析的建议
            section_analysis = analysis_results.get("section_analysis", {})
            missing_sections = section_analysis.get("missing_sections", [])
            
            if missing_sections:
                recommendations.append(f"建议添加缺失的必需章节: {', '.join(missing_sections)}")
            
            # 基于合规性评分的建议
            compliance_score = analysis_results.get("compliance_score", 0)
            
            if compliance_score < 60:
                recommendations.append("合规性评分较低，建议全面审查文档结构和内容，确保符合GJB438C标准要求")
            elif compliance_score < 80:
                recommendations.append("合规性评分中等，建议重点完善缺失的必需元素和字段")
            elif compliance_score < 95:
                recommendations.append("合规性评分良好，建议优化文档格式和内容质量")
            
            return recommendations
            
        except Exception as e:
            self.logger.error(f"改进建议生成失败: {e}")
            return []
    
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """实现BaseService的抽象方法"""
        # 转换输入数据为查询对象
        if "query_type" in input_data:
            query = KnowledgeGraphQuery(**input_data)
            result = await self.query_knowledge_graph(query)
        else:
            # 假设是模板合规性分析
            template = GJB438CTemplate(**input_data)
            result = await self.analyze_template_compliance(template)
        
        return result
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        # 调用父类健康检查，但避免AsyncCacheManager的ping问题
        try:
            base_health = await super().health_check()
        except Exception as e:
            # 如果父类健康检查失败，返回基本健康信息
            base_health = {
                "status": "partial",
                "timestamp": datetime.utcnow().isoformat(),
                "service": "knowledge_graph",
                "error": str(e)
            }
        
        # 添加知识图谱引擎特定的健康检查
        graph_health = {
            "total_nodes": len(self.nodes),
            "total_relations": len(self.relations),
            "graph_density": nx.density(self.graph) if self.graph.number_of_nodes() > 0 else 0,
            "enable_vector_search": self.enable_vector_search,
            "vector_store_available": self.vector_store is not None,
            "langchain_available": LANGCHAIN_AVAILABLE,
            "chromadb_available": CHROMADB_AVAILABLE
        }
        
        # 添加节点类型统计
        node_type_counts = {}
        for node in self.nodes.values():
            node_type = node.node_type
            node_type_counts[node_type] = node_type_counts.get(node_type, 0) + 1
        graph_health["node_type_distribution"] = node_type_counts
        
        # 添加关系类型统计
        relation_type_counts = {}
        for relation in self.relations.values():
            relation_type = relation.relation_type
            relation_type_counts[relation_type] = relation_type_counts.get(relation_type, 0) + 1
        graph_health["relation_type_distribution"] = relation_type_counts
        
        base_health.update(graph_health)
        return base_health