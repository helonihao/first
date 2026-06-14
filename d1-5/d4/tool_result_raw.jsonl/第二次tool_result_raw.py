import json
import re
from pathlib import Path

def clean_text(text: str) -> str:
    """极端彻底清洗：去注释、去语气词、去重复标点、去重复短语、压缩空白"""
    if not isinstance(text, str):
        return text

    # 1. 移除 HTML/XML 注释
    text = re.sub(r'<!--.*?-->', '', text, flags=re.DOTALL)

    # 2. 移除常见语气词（中英文）
    #   包括：嗯、啊、哦、啦、呀、哎、喔、呃、额、哈哈、嘿嘿、嘻嘻、retry(本身可能保留但要去重复)
    text = re.sub(r'(嗯+|啊+|哦+|啦+|呀+|哎+|喔+|呃+|额+|哈哈+|嘿嘿+|嘻嘻+)\s*', '', text)

    # 3. 将连续的多个相同标点符号（如 .... 或 .. 或 ?? 或 !! 或 ？？ 或 ！！）替换为单个
    text = re.sub(r'\.{2,}', '.', text)      # 多个英文句号 -> 一个
    text = re.sub(r'[?？]{2,}', '?', text)   # 多个问号 -> 一个
    text = re.sub(r'[!！]{2,}', '!', text)   # 多个感叹号 -> 一个
    text = re.sub(r'[,，]{2,}', ',', text)   # 多个逗号 -> 一个

    # 4. 去除重复的连续短语（如 "retry? retry?" 变为 "retry?"）
    #    使用正则匹配重复的单词/短语（由字母、数字、?、!等组成），重复两次或以上
    #    注意：为避免过度合并，只处理连续紧邻（带空格）重复的情况
    pattern = r'\b(\S+(?:\?\s*)?)\s+\1\b'
    for _ in range(2):  # 多次应用以消除三重及以上重复
        text = re.sub(pattern, r'\1', text, flags=re.IGNORECASE)

    # 5. 去除 "retry" 单词本身（如果单独出现或作为后缀）？用户要求保留错误信息核心，但可去除
    #    这里根据样例，retry? 可能是误加，可删除。但为了谨慎，只删除作为无意义填充的 "retry" 后跟空格或标点
    text = re.sub(r'\bretry\?*\s*', '', text, flags=re.IGNORECASE)

    # 6. 将连续的空白字符（换行、制表、多空格）替换为单个空格
    text = re.sub(r'\s+', ' ', text).strip()

    # 7. 去除末尾多余的标点符号（句号、感叹号、问号、逗号、分号等）
    text = re.sub(r'[。，,；;!！?？]+$', '', text)

    # 8. 去除开头多余空格（strip 已做）以及内部多余空格
    return text

def clean_entry(entry: dict) -> dict:
    """清洗单条记录，只保留原始字段"""
    cleaned = {}
    for key, value in entry.items():
        if key in ('raw_output', 'raw_output_clean'):
            cleaned[key] = clean_text(value)
        elif key == 'status':
            cleaned[key] = value.lower().strip()
        elif key == 'exec_ms':
            try:
                cleaned[key] = int(value)
            except (ValueError, TypeError):
                cleaned[key] = 0
        else:
            cleaned[key] = value
    return cleaned

def main(input_file: str, output_file: str = None):
    input_path = Path(input_file)
    if not input_path.exists():
        print(f"文件不存在: {input_file}")
        return

    with open(input_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    if not isinstance(data, list):
        print("输入 JSON 应为数组格式")
        return

    cleaned_data = [clean_entry(entry) for entry in data]

    if output_file is None:
        output_file = input_path.stem + "_cleaned.json"

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(cleaned_data, f, ensure_ascii=False, indent=2)

    print(f"彻底清洗完成！结果保存至: {output_file}")

if __name__ == "__main__":
    main("cleaned_tool_logs.json")