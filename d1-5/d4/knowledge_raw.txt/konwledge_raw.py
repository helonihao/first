import json
import re

def clean_text(text):
    if not isinstance(text, str):
        return text

    # 1. 去除口水词及语气词（保留语义）
    # 注意：需要避免误删正常词语（如“呃”在中文中很少作为正常词出现）
    patterns = [
        (r'嗯…*', ''),       # 嗯, 嗯…, 嗯…
        (r'呃…*', ''),       # 呃, 呃…
        (r'那个\s*', ''),    # 那个 或 那个加空格
        (r'然后然后', '然后'), # 重复的“然后然后”
        (r'然后\s*', '然后 '), # 保持“然后”后加空格，保留语义，但不过度
        (r'就是\s*', ''),    # 多余的口头禅“就是”
        (r'呃\s*', ''),
        (r'嗯\s*', ''),
    ]
    for pat, repl in patterns:
        text = re.sub(pat, repl, text)

    # 2. 全角空格（U+3000）转半角空格（U+0020）
    text = text.replace('　', ' ')

    # 3. 移除连续多余的句点或省略号（如“…”只保留一个点或保持省略号）
    text = re.sub(r'\.{2,}', '.', text)   # 多个英文句点变成1个
    text = re.sub(r'…+', '…', text)       # 多个中文省略号变成1个

    # 4. 移除特殊标记 *** (可能表示强调，直接删除)
    text = text.replace('***', '')

    # 5. 规范化数字列表：确保“1.”后面有空格，且缩进统一
    #   匹配行首的数字点（如“1.”, “2.”，忽略前面的空格）
    def fix_list(match):
        num = match.group(1)
        after = match.group(2)
        return f"{num}. {after.lstrip()}"
    text = re.sub(r'(\d+)\.\s*(.*?)(?=\n\d+\.|\n*$)', fix_list, text, flags=re.MULTILINE)

    # 6. 删除多余的空格（多个空格变成一个空格）
    text = re.sub(r' +', ' ', text)

    # 7. 去除行首行尾空白，并规范化换行（连续换行变成单个换行）
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    text = '\n'.join(lines)

    return text

def clean_entry(entry):
    # 清洗 content 字段
    if 'content' in entry:
        entry['content'] = clean_text(entry['content'])

    # 修正明显错别字（仅标题）
    if entry.get('title') == '会义纪要偏好计忆':
        entry['title'] = '会议纪要偏好记忆'

    # 可选：清理 tags 中的空白
    if 'tags' in entry and isinstance(entry['tags'], list):
        entry['tags'] = [tag.strip() for tag in entry['tags']]

    return entry

def main():
    input_file = 'knowledge_raw.json'
    output_file = 'knowledge_cleaned.json'

    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    cleaned_data = [clean_entry(entry) for entry in data]

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(cleaned_data, f, ensure_ascii=False, indent=2)

    print(f"清洗完成，结果已保存至 {output_file}")

if __name__ == '__main__':
    main()