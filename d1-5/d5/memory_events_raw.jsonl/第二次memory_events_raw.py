import re
import json
from datetime import datetime
from typing import Optional, Dict, List

# ==================== 原始数据（直接从图片拼接文本复制） ====================
LEFT_TEXT = r'''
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

RIGHT_TEXT = r'''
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

# ==================== 清洗函数（修复格式） ====================
def clean_left_line(line: str) -> Optional[Dict]:
    """清洗左半部分：修复不完整 JSON，提取基础字段。"""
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
        elif line.rstrip().endswith('"content",'):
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
    return data if data else None


def clean_right_line(line: str) -> Optional[Dict]:
    """清洗右半部分：去除脏前缀，提取 content, time, ttl, confidence。"""
    line = line.strip()
    if not line:
        return None
    # 去除开头的杂音
    line = re.sub(r'^[a-z]+[,:]?"', '"', line)
    line = re.sub(r'^[a-z]+",', '"', line)
    if not line.startswith('"event_type"') and not line.startswith('event_type'):
        match = re.search(r'(event_type:"[^"]+")', line)
        if match:
            line = line[line.index(match.group(1)):]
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


def normalize_time(time_str: str) -> str:
    """统一时间格式为 ISO 8601。"""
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
    if 'T' in time_str and ('+' in time_str or 'Z' in time_str):
        return time_str
    for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d'):
        try:
            dt = datetime.strptime(time_str, fmt)
            return dt.isoformat()
        except:
            continue
    print(f"警告：无法解析的时间格式 '{time_str}'，保持原样")
    return time_str


def normalize_confidence(conf: str) -> float:
    """confidence 转为浮点数。"""
    if isinstance(conf, (int, float)):
        return float(conf)
    conf = str(conf).lower()
    if conf == 'high':
        return 1.0
    try:
        return float(conf)
    except ValueError:
        print(f"警告：无法转换的 confidence '{conf}'，设为 0.5")
        return 0.5


# ==================== 隐私脱敏函数 ====================
def anonymize_uid(uids: List[str]) -> Dict[str, str]:
    """将原始 uid 映射为匿名 ID（user_001, user_002 ...），返回映射字典。"""
    unique_uids = sorted(set(uids))
    mapping = {uid: f"user_{i+1:03d}" for i, uid in enumerate(unique_uids)}
    return mapping


def mask_email(content: str) -> str:
    """将邮箱地址脱敏：保留前3个字符和域名，中间用 *** 替换。"""
    def replace_email(match):
        email = match.group(0)
        local, domain = email.split('@', 1)
        if len(local) <= 3:
            masked_local = local[0] + '***' if local else '***'
        else:
            masked_local = local[:3] + '***'
        return f"{masked_local}@{domain}"
    pattern = r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b'
    return re.sub(pattern, replace_email, content)


def mask_phone(content: str) -> str:
    """将中国大陆手机号（11位，1开头）脱敏：保留前3位和后4位，中间 ****。"""
    pattern = r'\b1[3-9]\d{9}\b'
    def replace_phone(match):
        phone = match.group(0)
        return phone[:3] + '****' + phone[-4:]
    return re.sub(pattern, replace_phone, content)


def apply_privacy(record: Dict, uid_mapping: Dict[str, str]) -> Dict:
    """对单条记录进行隐私处理：替换 uid，脱敏 content。"""
    # 替换 uid
    if 'uid' in record and record['uid'] in uid_mapping:
        record['uid'] = uid_mapping[record['uid']]
    # 脱敏 content
    if 'content' in record and isinstance(record['content'], str):
        content = record['content']
        content = mask_email(content)
        content = mask_phone(content)
        record['content'] = content
    return record


# ==================== 解析与合并 ====================
def parse_left_data(text: str) -> List[Dict]:
    lines = [l for l in text.splitlines() if l.strip()]
    records = []
    for line in lines:
        rec = clean_left_line(line)
        if rec:
            records.append(rec)
    return records


def parse_right_data(text: str) -> List[Dict]:
    lines = [l for l in text.splitlines() if l.strip()]
    records = []
    for line in lines:
        rec = clean_right_line(line)
        if rec:
            records.append(rec)
    return records


left_records = parse_left_data(LEFT_TEXT)
right_records = parse_right_data(RIGHT_TEXT)

print(f"解析左半部分记录数：{len(left_records)}")
print(f"解析右半部分记录数：{len(right_records)}")

# 对齐长度
min_len = min(len(left_records), len(right_records))
if len(left_records) != len(right_records):
    print(f"警告：左右记录数不一致，将按最小长度 {min_len} 合并，可能丢失数据！")
    left_records = left_records[:min_len]
    right_records = right_records[:min_len]

# 合并并去重（重复 event_id 只保留第一个）
merged_raw = []
seen_event_ids = set()
for left, right in zip(left_records, right_records):
    record = {**left, **right}
    eid = record.get('event_id')
    if eid in seen_event_ids:
        print(f"删除重复的 event_id: {eid}")
        continue  # 跳过重复项
    seen_event_ids.add(eid)
    # 标准化时间、置信度
    if 'time' in record:
        record['time'] = normalize_time(record['time'])
    if 'confidence' in record:
        record['confidence'] = normalize_confidence(record['confidence'])
    if 'ttl' not in record:
        record['ttl'] = 'default'
    merged_raw.append(record)

print(f"去重后剩余记录数：{len(merged_raw)}")

# 收集所有原始 uid 用于映射
original_uids = [rec.get('uid') for rec in merged_raw if rec.get('uid')]
uid_mapping = anonymize_uid(original_uids)

# 应用隐私脱敏
final_records = [apply_privacy(rec, uid_mapping) for rec in merged_raw]

# ==================== 生成 JSON 文件 ====================
output_file = 'memory_events_private.json'
with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(final_records, f, ensure_ascii=False, indent=2)

print(f"\n隐私处理完成！共生成 {len(final_records)} 条记录。")
print(f"输出文件：{output_file}")

# 打印映射关系（可选）
print("\nUID 匿名映射：")
for orig, anon in uid_mapping.items():
    print(f"  {orig} -> {anon}")

# 打印前两条示例
print("\n示例输出（前2条）：")
for i, rec in enumerate(final_records[:2]):
    print(json.dumps(rec, ensure_ascii=False, indent=2))
    if i == 0:
        print("...")