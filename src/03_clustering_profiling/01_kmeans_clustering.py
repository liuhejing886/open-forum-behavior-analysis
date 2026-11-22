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
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
    
# 设置绘图风格
sns.set(style="whitegrid")
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

print("正在加载特征数据...")
df = pd.read_csv(DATA_DIR / 'User_Features.csv')

# ==========================================
# 1. 特征选择与预处理
# ==========================================
features = ['ActivityScore', 'TotalScore', 'PageRank', 'Reputation']
X = df[features].values

# 标准化
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# ==========================================
# 2. 先进行 PCA 降维，再聚类
# ==========================================
pca = PCA(n_components=2)
X_pca = pca.fit_transform(X_scaled)

print("正在训练 K-Means 模型 (K=4)...")
kmeans = KMeans(n_clusters=4, random_state=42, n_init=10)
df['Cluster'] = kmeans.fit_predict(X_pca)

# ==========================================
# 3. 结果分析与智能命名
# ==========================================
# 计算每个簇在原始特征上的均值
cluster_centers_original = df.groupby('Cluster')[features].mean()
print("\n--- 各簇在原始特征上的均值 ---")
print(cluster_centers_original)

# 根据总分(TotalScore)高低进行排序
# sorted_clusters 是一个包含 Cluster ID 的列表，按影响力从高到低排列
sorted_clusters = cluster_centers_original['TotalScore'].sort_values(ascending=False).index.tolist()

label_map = {}

# --- 修复部分：使用循环逐个赋值 ---
# 定义标签列表，顺序对应：最高分 -> 最低分
label_names = ["意见领袖", "核心贡献者", "活跃参与者", "潜水员"]

for i, cluster_id in enumerate(sorted_clusters):
    # 如果 K=4，直接对应上面的 label_names
    # 如果 K 改变，这里会自动适配，或者你可以手动指定
    if i < len(label_names):
        label_map[cluster_id] = label_names[i]
    else:
        label_map[cluster_id] = f"其他群体{i}"

# 应用标签到主数据表
df['UserType'] = df['Cluster'].map(label_map)

# ==========================================
# 4. 可视化
# ==========================================
plt.figure(figsize=(10, 8))

scatter = sns.scatterplot(
    x=X_pca[:, 0],
    y=X_pca[:, 1],
    hue=df['UserType'],
    palette='viridis',
    alpha=0.7,
    s=80,
    legend='full'
)

plt.title("用户群体聚类分布 (K=4)", fontsize=16)
plt.xlabel("主成分 1 (影响力)", fontsize=12)
plt.ylabel("主成分 2 (活跃度)", fontsize=12)
plt.legend(title="用户类型", bbox_to_anchor=(1.05, 1), loc='upper left')
plt.grid(True, linestyle='--', alpha=0.7)

plt.tight_layout()
plt.savefig(OUTPUT_DIR / 'Cluster_Result_K4.png', dpi=300)
print("图表已保存。")
plt.show()

# 打印各类别人数
print("\n--- 各类别人数统计 ---")
print(df['UserType'].value_counts())

# 保存带标签的数据
df.to_csv(DATA_DIR / 'User_Features_With_Cluster.csv', index=False)