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
from scipy.stats import skew

# 设置绘图风格
sns.set(style="whitegrid")
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

print("正在加载最终数据集...")
# 读取你之前生成的最终论文数据集
df = pd.read_csv(DATA_DIR / 'Final_Thesis_Dataset.csv')
# 统一 PostTypeId 为字符串，避免与 '1'/'2' 比较时因整数类型匹配失败
df['PostTypeId'] = df['PostTypeId'].astype(str)

# ==========================================
# 1. 基础统计量计算
# ==========================================
# 用户总数 (去重)
user_count = df['UserId'].nunique()

# 交互记录总数 (总行数)
interaction_count = len(df)

# 问题与回答数量
question_count = len(df[df['PostTypeId'] == '1'])
answer_count = len(df[df['PostTypeId'] == '2'])

print(f"✅ 用户总数: {user_count}")
print(f"✅ 交互记录总数: {interaction_count}")
print(f"   - 其中提问数: {question_count}")
print(f"   - 其中回答数: {answer_count}")

# ==========================================
# 2. 发帖时间分布分析
# ==========================================
print("\n正在分析时间分布...")

# 转换时间列为 datetime 对象
df['CreationDate'] = pd.to_datetime(df['CreationDate'])

# 提取日期部分（忽略具体时分秒，只看哪一天发的）
df['DateOnly'] = df['CreationDate'].dt.date

# 按日期统计发帖量
daily_posts = df.groupby('DateOnly').size()

# 计算统计指标
mean_date_count = daily_posts.mean()
median_date_count = daily_posts.median()
std_date_count = daily_posts.std()

# 计算偏度 (Skewness)
# 偏度 > 0: 右偏 (长尾在右，大部分数据集中在左侧/低值区)
# 偏度 < 0: 左偏 (长尾在左，大部分数据集中在右侧/高值区)
# 偏度 ≈ 0: 正态分布
skewness_val = skew(daily_posts)

print(f"   日均发帖量: {mean_date_count:.2f}")
print(f"   发帖量中位数: {median_date_count:.2f}")
print(f"   偏度 (Skewness): {skewness_val:.2f}")

# 根据偏度生成描述性文字
time_distribution_desc = ""
if abs(skewness_val) < 0.5:
    time_distribution_desc = "近似正态分布"
elif skewness_val > 0.5:
    time_distribution_desc = "显著的右偏分布（即大部分日期的发帖量低于平均水平，少数日期出现发帖高峰）"
else:
    time_distribution_desc = "左偏分布"

# ==========================================
# 3. 生成填空答案
# ==========================================
print("\n" + "="*50)
print("📝 论文填空参考文本：")
print("="*50)
print(f"对抽样后的数据集进行描述性统计分析。结果显示，处理后的数据集共包含 [{user_count}] 名用户，产生了 [{interaction_count}] 条交互记录。发帖时间分布呈现出 [{time_distribution_desc}]。")
print("="*50)

# ==========================================
# 4. 可视化：发帖时间趋势图
# ==========================================
plt.figure(figsize=(12, 6))
plt.plot(daily_posts.index, daily_posts.values, linestyle='-', linewidth=1, color='#1f77b4')
plt.title("每日交互记录数量趋势图", fontsize=16)
plt.xlabel("日期", fontsize=12)
plt.ylabel("数量", fontsize=12)
plt.grid(True, linestyle='--', alpha=0.7)

# 旋转X轴日期标签以防重叠
plt.xticks(rotation=45)
plt.tight_layout()

plt.savefig(OUTPUT_DIR / 'Time_Distribution.png', dpi=300)
print("趋势图已保存至 Time_Distribution.png")
plt.show()