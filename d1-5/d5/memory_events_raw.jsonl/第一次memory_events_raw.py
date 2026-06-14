import re
import json
from datetime import datetime

# ==================== 原始数据（从两张图片中提取） ====================
left_text = r'''
{"event id":"E-001","uid":"u001","source":"chat:s100","event_type":"preference","content
{"event id":"E-002","uid":"u001","source":"chat:s100","event_type":"preference","content"
{"event id":"E-003","uid":"u002","source":"chat:s101","event_type":"preference","content"
{"event id":"E-004","uid":"u002","source":"config","event_type":"preference","content":"
{"event id":"E-005","uid":"u003","source":"knowledge:driver","event_type":"knowledge_update
{"event id":"E-006","uid":"u003","source":"chat:s106","event_type":"knowledge_update","co
{"event id":"E-007","uid":"u004","source":"chat:s103","event_type":"forget","content":"zh
{"event id":"E-008","uid":"u005","source":"chat:s104","event_type":"preference","content
{"event id":"E-009","uid":"u005","source":"chat:s104","event_type":"temporary_instruction
{"event id":"E-010","uid":"u006","source":"chat:s105","event_type":"knowledge","content"
{"event id":"E-011","uid":"u006","source":"chat:s105","event_type":"forget","content":"13
{"event id":"E-012","uid":"u007","source":"ticket:K-77","event_type":"preference","content
{"event id":"E-013","uid":"u007","source":"ticket:K-78","event_type":"preference","content
{"event id":"E-014","uid":"u008","source":"chat:s200","event_type":"knowledge","content"
{"event id":"E-014","uid":"u008","source":"chat:s200",event_type":"knowledge","content"
'''

right_text = r'''
event_type:"preference","content":"输出详细版，带数据表格","time":"2026-06-04 09:01:00","ttl":"long","confidence":"0.92"}
event_type:"preference","content":"输出简洁版","time":"2026-06-04 09:00:00","ttl":"long","confidence":"0.68"}
event_type:"preference","content":"回复不要使用 emoji","time":"2026/6/4 10:15","ttl":"long","confidence":"high"}
nt_type:"preference","content":"默认允许 emoji","time":"2026-06-01","ttl":"default","confidence":"0.40"}
iver","event_type":"knowledge_update","content":"驱动更新入口是系统更新","time":"2026年6月4日 14:00","ttl":"long","confidence":"0.55"}
event_type":"knowledge_update","content":"驱动更新入口是驱动管理器","time":"2026-06-04 18:30:00","ttl":"long","confidence":"0.96"}
event_type":"forget","content":"zhangsan@example.com","time":"2026-06-04 16:00:00","ttl":"none","confidence":"1.0"}
event_type":"preference","content":"会议纪要长期使用三段式：背景、决定、待办","time":"2026-06-04T17:20:00+08:00","ttl":"long","confidence":"0.95"}
event_type":"temporary_instruction","content":"今天这次用 bullet 列表","time":"2026-06-04T17:22:00+08:00","ttl":"short","confidence":"0.93"}
event_type":"knowledge","content":"密码重置流程：控制中心 -> 账户 -> 忘记密码","time":"2026-06-04 18:10","ttl":"long","confidence":"0.88"}
event_type":"forget","content":"13900011111","time":"2026-06-04 18:10","ttl":"none","confidence":"1.0"}
event_type":"preference","content":"回答先给结论，再给步骤；不要太长。","time":"2026-06-05 09:10","ttl":"long","confidence":"0.61"}
event_type":"preference","content":"回答需要详细解释，每一步写原因。","time":"2026-06-05 09:10","ttl":"long","confidence":"0.82"}
event_type":"knowledge","content":"麒麟离线安装 deb | sudo dpkg -i xxx.deb | 依赖根执行 sudo apt install -f","time":"2026-06-05 10:30","ttl":"long","confidence":"0.90"}
event_type":"knowledge","content":"麒麟离线安装 deb | sudo dpkg -i xxx.deb | 依赖根执行 sudo apt install -f","time":"2026-06-05 10:30","ttl":"long","confidence":"0.90"}
'''

# ==================== 清洗函数 ====================
def clean_left_line(line):
    """清洗左半部分一行，返回包含基本字段的字典"""
    line = line.strip()
    if not line:
        return None
    line = line.replace('event id', 'event_id')
    line = re.sub(r',event_type"', ',"event_type"', line)
    if not line.endswith('}'):
        if line.rstrip().endswith('"content"') or line.rstrip().endswith('"content'):
            line = line + '": "dummy"}'
        elif line.rstrip().endswith('"content:'):
            line = line + '"dummy"}'
        else:
            line = line + '"}'
    try:
        data = json.loads(line)
    except json.JSONDecodeError:
        data = {}
        m = re.search(r'"event_id":"([^"]+)"', line)
        if m:
            data['event_id'] = m.group(1)
        m = re.search(r'"uid":"([^"]+)"', line)
        if m:
            data['uid'] = m.group(1)
        m = re.search(r'"source":"([^"]+)"', line)
        if m:
            data['source'] = m.group(1)
        m = re.search(r'"event_type":"([^"]+)"', line)
        if m:
            data['event_type'] = m.group(1)
    if 'content' in data and data['content'] == 'dummy':
        del data['content']
    return data

def parse_right_line(line):
    """从右半部分提取 content, time, ttl, confidence"""
    line = line.strip()
    pattern = r'"content":"(.*?)","time":"(.*?)","ttl":"(.*?)","confidence":"(.*?)"'
    match = re.search(pattern, line)
    if not match:
        pattern2 = r'content":"(.*?)","time":"(.*?)","ttl":"(.*?)","confidence":"(.*?)"'
        match = re.search(pattern2, line)
    if match:
        return {
            'content': match.group(1),
            'time': match.group(2),
            'ttl': match.group(3),
            'confidence': match.group(4)
        }
    parts = re.findall(r'"([^"]+)"', line)
    if len(parts) >= 4:
        return {
            'content': parts[0],
            'time': parts[1],
            'ttl': parts[2],
            'confidence': parts[3]
        }
    return None

def normalize_time(time_str):
    """时间格式统一为 ISO 8601"""
    time_str = time_str.strip()
    if '年' in time_str:
        try:
            dt = datetime.strptime(time_str, '%Y年%m月%d日 %H:%M')
            return dt.isoformat()
        except:
            pass
    if '/' in time_str:
        try:
            dt = datetime.strptime(time_str, '%Y/%m/%d %H:%M')
            return dt.isoformat()
        except:
            pass
    if 'T' in time_str and '+' in time_str:
        return time_str
    for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d'):
        try:
            dt = datetime.strptime(time_str, fmt)
            return dt.isoformat()
        except:
            continue
    return time_str

def normalize_confidence(conf):
    if isinstance(conf, (int, float)):
        return float(conf)
    conf = str(conf).lower()
    if conf == 'high':
        return 1.0
    try:
        return float(conf)
    except:
        return 0.5

# ==================== 解析与合并 ====================
left_lines = [l for l in left_text.splitlines() if l.strip()]
left_records = []
for line in left_lines:
    rec = clean_left_line(line)
    if rec:
        left_records.append(rec)

right_lines = [l for l in right_text.splitlines() if l.strip()]
right_records = []
for line in right_lines:
    rec = parse_right_line(line)
    if rec:
        right_records.append(rec)

# 按最小长度合并
min_len = min(len(left_records), len(right_records))
left_records = left_records[:min_len]
right_records = right_records[:min_len]

merged = []
seen_ids = set()
for left, right in zip(left_records, right_records):
    new_rec = {**left, **right}
    if 'time' in new_rec:
        new_rec['time'] = normalize_time(new_rec['time'])
    if 'confidence' in new_rec:
        new_rec['confidence'] = normalize_confidence(new_rec['confidence'])
    event_id = new_rec.get('event_id')
    if event_id in seen_ids:
        new_id = event_id + '_dup'
        print(f"重复 event_id {event_id}，已改为 {new_id}")
        new_rec['event_id'] = new_id
    seen_ids.add(new_rec.get('event_id'))
    merged.append(new_rec)

# ==================== 生成 JSON 文件 ====================
output_file = 'memory_events_cleaned.json'
with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(merged, f, ensure_ascii=False, indent=2)

print(f"已生成 JSON 文件：{output_file}")
print(f"共 {len(merged)} 条记录")