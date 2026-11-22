# -*- coding: utf-8 -*-
# 路径配置：统一从项目根目录的 config.py 读取，避免硬编码 E:\shuju 之类的绝对路径
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import DATA_DIR, OUTPUT_DIR  # noqa: E402

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# 设置中文字体，防止论文图表中中文乱码
plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'sans-serif']
plt.rcParams['axes.unicode_minus'] = False

# 1. 加载数据
df = pd.read_csv(DATA_DIR / 'User_Features.csv')

# 2. 核心算法：计算“声望-活跃度”失衡系数（异常检测逻辑）
# 标准化处理，消除量纲差异
df['Reputation_Z'] = (df['Reputation'] - df['Reputation'].mean()) / df['Reputation'].std()
df['Activity_Z'] = (df['ActivityScore'] - df['ActivityScore'].mean()) / df['ActivityScore'].std()
# 失衡度 = 声望标准分 - 活跃度标准分 (值越大，说明越“名不副实”)
df['Imbalance_Score'] = df['Reputation_Z'] - df['Activity_Z']

# 筛选出 Top 10 的“休眠大神”用于重点标注
top_risk_users = df.sort_values(by='Imbalance_Score', ascending=False).head(10)

# 3. 绘制论文级高清散点图
plt.figure(figsize=(10, 7))

# 绘制所有普通用户（用浅灰色作为背景）
plt.scatter(df['ActivityScore'], df['Reputation'],
            color='lightgray', alpha=0.6, s=30, label='普通用户')

# 重点绘制 Top 10 高风险休眠用户（用醒目的红色表示）
plt.scatter(top_risk_users['ActivityScore'], top_risk_users['Reputation'],
            color='#E74C3C', s=120, edgecolors='black', linewidth=1.5,
            label='潜在休眠专家 (高风险)')

# 4. 给红点加上文字标注（显示用户ID）
for i, row in top_risk_users.iterrows():
    plt.annotate(f"ID: {int(row['UserId'])}",
                 (row['ActivityScore'], row['Reputation']),
                 textcoords="offset points",
                 xytext=(5, 5),  # 文字在点的右上方偏移5个像素
                 ha='left',
                 fontsize=10,
                 fontweight='bold')

# 5. 图表美化与标签
plt.title('社区用户流失风险预警：声望与活跃度失衡分析', fontsize=16, pad=20)
plt.xlabel('用户活跃度得分 (Activity Score)', fontsize=12)
plt.ylabel('用户声望值 (Reputation)', fontsize=12)
plt.grid(True, linestyle='--', alpha=0.5)
plt.legend(loc='upper right', fontsize=11)

# 6. 保存图片到本地（方便直接插入论文）
plt.savefig(OUTPUT_DIR / 'churn_risk_scatter.png', dpi=300, bbox_inches='tight')
print("✅ 图表已生成并保存为 churn_risk_scatter.png")

# 在屏幕上显示图表
plt.show()

# 7. 在控制台打印出 Top 10 的具体数据，方便你写论文时引用
print("\n📋 社区休眠专家（高声望低活跃）排行榜 Top 10：")
print(top_risk_users[['UserId', 'Reputation', 'ActivityScore', 'Imbalance_Score']])