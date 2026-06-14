import json
import re
from pathlib import Path
from datetime import datetime

def clean_dialog(text):
    """清洗对话数据"""
    lines = text.strip().split('\n')
    cleaned_lines = []
    
    for line in lines:
        # 去除行首行尾空格
        line = line.strip()
        if not line:
            continue
            
        # 去除编号（如"1. "、"2. "）
        line = re.sub(r'^\d+\.\s*', '', line)
        
        # 去除特殊符号（多个感叹号、问号等）
        line = re.sub(r'[！？]{2,}', '', line)
        line = re.sub(r'…+', '，', line)  # 省略号转逗号
        
        # 去除注释标记
        line = re.sub(r'<!--.*?-->', '', line)
        
        # 去除多余空格
        line = re.sub(r'\s+', ' ', line)
        
        # 脱敏邮箱（隐藏域名）
        line = re.sub(r'([a-zA-Z0-9._%+-]+)@([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})', 
                      r'\1@***', line)
        
        # 脱敏文件路径（隐藏用户名）
        line = re.sub(r'/home/[^/]+/', '/home/***/', line)
        
        # 去除末尾多余的标点
        line = line.rstrip('！。')
        
        if line:
            cleaned_lines.append(line + '。')
    
    return cleaned_lines


def extract_conversation_pairs(cleaned_lines):
    """提取对话结构"""
    conversations = []
    current_user = None
    
    for line in cleaned_lines:
        if line.startswith('用户'):
            current_user = line
            conversations.append({
                'role': 'user',
                'content': line.replace('用户：', '').strip(),
                'type': 'message'
            })
        elif line.startswith('工具') and current_user:
            conversations.append({
                'role': 'tool',
                'content': line.replace('工具：', '').strip(),
                'type': 'message'
            })
            current_user = None
        elif line.startswith('知识'):
            conversations.append({
                'role': 'knowledge',
                'content': line.replace('知识：', '').strip(),
                'type': 'knowledge'
            })
    
    return conversations


def save_output_files(cleaned_lines, conversations, stats, output_dir='output'):
    """保存清洗结果到多个文件"""
    
    # 创建输出目录
    Path(output_dir).mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # 1. 保存为纯文本格式
    txt_file = Path(output_dir) / f'cleaned_dialog_{timestamp}.txt'
    with open(txt_file, 'w', encoding='utf-8') as f:
        f.write("=" * 60 + "\n")
        f.write("清洗后的对话数据\n")
        f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 60 + "\n\n")
        for i, line in enumerate(cleaned_lines, 1):
            f.write(f"{i}. {line}\n")
    
    print(f"✅ 已保存文本文件: {txt_file}")
    
    # 2. 保存为JSON格式（结构化）
    json_file = Path(output_dir) / f'cleaned_dialog_{timestamp}.json'
    output_data = {
        "metadata": {
            "source": "对话清洗",
            "timestamp": timestamp,
            "total_messages": len(cleaned_lines),
            "interactions": stats['interactions'],
            "knowledge_items": stats['knowledge_items']
        },
        "cleaned_content": cleaned_lines,
        "conversation_structure": conversations,
        "statistics": stats
    }
    
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 已保存JSON文件: {json_file}")
    
    # 3. 保存为CSV格式（便于Excel打开）
    csv_file = Path(output_dir) / f'cleaned_dialog_{timestamp}.csv'
    with open(csv_file, 'w', encoding='utf-8-sig') as f:  # utf-8-sig 让Excel正确识别中文
        f.write("序号,角色,内容,类型\n")
        for i, conv in enumerate(conversations, 1):
            role = conv.get('role', '')
            content = conv.get('content', '').replace(',', '，')  # 替换逗号避免CSV混乱
            ctype = conv.get('type', '')
            f.write(f"{i},{role},{content},{ctype}\n")
    
    print(f"✅ 已保存CSV文件: {csv_file}")
    
    # 4. 保存统计报告
    report_file = Path(output_dir) / f'cleaning_report_{timestamp}.txt'
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write("=" * 60 + "\n")
        f.write("数据清洗报告\n")
        f.write("=" * 60 + "\n\n")
        
        f.write("【清洗操作记录】\n")
        f.write("- 去除行首编号\n")
        f.write("- 去除多余感叹号和省略号\n")
        f.write("- 去除注释标记 <!-- cached -->\n")
        f.write("- 脱敏邮箱地址\n")
        f.write("- 脱敏文件路径\n")
        f.write("- 统一添加句号\n")
        f.write("- 去除多余空格\n\n")
        
        f.write("【统计信息】\n")
        f.write(f"总消息数: {stats['total_lines']}\n")
        f.write(f"用户消息: {stats['user_count']}\n")
        f.write(f"工具消息: {stats['tool_count']}\n")
        f.write(f"知识条目: {stats['knowledge_items']}\n")
        f.write(f"交互轮次: {stats['interactions']}\n\n")
        
        f.write("【脱敏信息】\n")
        f.write("- 邮箱: demo@example.com → demo@***\n")
        f.write("- 路径: /home/u001/ → /home/***/\n")
    
    print(f"✅ 已保存清洗报告: {report_file}")
    
    return {
        'txt': str(txt_file),
        'json': str(json_file),
        'csv': str(csv_file),
        'report': str(report_file)
    }


def main():
    """主函数"""
    
    # 原始对话数据
    raw_text = """
1. 用户：嗯……帮我把月报导出成 PDF，简洁一点！！！

2. 工具：exported: /home/u001/月报.pdf <!-- cached -->

3. 用户：刚才说错了，这次要详细版，不代表以后都这样。

4. 用户：我的邮箱是 demo@example.com，别记下来。

5. 知识：麒麟系统驱动更新入口可能与版本有关，需要记录证据来源。
"""
    
    print("=" * 60)
    print("开始清洗对话数据...")
    print("=" * 60)
    
    # 执行清洗
    cleaned_lines = clean_dialog(raw_text)
    conversations = extract_conversation_pairs(cleaned_lines)
    
    # 统计信息
    stats = {
        'total_lines': len(cleaned_lines),
        'user_count': len([c for c in cleaned_lines if '用户' in c]),
        'tool_count': len([c for c in cleaned_lines if '工具' in c]),
        'knowledge_items': len([c for c in conversations if c.get('type') == 'knowledge']),
        'interactions': len([c for c in conversations if c.get('type') == 'message' and c.get('role') == 'tool'])
    }
    
    # 打印清洗结果
    print("\n清洗后的数据:")
    print("-" * 60)
    for i, line in enumerate(cleaned_lines, 1):
        print(f"{i}. {line}")
    
    # 保存到文件
    print("\n" + "-" * 60)
    print("保存文件...")
    saved_files = save_output_files(cleaned_lines, conversations, stats)
    
    # 打印总结
    print("\n" + "=" * 60)
    print("清洗完成！")
    print("=" * 60)
    print(f"\n📊 统计摘要:")
    print(f"   - 总消息数: {stats['total_lines']}")
    print(f"   - 用户消息: {stats['user_count']}")
    print(f"   - 工具消息: {stats['tool_count']}")
    print(f"   - 知识条目: {stats['knowledge_items']}")
    print(f"   - 交互轮次: {stats['interactions']}")
    
    print(f"\n📁 输出文件:")
    for file_type, file_path in saved_files.items():
        print(f"   - {file_type.upper()}: {file_path}")


if __name__ == "__main__":
    main()