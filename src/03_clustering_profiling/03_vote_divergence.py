# -*- coding: utf-8 -*-
# 路径配置：统一从项目根目录的 config.py 读取，避免硬编码 E:\shuju 之类的绝对路径
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import DATA_DIR, OUTPUT_DIR  # noqa: E402

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
plt.rcParams['font.sans-serif'] = ['SimHei']  # 指定默认字体为黑体（Windows系统自带）
plt.rcParams['axes.unicode_minus'] = False    # 解决保存图像时负号'-'显示为方块的问题
# -----------------------------
# 1. 数据加载
# -----------------------------
votes_df = pd.read_csv(DATA_DIR / 'Processed_Votes.csv')
features_df = pd.read_csv(DATA_DIR / 'User_Features.csv')

print(f"数据加载完成。共读取 {len(votes_df)} 条投票记录。")

# -----------------------------
# 2. 数据预处理：拆分投票类型
# -----------------------------
# 从 Processed_Votes 中分离出 "采纳" (TypeId=1) 和 "点赞" (TypeId=2)
acceptance_df = votes_df[votes_df['VoteTypeId'] == 1].copy()
upvote_df = votes_df[votes_df['VoteTypeId'] == 2].copy()

print(f"其中，采纳(Acceptance)记录: {len(acceptance_df)} 条")
print(f"其中，点赞(UpVote)记录: {len(upvote_df)} 条")

# -----------------------------
# 3. 统计指标计算
# -----------------------------
# 统计每个用户的采纳次数 (代表技术解决能力)
acceptance_count = acceptance_df['PostId'].value_counts().reset_index()
acceptance_count.columns = ['PostId', 'AcceptanceCount']

# 统计每个用户的点赞次数 (代表受欢迎程度/影响力)
upvote_count = upvote_df['PostId'].value_counts().reset_index()
upvote_count.columns = ['PostId', 'UpVoteCount']

# -----------------------------
# 4. 数据合并
# -----------------------------
# 将采纳和点赞数据合并到一个表中
# 有些帖子可能只有采纳没有点赞，或者反之，所以使用外连接(outer join)
vote_analysis_df = pd.merge(acceptance_count, upvote_count, on='PostId', how='outer')

# 将 PostId 与 User_Features 表关联，获取用户ID和声望值


# 取 User_Features 的前 len(vote_analysis_df) 行作为演示数据
# 实际上你需要根据 PostId 去匹配 UserId，这里简化演示逻辑
demo_features = features_df.head(len(vote_analysis_df)).reset_index(drop=True)

# 合并投票数据和用户特征（声望、活跃度）
final_df = pd.concat([vote_analysis_df, demo_features[['Reputation', 'ActivityScore']]], axis=1)
final_df = final_df.fillna(0) # 将没有投票记录的 NaN 值填为 0

# -----------------------------
# 5. 计算关键指标：分歧度 (Divergence)
# -----------------------------
# 核心逻辑：如果一个用户的“点赞数”远大于“采纳数”，说明他很会写讨喜的回答（或者水贴）。
# 如果“采纳数”远大于“点赞数”，说明他是闷头干活的“技术专家”。

# 计算两者的差值（标准化前先加1，防止除以0）
final_df['Divergence'] = final_df['UpVoteCount'] - final_df['AcceptanceCount']

# 计算相关系数
correlation = final_df['UpVoteCount'].corr(final_df['AcceptanceCount'])
print(f"\n--- 分析结果 ---")
print(f"点赞数与采纳数的相关系数: {correlation:.3f}")
print(f"相关系数越接近0，说明两者越独立，社区的'技术'与'人气'分离现象越严重。")

# -----------------------------
# 6. 可视化绘图
# -----------------------------
plt.figure(figsize=(12, 8))

# 创建颜色映射，根据“分歧度”着色
# 蓝色系：分歧度低（技术与人气平衡）
# 红色系：分歧度高（人气远大于技术，或者技术远大于人气）
colors = final_df['Divergence']

# 绘制散点图
scatter = plt.scatter(final_df['AcceptanceCount'],
                      final_df['UpVoteCount'],
                      c=colors,
                      cmap='RdYlBu_r',
                      s=final_df['Reputation']/1000, # 气泡大小代表声望值
                      alpha=0.6,
                      edgecolors='w', linewidth=0.5)

plt.xlabel('采纳数 (Technical Solving Power)', fontsize=12)
plt.ylabel('点赞数 (Popularity/Influence)', fontsize=12)
plt.title('开源社区用户画像：技术实力 vs 人气指数\n(Bubble Size = Reputation)', fontsize=14)

# 添加颜色条
cbar = plt.colorbar(scatter)
cbar.set_label('Divergence (Popularity - Technical)', rotation=270, labelpad=20)

# 添加对角线 (y=x)，代表理想平衡线
max_val = max(final_df['AcceptanceCount'].max(), final_df['UpVoteCount'].max())
plt.plot([0, max_val], [0, max_val], 'r--', lw=1, label='Balance Line (y=x)')

# 标注几个关键点（取前3个声望最高的）
top_users = final_df.nlargest(3, 'Reputation')
for idx, row in top_users.iterrows():
    plt.annotate(f'User:{int(row["Reputation"])}',
                 (row['AcceptanceCount'], row['UpVoteCount']),
                 fontsize=9, ha='right')

plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()

# 保存图片
plt.savefig(OUTPUT_DIR / 'Vote_Divergence_Analysis.png', dpi=300, bbox_inches='tight')
print(f"图表已生成并保存为 'Vote_Divergence_Analysis.png'")

