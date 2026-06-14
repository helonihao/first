import pandas as pd
import re
import emoji

def normalize_punctuation(text: str) -> str:
    """规范化标点符号：将连续标点缩减、统一省略号、转换中英文标点（可选）"""
    if not isinstance(text, str):
        return text

    # 1. 连续感叹号/问号缩减为单个
    text = re.sub(r'[！!]{2,}', '！', text)   # 多个中文/英文感叹号 → 一个中文感叹号
    text = re.sub(r'[？?]{2,}', '？', text)   # 多个问号 → 一个中文问号

    # 2. 连续句号/点号统一处理
    text = re.sub(r'[.。]{2,}', '。', text)   # 多个句号 → 一个句号
    text = re.sub(r'\.{3,}', '…', text)      # 3个以上英文点号 → 省略号
    text = re.sub(r'…{2,}', '…', text)       # 多个省略号 → 一个

    # 3. 可选的标点统一（将英文逗号、句号转为中文）
    text = re.sub(r',', '，', text)
    text = re.sub(r'\.(?!\d)', '。', text)    # 小数点后的点号不转换
    # 注意：可能会把邮箱、路径中的点误转，所以加了一点保护，但邮箱已在清洗中脱敏，路径不影响

    # 4. 去除句首的标点（感叹号/问号保留，除非是连续出现）
    text = re.sub(r'^[，,、。…]+', '', text)

    # 5. 去除句尾多余的标点（保留最后一个结束标点，避免空）
    text = re.sub(r'[，,、。…！？]+$', '。', text)   # 多个尾随标点 → 句号
    text = re.sub(r'[！？]+$', '！', text)          # 感叹号/问号保留单一

    # 6. 清理括号内的多余标点（可选，简单移除括号内的标点组合）
    # 暂时不做，以免影响正常内容

    return text

def clean_fillers(text: str) -> str:
    """综合清洗：去除填充词、重复词、表情、多余标点"""
    if not isinstance(text, str):
        return text

    # 1. 移除 emoji
    text = emoji.replace_emoji(text, replace='')

    # 2. 合并连续重复的中文词（2~4字，如 不对不对 -> 不对）
    text = re.sub(r'(\S{2,4})\1+', r'\1', text)

    # 3. 常见口语填充词模式
    filler_patterns = [
        r'(?:嗯|呃|啊|哦|那个|这个|就是说|其实就是|然后|那么|其实|反正|那个啥|就是)\…+',
        r'(?:嗯|呃|啊|哦|那个|这个|就是说|其实就是|然后|那么|其实|反正|那个啥|就是)\.\.+',
        r'(?:嗯|呃|啊|哦|欸|哎|呀|嘛|啦|咯|喽|哈|嘿|哇|呦|切|哼)\s*',
        r'(然后)\1+',
        r'(那个)\1+',
        r'(这个)\1+',
        r'(就是)\1+',
    ]
    for pat in filler_patterns:
        if pat.startswith('(?:') and pat.endswith(r'\s*'):
            text = re.sub(pat, '', text)
        elif r'\1+' in pat:
            text = re.sub(pat, r'\1', text)
        else:
            text = re.sub(pat, '', text)

    # 4. 删除句首的特定填充词
    text = re.sub(r'^(然后|那个|这个|就是|其实|反正|那么|好了|行吧|对了)\s*[,，、\s]*', '', text)
    text = re.sub(r'\s*[,，、]?\s*(啊|哦|哈|呀|嘛|啦|咯|喽)$', '', text)

    # 5. 清理多余省略号
    text = re.sub(r'^…+\s*', '', text)
    text = re.sub(r'\s*…+$', '', text)

    # 6. 合并空格
    text = re.sub(r'\s+', ' ', text).strip()

    # 7. 标点规范化（核心新增）
    text = normalize_punctuation(text)

    # 8. 再次清理由标点转换产生的多余空格
    text = re.sub(r'\s+', ' ', text).strip()

    if not text:
        return text
    return text

def main():
    input_file = "第一次cleaned_chat_logs.csv"
    output_file = "cleaned_chat_logs_final.csv"

    df = pd.read_csv(input_file, encoding='utf-8-sig')

    for col in ['original_text', 'cleaned_text']:
        if col in df.columns:
            df[col] = df[col].apply(clean_fillers)

    # 删除完全重复的行
    df.drop_duplicates(inplace=True)

    # 删除空内容的用户消息
    df = df[~((df['role'] == 'user') & (df['cleaned_text'].str.strip() == ''))]

    # 统一时间格式
    if 'normalized_ts' in df.columns:
        df['normalized_ts'] = pd.to_datetime(df['normalized_ts'], errors='coerce')
        df['normalized_ts'] = df['normalized_ts'].dt.strftime('%Y-%m-%d %H:%M:%S')

    df.to_csv(output_file, index=False, encoding='utf-8-sig')
    print(f"清洗完成！行数: {len(df)}，结果保存至: {output_file}")

if __name__ == "__main__":
    main()