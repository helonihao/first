import pandas as pd
from datetime import datetime

# 读取原始 CSV
df = pd.read_csv('user_memory_snapshots_raw.csv', dtype=str)

# 1. 统一 uid 为小写
df['uid'] = df['uid'].str.lower()

# 2. 去除字段首尾空格
for col in df.columns:
    if df[col].dtype == 'object':
        df[col] = df[col].str.strip()

# 3. 删除 note 中包含 "应移除" 的行（不区分大小写）
df = df[~df['note'].str.contains('应移除', case=False, na=False)]

# 4. 处理 last_seen：转为 datetime，无法解析的设为 NaT（缺失）
df['last_seen_dt'] = pd.to_datetime(df['last_seen'], errors='coerce')

# 5. 按 (uid, memory_key) 分组，每组保留 last_seen 最新的一条
#    若 last_seen 缺失，则排在旧时间之后（fillna 设为最小日期）
df_sorted = df.sort_values(
    by=['uid', 'memory_key', 'last_seen_dt'],
    ascending=[True, True, False],
    na_position='last'
)
df_cleaned = df_sorted.groupby(['uid', 'memory_key']).head(1).copy()

# 6. 删除辅助列
df_cleaned.drop(columns=['last_seen_dt'], inplace=True)

# 7. 重置索引
df_cleaned.reset_index(drop=True, inplace=True)

# 8. 保存清洗后的 CSV
df_cleaned.to_csv('cleaned_user_memory.csv', index=False)

print("清洗完成！结果保存为 cleaned_user_memory.csv")
print(f"原始记录数：{len(df)}，清洗后记录数：{len(df_cleaned)}")