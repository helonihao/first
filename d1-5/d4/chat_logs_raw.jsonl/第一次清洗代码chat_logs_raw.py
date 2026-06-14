#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
聊天日志清洗脚本
输入：原始 jsonl 文件（每行一个 JSON 对象）
输出：清洗后的 CSV 文件（包含标准化时间戳、脱敏文本等）
"""

import json
import re
import csv
from datetime import datetime
from typing import Optional, Dict, Any

# ---------- 时间戳标准化 ----------
def normalize_timestamp(ts_str: str) -> Optional[str]:
    """
    将多种时间格式统一转换为 "YYYY-MM-DD HH:MM:SS"
    支持格式：
      - 2026-06-04 09:00:00
      - 2026/6/4 10:15
      - 2026年6月4日 14:00
      - 2026-06-04T17:22:00+08:00
    """
    ts_str = ts_str.strip()
    if not ts_str:
        return None

    # 1. ISO8601 带时区 (如 2026-06-04T17:22:00+08:00)
    iso_match = re.match(r'(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})', ts_str)
    if iso_match:
        return f"{iso_match.group(1)} {iso_match.group(2)}"

    # 2. YYYY-MM-DD HH:MM:SS
    match = re.match(r'(\d{4})-(\d{1,2})-(\d{1,2})\s+(\d{1,2}):(\d{1,2}):(\d{1,2})', ts_str)
    if match:
        y, m, d, h, min_, s = match.groups()
        return f"{y}-{int(m):02d}-{int(d):02d} {int(h):02d}:{int(min_):02d}:{int(s):02d}"

    # 3. YYYY-MM-DD HH:MM (无秒)
    match = re.match(r'(\d{4})-(\d{1,2})-(\d{1,2})\s+(\d{1,2}):(\d{1,2})$', ts_str)
    if match:
        y, m, d, h, min_ = match.groups()
        return f"{y}-{int(m):02d}-{int(d):02d} {int(h):02d}:{int(min_):02d}:00"

    # 4. YYYY/MM/DD HH:MM:SS
    match = re.match(r'(\d{4})/(\d{1,2})/(\d{1,2})\s+(\d{1,2}):(\d{1,2}):(\d{1,2})', ts_str)
    if match:
        y, m, d, h, min_, s = match.groups()
        return f"{y}-{int(m):02d}-{int(d):02d} {int(h):02d}:{int(min_):02d}:{int(s):02d}"

    # 5. YYYY/MM/DD HH:MM
    match = re.match(r'(\d{4})/(\d{1,2})/(\d{1,2})\s+(\d{1,2}):(\d{1,2})$', ts_str)
    if match:
        y, m, d, h, min_ = match.groups()
        return f"{y}-{int(m):02d}-{int(d):02d} {int(h):02d}:{int(min_):02d}:00"

    # 6. 中文年月日 带秒
    match = re.match(r'(\d{4})年(\d{1,2})月(\d{1,2})日\s+(\d{1,2}):(\d{1,2}):(\d{1,2})', ts_str)
    if match:
        y, m, d, h, min_, s = match.groups()
        return f"{y}-{int(m):02d}-{int(d):02d} {int(h):02d}:{int(min_):02d}:{int(s):02d}"

    # 7. 中文年月日 无秒
    match = re.match(r'(\d{4})年(\d{1,2})月(\d{1,2})日\s+(\d{1,2}):(\d{1,2})$', ts_str)
    if match:
        y, m, d, h, min_ = match.groups()
        return f"{y}-{int(m):02d}-{int(d):02d} {int(h):02d}:{int(min_):02d}:00"

    # 无法识别，返回原字符串并警告
    print(f"警告：无法解析的时间格式 -> {ts_str}")
    return ts_str


# ---------- 文本清洗（脱敏+去噪）----------
def clean_text(text: str) -> str:
    """清洗文本：去除特殊符号、脱敏邮箱/手机号、规范空格"""
    if not isinstance(text, str):
        return ""

    # 1. 移除多余的 *** 和 @@@
    text = re.sub(r'\*+', '', text)      # 删除所有星号
    text = re.sub(r'@@@+', '', text)     # 删除所有 @@@

    # 2. 邮箱脱敏 (如 zhangsan@example.com -> z****n@***.com)
    def mask_email(match):
        email = match.group(0)
        local, domain = email.split('@')
        if len(local) <= 2:
            masked_local = local[0] + '***' if local else '***'
        else:
            masked_local = local[0] + '***' + local[-1]
        domain_parts = domain.split('.')
        if len(domain_parts) >= 2:
            masked_domain = '***.' + domain_parts[-1]
        else:
            masked_domain = '***'
        return f"{masked_local}@{masked_domain}"

    text = re.sub(r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b', mask_email, text)

    # 3. 手机号脱敏 (11位，保留前3后4)
    def mask_phone(match):
        phone = match.group(0)
        return phone[:3] + '****' + phone[-4:]

    text = re.sub(r'\b1[3-9]\d{9}\b', mask_phone, text)

    # 4. 合并多余空白字符 (连续空格/制表符 -> 单个空格)
    text = re.sub(r'\s+', ' ', text).strip()

    return text


# ---------- 主处理函数 ----------
def process_logs(input_file: str, output_file: str) -> None:
    """读取 jsonl 文件，清洗后写入 CSV"""
    cleaned_rows = []
    total_lines = 0
    parse_errors = 0

    with open(input_file, 'r', encoding='utf-8') as f:
        for line_num, raw_line in enumerate(f, 1):
            line = raw_line.strip()
            if not line or not line.startswith('{'):
                # 跳过空行或非JSON行（如命令行提示）
                continue

            try:
                record: Dict[str, Any] = json.loads(line)
                total_lines += 1
            except json.JSONDecodeError as e:
                print(f"第 {line_num} 行 JSON 解析失败: {e}\n内容: {line[:80]}")
                parse_errors += 1
                continue

            # 提取字段
            session = record.get('session', '')
            uid = record.get('uid', '')
            role = record.get('role', '')
            raw_text = record.get('text', '')
            raw_ts = record.get('ts', '')

            # 清洗
            cleaned_ts = normalize_timestamp(raw_ts)
            cleaned_text = clean_text(raw_text)

            cleaned_rows.append({
                'session': session,
                'uid': uid,
                'role': role,
                'original_text': raw_text,
                'cleaned_text': cleaned_text,
                'original_ts': raw_ts,
                'normalized_ts': cleaned_ts if cleaned_ts else raw_ts
            })

    # 写入 CSV
    if cleaned_rows:
        with open(output_file, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=cleaned_rows[0].keys())
            writer.writeheader()
            writer.writerows(cleaned_rows)

    # 打印统计信息
    print(f"处理完成！总有效记录：{total_lines}，解析错误：{parse_errors}")
    print(f"清洗后输出文件：{output_file}")


if __name__ == '__main__':
    # 使用示例（请根据实际路径修改）
    input_path = "chat_logs_raw.jsonl"   # 原始文件路径
    output_path = "cleaned_chat_logs.csv" # 输出文件路径
    process_logs(input_path, output_path)