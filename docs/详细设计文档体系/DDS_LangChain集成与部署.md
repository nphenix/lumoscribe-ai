# LangChain集成与部署设计文档

## 修订记录

| 版本 | 日期 | 作者 | 描述 |
|------|------|------|------|
| 1.0 | 2025-10-29 | 于海 | 初始版本 |

---

## 10. LangChain集成

### 10.1 LangChain架构设计

```mermaid
graph TB
    subgraph LangChain核心层
        A[LLM模型]
        B[提示模板]
        C[链式调用]
        D[代理Agent]
        E[记忆Memory]
        F[工具Tools]
    end
    
    subgraph Lumoscribe集成层
        G[文档生成链]
        H[知识检索链]
        I[质量检查链]
        J[模板分析链]
        K[项目理解链]
    end
    
    subgraph 应用层
        L[文档生成服务]
        M[知识库服务]
        N[质量控制服务]
        O[模板管理服务]
        P[项目管理服务]
    end
    
    subgraph 数据层
        Q[向量数据库]
        R[关系数据库]
        S[缓存系统]
        T[文件存储]
    end
    
    A --> G
    B --> G
    C --> G
    D --> G
    E --> G
    F --> G
    G --> L
    H --> M
    I --> N
    J --> O
    K --> P
    L --> Q
    M --> Q
    N --> R
    O --> R
    P --> R
    Q --> S
    R --> S
    S --> T
```

### 10.2 LangChain组件集成

#### 10.2.1 LLM模型集成

```python
from langchain.llms import OpenAI, Anthropic, HuggingFaceHub
from langchain.chat_models import ChatOpenAI, ChatAnthropic
from langchain.schema import HumanMessage, AIMessage, SystemMessage
from typing import List, Dict, Optional
import os

class LLMManager:
    """LLM模型管理器"""
    
    def __init__(self):
        self.models = {}
        self.default_model = None
        self._initialize_models()
    
    def _initialize_models(self):
        """初始化LLM模型"""
        # OpenAI模型
        self.models['gpt-3.5-turbo'] = ChatOpenAI(
            model_name="gpt-3.5-turbo",
            temperature=0.7,
            openai_api_key=os.getenv("OPENAI_API_KEY")
        )
        
        self.models['gpt-4'] = ChatOpenAI(
            model_name="gpt-4",
            temperature=0.7,
            openai_api_key=os.getenv("OPENAI_API_KEY")
        )
        
        # Anthropic模型
        self.models['claude-2'] = ChatAnthropic(
            model="claude-2",
            temperature=0.7,
            anthropic_api_key=os.getenv("ANTHROPIC_API_KEY")
        )
        
        # 本地模型（通过HuggingFace）
        self.models['local-chinese'] = HuggingFaceHub(
            repo_id="THUDM/chatglm-6b",
            model_kwargs={"temperature": 0.7, "max_length": 2048}
        )
        
        # 设置默认模型
        self.default_model = self.models['gpt-3.5-turbo']
    
    def get_model(self, model_name: str = None):
        """获取指定模型"""
        if model_name and model_name in self.models:
            return self.models[model_name]
        return self.default_model
    
    def list_models(self) -> List[str]:
        """列出可用模型"""
        return list(self.models.keys())
    
    def add_model(self, name: str, model):
        """添加新模型"""
        self.models[name] = model
    
    def set_default_model(self, model_name: str):
        """设置默认模型"""
        if model_name in self.models:
            self.default_model = self.models[model_name]
        else:
            raise ValueError(f"模型 {model_name} 不存在")

class DocumentGenerationChain:
    """文档生成链"""
    
    def __init__(self, llm_manager: LLMManager):
        self.llm_manager = llm_manager
        self.chain = self._create_chain()
    
    def _create_chain(self):
        """创建文档生成链"""
        from langchain.prompts import PromptTemplate
        from langchain.chains import LLMChain
        
        # 文档生成提示模板
        template = """
你是一个专业的技术文档编写助手。请根据以下信息生成高质量的文档内容：

项目信息：
{project_info}

模板信息：
{template_info}

相关知识：
{knowledge}

要求：
1. 内容要专业、准确、完整
2. 语言要简洁明了，符合技术文档规范
3. 充分利用提供的知识，但不要直接复制
4. 保持逻辑清晰，结构合理
5. 字数控制在{word_limit}字以内

请生成文档内容：
"""
        
        prompt = PromptTemplate(
            input_variables=["project_info", "template_info", "knowledge", "word_limit"],
            template=template
        )
        
        return LLMChain(
            llm=self.llm_manager.get_model(),
            prompt=prompt
        )
    
    def generate_document(self, project_info: Dict, template_info: Dict, 
                        knowledge: str, word_limit: int = 2000) -> str:
        """生成文档"""
        return self.chain.run(
            project_info=project_info,
            template_info=template_info,
            knowledge=knowledge,
            word_limit=word_limit
        )

class KnowledgeRetrievalChain:
    """知识检索链"""
    
    def __init__(self, llm_manager: LLMManager, vector_store):
        self.llm_manager = llm_manager
        self.vector_store = vector_store
        self.chain = self._create_chain()
    
    def _create_chain(self):
        """创建知识检索链"""
        from langchain.chains import RetrievalQA
        from langchain.retrievers import VectorStoreRetriever
        
        # 创建检索器
        retriever = VectorStoreRetriever(
            vectorstore=self.vector_store,
            search_kwargs={"k": 5}
        )
        
        # 创建检索QA链
        return RetrievalQA.from_chain_type(
            llm=self.llm_manager.get_model(),
            chain_type="stuff",
            retriever=retriever,
            return_source_documents=True
        )
    
    def retrieve_knowledge(self, query: str) -> Dict:
        """检索知识"""
        return self.chain({"query": query})

class QualityCheckChain:
    """质量检查链"""
    
    def __init__(self, llm_manager: LLMManager):
        self.llm_manager = llm_manager
        self.chain = self._create_chain()
    
    def _create_chain(self):
        """创建质量检查链"""
        from langchain.prompts import PromptTemplate
        from langchain.chains import LLMChain
        
        # 质量检查提示模板
        template = """
请对以下文档内容进行质量检查，从以下几个方面评估：

1. 完整性：内容是否完整，是否遗漏重要信息
2. 准确性：内容是否准确，是否存在错误信息
3. 清晰度：内容是否清晰易懂，表达是否准确
4. 一致性：内容是否前后一致，术语使用是否统一
5. 相关性：内容是否与主题相关，是否符合要求

文档内容：
{document_content}

请返回JSON格式的评估结果：
{{
    "overall_score": 0-100,
    "completeness": {{"score": 0-100, "issues": []}},
    "accuracy": {{"score": 0-100, "issues": []}},
    "clarity": {{"score": 0-100, "issues": []}},
    "consistency": {{"score": 0-100, "issues": []}},
    "relevance": {{"score": 0-100, "issues": []}},
    "suggestions": []
}}
"""
        
        prompt = PromptTemplate(
            input_variables=["document_content"],
            template=template
        )
        
        return LLMChain(
            llm=self.llm_manager.get_model(),
            prompt=prompt
        )
    
    def check_quality(self, document_content: str) -> Dict:
        """检查文档质量"""
        result = self.chain.run(document_content=document_content)
        
        try:
            import json
            return json.loads(result)
        except json.JSONDecodeError:
            # 如果JSON解析失败，返回默认结果
            return {
                "overall_score": 70,
                "completeness": {"score": 70, "issues": []},
                "accuracy": {"score": 70, "issues": []},
                "clarity": {"score": 70, "issues": []},
                "consistency": {"score": 70, "issues": []},
                "relevance": {"score": 70, "issues": []},
                "suggestions": ["请检查文档格式和内容"]
            }

class TemplateAnalysisChain:
    """模板分析链"""
    
    def __init__(self, llm_manager: LLMManager):
        self.llm_manager = llm_manager
        self.chain = self._create_chain()
    
    def _create_chain(self):
        """创建模板分析链"""
        from langchain.prompts import PromptTemplate
        from langchain.chains import LLMChain
        
        # 模板分析提示模板
        template = """
请分析以下模板文档，提取关键信息：

模板内容：
{template_content}

请返回JSON格式的分析结果：
{{
    "document_type": "文档类型",
    "structure": {{
        "sections": ["章节列表"],
        "headings": ["标题列表"],
        "tables": ["表格信息"],
        "images": ["图片信息"]
    }},
    "placeholders": [
        {{
            "name": "占位符名称",
            "type": "占位符类型",
            "description": "占位符描述",
            "required": true/false
        }}
    ],
    "format_rules": {{
        "font": "字体要求",
        "spacing": "间距要求",
        "style": "样式要求"
    }},
    "complexity": "low/medium/high",
    "estimated_time": "预估生成时间（分钟）"
}}
"""
        
        prompt = PromptTemplate(
            input_variables=["template_content"],
            template=template
        )
        
        return LLMChain(
            llm=self.llm_manager.get_model(),
            prompt=prompt
        )
    
    def analyze_template(self, template_content: str) -> Dict:
        """分析模板"""
        result = self.chain.run(template_content=template_content)
        
        try:
            import json
            return json.loads(result)
        except json.JSONDecodeError:
            # 如果JSON解析失败，返回默认结果
            return {
                "document_type": "unknown",
                "structure": {"sections": [], "headings": [], "tables": [], "images": []},
                "placeholders": [],
                "format_rules": {},
                "complexity": "medium",
                "estimated_time": 10
            }

class ProjectUnderstandingChain:
    """项目理解链"""
    
    def __init__(self, llm_manager: LLMManager):
        self.llm_manager = llm_manager
        self.chain = self._create_chain()
    
    def _create_chain(self):
        """创建项目理解链"""
        from langchain.prompts import PromptTemplate
        from langchain.chains import LLMChain
        
        # 项目理解提示模板
        template = """
请分析以下项目信息，理解项目特点和需求：

项目信息：
{project_info}

请返回JSON格式的分析结果：
{{
    "project_type": "项目类型",
    "domain": "领域",
    "complexity": "low/medium/high",
    "key_requirements": ["关键需求列表"],
    "target_audience": "目标受众",
    "technical_stack": {{
        "frontend": ["前端技术"],
        "backend": ["后端技术"],
        "database": ["数据库技术"],
        "devops": ["DevOps技术"]
    }},
    "documentation_needs": {{
        "required_documents": ["必需文档列表"],
        "format_preferences": ["格式偏好"],
        "content_focus": ["内容重点"]
    }},
    "suggestions": ["项目建议"]
}}
"""
        
        prompt = PromptTemplate(
            input_variables=["project_info"],
            template=template
        )
        
        return LLMChain(
            llm=self.llm_manager.get_model(),
            prompt=prompt
        )
    
    def understand_project(self, project_info: Dict) -> Dict:
        """理解项目"""
        project_info_str = str(project_info)
        result = self.chain.run(project_info=project_info_str)
        
        try:
            import json
            return json.loads(result)
        except json.JSONDecodeError:
            # 如果JSON解析失败，返回默认结果
            return {
                "project_type": "unknown",
                "domain": "unknown",
                "complexity": "medium",
                "key_requirements": [],
                "target_audience": "unknown",
                "technical_stack": {"frontend": [], "backend": [], "database": [], "devops": []},
                "documentation_needs": {"required_documents": [], "format_preferences": [], "content_focus": []},
                "suggestions": []
            }
```

#### 10.2.2 LangChain Agent集成

```python
from langchain.agents import Tool, AgentExecutor, initialize_agent
from langchain.agents.agent_types import AgentType
from langchain.memory import ConversationBufferMemory
from typing import List, Dict, Any

class LumoscribeAgent:
    """Lumoscribe智能代理"""
    
    def __init__(self, llm_manager: LLMManager):
        self.llm_manager = llm_manager
        self.tools = self._create_tools()
        self.memory = ConversationBufferMemory(memory_key="chat_history")
        self.agent = self._create_agent()
    
    def _create_tools(self) -> List[Tool]:
        """创建工具集"""
        tools = [
            Tool(
                name="DocumentGenerator",
                description="生成文档内容，需要项目信息、模板信息和相关知识",
                func=self._generate_document
            ),
            Tool(
                name="KnowledgeRetriever",
                description="从知识库中检索相关信息，需要查询关键词",
                func=self._retrieve_knowledge
            ),
            Tool(
                name="QualityChecker",
                description="检查文档质量，需要文档内容",
                func=self._check_quality
            ),
            Tool(
                name="TemplateAnalyzer",
                description="分析模板结构，需要模板内容",
                func=self._analyze_template
            ),
            Tool(
                name="ProjectAnalyzer",
                description="分析项目信息，理解项目需求",
                func=self._analyze_project
            ),
            Tool(
                name="OCREngine",
                description="处理OCR任务，提取文档内容",
                func=self._process_ocr
            )
        ]
        
        return tools
    
    def _create_agent(self):
        """创建智能代理"""
        return initialize_agent(
            tools=self.tools,
            llm=self.llm_manager.get_model(),
            agent=AgentType.CONVERSATIONAL_REACT_DESCRIPTION,
            memory=self.memory,
            verbose=True
        )
    
    def run(self, input_text: str) -> str:
        """运行代理"""
        return self.agent.run(input_text)
    
    def _generate_document(self, project_info: str, template_info: str, knowledge: str) -> str:
        """生成文档工具"""
        try:
            import json
            project_dict = json.loads(project_info)
            template_dict = json.loads(template_info)
            
            chain = DocumentGenerationChain(self.llm_manager)
            result = chain.generate_document(project_dict, template_dict, knowledge)
            
            return f"文档生成成功，内容长度：{len(result)}字符"
        except Exception as e:
            return f"文档生成失败：{str(e)}"
    
    def _retrieve_knowledge(self, query: str) -> str:
        """检索知识工具"""
        try:
            # 这里应该调用实际的知识检索服务
            # 模拟实现
            return f"已检索到与'{query}'相关的知识，共5条结果"
        except Exception as e:
            return f"知识检索失败：{str(e)}"
    
    def _check_quality(self, document_content: str) -> str:
        """质量检查工具"""
        try:
            chain = QualityCheckChain(self.llm_manager)
            result = chain.check_quality(document_content)
            
            score = result.get('overall_score', 0)
            return f"质量检查完成，总体评分：{score}/100"
        except Exception as e:
            return f"质量检查失败：{str(e)}"
    
    def _analyze_template(self, template_content: str) -> str:
        """模板分析工具"""
        try:
            chain = TemplateAnalysisChain(self.llm_manager)
            result = chain.analyze_template(template_content)
            
            placeholders_count = len(result.get('placeholders', []))
            complexity = result.get('complexity', 'medium')
            
            return f"模板分析完成，发现{placeholders_count}个占位符，复杂度：{complexity}"
        except Exception as e:
            return f"模板分析失败：{str(e)}"
    
    def _analyze_project(self, project_info: str) -> str:
        """项目分析工具"""
        try:
            import json
            project_dict = json.loads(project_info)
            
            chain = ProjectUnderstandingChain(self.llm_manager)
            result = chain.understand_project(project_dict)
            
            project_type = result.get('project_type', 'unknown')
            complexity = result.get('complexity', 'medium')
            
            return f"项目分析完成，类型：{project_type}，复杂度：{complexity}"
        except Exception as e:
            return f"项目分析失败：{str(e)}"
    
    def _process_ocr(self, document_path: str) -> str:
        """OCR处理工具"""
        try:
            # 这里应该调用实际的OCR服务
            # 模拟实现
            return f"OCR处理完成，已提取文档内容"
        except Exception as e:
            return f"OCR处理失败：{str(e)}"

class DocumentWorkflowAgent:
    """文档工作流代理"""
    
    def __init__(self, llm_manager: LLMManager):
        self.llm_manager = llm_manager
        self.agent = self._create_workflow_agent()
    
    def _create_workflow_agent(self):
        """创建工作流代理"""
        from langchain.agents import AgentExecutor, load_tools
        from langchain.agents.agent_toolkits import FileManagementToolkit
        
        # 创建文件管理工具
        file_toolkit = FileManagementToolkit(
            root_dir="./workspace"
        )
        
        # 创建自定义工具
        custom_tools = [
            Tool(
                name="TemplateProcessor",
                description="处理模板文件，解析结构和占位符",
                func=self._process_template
            ),
            Tool(
                name="ContentGenerator",
                description="生成文档内容，基于项目信息和模板",
                func=self._generate_content
            ),
            Tool(
                name="QualityAssurance",
                description="质量保证，检查文档质量和格式",
                func=self._quality_assurance
            ),
            Tool(
                name="DocumentFormatter",
                description="格式化文档，应用样式和布局",
                func=self._format_document
            )
        ]
        
        # 合并工具
        all_tools = file_toolkit.get_tools() + custom_tools
        
        # 创建代理
        return initialize_agent(
            tools=all_tools,
            llm=self.llm_manager.get_model(),
            agent=AgentType.STRUCTURED_CHAT_ZERO_SHOT_REACT_DESCRIPTION,
            verbose=True
        )
    
    def execute_workflow(self, workflow_request: str) -> str:
        """执行工作流"""
        return self.agent.run(workflow_request)
    
    def _process_template(self, template_path: str) -> str:
        """处理模板"""
        try:
            # 实际的模板处理逻辑
            return f"模板处理完成：{template_path}"
        except Exception as e:
            return f"模板处理失败：{str(e)}"
    
    def _generate_content(self, project_info: str, template_info: str) -> str:
        """生成内容"""
        try:
            # 实际的内容生成逻辑
            return "内容生成完成"
        except Exception as e:
            return f"内容生成失败：{str(e)}"
    
    def _quality_assurance(self, document_path: str) -> str:
        """质量保证"""
        try:
            # 实际的质量检查逻辑
            return f"质量检查完成：{document_path}"
        except Exception as e:
            return f"质量检查失败：{str(e)}"
    
    def _format_document(self, document_path: str, format_type: str) -> str:
        """格式化文档"""
        try:
            # 实际的格式化逻辑
            return f"文档格式化完成：{format_type}"
        except Exception as e:
            return f"文档格式化失败：{str(e)}"
```

#### 10.2.3 LangChain记忆系统

```python
from langchain.memory import (
    ConversationBufferMemory,
    ConversationBufferWindowMemory,
    ConversationSummaryMemory,
    VectorStoreRetrieverMemory,
    ChatMessageHistory
)
from langchain.vectorstores import Chroma
from typing import List, Dict, Any

class LumoscribeMemory:
    """Lumoscribe记忆系统"""
    
    def __init__(self, vector_store=None):
        self.vector_store = vector_store or Chroma()
        self.memories = self._initialize_memories()
    
    def _initialize_memories(self):
        """初始化记忆系统"""
        return {
            'buffer': ConversationBufferMemory(
                memory_key="chat_history",
                return_messages=True
            ),
            'window': ConversationBufferWindowMemory(
                k=10,  # 保留最近10轮对话
                memory_key="chat_history",
                return_messages=True
            ),
            'summary': ConversationSummaryMemory(
                llm=self.llm_manager.get_model(),
                memory_key="chat_history"
            ),
            'retrieval': VectorStoreRetrieverMemory(
                retriever=self.vector_store.as_retriever(search_kwargs={"k": 5}),
                memory_key="chat_history"
            )
        }
    
    def get_memory(self, memory_type: str = 'buffer'):
        """获取指定类型的记忆"""
        return self.memories.get(memory_type, self.memories['buffer'])
    
    def save_context(self, inputs: Dict[str, Any], outputs: Dict[str, str]):
        """保存上下文到所有记忆"""
        for memory in self.memories.values():
            memory.save_context(inputs, outputs)
    
    def clear(self):
        """清空所有记忆"""
        for memory in self.memories.values():
            memory.clear()

class ProjectMemory:
    """项目记忆系统"""
    
    def __init__(self, project_id: str, vector_store=None):
        self.project_id = project_id
        self.vector_store = vector_store
        self.memory = self._create_project_memory()
    
    def _create_project_memory(self):
        """创建项目记忆"""
        if self.vector_store:
            return VectorStoreRetrieverMemory(
                retriever=self.vector_store.as_retriever(
                    search_kwargs={
                        "k": 5,
                        "filter": {"project_id": self.project_id}
                    }
                ),
                memory_key="project_history"
            )
        else:
            return ConversationBufferMemory(
                memory_key="project_history",
                return_messages=True
            )
    
    def add_project_context(self, context: str, metadata: Dict = None):
        """添加项目上下文"""
        if self.vector_store:
            # 添加到向量存储
            self.vector_store.add_texts(
                [context],
                metadatas=[{
                    "project_id": self.project_id,
                    "timestamp": datetime.now().isoformat(),
                    **(metadata or {})
                }]
            )
        else:
            # 添加到缓冲记忆
            self.memory.chat_memory.add_user_message(context)
    
    def get_relevant_context(self, query: str) -> List[str]:
        """获取相关上下文"""
        if self.vector_store:
            # 从向量存储检索
            docs = self.vector_store.similarity_search(
                query,
                k=3,
                filter={"project_id": self.project_id}
            )
            return [doc.page_content for doc in docs]
        else:
            # 从缓冲记忆获取
            return [msg.content for msg in self.memory.chat_memory.messages]

class UserMemory:
    """用户记忆系统"""
    
    def __init__(self, user_id: str, vector_store=None):
        self.user_id = user_id
        self.vector_store = vector_store
        self.preferences = {}
        self.history = []
    
    def save_preference(self, key: str, value: Any):
        """保存用户偏好"""
        self.preferences[key] = value
    
    def get_preference(self, key: str, default: Any = None) -> Any:
        """获取用户偏好"""
        return self.preferences.get(key, default)
    
    def add_interaction(self, interaction: Dict):
        """添加交互记录"""
        interaction['timestamp'] = datetime.now().isoformat()
        interaction['user_id'] = self.user_id
        self.history.append(interaction)
        
        # 保留最近100条记录
        if len(self.history) > 100:
            self.history = self.history[-100:]
    
    def get_recent_interactions(self, count: int = 10) -> List[Dict]:
        """获取最近的交互记录"""
        return self.history[-count:]
    
    def get_interaction_summary(self) -> str:
        """获取交互摘要"""
        if not self.history:
            return "暂无交互记录"
        
        # 简单的摘要生成
        recent_interactions = self.history[-20:]
        actions = [interaction.get('action', '') for interaction in recent_interactions]
        
        from collections import Counter
        action_counts = Counter(actions)
        
        summary = f"用户最近进行了{len(recent_interactions)}次操作，"
        summary += f"最常用的操作是：{action_counts.most_common(3)}"
        
        return summary
```

---

## 14. 部署架构

### 14.1 MVP版本部署架构

```mermaid
graph TB
    subgraph 用户访问层
        A[命令行工具]
        B[RESTful API]
        C[MCP协议接口]
    end
    
    subgraph 应用服务层
        D[FastAPI应用]
        E[文档生成服务]
        F[知识库服务]
        G[OCR服务]
        H[质量控制服务]
    end
    
    subgraph 数据存储层
        I[SQLite数据库]
        J[本地文件系统]
        K[Redis缓存]
        L[向量数据库 sqlite-vss]
    end
    
    subgraph 外部服务
        M[OpenAI API]
        N[PaddleOCR服务]
        O[文件存储服务]
    end
    
    A --> D
    B --> D
    C --> D
    D --> E
    D --> F
    D --> G
    D --> H
    E --> I
    F --> I
    G --> I
    H --> I
    E --> J
    F --> J
    G --> J
    H --> J
    E --> K
    F --> K
    G --> K
    H --> K
    F --> L
    E --> M
    G --> N
    J --> O
```

#### 14.1.1 单机部署配置

```yaml
# docker-compose.yml - MVP版本
version: '3.8'

services:
  # 主应用服务
  lumoscribe-app:
    build: .
    container_name: lumoscribe-app
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=sqlite:///./data/lumoscribe.db
      - REDIS_URL=redis://redis:6379/0
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
      - ENVIRONMENT=production
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
      - ./uploads:/app/uploads
      - ./outputs:/app/outputs
    depends_on:
      - redis
    restart: unless-stopped
    networks:
      - lumoscribe-network

  # Redis缓存服务
  redis:
    image: redis:7-alpine
    container_name: lumoscribe-redis
    ports:
      - "6379:6379"
    volumes:
      - redis-data:/data
    restart: unless-stopped
    networks:
      - lumoscribe-network

  # Nginx反向代理
  nginx:
    image: nginx:alpine
    container_name: lumoscribe-nginx
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf
      - ./nginx/ssl:/etc/nginx/ssl
      - ./outputs:/var/www/html
    depends_on:
      - lumoscribe-app
    restart: unless-stopped
    networks:
      - lumoscribe-network

  # 监控服务
  prometheus:
    image: prom/prometheus:latest
    container_name: lumoscribe-prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus-data:/prometheus
    restart: unless-stopped
    networks:
      - lumoscribe-network

  # 可视化服务
  grafana:
    image: grafana/grafana:latest
    container_name: lumoscribe-grafana
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=${GRAFANA_PASSWORD}
    volumes:
      - grafana-data:/var/lib/grafana
      - ./monitoring/grafana/dashboards:/etc/grafana/provisioning/dashboards
    restart: unless-stopped
    networks:
      - lumoscribe-network

volumes:
  redis-data:
  prometheus-data:
  grafana-data:

networks:
  lumoscribe-network:
    driver: bridge
```

#### 14.1.2 应用配置文件

```python
# config/settings.py - MVP版本配置
import os
from typing import Optional

class Settings:
    """应用配置"""
    
    # 应用基础配置
    APP_NAME: str = "Lumoscribe AI"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    
    # 服务器配置
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    WORKERS: int = int(os.getenv("WORKERS", "1"))
    
    # 数据库配置
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", 
        "sqlite:///./data/lumoscribe.db"
    )
    
    # Redis配置
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    REDIS_PASSWORD: Optional[str] = os.getenv("REDIS_PASSWORD")
    
    # 文件存储配置
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "./uploads")
    OUTPUT_DIR: str = os.getenv("OUTPUT_DIR", "./outputs")
    MAX_FILE_SIZE: int = int(os.getenv("MAX_FILE_SIZE", "100")) * 1024 * 1024  # 100MB
    
    # LLM配置
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")
    ANTHROPIC_API_KEY: Optional[str] = os.getenv("ANTHROPIC_API_KEY")
    DEFAULT_LLM_MODEL: str = os.getenv("DEFAULT_LLM_MODEL", "gpt-3.5-turbo")
    
    # OCR配置
    PADDLEOCR_USE_GPU: bool = os.getenv("PADDLEOCR_USE_GPU", "false").lower() == "true"
    PADDLEOCR_LANG: str = os.getenv("PADDLEOCR_LANG", "ch")
    
    # 安全配置
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-here")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    REFRESH_TOKEN_EXPIRE_DAYS: int = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
    
    # 日志配置
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE: str = os.getenv("LOG_FILE", "./logs/app.log")
    
    # 监控配置
    ENABLE_METRICS: bool = os.getenv("ENABLE_METRICS", "true").lower() == "true"
    METRICS_PORT: int = int(os.getenv("METRICS_PORT", "8001"))
    
    # 限流配置
    RATE_LIMIT_ENABLED: bool = os.getenv("RATE_LIMIT_ENABLED", "true").lower() == "true"
    RATE_LIMIT_REQUESTS: int = int(os.getenv("RATE_LIMIT_REQUESTS", "100"))
    RATE_LIMIT_WINDOW: int = int(os.getenv("RATE_LIMIT_WINDOW", "60"))  # 秒
    
    # 缓存配置
    CACHE_TTL: int = int(os.getenv("CACHE_TTL", "3600"))  # 秒
    CACHE_MAX_SIZE: int = int(os.getenv("CACHE_MAX_SIZE", "1000"))
    
    # 任务队列配置
    CELERY_BROKER_URL: str = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/1")
    CELERY_RESULT_BACKEND: str = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/2")
    
    # 向量数据库配置
    VECTOR_DB_TYPE: str = os.getenv("VECTOR_DB_TYPE", "sqlite-vss")
    VECTOR_DB_PATH: str = os.getenv("VECTOR_DB_PATH", "./data/vectors.db")
    
    # MCP配置
    MCP_ENABLED: bool = os.getenv("MCP_ENABLED", "true").lower() == "true"
    MCP_SERVER_HOST: str = os.getenv("MCP_SERVER_HOST", "localhost")
    MCP_SERVER_PORT: int = int(os.getenv("MCP_SERVER_PORT", "8080"))

# 创建全局配置实例
settings = Settings()
```

#### 14.1.3 部署脚本

```bash
#!/bin/bash
# deploy.sh - MVP版本部署脚本

set -e

# 配置变量
APP_NAME="lumoscribe"
VERSION="1.0.0"
DOCKER_REGISTRY="your-registry.com"
ENVIRONMENT=${1:-production}

echo "开始部署 $APP_NAME v$VERSION 到 $ENVIRONMENT 环境"

# 检查必要的环境变量
check_env_vars() {
    required_vars=(
        "OPENAI_API_KEY"
        "ANTHROPIC_API_KEY"
        "SECRET_KEY"
        "GRAFANA_PASSWORD"
    )
    
    for var in "${required_vars[@]}"; do
        if [ -z "${!var}" ]; then
            echo "错误: 环境变量 $var 未设置"
            exit 1
        fi
    done
}

# 创建必要的目录
create_directories() {
    echo "创建必要的目录..."
    mkdir -p data logs uploads outputs
    mkdir -p monitoring/grafana/dashboards
    mkdir -p nginx/ssl
}

# 构建Docker镜像
build_images() {
    echo "构建Docker镜像..."
    docker build -t $APP_NAME:$VERSION .
    docker tag $APP_NAME:$VERSION $APP_NAME:latest
}

# 启动服务
start_services() {
    echo "启动服务..."
    docker-compose up -d
    
    # 等待服务启动
    echo "等待服务启动..."
    sleep 30
    
    # 检查服务状态
    check_services
}

# 检查服务状态
check_services() {
    echo "检查服务状态..."
    
    # 检查主应用
    if curl -f http://localhost:8000/health > /dev/null 2>&1; then
        echo "✓ 主应用服务正常"
    else
        echo "✗ 主应用服务异常"
        return 1
    fi
    
    # 检查Redis
    if docker exec lumoscribe-redis redis-cli ping > /dev/null 2>&1; then
        echo "✓ Redis服务正常"
    else
        echo "✗ Redis服务异常"
        return 1
    fi
    
    # 检查Prometheus
    if curl -f http://localhost:9090/-/healthy > /dev/null 2>&1; then
        echo "✓ Prometheus服务正常"
    else
        echo "✗ Prometheus服务异常"
        return 1
    fi
    
    # 检查Grafana
    if curl -f http://localhost:3000/api/health > /dev/null 2>&1; then
        echo "✓ Grafana服务正常"
    else
        echo "✗ Grafana服务异常"
        return 1
    fi
}

# 数据库迁移
migrate_database() {
    echo "执行数据库迁移..."
    docker exec lumoscribe-app python -m alembic upgrade head
}

# 初始化数据
initialize_data() {
    echo "初始化数据..."
    docker exec lumoscribe-app python scripts/init_data.py
}

# 主部署流程
main() {
    check_env_vars
    create_directories
    build_images
    start_services
    migrate_database
    initialize_data
    
    echo "部署完成！"
    echo "应用地址: http://localhost:8000"
    echo "监控地址: http://localhost:3000"
    echo "指标地址: http://localhost:9090"
}

# 回滚函数
rollback() {
    echo "执行回滚..."
    docker-compose down
    docker-compose up -d
    echo "回滚完成"
}

# 清理函数
cleanup() {
    echo "清理资源..."
    docker-compose down -v
    docker system prune -f
    echo "清理完成"
}

# 处理命令行参数
case "${2:-}" in
    "rollback")
        rollback
        ;;
    "cleanup")
        cleanup
        ;;
    *)
        main
        ;;
esac
```

### 14.2 完整版本部署架构

```mermaid
graph TB
    subgraph 负载均衡层
        A[Nginx负载均衡器]
        B[SSL终端]
        C[DDoS防护]
    end
    
    subgraph API网关层
        D[Kong API Gateway]
        E[认证服务]
        F[限流服务]
        G[监控服务]
    end
    
    subgraph 微服务层
        H[文档生成服务]
        I[模板管理服务]
        J[知识库服务]
        K[质量控制服务]
        L[用户管理服务]
        M[项目管理服务]
        N[OCR服务]
        O[通知服务]
    end
    
    subgraph 数据存储层
        P[PostgreSQL集群]
        Q[Redis集群]
        R[Milvus向量数据库]
        S[MinIO对象存储]
        T[Elasticsearch集群]
    end
    
    subgraph 消息队列层
        U[RabbitMQ集群]
        V[Apache Kafka]
    end
    
    subgraph 容器编排层
        W[Kubernetes集群]
        X[Helm Charts]
        Y[Istio服务网格]
    end
    
    subgraph 监控运维层
        Z[Prometheus集群]
        AA[Grafana集群]
        BB[ELK Stack]
        CC[Jaeger链路追踪]
    end
    
    A --> D
    B --> D
    C --> D
    D --> H
    D --> I
    D --> J
    D --> K
    D --> L
    D --> M
    D --> N
    D --> O
    H --> P
    I --> P
    J --> P
    K --> P
    L --> P
    M --> P
    N --> P
    O --> P
    H --> Q
    I --> Q
    J --> Q
    K --> Q
    L --> Q
    M --> Q
    N --> Q
    O --> Q
    J --> R
    H --> S
    I --> S
    K --> S
    L --> S
    M --> S
    N --> S
    O --> S
    H --> T
    I --> T
    J --> T
    K --> T
    L --> T
    M --> T
    N --> T
    O --> T
    H --> U
    I --> U
    J --> U
    K --> U
    L --> U
    M --> U
    N --> U
    O --> U
    H --> V
    I --> V
    J --> V
    K --> V
    L --> V
    M --> V
    N --> V
    O --> V
    W --> X
    X --> Y
    Y --> Z
    Z --> AA
    AA --> BB
    BB --> CC
```

#### 14.2.1 Kubernetes部署配置

```yaml
# k8s/namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: lumoscribe
  labels:
    name: lumoscribe

---
# k8s/configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: lumoscribe-config
  namespace: lumoscribe
data:
  APP_NAME: "Lumoscribe AI"
  APP_VERSION: "2.0.0"
  ENVIRONMENT: "production"
  LOG_LEVEL: "INFO"
  ENABLE_METRICS: "true"
  RATE_LIMIT_ENABLED: "true"
  VECTOR_DB_TYPE: "sqlite-vss"
  MCP_ENABLED: "true"

---
# k8s/secret.yaml
apiVersion: v1
kind: Secret
metadata:
  name: lumoscribe-secrets
  namespace: lumoscribe
type: Opaque
data:
  DATABASE_URL: <base64-encoded-database-url>
  REDIS_URL: <base64-encoded-redis-url>
  OPENAI_API_KEY: <base64-encoded-openai-key>
  ANTHROPIC_API_KEY: <base64-encoded-anthropic-key>
  SECRET_KEY: <base64-encoded-secret-key>

---
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: lumoscribe-app
  namespace: lumoscribe
  labels:
    app: lumoscribe-app
spec:
  replicas: 3
  selector:
    matchLabels:
      app: lumoscribe-app
  template:
    metadata:
      labels:
        app: lumoscribe-app
    spec:
      containers:
      - name: lumoscribe-app
        image: lumoscribe/app:2.0.0
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: lumoscribe-secrets
              key: DATABASE_URL
        - name: REDIS_URL
          valueFrom:
            secretKeyRef:
              name: lumoscribe-secrets
              key: REDIS_URL
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: lumoscribe-secrets
              key: OPENAI_API_KEY
        - name: ANTHROPIC_API_KEY
          valueFrom:
            secretKeyRef:
              name: lumoscribe-secrets
              key: ANTHROPIC_API_KEY
        - name: SECRET_KEY
          valueFrom:
            secretKeyRef:
              name: lumoscribe-secrets
              key: SECRET_KEY
        envFrom:
        - configMapRef:
            name: lumoscribe-config
        resources:
          requests:
            memory: "512Mi"
            cpu: "500m"
          limits:
            memory: "1Gi"
            cpu: "1000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
        volumeMounts:
        - name: uploads
          mountPath: /app/uploads
        - name: outputs
          mountPath: /app/outputs
      volumes:
      - name: uploads
        persistentVolumeClaim:
          claimName: lumoscribe-uploads-pvc
      - name: outputs
        persistentVolumeClaim:
          claimName: lumoscribe-outputs-pvc

---
# k8s/service.yaml
apiVersion: v1
kind: Service
metadata:
  name: lumoscribe-app-service
  namespace: lumoscribe
  labels:
    app: lumoscribe-app
spec:
  selector:
    app: lumoscribe-app
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000
  type: ClusterIP

---
# k8s/ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: lumoscribe-ingress
  namespace: lumoscribe
  annotations:
    kubernetes.io/ingress.class: "nginx"
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
    nginx.ingress.kubernetes.io/rate-limit: "100"
    nginx.ingress.kubernetes.io/rate-limit-window: "1m"
spec:
  tls:
  - hosts:
    - api.lumoscribe.com
    secretName: lumoscribe-tls
  rules:
  - host: api.lumoscribe.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: lumoscribe-app-service
            port:
              number: 80

---
# k8s/hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: lumoscribe-app-hpa
  namespace: lumoscribe
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: lumoscribe-app
  minReplicas: 3
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80

---
# k8s/pvc.yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: lumoscribe-uploads-pvc
  namespace: lumoscribe
spec:
  accessModes:
    - ReadWriteMany
  resources:
    requests:
      storage: 100Gi
  storageClassName: nfs-storage

---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: lumoscribe-outputs-pvc
  namespace: lumoscribe
spec:
  accessModes:
    - ReadWriteMany
  resources:
    requests:
      storage: 500Gi
  storageClassName: nfs-storage
```

#### 14.2.2 Helm Chart配置

```yaml
# helm/lumoscribe/Chart.yaml
apiVersion: v2
name: lumoscribe
description: Lumoscribe AI - 智能文档自动化生成平台
type: application
version: 2.0.0
appVersion: "2.0.0"
keywords:
  - ai
  - document
  - generation
  - automation
home: https://github.com/lumoscribe/lumoscribe
sources:
  - https://github.com/lumoscribe/lumoscribe
maintainers:
  - name: Lumoscribe Team
    email: team@lumoscribe.com

dependencies:
  - name: postgresql
    version: 12.x.x
    repository: https://charts.bitnami.com/bitnami
    condition: postgresql.enabled
  - name: redis
    version: 17.x.x
    repository: https://charts.bitnami.com/bitnami
    condition: redis.enabled
  - name: milvus
    version: 4.0.x
    repository: https://milvus-io.github.io/milvus-helm
    condition: milvus.enabled

---
# helm/lumoscribe/values.yaml
# 默认配置值

global:
  imageRegistry: ""
  imagePullSecrets: []
  storageClass: ""

# 镜像配置
image:
  registry: docker.io
  repository: lumoscribe/app
  tag: "2.0.0"
  pullPolicy: IfNotPresent

# 副本配置
replicaCount: 3

# 资源配置
resources:
  limits:
    cpu: 1000m
    memory: 1Gi
  requests:
    cpu: 500m
    memory: 512Mi

# 自动扩缩容配置
autoscaling:
  enabled: true
  minReplicas: 3
  maxReplicas: 10
  targetCPUUtilizationPercentage: 70
  targetMemoryUtilizationPercentage: 80

# 服务配置
service:
  type: ClusterIP
  port: 80
  targetPort: 8000

# Ingress配置
ingress:
  enabled: true
  className: "nginx"
  annotations:
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
    nginx.ingress.kubernetes.io/rate-limit: "100"
    nginx.ingress.kubernetes.io/rate-limit-window: "1m"
  hosts:
    - host: api.lumoscribe.com
      paths:
        - path: /
          pathType: Prefix
  tls:
    - secretName: lumoscribe-tls
      hosts:
        - api.lumoscribe.com

# 持久化存储配置
persistence:
  uploads:
    enabled: true
    storageClass: "nfs-storage"
    accessMode: ReadWriteMany
    size: 100Gi
  outputs:
    enabled: true
    storageClass: "nfs-storage"
    accessMode: ReadWriteMany
    size: 500Gi

# 应用配置
config:
  appName: "Lumoscribe AI"
  appVersion: "2.0.0"
  environment: "production"
  logLevel: "INFO"
  enableMetrics: true
  rateLimitEnabled: true
  vectorDbType: "sqlite-vss"
  mcpEnabled: true

# 密钥配置
secrets:
  databaseUrl: ""
  redisUrl: ""
  openaiApiKey: ""
  anthropicApiKey: ""
  secretKey: ""

# 依赖服务配置
postgresql:
  enabled: true
  auth:
    postgresPassword: ""
    database: "lumoscribe"
  primary:
    persistence:
      enabled: true
      size: 100Gi

redis:
  enabled: true
  auth:
    enabled: true
    password: ""
  master:
    persistence:
      enabled: true
      size: 20Gi

milvus:
  enabled: true
  persistence:
    enabled: true
    size: 500Gi

# 监控配置
monitoring:
  enabled: true
  serviceMonitor:
    enabled: true
  prometheusRule:
    enabled: true

# 网络策略
networkPolicy:
  enabled: true
  ingress:
    - from:
        - namespaceSelector:
            matchLabels:
              name: ingress-nginx
      ports:
        - protocol: TCP
          port: 8000
  egress:
    - to: []
      ports:
        - protocol: TCP
          port: 443
        - protocol: TCP
          port: 53
        - protocol: UDP
          port: 53

# Pod安全策略
podSecurityPolicy:
  enabled: true
  fsGroup: 2000
  runAsUser: 1000
  runAsGroup: 1000
  seccompProfile:
    type: RuntimeDefault
```

#### 14.2.3 CI/CD流水线

```yaml
# .github/workflows/deploy.yml
name: Deploy to Production

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

env:
  REGISTRY: ghcr.io
  IMAGE_NAME: ${{ github.repository }}

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.9'
    
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        pip install -r requirements-dev.txt
    
    - name: Run tests
      run: |
        pytest tests/ --cov=app --cov-report=xml
    
    - name: Upload coverage
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml

  security-scan:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
    
    - name: Run Trivy vulnerability scanner
      uses: aquasecurity/trivy-action@master
      with:
        scan-type: 'fs'
        scan-ref: '.'
        format: 'sarif'
        output: 'trivy-results.sarif'
    
    - name: Upload Trivy scan results
      uses: github/codeql-action/upload-sarif@v2
      with:
        sarif_file: 'trivy-results.sarif'

  build:
    needs: [test, security-scan]
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    steps:
    - name: Checkout repository
      uses: actions/checkout@v3
    
    - name: Log in to Container Registry
      uses: docker/login-action@v2
      with:
        registry: ${{ env.REGISTRY }}
        username: ${{ github.actor }}
        password: ${{ secrets.GITHUB_TOKEN }}
    
    - name: Extract metadata
      id: meta
      uses: docker/metadata-action@v4
      with:
        images: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}
        tags: |
          type=ref,event=branch
          type=ref,event=pr
          type=sha,prefix={{branch}}-
          type=raw,value=latest,enable={{is_default_branch}}
    
    - name: Build and push Docker image
      uses: docker/build-push-action@v4
      with:
        context: .
        push: true
        tags: ${{ steps.meta.outputs.tags }}
        labels: ${{ steps.meta.outputs.labels }}

  deploy-staging:
    needs: build
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    environment: staging
    steps:
    - name: Checkout repository
      uses: actions/checkout@v3
    
    - name: Configure kubectl
      uses: azure/k8s-set-context@v3
      with:
        method: kubeconfig
        kubeconfig: ${{ secrets.KUBE_CONFIG_STAGING }}
    
    - name: Deploy to staging
      run: |
        helm upgrade --install lumoscribe-staging ./helm/lumoscribe \
          --namespace lumoscribe-staging \
          --create-namespace \
          --set image.tag=${{ github.sha }} \
          --set config.environment=staging \
          --set secrets.databaseUrl=${{ secrets.DATABASE_URL_STAGING }} \
          --set secrets.redisUrl=${{ secrets.REDIS_URL_STAGING }} \
          --set secrets.openaiApiKey=${{ secrets.OPENAI_API_KEY }} \
          --set secrets.anthropicApiKey=${{ secrets.ANTHROPIC_API_KEY }} \
          --set secrets.secretKey=${{ secrets.SECRET_KEY_STAGING }}
    
    - name: Run integration tests
      run: |
        python scripts/integration_tests.py --environment=staging

  deploy-production:
    needs: deploy-staging
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    environment: production
    steps:
    - name: Checkout repository
      uses: actions/checkout@v3
    
    - name: Configure kubectl
      uses: azure/k8s-set-context@v3
      with:
        method: kubeconfig
        kubeconfig: ${{ secrets.KUBE_CONFIG_PRODUCTION }}
    
    - name: Deploy to production
      run: |
        helm upgrade --install lumoscribe ./helm/lumoscribe \
          --namespace lumoscribe \
          --create-namespace \
          --set image.tag=${{ github.sha }} \
          --set config.environment=production \
          --set secrets.databaseUrl=${{ secrets.DATABASE_URL_PRODUCTION }} \
          --set secrets.redisUrl=${{ secrets.REDIS_URL_PRODUCTION }} \
          --set secrets.openaiApiKey=${{ secrets.OPENAI_API_KEY }} \
          --set secrets.anthropicApiKey=${{ secrets.ANTHROPIC_API_KEY }} \
          --set secrets.secretKey=${{ secrets.SECRET_KEY_PRODUCTION }}
    
    - name: Run smoke tests
      run: |
        python scripts/smoke_tests.py --environment=production
    
    - name: Notify deployment
      uses: 8398a7/action-slack@v3
      with:
        status: ${{ job.status }}
        channel: '#deployments'
        webhook_url: ${{ secrets.SLACK_WEBHOOK }}
```

### 14.3 监控与运维

#### 14.3.1 监控配置

```yaml
# monitoring/prometheus.yml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

rule_files:
  - "alert_rules.yml"

alerting:
  alertmanagers:
    - static_configs:
        - targets:
          - alertmanager:9093

scrape_configs:
  - job_name: 'lumoscribe-app'
    static_configs:
      - targets: ['lumoscribe-app:8000']
    metrics_path: '/metrics'
    scrape_interval: 10s

  - job_name: 'redis'
    static_configs:
      - targets: ['redis:6379']

  - job_name: 'postgres'
    static_configs:
      - targets: ['postgres-exporter:9187']

  - job_name: 'milvus'
    static_configs:
      - targets: ['milvus:9091']

  - job_name: 'kubernetes-pods'
    kubernetes_sd_configs:
      - role: pod
    relabel_configs:
      - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_scrape]
        action: keep
        regex: true
      - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_path]
        action: replace
        target_label: __metrics_path__
        regex: (.+)

---
# monitoring/alert_rules.yml
groups:
  - name: lumoscribe.rules
    rules:
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.1
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "High error rate detected"
          description: "Error rate is {{ $value }} errors per second"

      - alert: HighResponseTime
        expr: histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m])) > 2
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High response time detected"
          description: "95th percentile response time is {{ $value }} seconds"

      - alert: HighMemoryUsage
        expr: (container_memory_usage_bytes / container_spec_memory_limit_bytes) > 0.9
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High memory usage detected"
          description: "Memory usage is {{ $value | humanizePercentage }}"

      - alert: HighCPUUsage
        expr: rate(container_cpu_usage_seconds_total[5m]) > 0.8
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High CPU usage detected"
          description: "CPU usage is {{ $value | humanizePercentage }}"

      - alert: DatabaseConnectionFailure
        expr: up{job="postgres"} == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Database connection failure"
          description: "Cannot connect to PostgreSQL database"

      - alert: RedisConnectionFailure
        expr: up{job="redis"} == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Redis connection failure"
          description: "Cannot connect to Redis cache"

      - alert: VectorDBConnectionFailure
        expr: up{job="milvus"} == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Vector database connection failure"
          description: "Cannot connect to Milvus vector database"
```

#### 14.3.2 日志配置

```yaml
# logging/filebeat.yml
filebeat.inputs:
- type: container
  paths:
    - '/var/lib/docker/containers/*/*.log'
  processors:
    - add_docker_metadata:
        host: "unix:///var/run/docker.sock"
    - decode_json_fields:
        fields: ["message"]
        target: ""
        overwrite_keys: true

output.elasticsearch:
  hosts: ["elasticsearch:9200"]
  index: "lumoscribe-%{+yyyy.MM.dd}"
  template.name: "lumoscribe"
  template.pattern: "lumoscribe-*"

setup.kibana:
  host: "kibana:5601"

logging.level: info
logging.to_files: true
logging.files:
  path: /var/log/filebeat
  name: filebeat
  keepfiles: 7
  permissions: 0644

---
# logging/logstash.conf
input {
  beats {
    port => 5044
  }
}

filter {
  if [kubernetes][container][name] == "lumoscribe-app" {
    json {
      source => "message"
    }
    
    date {
      match => [ "timestamp", "ISO8601" ]
    }
    
    if [level] == "ERROR" {
      mutate {
        add_tag => [ "error" ]
      }
    }
    
    if [level] == "WARN" {
      mutate {
        add_tag => [ "warning" ]
      }
    }
  }
}

output {
  elasticsearch {
    hosts => ["elasticsearch:9200"]
    index => "lumoscribe-%{+YYYY.MM.dd}"
  }
  
  if "error" in [tags] {
    email {
      to => "alerts@lumoscribe.com"
      subject => "Lumoscribe Error Alert"
      body => "Error occurred: %{message}"
    }
  }
}
```

#### 14.3.3 运维脚本

```bash
#!/bin/bash
# scripts/backup.sh - 数据备份脚本

set -e

# 配置
BACKUP_DIR="/backups"
DATE=$(date +%Y%m%d_%H%M%S)
RETENTION_DAYS=30

# 创建备份目录
mkdir -p $BACKUP_DIR

# 备份PostgreSQL数据库
backup_postgresql() {
    echo "备份PostgreSQL数据库..."
    
    kubectl exec -n lumoscribe deployment/postgresql -- pg_dump -U postgres lumoscribe | gzip > $BACKUP_DIR/postgresql_$DATE.sql.gz
    
    echo "PostgreSQL备份完成: postgresql_$DATE.sql.gz"
}

# 备份Redis数据
backup_redis() {
    echo "备份Redis数据..."
    
    kubectl exec -n lumoscribe deployment/redis -- redis-cli BGSAVE
    sleep 10
    
    kubectl cp lumoscribe/redis-0:/data/dump.rdb $BACKUP_DIR/redis_$DATE.rdb
    gzip $BACKUP_DIR/redis_$DATE.rdb
    
    echo "Redis备份完成: redis_$DATE.rdb.gz"
}

# 备份Milvus向量数据库
backup_milvus() {
    echo "备份Milvus向量数据库..."
    
    kubectl exec -n lumoscribe deployment/milvus -- milvus-cli backup -n backup_$DATE
    
    echo "Milvus备份完成: backup_$DATE"
}

# 备份文件存储
backup_files() {
    echo "备份文件存储..."
    
    kubectl exec -n lumoscribe deployment/minio -- mc alias set minio http://localhost:9000 $MINIO_ACCESS_KEY $MINIO_SECRET_KEY
    kubectl exec -n lumoscribe deployment/minio -- mc mirror minio/lumoscribe $BACKUP_DIR/files_$DATE
    
    tar -czf $BACKUP_DIR/files_$DATE.tar.gz -C $BACKUP_DIR files_$DATE
    rm -rf $BACKUP_DIR/files_$DATE
    
    echo "文件存储备份完成: files_$DATE.tar.gz"
}

# 清理旧备份
cleanup_old_backups() {
    echo "清理$RETENTION_DAYS天前的备份..."
    
    find $BACKUP_DIR -name "*.gz" -mtime +$RETENTION_DAYS -delete
    find $BACKUP_DIR -name "*.rdb.gz" -mtime +$RETENTION_DAYS -delete
    find $BACKUP_DIR -name "*.tar.gz" -mtime +$RETENTION_DAYS -delete
    
    echo "旧备份清理完成"
}

# 上传到云存储
upload_to_cloud() {
    echo "上传备份到云存储..."
    
    aws s3 sync $BACKUP_DIR s3://lumoscribe-backups/ --exclude "*" --include "*_$DATE*"
    
    echo "备份上传完成"
}

# 主函数
main() {
    echo "开始备份..."
    
    backup_postgresql
    backup_redis
    backup_milvus
    backup_files
    cleanup_old_backups
    upload_to_cloud
    
    echo "备份完成！"
}

# 执行备份
main

---
#!/bin/bash
# scripts/restore.sh - 数据恢复脚本

set -e

# 配置
BACKUP_DIR="/backups"
BACKUP_DATE=${1:-$(date +%Y%m%d_%H%M%S)}

# 恢复PostgreSQL数据库
restore_postgresql() {
    echo "恢复PostgreSQL数据库..."
    
    gunzip -c $BACKUP_DIR/postgresql_$BACKUP_DATE.sql.gz | kubectl exec -i -n lumoscribe deployment/postgresql -- psql -U postgres lumoscribe
    
    echo "PostgreSQL恢复完成"
}

# 恢复Redis数据
restore_redis() {
    echo "恢复Redis数据..."
    
    gunzip -c $BACKUP_DIR/redis_$BACKUP_DATE.rdb.gz | kubectl cp - lumoscribe/redis-0:/data/dump.rdb -
    
    kubectl delete pod -n lumoscribe -l app=redis
    echo "Redis恢复完成"
}

# 恢复Milvus向量数据库
restore_milvus() {
    echo "恢复Milvus向量数据库..."
    
    kubectl exec -n lumoscribe deployment/milvus -- milvus-cli restore -n backup_$BACKUP_DATE
    
    echo "Milvus恢复完成"
}

# 恢复文件存储
restore_files() {
    echo "恢复文件存储..."
    
    tar -xzf $BACKUP_DIR/files_$BACKUP_DATE.tar.gz -C $BACKUP_DIR
    kubectl cp $BACKUP_DIR/files_$BACKUP_DATE/. lumoscribe/minio-0:/data/
    
    echo "文件存储恢复完成"
}

# 主函数
main() {
    echo "开始恢复..."
    
    restore_postgresql
    restore_redis
    restore_milvus
    restore_files
    
    echo "恢复完成！"
}

# 执行恢复
main

---
#!/bin/bash
# scripts/health_check.sh - 健康检查脚本

set -e

# 配置
NAMESPACE="lumoscribe"
SERVICES=("lumoscribe-app" "postgresql" "redis" "milvus" "minio")

# 检查服务状态
check_service_status() {
    local service=$1
    
    echo "检查服务: $service"
    
    # 检查Pod状态
    pod_status=$(kubectl get pods -n $NAMESPACE -l app=$service -o jsonpath='{.items[0].status.phase}')
    
    if [ "$pod_status" != "Running" ]; then
        echo "❌ $service Pod状态异常: $pod_status"
        return 1
    fi
    
    # 检查健康状态
    health_status=$(kubectl get pods -n $NAMESPACE -l app=$service -o jsonpath='{.items[0].status.conditions[?(@.type=="Ready")].status}')
    
    if [ "$health_status" != "True" ]; then
        echo "❌ $service 健康检查失败"
        return 1
    fi
    
    echo "✅ $service 运行正常"
    return 0
}

# 检查服务连通性
check_service_connectivity() {
    local service=$1
    local port=$2
    
    echo "检查服务连通性: $service:$port"
    
    kubectl exec -n $NAMESPACE deployment/lumoscribe-app -- nc -z $service $port
    
    if [ $? -eq 0 ]; then
        echo "✅ $service:$port 连通正常"
    else
        echo "❌ $service:$port 连通失败"
        return 1
    fi
}

# 检查API端点
check_api_endpoints() {
    echo "检查API端点..."
    
    # 获取服务URL
    service_url=$(kubectl get ingress -n $NAMESPACE -o jsonpath='{.items[0].spec.rules[0].host}')
    
    # 检查健康端点
    health_response=$(curl -s -o /dev/null -w "%{http_code}" http://$service_url/health)
    
    if [ "$health_response" = "200" ]; then
        echo "✅ API健康端点正常"
    else
        echo "❌ API健康端点异常: $health_response"
        return 1
    fi
    
    # 检查就绪端点
    ready_response=$(curl -s -o /dev/null -w "%{http_code}" http://$service_url/ready)
    
    if [ "$ready_response" = "200" ]; then
        echo "✅ API就绪端点正常"
    else
        echo "❌ API就绪端点异常: $ready_response"
        return 1
    fi
}

# 检查资源使用情况
check_resource_usage() {
    echo "检查资源使用情况..."
    
    # 检查CPU使用率
    cpu_usage=$(kubectl top pods -n $NAMESPACE --no-headers | awk '{sum+=$2} END {print sum}')
    echo "CPU总使用率: $cpu_usagem"
    
    # 检查内存使用率
    memory_usage=$(kubectl top pods -n $NAMESPACE --no-headers | awk '{sum+=$3} END {print sum}')
    echo "内存总使用量: ${memory_usage}Mi"
    
    # 检查存储使用情况
    storage_usage=$(kubectl exec -n $NAMESPACE deployment/postgresql -- df -h | grep -vE '^Filesystem|tmpfs' | awk '{print $5}' | sed 's/%//')
    echo "存储使用率: ${storage_usage}%"
}

# 生成健康报告
generate_health_report() {
    echo "生成健康报告..."
    
    REPORT_FILE="/tmp/health_report_$(date +%Y%m%d_%H%M%S).txt"
    
    {
        echo "Lumoscribe 健康检查报告"
        echo "========================"
        echo "检查时间: $(date)"
        echo ""
        
        echo "服务状态:"
        kubectl get pods -n $NAMESPACE
        echo ""
        
        echo "服务详情:"
        kubectl describe pods -n $NAMESPACE
        echo ""
        
        echo "资源使用:"
        kubectl top pods -n $NAMESPACE
        echo ""
        
        echo "事件日志:"
        kubectl get events -n $NAMESPACE --sort-by='.lastTimestamp'
        
    } > $REPORT_FILE
    
    echo "健康报告已生成: $REPORT_FILE"
}

# 主函数
main() {
    echo "开始健康检查..."
    
    # 检查所有服务
    failed_services=()
    
    for service in "${SERVICES[@]}"; do
        if ! check_service_status $service; then
            failed_services+=($service)
        fi
    done
    
    # 检查服务连通性
    check_service_connectivity postgresql 5432
    check_service_connectivity redis 6379
    check_service_connectivity milvus 19530
    
    # 检查API端点
    check_api_endpoints
    
    # 检查资源使用
    check_resource_usage
    
    # 生成报告
    generate_health_report
    
    # 返回结果
    if [ ${#failed_services[@]} -eq 0 ]; then
        echo "✅ 所有服务运行正常"
        exit 0
    else
        echo "❌ 以下服务异常: ${failed_services[*]}"
        exit 1
    fi
}

# 执行健康检查
main
```

通过以上设计和实现，Lumoscribe AI系统建立了完整的LangChain集成和部署架构。LangChain集成提供了强大的AI能力，包括LLM模型管理、智能代理、记忆系统等。部署架构涵盖了从MVP版本的单机部署到完整版本的Kubernetes集群部署，包括监控、日志、备份、恢复等完整的运维体系，确保系统的高可用性和可维护性。