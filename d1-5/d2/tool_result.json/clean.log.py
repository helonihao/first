import json
import re
from pathlib import Path

def clean_tool_results(input_file='tool_result.json', output_file='cleaned_results.json'):
    """
    清洗工具调用结果JSON数据，并增加 effect 字段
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
        data = json.loads(content)
    except json.JSONDecodeError:
        print("⚠️  直接解析失败，尝试提取JSON内容...")
        match = re.search(r'\{[^{}]*"results".*?\}', content, re.DOTALL)
        if match:
            data = json.loads(match.group())
        else:
            print("❌ 错误: 无法解析JSON格式")
            return

    results = data.get('results', [])
    if not results:
        print("⚠️  警告: 未找到results数据")
        return

    # 定义效应评估函数
    def evaluate_effect(status, output):
        if status != "success":
            return "bad"
        # 注意：使用英文双引号，关键词用小写
        negative_keywords = ["error", "fail", "exception", "timeout", "unavailable", "无法", "失败"]
        output_lower = output.lower()
        if any(kw in output_lower for kw in negative_keywords):
            return "warning"
        return "good"

    # 清洗数据并增加 effect 字段
    cleaned_results = []
    for item in results:
        # 处理延迟字段（可能是字符串）
        latency_raw = item.get('latency_ms', 0)
        if isinstance(latency_raw, str):
            try:
                latency_ms = int(latency_raw)
            except ValueError:
                latency_ms = 0
        else:
            latency_ms = latency_raw if isinstance(latency_raw, (int, float)) else 0

        cleaned = {
            'trace_id': item.get('trace_id', ''),
            'tool': item.get('tool', ''),
            'status': item.get('status', ''),
            'output': item.get('output', '').strip(),
            'latency_ms': latency_ms,
            'effect': evaluate_effect(item.get('status', ''), item.get('output', ''))
        }
        cleaned_results.append(cleaned)

    # 保存清洗后的数据
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(cleaned_results, f, ensure_ascii=False, indent=2)

    print(f"✅ 清洗完成！已保存到: {output_file}")
    print(f"📊 共处理 {len(cleaned_results)} 条记录\n")

    # 统计信息
    print("=" * 50)
    print("统计信息:")
    print("=" * 50)

    success_count = sum(1 for r in cleaned_results if r['status'] == 'success')
    fail_count = len(cleaned_results) - success_count
    print(f"✅ 成功: {success_count} 条")
    print(f"❌ 失败: {fail_count} 条")

    # 按工具统计
    tools = {}
    for r in cleaned_results:
        tools[r['tool']] = tools.get(r['tool'], 0) + 1
    print("\n📁 按工具统计:")
    for tool, count in tools.items():
        print(f"   - {tool}: {count} 条")

    # 效应分布统计
    effect_counts = {}
    for r in cleaned_results:
        eff = r.get('effect', 'unknown')
        effect_counts[eff] = effect_counts.get(eff, 0) + 1
    print("\n📊 效应分布:")
    for eff, cnt in effect_counts.items():
        print(f"   - {eff}: {cnt} 条")

    # 平均延迟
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
        print(f"    效应: {item['effect']}")
        print(f"    延迟: {item['latency_ms']} ms")
        print(f"    输出: {item['output'][:100]}{'...' if len(item['output']) > 100 else ''}")

    return cleaned_results


def print_formatted_output(cleaned_results):
    """以格式化方式打印结果"""
    print("\n" + "=" * 50)
    print("格式化输出:")
    print("=" * 50)
    for item in cleaned_results:
        print("{")
        print(f'  "trace_id": "{item["trace_id"]}",')
        print(f'  "tool": "{item["tool"]}",')
        print(f'  "status": "{item["status"]}",')
        print(f'  "effect": "{item["effect"]}",')
        print(f'  "output": "{item["output"]}",')
        print(f'  "latency_ms": {item["latency_ms"]}')
        print("}")


if __name__ == "__main__":
    cleaned = clean_tool_results('tool_result.json', 'cleaned_results.json')
    if cleaned:
        print_formatted_output(cleaned)
        print("\n" + "=" * 50)
        print("✨ 处理完成！")
        print("💡 提示: 清洗后的数据已保存到 cleaned_results.json")