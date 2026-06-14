import pandas as pd

# 读取原始数据
df = pd.read_csv('chat_sessions_dirty.csv')

# 仅删除 user_id 为空的行（S004的两条记录）
df_cleaned = df[df['user_id'].notna()].copy()

# 重置索引
df_cleaned = df_cleaned.reset_index(drop=True)

# 只保存为 CSV 文件
df_cleaned.to_csv('chat_sessions_cleaned.csv', index=False, encoding='utf-8-sig')

print(f"清洗完成！共 {len(df_cleaned)} 行（期望9行）")
print("CSV 文件已保存：chat_sessions_cleaned.csv")
print("\n清洗后的数据预览：")
print(df_cleaned.to_string())
print("\n原始数据预览：")
print(df.to_string())
print("\n原始数据行数：", len(df))