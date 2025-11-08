#!/usr/bin/env python3
"""
Lumoscribe AI - 文本处理工具
基于Phase 1架构设计的文本处理函数
"""

import re
import logging
from typing import List, Dict, Optional
import jieba  # 中文分词
import jieba.analyse  # 中文关键词提取

logger = logging.getLogger(__name__)


class TextUtils:
    """文本处理工具类"""
    
    @staticmethod
    def clean_text(text: str, remove_html: bool = True, remove_special_chars: bool = True) -> str:
        """清理文本"""
        try:
            if not isinstance(text, str):
                return ""
            
            cleaned_text = text
            
            # 移除HTML标签
            if remove_html:
                cleaned_text = re.sub(r'<[^>]+>', '', cleaned_text)
            
            # 移除特殊字符
            if remove_special_chars:
                cleaned_text = re.sub(r'[^\w\s\u4e00-\u9fff]', '', cleaned_text)
            
            # 移除多余的空白字符
            cleaned_text = re.sub(r'\s+', ' ', cleaned_text).strip()
            
            return cleaned_text
        except Exception as e:
            logger.error(f"文本清理失败: {e}")
            return text
    
    @staticmethod
    def extract_keywords(text: str, top_k: int = 10, language: str = "auto") -> List[str]:
        """提取关键词"""
        try:
            if not isinstance(text, str) or not text.strip():
                return []
            
            keywords = []
            
            if language == "chinese" or (language == "auto" and TextUtils._is_chinese_text(text)):
                # 使用jieba进行中文关键词提取
                keywords = jieba.analyse.extract_tags(text, topK=top_k)
            else:
                # 使用简单的英文关键词提取
                words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
                word_freq = {}
                for word in words:
                    if len(word) > 2:  # 过滤短词
                        word_freq[word] = word_freq.get(word, 0) + 1
                
                # 按频率排序
                sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
                keywords = [word for word, freq in sorted_words[:top_k]]
            
            return keywords
        except Exception as e:
            logger.error(f"关键词提取失败: {e}")
            return []
    
    @staticmethod
    def _is_chinese_text(text: str, threshold: float = 0.3) -> bool:
        """判断是否为中文文本"""
        try:
            chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
            total_chars = len(text)
            
            if total_chars == 0:
                return False
            
            return chinese_chars / total_chars > threshold
        except Exception as e:
            logger.error(f"判断中文文本失败: {e}")
            return False
    
    @staticmethod
    def format_text(text: str, format_type: str = "normal") -> str:
        """格式化文本"""
        try:
            if not isinstance(text, str):
                return ""
            
            if format_type == "title":
                return text.title()
            elif format_type == "upper":
                return text.upper()
            elif format_type == "lower":
                return text.lower()
            elif format_type == "capitalize":
                return text.capitalize()
            else:
                return text.strip()
        except Exception as e:
            logger.error(f"文本格式化失败: {e}")
            return text
    
    @staticmethod
    def split_text_by_length(text: str, max_length: int = 1000, overlap: int = 0) -> List[str]:
        """按长度分割文本"""
        try:
            if not isinstance(text, str) or not text.strip():
                return []
            
            segments = []
            start = 0
            
            while start < len(text):
                end = start + max_length
                
                # 确保不在单词中间分割（英文）
                if end < len(text):
                    while end > start and text[end-1].isalnum() and text[end].isalnum():
                        end -= 1
                
                segment = text[start:end]
                segments.append(segment)
                
                # 计算下一个起始位置，考虑重叠
                start = end - overlap if overlap > 0 and end < len(text) else end
            
            return segments
        except Exception as e:
            logger.error(f"文本分割失败: {e}")
            return [text]
    
    @staticmethod
    def count_words(text: str, language: str = "auto") -> Dict[str, int]:
        """统计词频"""
        try:
            if not isinstance(text, str) or not text.strip():
                return {"total": 0, "unique": 0}
            
            words = []
            
            if language == "chinese" or (language == "auto" and TextUtils._is_chinese_text(text)):
                # 中文分词
                words = list(jieba.cut(text))
            else:
                # 英文分词
                words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
            
            word_count = len(words)
            unique_words = len(set(words))
            
            return {
                "total": word_count,
                "unique": unique_words,
                "words": words[:10] if words else []  # 返回前10个词作为示例
            }
        except Exception as e:
            logger.error(f"词频统计失败: {e}")
            return {"total": 0, "unique": 0}
    
    @staticmethod
    def detect_language(text: str) -> str:
        """检测文本语言"""
        try:
            if not isinstance(text, str) or not text.strip():
                return "unknown"
            
            # 简单的语言检测
            chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
            english_chars = len(re.findall(r'[a-zA-Z]', text))
            digits = len(re.findall(r'\d', text))
            
            total_chars = chinese_chars + english_chars + digits
            
            if total_chars == 0:
                return "unknown"
            
            chinese_ratio = chinese_chars / total_chars
            english_ratio = english_chars / total_chars
            
            if chinese_ratio > 0.5:
                return "chinese"
            elif english_ratio > 0.5:
                return "english"
            else:
                return "mixed"
        except Exception as e:
            logger.error(f"语言检测失败: {e}")
            return "unknown"
    
    @staticmethod
    def remove_stopwords(text: str, language: str = "auto") -> str:
        """移除停用词"""
        try:
            if not isinstance(text, str):
                return ""
            
            if language == "chinese" or (language == "auto" and TextUtils._is_chinese_text(text)):
                # 中文停用词
                stopwords = {
                    '的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个',
                    '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己',
                    '这', '那', '它', '他', '她', '们', '个', '为', '之', '以', '于', '而', '等'
                }
                words = list(jieba.cut(text))
                filtered_words = [word for word in words if word not in stopwords]
                return ''.join(filtered_words)
            else:
                # 英文停用词
                stopwords = {
                    'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of',
                    'with', 'by', 'is', 'was', 'were', 'be', 'been', 'being', 'have', 'has',
                    'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should'
                }
                words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
                filtered_words = [word for word in words if word not in stopwords]
                return ' '.join(filtered_words)
        except Exception as e:
            logger.error(f"移除停用词失败: {e}")
            return text
    
    @staticmethod
    def generate_summary(text: str, max_length: int = 100) -> str:
        """生成文本摘要"""
        try:
            if not isinstance(text, str) or not text.strip():
                return ""
            
            # 简单的摘要生成：取前几句
            sentences = re.split(r'[。！？.!?]', text)
            summary = ""
            
            for sentence in sentences:
                if len(summary) + len(sentence) <= max_length:
                    summary += sentence + "。"
                else:
                    break
            
            return summary.strip()
        except Exception as e:
            logger.error(f"生成摘要失败: {e}")
            return text[:max_length] + "..." if len(text) > max_length else text
    
    @staticmethod
    def find_similar_texts(text: str, text_list: List[str], threshold: float = 0.8) -> List[dict]:
        """查找相似文本"""
        try:
            if not isinstance(text, str) or not text_list:
                return []
            
            similar_texts = []
            
            for i, candidate in enumerate(text_list):
                if not isinstance(candidate, str):
                    continue
                
                similarity = TextUtils._calculate_similarity(text, candidate)
                
                if similarity >= threshold:
                    similar_texts.append({
                        "index": i,
                        "text": candidate,
                        "similarity": similarity
                    })
            
            # 按相似度排序
            similar_texts.sort(key=lambda x: x["similarity"], reverse=True)
            
            return similar_texts
        except Exception as e:
            logger.error(f"查找相似文本失败: {e}")
            return []
    
    @staticmethod
    def _calculate_similarity(text1: str, text2: str) -> float:
        """计算文本相似度"""
        try:
            # 简单的字符级相似度计算
            set1 = set(text1)
            set2 = set(text2)
            
            intersection = set1.intersection(set2)
            union = set1.union(set2)
            
            if len(union) == 0:
                return 0.0
            
            return len(intersection) / len(union)
        except Exception as e:
            logger.error(f"计算相似度失败: {e}")
            return 0.0