import re
import json

def clean_conflict_candidates(file_path, output_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 按空行分割段落
    blocks = re.split(r'\n\s*\n', content.strip())
    cases = []

    for block in blocks:
        lines = block.strip().splitlines()
        if not lines:
            continue

        id_match = re.match(r'\[(u\d+)\]', lines[0])
        if not id_match:
            continue
        case_id = id_match.group(1)

        user_statements = []
        expected = ""

        for line in lines[1:]:
            line = line.strip()
            if line.startswith('预期：'):
                expected = line.replace('预期：', '').strip()
            elif '用户说' in line:
                # 提取 "用户说" 后面的内容，去除时间戳
                user_part = re.sub(r'^.*?用户说', '', line).strip()
                user_part = re.sub(r'^\d{2}:\d{2}\s*', '', user_part)
                user_statements.append(user_part)

        cases.append({
            "id": case_id,
            "user_statements": user_statements,
            "expected": expected
        })

    # 写入 JSON 文件
    with open(output_path, 'w', encoding='utf-8') as out_f:
        json.dump(cases, out_f, ensure_ascii=False, indent=2)

    print(f"清洗完成，已保存至 {output_path}")

if __name__ == "__main__":
    clean_conflict_candidates("conflict_candidates_raw.txt", "conflict_candidates_cleaned.json")