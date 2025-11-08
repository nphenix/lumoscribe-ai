"""
Unstructured文本清洗模块
提供全面的文本清洗和预处理功能
基于Unstructured 0.18版本的最新清洗功能
"""

import re
import logging
from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass

# Unstructured清洗功能导入
try:
    # 根据 context7 官方文档，正确的导入方式
    from unstructured.partition.auto import partition
    from unstructured.cleaners.core import (
        clean_bullets,
        clean_ordered_bullets,
        clean_ligatures,
        clean_non_ascii_chars,
        clean_extra_whitespace,
        group_broken_paragraphs
    )
    
    # 尝试导入更多清洗函数（如果可用）
    try:
        from unstructured.cleaners.core import (
            clean_prefix,
            clean_suffix,
            clean_postfix,
            clean_header_footer,
            clean_email,
            clean_phone_numbers,
            clean_urls,
            clean_currency_symbols,
            clean_punctuation,
            clean_quotes,
            clean_dashes,
            clean_unicode_quotes,
            clean_ascii_quotes,
            clean_extra_newlines,
            clean_trailing_whitespace,
            clean_leading_whitespace,
            clean_copyright_symbols,
            clean_trademark_symbols,
            clean_degree_symbols,
            clean_registered_symbols
        )
        UNSTRUCTURED_ADVANCED_CLEANERS_AVAILABLE = True
    except ImportError:
        UNSTRUCTURED_ADVANCED_CLEANERS_AVAILABLE = False
        logging.debug("部分高级Unstructured清洗功能不可用")
    
    # 尝试导入文本清洗函数
    try:
        from unstructured.cleaners.text import (
            normalize_whitespace,
            remove_empty_lines,
            fix_encoding_issues,
            standardize_quotes,
            normalize_hyphens,
            remove_control_characters,
            clean_text_blocks
        )
        UNSTRUCTURED_TEXT_CLEANERS_AVAILABLE = True
    except ImportError:
        UNSTRUCTURED_TEXT_CLEANERS_AVAILABLE = False
        logging.debug("Unstructured文本清洗功能不可用")
    
    UNSTRUCTURED_CLEANERS_AVAILABLE = True
    UNSTRUCTURED_PARTITION_AVAILABLE = True
    
except ImportError as e:
    UNSTRUCTURED_CLEANERS_AVAILABLE = False
    UNSTRUCTURED_PARTITION_AVAILABLE = False
    UNSTRUCTURED_ADVANCED_CLEANERS_AVAILABLE = False
    UNSTRUCTURED_TEXT_CLEANERS_AVAILABLE = False
    logging.warning(f"Unstructured清洗功能不可用，将使用基础清洗功能: {e}")

# 配置日志
logger = logging.getLogger(__name__)


@dataclass
class TextCleaningConfig:
    """文本清洗配置"""
    # 基础清洗选项
    remove_extra_whitespace: bool = True
    normalize_whitespace: bool = True
    remove_empty_lines: bool = True
    fix_encoding_issues: bool = True
    
    # 格式清洗选项
    clean_bullets: bool = True
    clean_ordered_bullets: bool = True
    clean_quotes: bool = True
    clean_dashes: bool = True
    clean_punctuation: bool = False  # 保守设置，默认不清理标点
    
    # 特殊字符清洗
    clean_ligatures: bool = True
    clean_non_ascii: bool = False  # 保守设置，保留非ASCII字符
    remove_control_characters: bool = True
    
    # 结构清洗选项
    group_broken_paragraphs: bool = True
    clean_prefix_suffix: bool = True
    clean_header_footer: bool = True
    
    # 特殊内容清洗
    clean_emails: bool = False  # 默认保留邮箱
    clean_phone_numbers: bool = False  # 默认保留电话
    clean_urls: bool = False  # 默认保留URL
    clean_currency: bool = False  # 默认保留货币符号
    clean_copyright_symbols: bool = False  # 默认保留版权符号
    clean_trademark_symbols: bool = False  # 默认保留商标符号
    
    # 高级选项
    preserve_line_breaks: bool = False
    preserve_paragraph_structure: bool = True
    language: str = "zh"  # 默认中文
    min_chunk_length: int = 10  # 最小文本块长度


class TextCleaner:
    """Unstructured文本清洗器"""
    
    def __init__(self, config: TextCleaningConfig = None):
        """初始化文本清洗器"""
        self.config = config or TextCleaningConfig()
        self.logger = logging.getLogger(__name__)
        
        # 检查Unstructured清洗功能可用性
        if not UNSTRUCTURED_CLEANERS_AVAILABLE:
            self.logger.warning("Unstructured清洗功能不可用，将使用基础清洗功能")
        
        # 编译正则表达式模式
        self._compile_patterns()
    
    def _compile_patterns(self):
        """编译常用的正则表达式模式"""
        # 中文标点符号模式
        self.chinese_punctuation_pattern = re.compile(r'[，。！？；：""''（）【】《》]')
        
        # 英文标点符号模式
        self.english_punctuation_pattern = re.compile(r'[.,!?;:"\'()\[\]{}]')
        
        # 多个空白字符模式
        self.multiple_whitespace_pattern = re.compile(r'\s+')
        
        # 行首行尾空白模式
        self.leading_trailing_whitespace_pattern = re.compile(r'^\s+|\s+$')
        
        # 多个换行符模式
        self.multiple_newlines_pattern = re.compile(r'\n\s*\n\s*\n+')
        
        # 破损段落模式（以小写字母开头的行）
        self.broken_paragraph_pattern = re.compile(r'(?<=[.!?。！？])\s*([a-z\u4e00-\u9fff])')
        
        # 数字和单位之间的空格模式
        self.number_unit_pattern = re.compile(r'(\d)([a-zA-Z\u4e00-\u9fff])')
        
        # 中英文混排空格模式
        self.mixed_language_pattern = re.compile(r'([a-zA-Z])([\u4e00-\u9fff])|([\u4e00-\u9fff])([a-zA-Z])')
    
    def clean_text(self, text: str, config: TextCleaningConfig = None) -> str:
        """清洗单个文本
        
        Args:
            text: 待清洗的文本
            config: 清洗配置，如果为None则使用默认配置
            
        Returns:
            str: 清洗后的文本
        """
        if not text or not isinstance(text, str):
            return ""
        
        # 使用提供的配置或默认配置
        config = config or self.config
        
        try:
            cleaned_text = text
            
            # 1. 基础清洗
            cleaned_text = self._basic_cleaning(cleaned_text, config)
            
            # 2. 格式清洗
            cleaned_text = self._format_cleaning(cleaned_text, config)
            
            # 3. 特殊字符清洗
            cleaned_text = self._character_cleaning(cleaned_text, config)
            
            # 4. 结构清洗
            cleaned_text = self._structure_cleaning(cleaned_text, config)
            
            # 5. 特殊内容清洗
            cleaned_text = self._content_cleaning(cleaned_text, config)
            
            # 6. 高级清洗
            cleaned_text = self._advanced_cleaning(cleaned_text, config)
            
            # 7. 后处理
            cleaned_text = self._post_processing(cleaned_text, config)
            
            return cleaned_text
            
        except Exception as e:
            self.logger.error(f"文本清洗失败: {e}")
            return text  # 返回原始文本
    
    def _basic_cleaning(self, text: str, config: TextCleaningConfig) -> str:
        """基础清洗"""
        if UNSTRUCTURED_CLEANERS_AVAILABLE:
            # 使用Unstructured的基础清洗功能
            if config.remove_extra_whitespace:
                text = clean_extra_whitespace(text)
            
            if config.normalize_whitespace and UNSTRUCTURED_TEXT_CLEANERS_AVAILABLE:
                text = normalize_whitespace(text)
            
            if config.remove_empty_lines and UNSTRUCTURED_TEXT_CLEANERS_AVAILABLE:
                text = remove_empty_lines(text)
            
            if config.fix_encoding_issues and UNSTRUCTURED_TEXT_CLEANERS_AVAILABLE:
                text = fix_encoding_issues(text)
        else:
            # 使用基础清洗功能
            if config.remove_extra_whitespace:
                text = self.multiple_whitespace_pattern.sub(' ', text)
            
            if config.remove_empty_lines:
                text = re.sub(r'\n\s*\n', '\n', text)
        
        return text
    
    def _format_cleaning(self, text: str, config: TextCleaningConfig) -> str:
        """格式清洗"""
        if UNSTRUCTURED_CLEANERS_AVAILABLE:
            if config.clean_bullets:
                text = clean_bullets(text)
            
            if config.clean_ordered_bullets:
                text = clean_ordered_bullets(text)
            
            if config.clean_quotes and UNSTRUCTURED_ADVANCED_CLEANERS_AVAILABLE:
                text = clean_quotes(text)
            
            if config.clean_dashes and UNSTRUCTURED_ADVANCED_CLEANERS_AVAILABLE:
                text = clean_dashes(text)
            
            if config.clean_punctuation and UNSTRUCTURED_ADVANCED_CLEANERS_AVAILABLE:
                text = clean_punctuation(text)
        else:
            # 使用基础格式清洗
            if config.clean_bullets:
                # 清理项目符号
                text = re.sub(r'^[•·▪▫◦‣⁃]\s*', '', text, flags=re.MULTILINE)
                text = re.sub(r'^\d+\.\s*', '', text, flags=re.MULTILINE)
            
            if config.clean_quotes:
                # 标准化引号
                text = text.replace('"', '"').replace('"', '"')
                text = text.replace(''', "'").replace(''', "'")
            
            if config.clean_dashes:
                # 标准化破折号
                text = text.replace('–', '-').replace('—', '--')
        
        return text
    
    def _character_cleaning(self, text: str, config: TextCleaningConfig) -> str:
        """特殊字符清洗"""
        if UNSTRUCTURED_CLEANERS_AVAILABLE:
            if config.clean_ligatures:
                text = clean_ligatures(text)
            
            if config.clean_non_ascii:
                text = clean_non_ascii_chars(text)
            
            if config.remove_control_characters and UNSTRUCTURED_TEXT_CLEANERS_AVAILABLE:
                text = remove_control_characters(text)
        else:
            # 使用基础字符清洗
            if config.clean_ligatures:
                # 修复常见连字
                ligatures = {
                    'ﬁ': 'fi',
                    'ﬂ': 'fl',
                    'ﬀ': 'ff',
                    'ﬃ': 'ffi',
                    'ﬄ': 'ffl',
                    'æ': 'ae',
                    'œ': 'oe'
                }
                for ligature, replacement in ligatures.items():
                    text = text.replace(ligature, replacement)
            
            if config.remove_control_characters:
                # 移除控制字符
                text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', text)
        
        return text
    
    def _structure_cleaning(self, text: str, config: TextCleaningConfig) -> str:
        """结构清洗"""
        if UNSTRUCTURED_CLEANERS_AVAILABLE:
            if config.group_broken_paragraphs:
                text = group_broken_paragraphs(text)
            
            if config.clean_prefix_suffix and UNSTRUCTURED_ADVANCED_CLEANERS_AVAILABLE:
                text = clean_prefix(text)
                text = clean_suffix(text)
                text = clean_postfix(text)
            
            if config.clean_header_footer and UNSTRUCTURED_ADVANCED_CLEANERS_AVAILABLE:
                text = clean_header_footer(text)
        else:
            # 使用基础结构清洗
            if config.group_broken_paragraphs:
                # 修复破损段落
                text = self.broken_paragraph_pattern.sub(r' \1', text)
            
            if config.clean_prefix_suffix:
                # 移除常见的前缀和后缀
                text = re.sub(r'^(第[一二三四五六七八九十\d]+[章节条款]|[一二三四五六七八九十\d]+[、])\s*', '', text, flags=re.MULTILINE)
                text = re.sub(r'\s*(第[一二三四五六七八九十\d]+[章节条款]|[一二三四五六七八九十\d]+[、])$', '', text, flags=re.MULTILINE)
        
        return text
    
    def _content_cleaning(self, text: str, config: TextCleaningConfig) -> str:
        """特殊内容清洗"""
        if UNSTRUCTURED_CLEANERS_AVAILABLE and UNSTRUCTURED_ADVANCED_CLEANERS_AVAILABLE:
            if config.clean_emails:
                text = clean_email(text)
            
            if config.clean_phone_numbers:
                text = clean_phone_numbers(text)
            
            if config.clean_urls:
                text = clean_urls(text)
            
            if config.clean_currency:
                text = clean_currency_symbols(text)
            
            if config.clean_copyright_symbols:
                text = clean_copyright_symbols(text)
            
            if config.clean_trademark_symbols:
                text = clean_trademark_symbols(text)
        else:
            # 使用基础内容清洗
            if config.clean_emails:
                # 移除邮箱地址
                text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '[EMAIL]', text)
            
            if config.clean_phone_numbers:
                # 移除电话号码
                text = re.sub(r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', '[PHONE]', text)
            
            if config.clean_urls:
                # 移除URL
                text = re.sub(r'https?://[^\s<>"{}|\\^`\[\]]+', '[URL]', text)
                text = re.sub(r'www\.[^\s<>"{}|\\^`\[\]]+', '[URL]', text)
        
        return text
    
    def _advanced_cleaning(self, text: str, config: TextCleaningConfig) -> str:
        """高级清洗"""
        if UNSTRUCTURED_CLEANERS_AVAILABLE:
            if config.language == "zh":
                # 中文特定清洗
                text = self._chinese_specific_cleaning(text)
            elif config.language == "en":
                # 英文特定清洗
                text = self._english_specific_cleaning(text)
        else:
            # 使用基础高级清洗
            if config.language == "zh":
                text = self._chinese_specific_cleaning(text)
            elif config.language == "en":
                text = self._english_specific_cleaning(text)
        
        return text
    
    def _chinese_specific_cleaning(self, text: str) -> str:
        """中文特定清洗"""
        # 1. 中英文混排空格处理
        def add_mixed_language_spaces(match):
            groups = match.groups()
            if groups[0]:  # 英文+中文
                return f"{groups[0]} {groups[1]}"
            else:  # 中文+英文
                return f"{groups[2]} {groups[3]}"
        
        text = self.mixed_language_pattern.sub(add_mixed_language_spaces, text)
        
        # 2. 数字和单位之间添加空格
        text = self.number_unit_pattern.sub(r'\1 \2', text)
        
        # 3. 清理中文标点符号周围的空格
        text = re.sub(r'\s+([，。！？；：])', r'\1', text)
        text = re.sub(r'([，。！？；：])\s+', r'\1', text)
        
        # 4. 清理重复的中文标点符号
        text = re.sub(r'([，。！？；：])\1+', r'\1', text)
        
        return text
    
    def _english_specific_cleaning(self, text: str) -> str:
        """英文特定清洗"""
        # 1. 清理重复的空格
        text = re.sub(r' +', ' ', text)
        
        # 2. 清理重复的标点符号
        text = re.sub(r'([.,!?;:])\1+', r'\1', text)
        
        # 3. 确保句子首字母大写
        sentences = re.split(r'([.!?]+)', text)
        for i in range(0, len(sentences), 2):
            if sentences[i].strip():
                sentences[i] = sentences[i][0].upper() + sentences[i][1:] if len(sentences[i]) > 1 else sentences[i].upper()
        
        text = ''.join(sentences)
        
        return text
    
    def _post_processing(self, text: str, config: TextCleaningConfig) -> str:
        """后处理"""
        # 1. 移除过短的行
        lines = text.split('\n')
        if config.min_chunk_length > 0:
            lines = [line for line in lines if len(line.strip()) >= config.min_chunk_length]
        
        # 2. 处理换行符
        if not config.preserve_line_breaks:
            text = ' '.join(lines)
        else:
            text = '\n'.join(lines)
        
        # 3. 最终清理
        text = text.strip()
        
        # 4. 确保文本不为空
        if not text:
            text = "[清洗后文本为空]"
        
        return text
    
    def clean_texts(self, texts: List[str], config: TextCleaningConfig = None) -> List[str]:
        """批量清洗文本
        
        Args:
            texts: 待清洗的文本列表
            config: 清洗配置
            
        Returns:
            List[str]: 清洗后的文本列表
        """
        if not texts:
            return []
        
        cleaned_texts = []
        for i, text in enumerate(texts):
            try:
                cleaned_text = self.clean_text(text, config)
                cleaned_texts.append(cleaned_text)
            except Exception as e:
                self.logger.error(f"清洗第{i}个文本失败: {e}")
                cleaned_texts.append(text)  # 保留原始文本
        
        return cleaned_texts
    
    def clean_document_elements(self, elements: List[Any], config: TextCleaningConfig = None) -> List[Any]:
        """清洗文档元素
        
        Args:
            elements: 文档元素列表
            config: 清洗配置
            
        Returns:
            List[Any]: 清洗后的文档元素列表
        """
        if not elements:
            return []
        
        cleaned_elements = []
        for i, element in enumerate(elements):
            try:
                # 获取元素文本
                if hasattr(element, 'text'):
                    original_text = element.text
                elif isinstance(element, dict):
                    original_text = element.get('text', '')
                else:
                    original_text = str(element)
                
                # 清洗文本
                cleaned_text = self.clean_text(original_text, config)
                
                # 更新元素
                if hasattr(element, 'text'):
                    element.text = cleaned_text
                elif isinstance(element, dict):
                    element['text'] = cleaned_text
                
                # 添加清洗标记
                if hasattr(element, 'metadata'):
                    metadata = element.metadata
                    # 检查metadata是否支持字典操作
                    try:
                        # 尝试字典操作
                        if hasattr(metadata, 'get'):
                            # 字典或类似字典的对象
                            if metadata.get('cleaning_info') is None:
                                metadata['cleaning_info'] = {}
                            metadata['cleaning_info'] = {
                                'cleaned': True,
                                'original_length': len(original_text),
                                'cleaned_length': len(cleaned_text)
                            }
                        elif hasattr(metadata, '__setitem__'):
                            # 支持字典式赋值
                            if 'cleaning_info' not in metadata:
                                metadata['cleaning_info'] = {}
                            metadata['cleaning_info'] = {
                                'cleaned': True,
                                'original_length': len(original_text),
                                'cleaned_length': len(cleaned_text)
                            }
                        else:
                            # 尝试属性操作
                            if not hasattr(metadata, 'cleaning_info'):
                                metadata.cleaning_info = {}
                            metadata.cleaning_info = {
                                'cleaned': True,
                                'original_length': len(original_text),
                                'cleaned_length': len(cleaned_text)
                            }
                    except (TypeError, AttributeError):
                        # 如果都不支持，创建一个新的字典
                        new_metadata = {}
                        new_metadata['cleaning_info'] = {
                            'cleaned': True,
                            'original_length': len(original_text),
                            'cleaned_length': len(cleaned_text)
                        }
                        # 尝试替换整个metadata
                        try:
                            element.metadata = new_metadata
                        except (TypeError, AttributeError):
                            # 如果无法设置metadata，跳过
                            pass
                elif isinstance(element, dict):
                    if 'metadata' not in element:
                        element['metadata'] = {}
                    element['metadata']['cleaning_info'] = {
                        'cleaned': True,
                        'original_length': len(original_text),
                        'cleaned_length': len(cleaned_text)
                    }
                
                cleaned_elements.append(element)
                
            except Exception as e:
                self.logger.error(f"清洗第{i}个元素失败: {e}")
                cleaned_elements.append(element)  # 保留原始元素
        
        return cleaned_elements
    
    def get_cleaning_statistics(self, original_texts: List[str], cleaned_texts: List[str]) -> Dict[str, Any]:
        """获取清洗统计信息
        
        Args:
            original_texts: 原始文本列表
            cleaned_texts: 清洗后文本列表
            
        Returns:
            Dict[str, Any]: 清洗统计信息
        """
        if len(original_texts) != len(cleaned_texts):
            raise ValueError("原始文本和清洗后文本数量不匹配")
        
        stats = {
            'total_texts': len(original_texts),
            'total_original_length': sum(len(text) for text in original_texts),
            'total_cleaned_length': sum(len(text) for text in cleaned_texts),
            'average_reduction': 0,
            'texts_with_changes': 0,
            'texts_unchanged': 0,
            'empty_texts': 0
        }
        
        length_changes = []
        for original, cleaned in zip(original_texts, cleaned_texts):
            original_length = len(original)
            cleaned_length = len(cleaned)
            
            if original_length != cleaned_length:
                stats['texts_with_changes'] += 1
                length_changes.append(original_length - cleaned_length)
            else:
                stats['texts_unchanged'] += 1
            
            if not cleaned.strip():
                stats['empty_texts'] += 1
        
        if length_changes:
            stats['average_reduction'] = sum(length_changes) / len(length_changes)
        
        stats['reduction_percentage'] = (
            (stats['total_original_length'] - stats['total_cleaned_length']) / 
            stats['total_original_length'] * 100 if stats['total_original_length'] > 0 else 0
        )
        
        return stats


# 预定义的清洗配置
class TextCleaningPresets:
    """文本清洗预设配置"""
    
    @staticmethod
    def get_aggressive_config() -> TextCleaningConfig:
        """获取激进清洗配置"""
        return TextCleaningConfig(
            remove_extra_whitespace=True,
            normalize_whitespace=True,
            remove_empty_lines=True,
            fix_encoding_issues=True,
            clean_bullets=True,
            clean_ordered_bullets=True,
            clean_quotes=True,
            clean_dashes=True,
            clean_punctuation=True,
            clean_ligatures=True,
            clean_non_ascii=True,
            remove_control_characters=True,
            group_broken_paragraphs=True,
            clean_prefix_suffix=True,
            clean_header_footer=True,
            clean_emails=True,
            clean_phone_numbers=True,
            clean_urls=True,
            clean_currency=True,
            clean_copyright_symbols=True,
            clean_trademark_symbols=True,
            preserve_line_breaks=False,
            preserve_paragraph_structure=True,
            language="zh"
        )
    
    @staticmethod
    def get_conservative_config() -> TextCleaningConfig:
        """获取保守清洗配置"""
        return TextCleaningConfig(
            remove_extra_whitespace=True,
            normalize_whitespace=True,
            remove_empty_lines=True,
            fix_encoding_issues=True,
            clean_bullets=False,
            clean_ordered_bullets=False,
            clean_quotes=False,
            clean_dashes=False,
            clean_punctuation=False,
            clean_ligatures=True,
            clean_non_ascii=False,
            remove_control_characters=True,
            group_broken_paragraphs=True,
            clean_prefix_suffix=False,
            clean_header_footer=False,
            clean_emails=False,
            clean_phone_numbers=False,
            clean_urls=False,
            clean_currency=False,
            clean_copyright_symbols=False,
            clean_trademark_symbols=False,
            preserve_line_breaks=True,
            preserve_paragraph_structure=True,
            language="zh"
        )
    
    @staticmethod
    def get_chinese_config() -> TextCleaningConfig:
        """获取中文专用清洗配置"""
        return TextCleaningConfig(
            remove_extra_whitespace=True,
            normalize_whitespace=True,
            remove_empty_lines=True,
            fix_encoding_issues=True,
            clean_bullets=True,
            clean_ordered_bullets=True,
            clean_quotes=True,
            clean_dashes=True,
            clean_punctuation=False,
            clean_ligatures=True,
            clean_non_ascii=False,
            remove_control_characters=True,
            group_broken_paragraphs=True,
            clean_prefix_suffix=True,
            clean_header_footer=True,
            clean_emails=False,
            clean_phone_numbers=False,
            clean_urls=False,
            clean_currency=False,
            clean_copyright_symbols=False,
            clean_trademark_symbols=False,
            preserve_line_breaks=False,
            preserve_paragraph_structure=True,
            language="zh"
        )
    
    @staticmethod
    def get_english_config() -> TextCleaningConfig:
        """获取英文专用清洗配置"""
        return TextCleaningConfig(
            remove_extra_whitespace=True,
            normalize_whitespace=True,
            remove_empty_lines=True,
            fix_encoding_issues=True,
            clean_bullets=True,
            clean_ordered_bullets=True,
            clean_quotes=True,
            clean_dashes=True,
            clean_punctuation=False,
            clean_ligatures=True,
            clean_non_ascii=True,
            remove_control_characters=True,
            group_broken_paragraphs=True,
            clean_prefix_suffix=True,
            clean_header_footer=True,
            clean_emails=False,
            clean_phone_numbers=False,
            clean_urls=False,
            clean_currency=False,
            clean_copyright_symbols=False,
            clean_trademark_symbols=False,
            preserve_line_breaks=False,
            preserve_paragraph_structure=True,
            language="en"
        )


# 使用示例
if __name__ == "__main__":
    # 创建文本清洗器
    cleaner = TextCleaner()
    
    # 测试文本
    test_text = """
    这是一个测试文档。
    
    • 第一个项目
    • 第二个项目
    • 第三个项目
    
    1.1 这是一个有序列表项
    1.2 这是另一个有序列表项
    
    这里有一些多余的   空格和特殊字符：ﬁﬂﬀ
    
    联系方式：email@example.com 或 +86-138-0013-8000
    
    网址：https://www.example.com
    
    版权所有 © 2023 商标®
    """
    
    print("原始文本:")
    print(test_text)
    print("\n" + "="*50 + "\n")
    
    # 使用不同配置清洗
    configs = [
        ("保守配置", TextCleaningPresets.get_conservative_config()),
        ("中文配置", TextCleaningPresets.get_chinese_config()),
        ("激进配置", TextCleaningPresets.get_aggressive_config())
    ]
    
    for name, config in configs:
        print(f"{name}清洗结果:")
        cleaned_text = cleaner.clean_text(test_text, config)
        print(cleaned_text)
        print("\n" + "-"*50 + "\n")
    
    # 获取清洗统计
    original_texts = [test_text]
    cleaned_texts = [cleaner.clean_text(test_text)]
    stats = cleaner.get_cleaning_statistics(original_texts, cleaned_texts)
    
    print("清洗统计:")
    for key, value in stats.items():
        print(f"  {key}: {value}")