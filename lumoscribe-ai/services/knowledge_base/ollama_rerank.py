"""
Ollama Rerank模型实现
基于LlamaIndex的rerank接口，支持本地部署的BGE rerank模型
"""

import logging
import json
import requests
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class OllamaRerankConfig:
    """Ollama Rerank配置"""
    model_name: str = "bge-reranker-large:latest"  # 修正模型名称
    base_url: str = "http://localhost:11434"
    top_k: int = 5
    timeout: int = 30  # 减少超时时间
    request_timeout: float = 30.0  # 减少请求超时


class OllamaRerank:
    """
    Ollama Rerank实现
    支持本地部署的BGE rerank模型
    """
    
    def __init__(self, config: OllamaRerankConfig = None):
        """初始化Ollama Rerank"""
        self.config = config or OllamaRerankConfig()
        self.logger = logging.getLogger(__name__)
        
        self.logger.info(f"初始化Ollama Rerank，模型: {self.config.model_name}")
        self.logger.info(f"API地址: {self.config.base_url}")
    
    def _check_model_available(self) -> bool:
        """检查rerank模型是否可用"""
        try:
            url = f"{self.config.base_url}/api/tags"
            response = requests.get(url, timeout=5.0)
            if response.status_code == 200:
                models = response.json().get("models", [])
                model_names = [model.get("name", "") for model in models]
                return any(self.config.model_name in name for name in model_names)
            return False
        except Exception as e:
            self.logger.warning(f"检查模型可用性失败: {e}")
            return False
    
    def _make_request(self, query: str, documents: List[str]) -> Dict[str, Any]:
        """发送rerank请求到Ollama"""
        try:
            # 首先检查模型是否可用
            if not self._check_model_available():
                self.logger.warning(f"Rerank模型 {self.config.model_name} 不可用，跳过rerank")
                return {"results": []}
            
            # 使用正确的API端点
            url = f"{self.config.base_url}/api/generate"
            
            # 构建更简单的rerank提示词
            rerank_prompt = f"""根据查询对文档重新排序，只返回JSON格式的结果。

查询: {query}

文档:
{chr(10).join([f"[{i}] {doc[:100]}..." for i, doc in enumerate(documents)])}

返回格式:
[{{"index": 0, "score": 0.9}}, {{"index": 1, "score": 0.8}}]
"""
            
            payload = {
                "model": self.config.model_name,
                "prompt": rerank_prompt,
                "stream": False,
                "options": {
                    "temperature": 0.0,  # 最低温度确保一致性
                    "top_p": 1.0,      # 确定性输出
                    "max_tokens": 50     # 限制输出长度
                }
            }
            
            headers = {
                "Content-Type": "application/json"
            }
            
            response = requests.post(
                url,
                json=payload,
                headers=headers,
                timeout=self.config.request_timeout
            )
            
            if response.status_code == 200:
                # 解析响应
                response_text = response.text.strip()
                
                # 尝试解析JSON格式的响应
                try:
                    # 查找JSON数组格式
                    if response_text.startswith('[') and response_text.endswith(']'):
                        result_data = json.loads(response_text)
                        return {"results": result_data}
                    
                    # 查找JSON对象格式
                    elif response_text.startswith('{') and response_text.endswith('}'):
                        result_data = json.loads(response_text)
                        if "results" in result_data:
                            return result_data
                        else:
                            # 如果是单个结果，包装成结果格式
                            return {"results": [result_data]}
                    
                except json.JSONDecodeError:
                    # 如果不是JSON，尝试解析文本
                    results = []
                    lines = response_text.strip().split('\n')
                    
                    for line in lines:
                        line = line.strip()
                        if line.startswith('{"index":') and '"score":' in line:
                            try:
                                result = json.loads(line)
                                results.append(result)
                            except:
                                continue
                    
                    return {"results": results}
                    
            else:
                self.logger.error(f"Rerank请求失败: {response.status_code}, {response.text}")
                return {"results": []}
                
        except requests.exceptions.Timeout:
            self.logger.warning(f"Rerank请求超时 ({self.config.request_timeout}s)")
            return {"results": []}
        except Exception as e:
            self.logger.error(f"Rerank请求异常: {e}")
            return {"results": []}
    
    def rerank(self, query: str, documents: List[str], top_k: int = None) -> List[Dict[str, Any]]:
        """
        对文档进行重排序
        
        Args:
            query: 查询文本
            documents: 文档列表
            top_k: 返回的top结果数量
            
        Returns:
            重排序后的结果列表，包含index和score
        """
        if not query or not documents:
            return []
        
        # 使用配置的top_k或传入的top_k
        actual_top_k = top_k or self.config.top_k
        
        # 发送rerank请求
        response = self._make_request(query, documents)
        
        if not response or "results" not in response:
            self.logger.warning("Rerank响应为空，返回原始顺序")
            # 返回原始顺序
            return [{"index": i, "score": 1.0} for i in range(len(documents))]
        
        results = response["results"]
        
        # 限制返回数量
        if len(results) > actual_top_k:
            results = results[:actual_top_k]
        
        self.logger.info(f"Rerank完成，处理了{len(documents)}个文档，返回{len(results)}个结果")
        
        return results
    
    def postprocess_nodes(self, nodes, query_bundle):
        """
        LlamaIndex兼容的节点后处理方法
        
        Args:
            nodes: 检索到的节点列表
            query_bundle: 查询包
            
        Returns:
            重排序后的节点列表
        """
        if not nodes:
            return nodes
        
        query = query_bundle.query_str
        documents = [node.node.get_text() for node in nodes]
        
        # 执行rerank
        rerank_results = self.rerank(query, documents)
        
        if not rerank_results:
            return nodes
        
        # 根据rerank结果重新排序节点
        reranked_nodes = []
        used_indices = set()
        
        for result in rerank_results:
            index = result["index"]
            if 0 <= index < len(nodes) and index not in used_indices:
                # 更新节点的分数
                nodes[index].score = result.get("score", nodes[index].score)
                reranked_nodes.append(nodes[index])
                used_indices.add(index)
        
        # 添加未被rerank的节点（保持原始顺序）
        for i, node in enumerate(nodes):
            if i not in used_indices:
                reranked_nodes.append(node)
        
        return reranked_nodes


# 使用示例
if __name__ == "__main__":
    import logging
    
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建配置
    config = OllamaRerankConfig(
        model_name="qllama/bge-reranker-large:latest",
        base_url="http://localhost:11434",
        top_k=5
    )
    
    # 创建rerank实例
    rerank = OllamaRerank(config)
    
    # 测试文档
    documents = [
        "LlamaIndex是一个用于构建上下文增强LLM应用程序的数据框架。",
        "Chroma是一个开源的向量数据库，专为LLM应用设计。",
        "Ollama是一个用于本地运行大语言模型的工具。",
        "BGE是一个高效的嵌入模型系列。",
        "Rerank模型用于重新排序检索结果以提高相关性。"
    ]
    
    query = "什么是LlamaIndex"
    
    # 执行rerank
    results = rerank.rerank(query, documents)
    
    print("Rerank结果:")
    for result in results:
        idx = result["index"]
        score = result["score"]
        print(f"  {idx}: {score:.4f} - {documents[idx][:50]}...")