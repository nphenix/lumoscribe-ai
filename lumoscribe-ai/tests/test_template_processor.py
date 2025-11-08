"""
测试GJB438C模板处理器
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from services.gjb438c.template_processor import GJB438CTemplateProcessor, ProcessingContext

def test_template_processor():
    """测试模板处理器"""
    print("=== GJB438C模板处理器测试 ===")
    
    # 初始化处理器
    processor = GJB438CTemplateProcessor()
    
    # 获取可用模板
    available_templates = processor.get_available_templates()
    print(f"可用模板数量: {len(available_templates)}")
    print("前5个模板:")
    for template in available_templates[:5]:
        print(f"  - {template}")
    
    # 测试模板信息获取
    if available_templates:
        test_template = available_templates[0]
        print(f"\n--- 测试模板信息: {test_template} ---")
        
        template_info = processor.get_template_info(test_template)
        print(f"模板信息: {template_info}")
        
        # 测试模板处理
        print(f"\n--- 测试模板处理: {test_template} ---")
        
        # 创建处理上下文
        context = ProcessingContext(
            project_name="Lumoscribe AI",
            system_type="AI文档处理平台",
            version="1.0.0",
            company="AI研发团队",
            stage="开发阶段"
        )
        
        # 处理模板
        try:
            result = processor.process_template(test_template, context)
            
            print(f"处理结果统计:")
            print(f"  - 总字段: {result['processing_stats']['total_fields']}")
            print(f"  - 成功填充: {result['processing_stats']['filled_fields']}")
            print(f"  - 失败字段: {result['processing_stats']['failed_fields']}")
            print(f"  - 处理时间: {result['processing_stats']['processing_time']:.2f}s")
            
            # 显示部分填充结果
            print(f"\n填充字段示例:")
            count = 0
            for field_name, field_mapping in result['filled_fields'].items():
                if count >= 3:  # 只显示前3个
                    break
                print(f"  - {field_name}: {field_mapping.content[:50]}...")
                print(f"    置信度: {field_mapping.confidence:.2f}, 来源: {[s.value for s in field_mapping.content_sources]}")
                count += 1
            
            # 测试导出功能
            print(f"\n--- 测试导出功能 ---")
            
            # 导出为JSON
            json_result = processor.export_filled_template(result, "json")
            print(f"JSON导出长度: {len(json_result)} 字符")
            
            # 导出为Markdown
            md_result = processor.export_filled_template(result, "markdown")
            print(f"Markdown导出长度: {len(md_result)} 字符")
            
            # 保存导出结果
            output_dir = Path("output")
            output_dir.mkdir(exist_ok=True)
            
            json_file = output_dir / f"{test_template}_filled.json"
            with open(json_file, 'w', encoding='utf-8') as f:
                f.write(json_result)
            print(f"JSON结果已保存到: {json_file}")
            
            md_file = output_dir / f"{test_template}_filled.md"
            with open(md_file, 'w', encoding='utf-8') as f:
                f.write(md_result)
            print(f"Markdown结果已保存到: {md_file}")
            
        except Exception as e:
            print(f"模板处理失败: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n=== 测试完成 ===")

def test_multiple_templates():
    """测试多个模板处理"""
    print("\n=== 多模板处理测试 ===")
    
    processor = GJB438CTemplateProcessor()
    available_templates = processor.get_available_templates()
    
    # 测试前3个模板
    test_templates = available_templates[:3]
    
    for template_name in test_templates:
        print(f"\n--- 处理模板: {template_name} ---")
        
        try:
            result = processor.process_template(template_name)
            stats = result['processing_stats']
            
            print(f"处理结果: 成功 {stats['filled_fields']}/{stats['total_fields']} 字段, 耗时 {stats['processing_time']:.2f}s")
            
        except Exception as e:
            print(f"处理失败: {e}")

if __name__ == "__main__":
    test_template_processor()
    test_multiple_templates()