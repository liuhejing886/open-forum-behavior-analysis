# -*- coding: utf-8 -*-
# 路径配置：统一从项目根目录的 config.py 读取，避免硬编码 E:\shuju 之类的绝对路径
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import DATA_DIR, OUTPUT_DIR  # noqa: E402

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import networkx as nx
import warnings

warnings.filterwarnings("ignore") # 忽略一些网络计算时的警告

# 设置绘图风格
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

print("正在加载数据并构建网络...")
df = pd.read_csv(DATA_DIR / 'Final_Thesis_Dataset.csv')

# ==========================================
# 1. 构建社交网络图
# ==========================================
# 我们构建一个“回答网络”：边从“回答者”指向“提问者”
# 这代表了知识流动的方向：回答者 -> 帮助 -> 提问者

G = nx.DiGraph() # 创建有向图

# 筛选出回答数据 (PostTypeId == 2)
# 注意：回答的 ParentId 对应问题的 PostId
answers = df[df['PostTypeId'] == 2][['UserId', 'ParentId']].copy()
answers.rename(columns={'UserId': 'AnswererId', 'ParentId': 'QuestionPostId'}, inplace=True)

# 获取问题数据，将 PostId 映射回 提问者 UserId
questions = df[df['PostTypeId'] == 1][['PostId', 'UserId']].copy()
questions.rename(columns={'PostId': 'QuestionPostId', 'UserId': 'QuestionerId'}, inplace=True)

# 合并数据，得到 回答者 -> 提问者 的边
edges = answers.merge(questions, on='QuestionPostId')

# 添加边到图中
# 为了简化计算，我们这里只添加唯一的边（存在交互即可），或者可以加权重
for _, row in edges.iterrows():
    if not G.has_edge(row['AnswererId'], row['QuestionerId']):
        G.add_edge(row['AnswererId'], row['QuestionerId'])

# ==========================================
# 2. 计算全局网络指标 (论文 5.2 核心数据)
# ==========================================
print("\n--- 社交网络全局指标 ---")

# A. 节点数与边数
num_nodes = G.number_of_nodes()
num_edges = G.number_of_edges()
print(f"网络节点数 (用户): {num_nodes}")
print(f"网络边数 (交互): {num_edges}")

# B. 网络密度 (Density)
# 范围 0-1，越接近1表示联系越紧密
density = nx.density(G)
print(f"网络密度: {density:.5f}")

# C. 平均路径长度 & 直径
# 仅计算弱连通分量（因为是有向图，可能不连通）
# 如果图太大，计算全图平均路径长度会非常慢，这里我们只计算最大的连通子图
largest_cc = max(nx.weakly_connected_components(G), key=len)
subgraph = G.subgraph(largest_cc).copy()

# 转为无向图计算路径长度（通常SNA分析中看可达性）
undirected_sub = subgraph.to_undirected()
avg_path_length = nx.average_shortest_path_length(undirected_sub)
diameter = nx.diameter(undirected_sub)

print(f"最大连通子图平均路径长度: {avg_path_length:.2f}")
print(f"网络直径: {diameter}")

# D. 平均聚类系数 (Clustering Coefficient)
# 衡量“朋友的朋友也是朋友”的程度
# 对于有向图，networkx使用一种特定的定义
avg_clustering = nx.average_clustering(G.to_undirected())
print(f"平均聚类系数: {avg_clustering:.4f}")

# ==========================================
# 3. 计算节点中心性 (识别关键节点)
# ==========================================
print("\n正在计算节点中心性...")

# A. 度中心性 (Degree Centrality)
# 入度：被多少人回答（代表受欢迎/求助）
# 出度：回答了多少人（代表活跃/助人）
in_degree = nx.in_degree_centrality(G)
out_degree = nx.out_degree_centrality(G)

# B. 介数中心性 (Betweenness Centrality)
# 衡量节点作为“桥梁”的程度
betweenness = nx.betweenness_centrality(G)

# C. 页面排名 (PageRank)
# 综合衡量影响力
pagerank = nx.pagerank(G)

# 将指标合并到一个 DataFrame 以便分析
centrality_df = pd.DataFrame({
    'UserId': list(G.nodes()),
    'InDegree': [in_degree[n] for n in G.nodes()],
    'OutDegree': [out_degree[n] for n in G.nodes()],
    'Betweenness': [betweenness[n] for n in G.nodes()],
    'PageRank': [pagerank[n] for n in G.nodes()]
})

# 找出 Top 5 关键节点
top_influencers = centrality_df.sort_values('PageRank', ascending=False).head(5)
print("\n--- Top 5 核心意见领袖 (按PageRank) ---")
print(top_influencers)
# ==========================================
# 4. 可视化网络拓扑结构 (已修复 Colorbar 报错)
# ==========================================
print("\n正在生成网络拓扑图 (这可能需要一点时间)...")

# 创建画布
fig = plt.figure(figsize=(14, 12))
ax = fig.add_subplot(111) # 显式创建一个 Axes 对象

# 使用 Spring 布局算法
# k参数控制节点间距，iterations控制布局优化次数
# seed=42 保证每次生成的图形位置一致
pos = nx.spring_layout(G, k=0.15, iterations=20, seed=42)

# 准备节点属性
node_sizes = [pagerank[n] * 50000 for n in G.nodes()] # 放大节点以便观察
node_colors = [in_degree[n] for n in G.nodes()]

# 绘制节点
# 注意：这里传入了 ax=ax
nx.draw_networkx_nodes(G, pos, ax=ax, node_size=node_sizes, node_color=node_colors, cmap=plt.cm.Blues, alpha=0.8)

# 绘制边
nx.draw_networkx_edges(G, pos, ax=ax, edge_color='gray', alpha=0.1, width=0.5)

# 设置标题
ax.set_title("社区用户交互网络拓扑图\n(节点大小=影响力, 颜色深浅=被求助次数)", fontsize=16)
ax.axis('off') # 关闭坐标轴

# --- 修复核心：手动创建颜色条坐标轴 ---
# 方法：使用 mpl_toolkits.axes_grid1 来精确控制颜色条的位置
from mpl_toolkits.axes_grid1 import make_axes_locatable

divider = make_axes_locatable(ax)
cax = divider.append_axes("right", size="5%", pad=0.05) # 在主图右侧创建一个占 5% 宽度的轴

# 创建颜色条，并指定 cax
sm = plt.cm.ScalarMappable(cmap=plt.cm.Blues, norm=plt.Normalize(vmin=min(node_colors), vmax=max(node_colors)))
sm.set_array([])
cbar = plt.colorbar(sm, cax=cax, label='入度中心性 (被求助频率)') # 将颜色条绑定到 cax

plt.tight_layout()
plt.savefig(OUTPUT_DIR / 'Network_Topology.png', dpi=300)
print("拓扑图已保存至 Network_Topology.png")
plt.show()

# 保存中心性数据，供后续分析
centrality_df.to_csv(DATA_DIR / 'User_Centrality.csv', index=False)
print("中心性数据已保存。")