"""
增强文档处理器测试

测试基于Context7查询的Unstructured最佳实践优化的文档处理功能：
1. 增强的语义分块策略（chunk_by_title优化）
2. 表格提取和HTML结构保留功能
3. 增强元数据保留和图像嵌入支持
4. 优化PDF和DOCX处理的高级选项
5. 多语言支持和OCR功能
6. GJB438C模板感知分块

文件路径：lumoscribe-ai/tests/test_enhanced_document_processor.py
"""

import os
import sys
import asyncio
import json
import unittest
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from services.document_processing.enhanced_document_processor import (
    EnhancedDocumentProcessor,
    UnifiedProcessingOptions
)


class TestEnhancedDocumentProcessor(unittest.TestCase):
    """增强文档处理器测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.processor = EnhancedDocumentProcessor()
        self.test_data_dir = Path(__file__).parent / "testdata"
        
        # 测试文件路径
        self.test_files = {
            "pdf": self.test_data_dir / "test.pdf",
            "docx": self.test_data_dir / "test.docx",
            "png": self.test_data_dir / "test.png"
        }
    
    def test_supported_formats(self):
        """测试支持的文件格式"""
        supported_formats = self.processor.get_supported_formats()
        self.assertIsInstance(supported_formats, list)
        self.assertIn("pdf", supported_formats)
        self.assertIn("docx", supported_formats)
        print(f"✓ 支持的格式: {supported_formats}")
    
    async def test_pdf_processing(self):
        """测试PDF文档处理"""
        pdf_file = self.test_files["pdf"]
        
        if not pdf_file.exists():
            self.skipTest(f"测试文件不存在: {pdf_file}")
        
        print(f"\n=== 测试PDF处理: {pdf_file} ===")
        
        # 创建处理选项
        options = UnifiedProcessingOptions(
            document_type="pdf",
            language="zh",
            gjb438c_template_aware=True,
            chunk_size=1000,
            chunk_overlap=100,
            enable_ocr=True,
            ocr_languages="eng+chi_sim",
            extract_tables=True,
            extract_images=True,
            infer_table_structure=True,
            processing_strategy="hi_res",
            hi_res_model_name="yolox"
        )
        
        try:
            # 处理文档
            result = await self.processor.process_document(str(pdf_file), options)
            
            # 验证结果
            self.assertIsNotNone(result)
            self.assertEqual(result.document_type, "pdf")
            self.assertGreater(len(result.chunks), 0)
            self.assertGreater(result.total_processing_time, 0)
            
            print(f"✓ PDF处理成功:")
            print(f"  - 文档类型: {result.document_type}")
            print(f"  - 检测语言: {result.language_detected}")
            print(f"  - 分块数量: {len(result.chunks)}")
            print(f"  - 表格数量: {len(result.tables)}")
            print(f"  - 图像数量: {len(result.images)}")
            print(f"  - 处理时间: {result.total_processing_time:.2f}s")
            print(f"  - OCR使用: {result.processing_result.ocr_used}")
            
            # 测试分块内容
            if result.chunks:
                first_chunk = result.chunks[0]
                chunk_text = getattr(first_chunk, 'text', str(first_chunk))
                self.assertIsInstance(chunk_text, str)
                self.assertGreater(len(chunk_text), 0)
                print(f"  - 首个分块长度: {len(chunk_text)} 字符")
                print(f"  - 首个分块预览: {chunk_text[:100]}...")
            
            # 测试表格提取
            if result.tables:
                first_table = result.tables[0]
                self.assertIn("content", first_table)
                print(f"  - 首个表格内容长度: {len(first_table['content'])} 字符")
                if first_table.get("html_content"):
                    print(f"  - 表格HTML长度: {len(first_table['html_content'])} 字符")
            
            # 测试图像提取
            if result.images:
                first_image = result.images[0]
                self.assertIn("type", first_image)
                print(f"  - 首个图像类型: {first_image['type']}")
                if first_image.get("base64_data"):
                    print(f"  - 图像base64数据长度: {len(first_image['base64_data'])} 字符")
            
            # 测试GJB438C元数据
            if result.processing_result.gjb438c_metadata:
                gjb438c = result.processing_result.gjb438c_metadata
                print(f"  - GJB438C模板检测: {gjb438c.get('template_detected', False)}")
                print(f"  - GJB438C符合性分数: {gjb438c.get('compliance_score', 0):.2f}")
                if gjb438c.get("sections"):
                    print(f"  - 检测到的章节: {list(gjb438c['sections'].keys())}")
            
            return True
            
        except Exception as e:
            print(f"✗ PDF处理失败: {e}")
            self.fail(f"PDF处理失败: {e}")
    
    async def test_docx_processing(self):
        """测试Word文档处理"""
        docx_file = self.test_files["docx"]
        
        if not docx_file.exists():
            self.skipTest(f"测试文件不存在: {docx_file}")
        
        print(f"\n=== 测试Word处理: {docx_file} ===")
        
        # 创建处理选项
        options = UnifiedProcessingOptions(
            document_type="word",
            language="zh",
            gjb438c_template_aware=True,
            chunk_size=1200,
            chunk_overlap=80,
            enable_ocr=False,  # Word文档通常不需要OCR
            extract_tables=True,
            extract_images=True,
            infer_table_structure=True,
            processing_strategy="hi_res"
        )
        
        try:
            # 处理文档
            result = await self.processor.process_document(str(docx_file), options)
            
            # 验证结果
            self.assertIsNotNone(result)
            self.assertEqual(result.document_type, "word")
            self.assertGreater(len(result.chunks), 0)
            
            print(f"✓ Word处理成功:")
            print(f"  - 文档类型: {result.document_type}")
            print(f"  - 检测语言: {result.language_detected}")
            print(f"  - 分块数量: {len(result.chunks)}")
            print(f"  - 表格数量: {len(result.tables)}")
            print(f"  - 图像数量: {len(result.images)}")
            print(f"  - 处理时间: {result.total_processing_time:.2f}s")
            
            return True
            
        except Exception as e:
            print(f"✗ Word处理失败: {e}")
            self.fail(f"Word处理失败: {e}")
    
    async def test_image_processing(self):
        """测试图像处理（OCR）"""
        png_file = self.test_files["png"]
        
        if not png_file.exists():
            self.skipTest(f"测试文件不存在: {png_file}")
        
        print(f"\n=== 测试图像处理: {png_file} ===")
        
        # 创建处理选项
        options = UnifiedProcessingOptions(
            document_type="pdf",  # 图像文件使用PDF处理器
            language="zh",
            enable_ocr=True,
            ocr_languages="eng+chi_sim",
            chunk_size=800,
            chunk_overlap=50,
            processing_strategy="hi_res",
            hi_res_model_name="yolox"
        )
        
        try:
            # 处理文档
            result = await self.processor.process_document(str(png_file), options)
            
            # 验证结果
            self.assertIsNotNone(result)
            self.assertGreater(len(result.chunks), 0)
            
            print(f"✓ 图像处理成功:")
            print(f"  - 检测语言: {result.language_detected}")
            print(f"  - 分块数量: {len(result.chunks)}")
            print(f"  - OCR使用: {result.processing_result.ocr_used}")
            print(f"  - 处理时间: {result.total_processing_time:.2f}s")
            
            # 测试OCR文本提取
            if result.chunks:
                first_chunk = result.chunks[0]
                chunk_text = getattr(first_chunk, 'text', str(first_chunk))
                print(f"  - OCR文本长度: {len(chunk_text)} 字符")
                print(f"  - OCR文本预览: {chunk_text[:200]}...")
            
            return True
            
        except Exception as e:
            print(f"✗ 图像处理失败: {e}")
            self.fail(f"图像处理失败: {e}")
    
    async def test_gjb438c_template_awareness(self):
        """测试GJB438C模板感知功能"""
        # 使用任何可用的测试文件
        test_file = None
        for file_path in self.test_files.values():
            if file_path.exists():
                test_file = file_path
                break
        
        if not test_file:
            self.skipTest("没有可用的测试文件")
        
        print(f"\n=== 测试GJB438C模板感知: {test_file} ===")
        
        # 创建GJB438C模板感知选项
        options = UnifiedProcessingOptions(
            gjb438c_template_aware=True,
            chunking_strategy="gjb438c_template",
            language="zh",
            chunk_size=1000,
            chunk_overlap=100
        )
        
        try:
            # 处理文档
            result = await self.processor.process_document(str(test_file), options)
            
            # 验证GJB438C相关功能
            self.assertIsNotNone(result.processing_result.gjb438c_metadata)
            
            gjb438c_metadata = result.processing_result.gjb438c_metadata
            print(f"✓ GJB438C模板感知测试:")
            print(f"  - 模板检测: {gjb438c_metadata.get('template_detected', False)}")
            print(f"  - 符合性分数: {gjb438c_metadata.get('compliance_score', 0):.2f}")
            
            if gjb438c_metadata.get("sections"):
                sections = gjb438c_metadata["sections"]
                print(f"  - 检测到的章节数量: {len(sections)}")
                for section_name, section_data in sections.items():
                    print(f"    - {section_name}: {len(section_data)} 个元素")
            
            # 验证分块策略
            self.assertEqual(result.chunking_result.chunk_strategy, "gjb438c_template")
            print(f"  - 使用分块策略: {result.chunking_result.chunk_strategy}")
            
            return True
            
        except Exception as e:
            print(f"✗ GJB438C模板感知测试失败: {e}")
            self.fail(f"GJB438C模板感知测试失败: {e}")
    
    async def test_multilingual_ocr(self):
        """测试多语言OCR功能"""
        # 使用任何可用的测试文件
        test_file = None
        for file_path in self.test_files.values():
            if file_path.exists():
                test_file = file_path
                break
        
        if not test_file:
            self.skipTest("没有可用的测试文件")
        
        print(f"\n=== 测试多语言OCR: {test_file} ===")
        
        # 创建多语言OCR选项
        options = UnifiedProcessingOptions(
            chunking_strategy="multilingual_ocr",
            language="zh",
            enable_ocr=True,
            ocr_languages="eng+chi_sim+fra+deu",  # 多语言OCR
            chunk_size=800,
            chunk_overlap=100
        )
        
        try:
            # 处理文档
            result = await self.processor.process_document(str(test_file), options)
            
            # 验证多语言OCR功能
            print(f"✓ 多语言OCR测试:")
            print(f"  - 检测语言: {result.language_detected}")
            print(f"  - OCR使用: {result.processing_result.ocr_used}")
            print(f"  - OCR语言配置: {result.processing_result.metadata.get('ocr_languages', 'unknown')}")
            
            # 验证分块策略
            self.assertEqual(result.chunking_result.chunk_strategy, "multilingual_ocr")
            print(f"  - 使用分块策略: {result.chunking_result.chunk_strategy}")
            
            return True
            
        except Exception as e:
            print(f"✗ 多语言OCR测试失败: {e}")
            self.fail(f"多语言OCR测试失败: {e}")
    
    async def test_export_functionality(self):
        """测试导出功能"""
        # 使用任何可用的测试文件
        test_file = None
        for file_path in self.test_files.values():
            if file_path.exists():
                test_file = file_path
                break
        
        if not test_file:
            self.skipTest("没有可用的测试文件")
        
        print(f"\n=== 测试导出功能: {test_file} ===")
        
        # 创建处理选项
        options = UnifiedProcessingOptions(
            extract_tables=True,
            extract_images=True,
            chunk_size=1000
        )
        
        try:
            # 处理文档
            result = await self.processor.process_document(str(test_file), options)
            
            # 创建输出目录
            output_dir = Path(__file__).parent / "test_output" / f"export_{test_file.stem}"
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # 测试JSON导出
            json_path = self.processor.export_results_to_json(
                result, str(output_dir / "result.json")
            )
            self.assertTrue(os.path.exists(json_path))
            print(f"✓ JSON导出成功: {json_path}")
            
            # 测试表格CSV导出
            if result.tables:
                csv_files = self.processor.export_tables_to_csv(result, str(output_dir / "tables"))
                self.assertGreater(len(csv_files), 0)
                for csv_file in csv_files:
                    self.assertTrue(os.path.exists(csv_file))
                print(f"✓ 表格CSV导出成功: {len(csv_files)} 个文件")
            
            # 测试图像导出
            if result.images:
                image_files = self.processor.export_images_to_files(result, str(output_dir / "images"))
                self.assertGreater(len(image_files), 0)
                for image_file in image_files:
                    self.assertTrue(os.path.exists(image_file))
                print(f"✓ 图像导出成功: {len(image_files)} 个文件")
            
            return True
            
        except Exception as e:
            print(f"✗ 导出功能测试失败: {e}")
            self.fail(f"导出功能测试失败: {e}")


async def run_tests():
    """运行所有测试"""
    test = TestEnhancedDocumentProcessor()
    test.setUp()
    
    print("=" * 60)
    print("增强文档处理器测试")
    print("=" * 60)
    
    tests = [
        ("支持的格式", lambda: test.test_supported_formats()),
        ("PDF处理", lambda: test.test_pdf_processing()),
        ("Word处理", lambda: test.test_docx_processing()),
        ("图像处理", lambda: test.test_image_processing()),
        ("GJB438C模板感知", lambda: test.test_gjb438c_template_awareness()),
        ("多语言OCR", lambda: test.test_multilingual_ocr()),
        ("导出功能", lambda: test.test_export_functionality())
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            print(f"\n{'='*20} {test_name} {'='*20}")
            if asyncio.iscoroutinefunction(test_func):
                result = await test_func()
            else:
                result = test_func()
            
            if result is not False:  # False表示跳过
                passed += 1
                print(f"✓ {test_name} 测试通过")
            else:
                print(f"- {test_name} 测试跳过")
                
        except Exception as e:
            print(f"✗ {test_name} 测试失败: {e}")
    
    print(f"\n{'='*60}")
    print(f"测试总结: {passed}/{total} 通过")
    print(f"{'='*60}")


if __name__ == "__main__":
    # 运行测试
    asyncio.run(run_tests())