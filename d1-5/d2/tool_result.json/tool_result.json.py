import json
import re
from pathlib import Path

def clean_tool_results(input_file='tool_result.json', output_file='cleaned_results.json'):
    """
    清洗工具调用结果JSON数据
    
    Args:
        input_file: 输入的JSON文件路径
        output_file: 输出的清洗后JSON文件路径
    """
    
    # 检查输入文件是否存在
    if not Path(input_file).exists():
        print(f"❌ 错误: 找不到文件 '{input_file}'")
        print(f"   请确保文件存在，或修改input_file参数")
        return
    
    # 读取原始JSON数据
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 尝试直接解析JSON
        data = json.loads(content)
        
    except json.JSONDecodeError:
        # 如果直接解析失败，尝试提取JSON部分
        print("⚠️  直接解析失败，尝试提取JSON内容...")
        match = re.search(r'\{[^{}]*"results".*?\}', content, re.DOTALL)
        if match:
            data = json.loads(match.group())
        else:
            print("❌ 错误: 无法解析JSON格式")
            return
    
    # 提取results列表
    results = data.get('results', [])
    
    if not results:
        print("⚠️  警告: 未找到results数据")
        return
    
    # 清洗数据
    cleaned_results = []
    for item in results:
        cleaned = {
            'trace_id': item.get('trace_id', ''),
            'tool': item.get('tool', ''),
            'status': item.get('status', ''),
            'output': item.get('output', '').strip(),  # 去除首尾空白
            'latency_ms': int(item['latency_ms']) if isinstance(item.get('latency_ms'), str) else item.get('latency_ms', 0)
        }
        cleaned_results.append(cleaned)
    
    # 保存清洗后的数据
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(cleaned_results, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 清洗完成！已保存到: {output_file}")
    print(f"📊 共处理 {len(cleaned_results)} 条记录\n")
    
    # 打印统计信息
    print("=" * 50)
    print("统计信息:")
    print("=" * 50)
    
    success_count = sum(1 for r in cleaned_results if r['status'] == 'success')
    fail_count = len(cleaned_results) - success_count
    
    print(f"✅ 成功: {success_count} 条")
    print(f"❌ 失败: {fail_count} 条")
    
    # 按工具类型统计
    tools = {}
    for r in cleaned_results:
        tools[r['tool']] = tools.get(r['tool'], 0) + 1
    
    print(f"\n📁 按工具统计:")
    for tool, count in tools.items():
        print(f"   - {tool}: {count} 条")
    
    # 计算平均延迟
    latencies = [r['latency_ms'] for r in cleaned_results if isinstance(r['latency_ms'], (int, float))]
    if latencies:
        avg_latency = sum(latencies) / len(latencies)
        print(f"\n⏱️  平均延迟: {avg_latency:.1f} ms")
        print(f"  最快: {min(latencies)} ms")
        print(f"  最慢: {max(latencies)} ms")
    
    # 打印详细结果
    print("\n" + "=" * 50)
    print("详细结果:")
    print("=" * 50)
    
    for i, item in enumerate(cleaned_results, 1):
        print(f"\n[{i}] Trace ID: {item['trace_id']}")
        print(f"    工具: {item['tool']}")
        print(f"    状态: {item['status']}")
        print(f"    延迟: {item['latency_ms']} ms")
        print(f"    输出: {item['output'][:100]}{'...' if len(item['output']) > 100 else ''}")
    
    return cleaned_results


def print_formatted_output(cleaned_results):
    """
    以格式化方式打印结果（类似你原来想要的格式）
    """
    print("\n" + "=" * 50)
    print("格式化输出:")
    print("=" * 50)
    
    for item in cleaned_results:
        print("{")
        print(f'  "trace_id": "{item["trace_id"]}",')
        print(f'  "tool": "{item["tool"]}",')
        print(f'  "status": "{item["status"]}",')
        print(f'  "output": "{item["output"]}",')
        print(f'  "latency_ms": {item["latency_ms"]}')
        print("}")


if __name__ == "__main__":
    # 运行清洗函数
    # 如果你的文件名不是 tool_result.json，请修改这里的参数
    cleaned = clean_tool_results('tool_result.json', 'cleaned_results.json')
    
    if cleaned:
        # 打印格式化输出
        print_formatted_output(cleaned)
        
        print("\n" + "=" * 50)
        print("✨ 处理完成！")
        print("💡 提示: 清洗后的数据已保存到 cleaned_results.json")