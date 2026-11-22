# -*- coding: utf-8 -*-
# 路径配置：统一从项目根目录的 config.py 读取，避免硬编码 E:\shuju 之类的绝对路径
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import DATA_DIR, OUTPUT_DIR  # noqa: E402

import pandas as pd

# 1. 读取生成的 CSV
df = pd.read_csv(DATA_DIR / 'Sampled_Posts_202301.csv')

# 确保 UserId 是整数
df['UserId'] = pd.to_numeric(df['UserId'], errors='coerce').fillna(0).astype(int)
# 确保 PostTypeId 是字符串
df['PostTypeId'] = df['PostTypeId'].astype(str)

print(f"🔍 数据读取完成，共 {len(df)} 行")

# 2. 【关键步骤】用户贡献度筛选 (论文核心逻辑)
# 统计每个用户的提问数、回答数以及总得分
user_stats = df.groupby('UserId').agg(
    questions = ('PostTypeId', lambda x: (x == '1').sum()),
    answers = ('PostTypeId', lambda x: (x == '2').sum()),
    total_score = ('Score', 'sum') # 新增：统计总得分，用于过滤低质量用户
).reset_index()

print(f"📊 统计的用户总数: {len(user_stats)} 人")

# 3. 筛选活跃且高质量的用户
# 逻辑：(提问>20 或 回答>10) 且 (总得分 > 0)
active_users = user_stats[
    ((user_stats['questions'] > 20) | (user_stats['answers'] > 10)) &
    (user_stats['total_score'] > 0)
]

print(f"✅ 筛选出的活跃用户数: {len(active_users)} 人")

# 4. 过滤原始数据, 只保留活跃用户的数据
final_df = df[df['UserId'].isin(active_users['UserId'].astype(int))]

# 5. 最终检查：确保 ParentId 还在
if 'ParentId' in final_df.columns:
    print("✅ 检查通过：ParentId 列已保留，可用于后续 PageRank 计算。")
    # 将 ParentId 中的 NaN 替换为 0
    final_df['ParentId'] = final_df['ParentId'].fillna(0).astype(int)
else:
    print("⚠️ 警告：未找到 ParentId 列！请检查上一步 XML 解析代码。")

# 6. 保存最终论文数据集
final_df.to_csv(DATA_DIR / 'Final_Thesis_Dataset.csv', index=False)

print("-" * 30)
print("🎉 最终论文数据集已生成!")
print(f"📦 最终数据量: {len(final_df)} 行")
print(f"👥 涉及活跃用户数: {final_df['UserId'].nunique()} 人")
print(f"❓ 问题数: {len(final_df[final_df['PostTypeId'] == '1'])}")
print(f"💬 回答数: {len(final_df[final_df['PostTypeId'] == '2'])}")
print("-" * 30)