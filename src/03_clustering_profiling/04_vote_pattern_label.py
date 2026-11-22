# -*- coding: utf-8 -*-
# 路径配置：统一从项目根目录的 config.py 读取，避免硬编码 E:\shuju 之类的绝对路径
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import DATA_DIR, OUTPUT_DIR  # noqa: E402

import pandas as pd

# 1. 加载数据
print("正在加载数据...")
posts_df = pd.read_csv(DATA_DIR / 'Final_Thesis_Dataset.csv')  # 帖子信息表
votes_df = pd.read_csv(DATA_DIR / 'Processed_Votes.csv')       # 投票记录表

print(f"帖子数据行数: {len(posts_df)}, 投票记录行数: {len(votes_df)}")

# 2. 数据融合：以 PostId 为桥梁，将投票记录合并到帖子表中
print("正在通过 PostId 关联帖子与投票数据...")
merged_df = posts_df.merge(votes_df, on='PostId', how='left')

# 剔除掉没有任何投票记录的帖子
merged_with_votes = merged_df.dropna(subset=['VoteTypeId'])

# 修复 SettingWithCopyWarning：显式创建副本
merged_with_votes = merged_with_votes.copy()
merged_with_votes['VoteTypeId'] = merged_with_votes['VoteTypeId'].astype(int)

print(f"成功关联到投票记录的帖子条目数: {len(merged_with_votes)}")

# 3. 投票模式标签化 (优化版逻辑)
print("正在计算发帖用户的投票模式标签...")

# 统计每个用户（作为发帖人）收到的投票明细
user_vote_stats = merged_with_votes.groupby('UserId')['VoteTypeId'].agg(
    total_votes_received = 'count',
    upvote_count = lambda x: (x == 1).sum(),
    downvote_count = lambda x: (x == 2).sum()
).reset_index()

# 计算比率
user_vote_stats['upvote_ratio'] = user_vote_stats['upvote_count'] / user_vote_stats['total_votes_received']
user_vote_stats['downvote_ratio'] = user_vote_stats['downvote_count'] / user_vote_stats['total_votes_received']
user_vote_stats[['upvote_ratio', 'downvote_ratio']] = user_vote_stats[['upvote_ratio', 'downvote_ratio']].fillna(0)

# 打印数据分布概览，帮助你了解真实的数据情况
print("\n--- 数据分布概览 ---")
print("赞成率均值:", user_vote_stats['upvote_ratio'].mean())
print("反对率均值:", user_vote_stats['downvote_ratio'].mean())
print("赞成率中位数:", user_vote_stats['upvote_ratio'].median())
print("反对率中位数:", user_vote_stats['downvote_ratio'].median())

# 定义标签规则 (优化后的阈值，更具包容性)
def label_user(row):
    # 如果赞成率超过 50%，视为正向认可
    if row['upvote_ratio'] >= 0.5:
        return 'Positive'
    # 如果反对率超过 20%，视为争议
    elif row['downvote_ratio'] >= 0.2:
        return 'Controversial'
    # 其余为中立
    else:
        return 'Neutral'

# 打上标签
user_vote_stats['Vote_Label'] = user_vote_stats.apply(label_user, axis=1)

# 4. 将标签合并回原始的帖子数据集
print("正在将标签合并回总表...")
final_output = posts_df.merge(
    user_vote_stats[['UserId', 'Vote_Label', 'total_votes_received', 'upvote_ratio', 'downvote_ratio']],
    on='UserId',
    how='left'
)

# 5. 处理没有收到过投票的用户/帖子
final_output['Vote_Label'] = final_output['Vote_Label'].fillna('No_Votes_Received')
final_output['total_votes_received'] = final_output['total_votes_received'].fillna(0)
final_output['upvote_ratio'] = final_output['upvote_ratio'].fillna(0)
final_output['downvote_ratio'] = final_output['downvote_ratio'].fillna(0)

# 6. 保存最终结果
output_filename = DATA_DIR / 'Final_Thesis_Dataset_With_User_Labels.csv'
final_output.to_csv(output_filename, index=False)

print(f"\n处理完成！结果已保存至：{output_filename}")
print("\n各标签用户数量统计：")
print(final_output['Vote_Label'].value_counts())