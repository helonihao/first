import pandas as pd
import re

# 读取原始文件
df = pd.read_csv('preferences_raw.csv', encoding='utf-8')

# 统一列名小写并去除空格
df.columns = df.columns.str.lower().str.strip()

# 清洗 uid 列：小写、去空格、删除空值
df['uid'] = df['uid'].astype(str).str.lower().str.strip()
df = df[df['uid'].notna() & (df['uid'] != '') & (df['uid'] != 'nan')]

# 添加一个辅助版本号数字列
df['version_num'] = df['version'].str.extract(r'v(\d+)').astype(float)

# 按 (uid, pref_key) 分组，自定义保留规则
def keep_best(grp):
    # 排除“仅本次例外”
    grp = grp[~grp['note'].str.contains('仅本次例外', na=False)]
    if grp.empty:
        return None
    # 优先保留含“用户纠正”或“需覆盖旧知识”的行
    corrected = grp[grp['note'].str.contains('用户纠正|需覆盖旧知识', na=False)]
    if not corrected.empty:
        return corrected.iloc[0]
    # 否则保留版本号最大的
    return grp.loc[grp['version_num'].idxmax()]

# 应用规则，得到干净 DataFrame
df_clean = df.groupby(['uid', 'pref_key'], as_index=False).apply(keep_best).dropna(how='all')

# 如果 apply 返回的是 Series，需要还原成 DataFrame
if isinstance(df_clean, pd.Series):
    df_clean = df_clean.to_frame().T
# 确保列顺序正确
df_clean = df_clean.reset_index(drop=True)

# 修正错别字
df_clean['pref_value'] = df_clean['pref_value'].str.replace('奇麟', '麒麟', regex=False)

# 删除辅助列
df_clean = df_clean.drop(columns=['version_num'])

# 最后排序（uid 和 pref_key 一定存在）
df_clean = df_clean.sort_values(['uid', 'pref_key']).reset_index(drop=True)

# 保存结果
df_clean.to_csv('preferences_clean.csv', index=False, encoding='utf-8')

print("清洗成功！结果如下：")
print(df_clean[['pref_id', 'uid', 'pref_key', 'pref_value', 'version', 'note']].to_string(index=False))