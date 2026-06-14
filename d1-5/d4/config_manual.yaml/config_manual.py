#!/usr/bin/env python3
"""
清洗并规范化 YAML 配置文件，检测已知冲突，生成清理后的 YAML 和冲突报告。
"""

import yaml
import re
from pathlib import Path

def clean_yaml_file(input_path: str, output_yaml: str = "cleaned_config.yaml", output_conflicts: str = "conflicts_report.json"):
    """
    读取 YAML 文件，解析内容，检测冲突，并输出清洗后的 YAML 和冲突报告。

    参数:
        input_path: 原始 YAML 文件路径
        output_yaml: 清洗后 YAML 输出路径
        output_conflicts: 冲突报告 JSON 输出路径
    """
    # 读取原始文件内容（保留原始行用于错误诊断，但实际使用 yaml 库解析）
    with open(input_path, 'r', encoding='utf-8') as f:
        raw_content = f.read()

    # 尝试解析 YAML
    try:
        config = yaml.safe_load(raw_content)
        print("[✓] YAML 解析成功")
    except yaml.YAMLError as e:
        print(f"[✗] YAML 解析失败: {e}")
        # 此处可添加更多修复逻辑，但当前文件无格式错误，故直接退出
        return

    conflicts = []

    # 检测预设的冲突规则
    # 规则1: emoji_policy 与 U002 冲突（根据注释标记）
    try:
        emoji_policy = config.get("preferences_defaults", {}).get("emoji_policy")
        if emoji_policy == "允许":
            conflicts.append({
                "type": "policy_conflict",
                "field": "preferences_defaults.emoji_policy",
                "value": emoji_policy,
                "conflict_with": "U002",
                "description": "与 U002 要求冲突，需人工确认"
            })
    except KeyError:
        pass

    # 可扩展更多冲突检测逻辑...

    # 输出清洗后的 YAML（移除注释、规范化格式）
    # 使用 yaml.dump 生成干净的 YAML，注意避免别名的产生
    cleaned_yaml = yaml.dump(config, sort_keys=False, allow_unicode=True, indent=2)
    with open(output_yaml, 'w', encoding='utf-8') as f:
        f.write(cleaned_yaml)
    print(f"[✓] 清洗后 YAML 已保存至: {output_yaml}")

    # 输出冲突报告
    import json
    with open(output_conflicts, 'w', encoding='utf-8') as f:
        json.dump(conflicts, f, ensure_ascii=False, indent=2)
    print(f"[✓] 冲突报告已保存至: {output_conflicts}")

    if conflicts:
        print(f"[!] 检测到 {len(conflicts)} 个冲突，请查看报告文件。")
    else:
        print("[✓] 未检测到已知冲突。")

if __name__ == "__main__":
    # 假设原始文件名为 config_manual.yaml，位于当前目录
    clean_yaml_file("config_manual.yaml")