import re
import json
import ast
from typing import Dict, List, Any, Optional

# ========== 原始数据（模拟从图片中读取的文本）==========
# 第一个文件内容（美观但非标准 JSON）
TEXT1 = '''{
  "trace": "T-501", "tool": "file_export", "status": "ok", "raw_output": "exported: /home/u001/月报_简洁版.pdf\\n\\n<!--done-->" , "exec_ms":420
  "trace": "T-502", "tool": "file_export", "status": "ok", "raw_output": "exported: /home/u001/月报_详细版.pdf 嗯嗯嗯完成啦！！", "exec_ms":510
  "trace": "T-503", "tool": "shell_search", "status": "error", "raw_output": "timeout after 3000ms .... 网络那个不稳定"
  "trace": "T-504", "tool": "calendar_write", "status": "ok", "raw_output": "created event: 项目复盘 2026-06-05 15:08; attendedee=li@example.com <!--cache:hit=false-->", "exec_ms":88
  "trace": "T-505", "tool": "file_export", "status": "fail", "raw_output": "ERROR permission denied: /root/report.docx 嗯... retry? retry?", "exec_ms":920
  "trace": "T-506", "tool": "file_export", "status": "fail", "raw_output": "ERROR permission denied: /root/report.docx 嗯... retry? retry?", "exec_ms":920
  "trace": "T-507", "tool": "memory_delete", "status": "ok", "raw_output": "deleted candidate memory: email=zhang@example.com reason=forget_command", "exec_ms":77
}'''

# 第二个文件内容（不规范的 JSONL）
TEXT2 = '''{"T-501":"tool":"file_export","status":"ok","raw_output":"exported:/home/u001/月报_简洁版.pdf\\n\\n<1-done->","exec_ms":420}
{"T-502":"tool":"file_export","status":"ok","raw_output":"exported:/home/u001/月报_详细版.pdf 嗯嗯完成啦！","exec_ms":510}
{"T-503":"tool":"shell_exec","status":"ok","raw_output":"kylin-driver-check: version 2.1.0\\nstdout: OK","exec_ms":88}
{"T-504":"tool":"calendar_write","status":"ok","raw_output":"created event: 项目复盘 2020-06-05 15:00; attendee=li@example.com <1--cache-hit=false-->","exec_ms":"640"}
{"T-505":"tool":"file_export","status":"fail","raw_output":"ERROR permission denied: /root/report.docx 嗯... retry? retry?","exec_ms":"920"}
{"T-506":"tool":"file_export","status":"fail","raw_output":"ERROR permission denied: /root/report.docx 嗯... retry? retry?","exec_ms":"920"}
{"T-507":"tool":"memory_delete","status":"ok","raw_output":"deleted candidate memory: email=zhangsan@example.com reason=forget_command","exec_ms":77}'''

# ========== 清洗函数 ==========
def clean_raw_output(raw: str) -> str:
    """清洗 raw_output 字段，删除注释、多余表情、控制字符等"""
    # 删除 HTML/XML 注释 <!-- ... -->
    raw = re.sub(r'<!--.*?-->', '', raw, flags=re.DOTALL)
    # 删除类似 <1-done-> 的标记
    raw = re.sub(r'<[\d\-a-z]+->', '', raw)
    # 删除多余的表情符号 (保留中文、英文、数字、常用标点)
    # 保留字母数字空格中文以及常见标点，删除其他 unicode 表情
    raw = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9\s\.\,\!\?\:\;\/\-\_\\\=\+\*\&\%\$\#\@\(\)\[\]\{\}]', '', raw)
    # 压缩多个空白为一个空格
    raw = re.sub(r'\s+', ' ', raw).strip()
    # 去除首尾多余标点
    raw = raw.strip('!？。，')
    return raw

def parse_text1(content: str) -> Dict[str, Dict]:
    """解析第一个文件（类似字典行的文本），返回 {trace: record}"""
    lines = content.strip().strip('{}').strip().split('\n')
    records = {}
    for line in lines:
        line = line.strip()
        if not line or line == '{' or line == '}':
            continue
        # 尝试将每行解析为键值对字典，注意 raw_output 中包含换行和引号
        # 格式如: "trace": "T-501", "tool": "file_export", ...
        # 使用正则提取所有键值对
        pattern = r'("(?:trace|tool|status|raw_output|exec_ms)")\s*:\s*(".*?"|\d+)'
        matches = re.findall(pattern, line)
        if not matches:
            continue
        record = {}
        for key, val in matches:
            key = key.strip('"')
            if val.isdigit():
                record[key] = int(val)
            else:
                # 去除首尾引号，并处理转义
                val = val.strip('"')
                # 处理 raw_output 中的转义换行
                val = val.replace('\\n', '\n')
                record[key] = val
        if 'trace' in record:
            records[record['trace']] = record
    return records

def parse_text2(content: str) -> Dict[str, Dict]:
    """解析第二个文件（脏 JSONL），返回 {trace: record}"""
    records = {}
    for line in content.strip().split('\n'):
        line = line.strip()
        if not line:
            continue
        # 修复格式: {"T-501":"tool":"file_export",...} -> {"trace":"T-501","tool":"file_export",...}
        # 先提取出 T-xxx 编号
        match_trace = re.match(r'\{\"([Tt]\-\d+)\"', line)
        if not match_trace:
            continue
        trace_id = match_trace.group(1)
        # 将第一个键值对替换
        line_fixed = re.sub(r'^\{\"[Tt]\-\d+\"\s*:\s*\"', f'{{"trace":"{trace_id}","', line, count=1)
        # 修复后续可能存在的连续冒号: ":"tool":"  -> ","tool":
        line_fixed = re.sub(r'\"\s*:\s*\"([^\"]+)\"\s*:\s*\"', r'","\1":"', line_fixed)
        # 修复 exec_ms 可能是字符串数字的情况
        line_fixed = re.sub(r'\"exec_ms\"\s*:\s*\"(\d+)\"', r'"exec_ms":\1', line_fixed)
        # 尝试解析 JSON
        try:
            record = json.loads(line_fixed)
        except json.JSONDecodeError:
            # 最后尝试使用 ast.literal_eval（更宽松）
            try:
                # 将 null, true, false 替换为 Python 写法
                line_fixed = line_fixed.replace('null', 'None').replace('true', 'True').replace('false', 'False')
                record = ast.literal_eval(line_fixed)
            except:
                continue
        # 标准化字段名：确保有 trace，可能被写为 trace 或 T-501 等
        if 'trace' not in record:
            record['trace'] = trace_id
        # 转换 exec_ms 为 int
        if 'exec_ms' in record:
            try:
                record['exec_ms'] = int(record['exec_ms'])
            except:
                record['exec_ms'] = 0
        records[record['trace']] = record
    return records

def merge_records(rec1: Dict[str, Dict], rec2: Dict[str, Dict]) -> List[Dict]:
    """合并两个来源的记录，优先使用 rec1（第一个文件）的值"""
    all_traces = set(rec1.keys()) | set(rec2.keys())
    merged = []
    for trace in sorted(all_traces):
        r = rec1.get(trace, {}).copy()
        # 如果 rec1 没有该 trace，则从 rec2 获取
        if not r and trace in rec2:
            r = rec2[trace].copy()
        else:
            # 补充 rec2 中可能额外的字段（如 shell_exec 的 stdout）
            if trace in rec2:
                for k, v in rec2[trace].items():
                    if k not in r or not r[k]:
                        r[k] = v
        # 清洗 raw_output
        if 'raw_output' in r:
            r['raw_output_clean'] = clean_raw_output(r['raw_output'])
            # 可选：保留原始输出，但加上清洗版
        # 确保必要字段存在
        r.setdefault('trace', trace)
        r.setdefault('status', 'unknown')
        r.setdefault('tool', 'unknown')
        r.setdefault('exec_ms', 0)
        merged.append(r)
    return merged

def main():
    # 解析两个来源
    rec1 = parse_text1(TEXT1)
    rec2 = parse_text2(TEXT2)
    
    # 合并
    merged_records = merge_records(rec1, rec2)
    
    # 输出为 JSON 文件（可读格式）
    output_path = 'cleaned_tool_logs.json'
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(merged_records, f, ensure_ascii=False, indent=2)
    
    print(f"清洗完成，共 {len(merged_records)} 条记录，已保存至 {output_path}")
    # 打印示例
    print("\n示例第一条记录：")
    print(json.dumps(merged_records[0], ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()