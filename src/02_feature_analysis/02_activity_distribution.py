# -*- coding: utf-8 -*-
# 路径配置：统一从项目根目录的 config.py 读取，避免硬编码 E:\shuju 之类的绝对路径
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import DATA_DIR, OUTPUT_DIR  # noqa: E402

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

# 设置绘图风格
sns.set(style="whitegrid")
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

print("正在加载最终数据集...")
df = pd.read_csv(DATA_DIR / 'Final_Thesis_Dataset.csv')

# ==========================================
# 1. 计算用户活跃度与质量指标
# ==========================================
# 活跃度：每个用户的发帖数量
user_activity = df.groupby('UserId').size().reset_index(name='PostCount')

# 质量贡献：每个用户获得的总得分 (Score)
# 注意：这里假设 Score 越高代表内容质量越高
user_quality = df.groupby('UserId')['Score'].sum().reset_index(name='TotalScore')

# 合并数据
user_stats = user_activity.merge(user_quality, on='UserId')

# ==========================================
# 2. 帕累托分析 (二八定律验证)
# ==========================================
print("正在计算核心用户贡献占比...")

# 按发帖量降序排列，找出最活跃的用户
user_stats_sorted = user_stats.sort_values('PostCount', ascending=False)

# 计算总用户数
total_users = len(user_stats_sorted)

# 定义核心用户比例 (通常取 20%)
core_ratio = 0.20
core_user_count = int(total_users * core_ratio)

# 获取前 20% 核心用户的数据
core_users = user_stats_sorted.head(core_user_count)

# 计算核心用户的发帖总量和得分总量
core_posts_sum = core_users['PostCount'].sum()
core_score_sum = core_users['TotalScore'].sum()

# 计算总发帖量和总得分
total_posts_sum = user_stats['PostCount'].sum()
total_score_sum = user_stats['TotalScore'].sum()

# 计算占比
post_contribution_ratio = core_posts_sum / total_posts_sum
score_contribution_ratio = core_score_sum / total_score_sum

print(f"✅ 核心用户数 (前{int(core_ratio*100)}%): {core_user_count} 人")
print(f"   - 发帖量占比: {post_contribution_ratio:.2%}")
print(f"   - 质量得分占比: {score_contribution_ratio:.2%}")

# ==========================================
# 3. 生成填空答案
# ==========================================
print("\n" + "="*50)
print("📝 论文填空参考文本：")
print("="*50)
# 这里我们使用“质量得分”来代表“高质量内容”
print(f"绘制用户活跃度直方图。实验结果验证了 [帕累托法则（二八定律）]：约 [{int(core_ratio*100)}]% 的核心用户贡献了超过 [{score_contribution_ratio:.0f}]% 的高质量内容。")
print("="*50)

# ==========================================
# 4. 绘制用户活跃度直方图
# ==========================================
plt.figure(figsize=(10, 6))

# 绘制直方图
# bins=50 表示分50组，可以根据数据分布调整
sns.histplot(user_stats['PostCount'], bins=50, kde=True, color='skyblue', edgecolor='black', alpha=0.7)

plt.title("用户活跃度分布直方图 (发帖数量)", fontsize=16)
plt.xlabel("发帖数量", fontsize=12)
plt.ylabel("用户频数", fontsize=12)

# 添加一条平均线
plt.axvline(user_stats['PostCount'].mean(), color='red', linestyle='dashed', linewidth=1, label=f'均值: {user_stats["PostCount"].mean():.1f}')
plt.legend()

plt.grid(True, linestyle='--', alpha=0.7)
plt.tight_layout()

plt.savefig(OUTPUT_DIR / 'User_Activity_Histogram.png', dpi=300)
print("直方图已保存至 User_Activity_Histogram.png")
plt.show()