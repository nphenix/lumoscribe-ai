"""
Unstructured库兼容性处理模块
统一管理不同版本的unstructured库兼容性问题
"""

import logging
from typing import Any, Optional, Dict, List
import sys

# 简化日志记录，避免测试卡死
logger = logging.getLogger(__name__)
logger.setLevel(logging.WARNING)  # 只记录警告和错误，减少日志输出


class UnstructuredCompatibilityError(Exception):
    """Unstructured库兼容性错误"""
    
    def __init__(self, message: str, original_error: Exception = None):
        super().__init__(message)
        self.original_error = original_error


class UnstructuredCompatibility:
    """Unstructured库版本兼容性管理器"""
    
    def __init__(self):
        self._version = None
        self._initialized = False
        self._cache = {}
    
    def _get_version(self) -> str:
        """获取unstructured版本"""
        if self._version is None:
            try:
                import unstructured
                self._version = getattr(unstructured, '__version__', 'unknown')
            except ImportError:
                self._version = 'not_installed'
        return self._version
    
    def _safe_import(self, module_path: str, fallback_path: str = None) -> Any:
        """安全导入模块，支持fallback"""
        cache_key = f"{module_path}:{fallback_path}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        try:
            import importlib
            module = importlib.import_module(module_path)
            self._cache[cache_key] = module
            return module
        except ImportError as e:
            if fallback_path:
                try:
                    import importlib
                    module = importlib.import_module(fallback_path)
                    self._cache[cache_key] = module
                    return module
                except ImportError:
                    logger.debug(f"无法导入 {module_path} 或 {fallback_path}: {e}")
            else:
                logger.debug(f"无法导入 {module_path}: {e}")
            raise
    
    def get_partition_auto(self):
        """获取partition.auto模块"""
        return self._safe_import('unstructured.partition.auto')
    
    def get_chunking_basic(self):
        """获取chunking.basic模块"""
        # 正确路径优先
        return self._safe_import('unstructured.chunking.basic')
    
    def get_chunking_title(self):
        """获取chunking.title模块"""
        # 正确路径优先
        return self._safe_import('unstructured.chunking.title')
    
    def get_partition_pdf(self):
        """获取partition.pdf模块"""
        return self._safe_import('unstructured.partition.pdf')
    
    def get_partition_docx(self):
        """获取partition.docx模块"""
        return self._safe_import('unstructured.partition.docx')
    
    def get_partition_pptx(self):
        """获取partition.pptx模块"""
        return self._safe_import('unstructured.partition.pptx')
    
    def get_partition_xlsx(self):
        """获取partition.xlsx模块"""
        return self._safe_import('unstructured.partition.xlsx')
    
    def get_partition_csv(self):
        """获取partition.csv模块"""
        return self._safe_import('unstructured.partition.csv')
    
    def get_partition_image(self):
        """获取partition.image模块"""
        return self._safe_import('unstructured.partition.image')
    
    def is_available(self) -> bool:
        """检查unstructured是否可用"""
        try:
            self.get_partition_auto()
            return True
        except ImportError:
            return False
    
    def get_version_info(self) -> Dict[str, Any]:
        """获取版本信息"""
        version = self._get_version()
        return {
            'version': version,
            'is_available': self.is_available(),
            'python_version': sys.version_info
        }


# 全局兼容性实例
compat = UnstructuredCompatibility()


def safe_partition(filename: str = None, file=None, metadata_filename: str = None, **kwargs):
    """安全的自动分区函数"""
    try:
        partition_auto = compat.get_partition_auto()
        return partition_auto.partition(filename=filename, file=file, metadata_filename=metadata_filename, **kwargs)
    except ImportError as e:
        error_msg = "未安装unstructured或相关依赖"
        logger.error(f"{error_msg}: {e}")
        raise UnstructuredCompatibilityError(error_msg, original_error=e)
    except Exception as e:
        error_msg = f"自动分区文档时发生错误: {str(e)}"
        logger.error(error_msg)
        raise UnstructuredCompatibilityError(error_msg, original_error=e)


def check_unstructured_version():
    """检查unstructured版本并发出警告"""
    try:
        import unstructured
        version = unstructured.__version__
        
        # 检查是否为已知有问题的版本
        if version < "0.14.0":
            logger.warning(f"检测到unstructured版本 {version}，建议升级到0.14.0以上版本")
        elif version < "0.18.0":
            logger.info(f"当前unstructured版本 {version}，建议考虑升级到最新版本")
        
        return version
        
    except ImportError:
        logger.error("unstructured库未安装")
        return None
    except Exception as e:
        logger.error(f"检查unstructured版本时出错: {e}")
        return None


def _ensure_element_has_known_fields(element):
    """确保元素有known_fields属性"""
    # 定义一个轻量的元数据包装器：同时满足对象访问和字典接口
    class MetadataWrapper:
        known_fields = ['text', 'category', 'metadata']
        
        def __init__(self, source=None):
            if isinstance(source, dict):
                data = dict(source)
            elif source is None:
                data = {}
            else:
                # 尝试从对象中提取属性
                data = {}
                # 尝试获取常见的属性
                for attr in ['page_number', 'filename', 'element_id', 'coordinates', 'category', 'text']:
                    if hasattr(source, attr):
                        value = getattr(source, attr)
                        data[attr] = value
                
                # 如果没有提取到任何属性，将整个对象存储为raw
                if not data:
                    data = {'raw': source}
            
            # 补齐基础字段
            if 'page_number' not in data:
                data['page_number'] = 1
            if 'filename' not in data:
                data['filename'] = ''
            self._data = data
        
        # 字典接口
        def items(self):
            return self._data.items()
        def keys(self):
            return self._data.keys()
        def values(self):
            return self._data.values()
        def get(self, key, default=None):
            return self._data.get(key, default)
        def to_dict(self):
            return dict(self._data)
        def __contains__(self, key):
            return key in self._data
        def __iter__(self):
            return iter(self._data)
        # 属性访问回退到字典
        def __getattr__(self, name):
            try:
                return self._data[name]
            except KeyError:
                raise AttributeError(name)

    if isinstance(element, dict):
        # 如果是字典，转换为兼容对象
        class CompatibleElement:
            # 添加known_fields类属性以兼容新版本unstructured
            known_fields = ['text', 'category', 'metadata']
            
            def __init__(self, data):
                self.text = data.get('text', '')
                self.category = data.get('category', 'Uncategorized')
                # 创建metadata包装器
                self.metadata = MetadataWrapper(data.get('metadata', {}))
        
        return CompatibleElement(element)
    else:
        # 对于非字典元素，确保有known_fields属性
        if not hasattr(element, 'known_fields'):
            # 动态添加known_fields属性
            element.known_fields = ['text', 'category', 'metadata']
        # 保障必要字段存在
        if not hasattr(element, 'text'):
            setattr(element, 'text', '')
        if not hasattr(element, 'category'):
            setattr(element, 'category', 'Uncategorized')
        # 统一包装metadata
        current_metadata = getattr(element, 'metadata', None)
        setattr(element, 'metadata', MetadataWrapper(current_metadata))
        return element


def safe_chunk_elements(elements, **kwargs):
    """安全的chunk_elements函数"""
    try:
        if not elements:
            return elements

        # 先构造兼容元素
        compatible_elements = []
        for element in elements:
            compatible_elements.append(_ensure_element_has_known_fields(element))

        # 为提高稳健性，统一走本地基础分块回退逻辑

        # 本地基础分块（长度驱动）
        max_characters = int(kwargs.get('max_characters', 1000))
        new_after_n_chars = int(kwargs.get('new_after_n_chars', 800))
        overlap = int(kwargs.get('overlap', 50))

        class SimpleChunk:
            known_fields = ['text', 'category', 'metadata']
            def __init__(self, text, metadata=None):
                self.text = text
                self.metadata = metadata or {}
            
            def __str__(self):
                """确保SimpleChunk可以正确转换为字符串"""
                return self.text if self.text else ""

        # 提取文本与元数据
        texts = []
        metas = []
        for e in compatible_elements:
            if hasattr(e, 'text'):
                text = e.text or ''
            elif isinstance(e, str):
                text = e
            else:
                text = str(e)
            metadata = getattr(e, 'metadata', {})
            if hasattr(metadata, 'to_dict'):
                metadata = metadata.to_dict()
            elif not isinstance(metadata, dict):
                metadata = {'raw': metadata}
            texts.append(text)
            metas.append(metadata)

        chunks = []
        buffer = ''
        buffer_meta = {}
        for text, meta in zip(texts, metas):
            if not buffer:
                buffer_meta = meta
            buffer += text
            while buffer and (len(buffer) >= new_after_n_chars or len(buffer) > max_characters):
                emit_len = min(max_characters, max(new_after_n_chars, 1))
                emit = buffer[:emit_len]
                chunks.append(SimpleChunk(emit, buffer_meta))
                if overlap > 0 and len(buffer) > overlap:
                    buffer = buffer[emit_len - overlap:]
                else:
                    buffer = buffer[emit_len:]
        if buffer:
            chunks.append(SimpleChunk(buffer, buffer_meta))

        return chunks
    except Exception as e:
        logger.error(f"chunk_elements执行失败: {e}")
        # 返回原始元素作为fallback
        return elements


def safe_chunk_by_title(elements, **kwargs):
    """安全的chunk_by_title函数"""
    try:
        if not elements:
            return elements

        # 先构造兼容元素
        compatible_elements = []
        for element in elements:
            compatible_elements.append(_ensure_element_has_known_fields(element))

        # 为提高稳健性，统一走本地回退分块逻辑（不调用第三方原生实现）

        # 否则，执行本地回退分块（按字符长度，模拟标题分块参数）
        max_characters = int(kwargs.get('max_characters', 1500))
        new_after_n_chars = int(kwargs.get('new_after_n_chars', 1000))
        combine_text_under_n_chars = int(kwargs.get('combine_text_under_n_chars', 500))
        overlap = int(kwargs.get('overlap', 50))

        class SimpleChunk:
            known_fields = ['text', 'category', 'metadata']
            def __init__(self, text, metadata=None):
                self.text = text
                self.metadata = metadata or {}
            
            def __str__(self):
                """确保SimpleChunk可以正确转换为字符串"""
                if self.text is None:
                    return ""
                if isinstance(self.text, str):
                    return self.text
                return str(self.text)
            
            def __repr__(self):
                """提供更好的调试表示"""
                return f"SimpleChunk(text={self.text!r}, metadata={self.metadata!r})"
            
            def __format__(self, format_spec):
                """支持格式化字符串"""
                return self.__str__().__format__(format_spec)
            
            def __bool__(self):
                """支持布尔值转换"""
                return bool(self.text and str(self.text).strip())

        # 提取纯文本序列
        texts = []
        metas = []
        for e in compatible_elements:
            if hasattr(e, 'text'):
                text = e.text or ''
            elif isinstance(e, dict):
                text = str(e.get('text', ''))
            else:
                text = str(e)
            metadata = getattr(e, 'metadata', {})
            # 尝试将包装器转为dict
            if hasattr(metadata, 'to_dict'):
                metadata = metadata.to_dict()
            elif not isinstance(metadata, dict):
                metadata = {'raw': metadata}
            texts.append(text)
            metas.append(metadata)

        # 合并并按长度切分（支持在 new_after_n_chars 处换块，且不超过 max_characters）
        chunks = []
        buffer = ''
        buffer_meta = {}
        for text, meta in zip(texts, metas):
            if not buffer:
                buffer_meta = meta
            buffer += text
            # 尽量在 new_after_n_chars 处分块，限制块大小不超过 max_characters
            while buffer and (len(buffer) >= new_after_n_chars or len(buffer) > max_characters):
                emit_len = min(max_characters, max(new_after_n_chars, 1))
                emit = buffer[:emit_len]
                chunks.append(SimpleChunk(emit, buffer_meta))
                # 计算重叠
                if overlap > 0 and len(buffer) > overlap:
                    buffer = buffer[emit_len - overlap:]
                else:
                    buffer = buffer[emit_len:]
                # 后续片段沿用相同的 meta
        if buffer:
            chunks.append(SimpleChunk(buffer, buffer_meta))

        # 合并过短分块
        merged = []
        for ch in chunks:
            if merged and len(ch.text) < combine_text_under_n_chars:
                prev = merged[-1]
                prev.text = (prev.text + ' ' + ch.text).strip()
            else:
                merged.append(ch)

        return merged
    except Exception as e:
        logger.error(f"chunk_by_title执行失败: {e}")
        # 返回原始元素作为fallback
        return elements


def safe_partition_pdf(filename: str, **kwargs):
    """安全的PDF分区函数"""
    try:
        # 直接导入并使用partition_pdf函数（unstructured 0.18.15+ 版本）
        from unstructured.partition.pdf import partition_pdf
        return partition_pdf(filename=filename, **kwargs)
    except ImportError as e:
        # 尝试回退到旧版本的import路径
        try:
            from unstructured.partition.auto import partition_pdf as auto_partition_pdf
            return auto_partition_pdf(filename=filename, **kwargs)
        except ImportError:
            error_msg = "未安装unstructured-pdf或相关依赖"
            logger.error(f"{error_msg}: {e}")
            raise UnstructuredCompatibilityError(error_msg, original_error=e)
    except Exception as e:
        error_msg = f"处理PDF文档时发生错误: {str(e)}"
        logger.error(error_msg)
        raise UnstructuredCompatibilityError(error_msg, original_error=e)


def safe_partition_docx(filename: str, **kwargs):
    """安全的DOCX分区函数"""
    try:
        # 直接导入并使用partition_docx函数
        from unstructured.partition.docx import partition_docx
        return partition_docx(filename=filename, **kwargs)
    except ImportError as e:
        error_msg = "未安装unstructured-docx或相关依赖"
        logger.error(f"{error_msg}: {e}")
        raise UnstructuredCompatibilityError(error_msg, original_error=e)
    except Exception as e:
        error_msg = f"处理Word文档时发生错误: {str(e)}"
        logger.error(error_msg)
        raise UnstructuredCompatibilityError(error_msg, original_error=e)


def safe_partition_pptx(filename: str, **kwargs):
    """安全的PPTX分区函数"""
    try:
        # 直接导入并使用partition_pptx函数
        from unstructured.partition.pptx import partition_pptx
        return partition_pptx(filename=filename, **kwargs)
    except ImportError as e:
        error_msg = "未安装unstructured-pptx或相关依赖"
        logger.error(f"{error_msg}: {e}")
        raise UnstructuredCompatibilityError(error_msg, original_error=e)
    except Exception as e:
        error_msg = f"处理PowerPoint文档时发生错误: {str(e)}"
        logger.error(error_msg)
        raise UnstructuredCompatibilityError(error_msg, original_error=e)


def safe_partition_xlsx(filename: str, **kwargs):
    """安全的XLSX分区函数"""
    try:
        # 直接导入并使用partition_xlsx函数
        from unstructured.partition.xlsx import partition_xlsx
        return partition_xlsx(filename=filename, **kwargs)
    except ImportError as e:
        error_msg = "未安装unstructured-xlsx或相关依赖"
        logger.error(f"{error_msg}: {e}")
        raise UnstructuredCompatibilityError(error_msg, original_error=e)
    except Exception as e:
        error_msg = f"处理Excel文档时发生错误: {str(e)}"
        logger.error(error_msg)
        raise UnstructuredCompatibilityError(error_msg, original_error=e)


def safe_partition_csv(filename: str, **kwargs):
    """安全的CSV分区函数"""
    try:
        # 直接导入并使用partition_csv函数
        from unstructured.partition.csv import partition_csv
        return partition_csv(filename=filename, **kwargs)
    except ImportError as e:
        error_msg = "未安装unstructured-csv或相关依赖"
        logger.error(f"{error_msg}: {e}")
        raise UnstructuredCompatibilityError(error_msg, original_error=e)
    except Exception as e:
        error_msg = f"处理CSV文档时发生错误: {str(e)}"
        logger.error(error_msg)
        raise UnstructuredCompatibilityError(error_msg, original_error=e)


def safe_partition_image(filename: str, **kwargs):
    """安全的图片分区函数"""
    try:
        # 直接导入并使用partition_image函数
        from unstructured.partition.image import partition_image
        return partition_image(filename=filename, **kwargs)
    except ImportError as e:
        error_msg = "未安装unstructured-image或相关依赖"
        logger.error(f"{error_msg}: {e}")
        raise UnstructuredCompatibilityError(error_msg, original_error=e)
    except Exception as e:
        error_msg = f"处理图片文档时发生错误: {str(e)}"
        logger.error(error_msg)
        raise UnstructuredCompatibilityError(error_msg, original_error=e)
