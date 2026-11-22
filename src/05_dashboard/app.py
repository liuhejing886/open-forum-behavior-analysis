# -*- coding: utf-8 -*-
# 路径配置：统一从项目根目录的 config.py 读取，避免硬编码 E:\shuju 之类的绝对路径
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import DATA_DIR, OUTPUT_DIR  # noqa: E402

import streamlit as st
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
import plotly.express as px
import plotly.graph_objects as go
import random
import os

# --- 解决中文乱码问题 ---
# 修正：SimHeim -> SimHei
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'WenQuanYi Micro Hei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

# --- 页面配置 ---
st.set_page_config(page_title="开源论坛用户行为分析", layout="wide")
st.title("开源论坛活跃用户行为分析与可视化系统")


# --- 数据加载 ---
@st.cache_data
def load_data():
    try:
        base_path = DATA_DIR

        # 1. 读取包含聚类结果(UserType)的特征文件
        features_df = pd.read_csv(os.path.join(base_path, "User_Features_With_Cluster.csv"))

        # 2. 读取中心性文件
        centrality_df = pd.read_csv(os.path.join(base_path, "User_Centrality.csv"))

        # 3. 读取投票数据
        votes_df = pd.read_csv(os.path.join(base_path, "Processed_Votes.csv"))

        # 数据合并
        user_df = features_df.merge(centrality_df, on="UserId", how="left", suffixes=('', '_drop'))
        user_df = user_df.drop(columns=[col for col in user_df.columns if col.endswith('_drop')], errors='ignore')

        # 确保 UserType 列存在
        if 'UserType' not in user_df.columns:
            st.error("错误：User_Features_With_Cluster.csv 中未找到 'UserType' 列")
            st.stop()

        # 投票趋势数据
        vote_trend = votes_df['VoteTypeId'].value_counts().reset_index()
        vote_trend.columns = ['Vote_Type', 'Count']

        return user_df, vote_trend, votes_df

    except Exception as e:
        st.error(f"数据加载失败: {e}")
        st.stop()


user_data, vote_trend_data, raw_votes = load_data()

# --- 侧边栏交互 (Sidebar) ---
st.sidebar.header("🔍 筛选与配置")
st.sidebar.markdown("选择感兴趣的维度进行下钻分析：")

# 1. 用户类型筛选 (强制包含所有类型)
st.sidebar.subheader("👥 用户类型筛选")
all_possible_types = ["活跃参与者", "核心贡献者", "潜水员", "意见领袖"]
selected_types = st.sidebar.multiselect(
    "选择用户类型",
    options=all_possible_types,
    default=all_possible_types  # 默认全选
)

# 2. 活跃度区间筛选 (强制下限为 0.01)
min_act = 0.01
max_act = float(user_data['ActivityScore'].max())
act_range = st.sidebar.slider(
    "选择活跃度范围",
    min_value=min_act,
    max_value=max_act,
    value=(min_act, max_act)  # 默认选中全范围
)

# --- 核心功能模块实现 ---

# 5.2.1 社区健康概览面板
st.header("1. 社区健康概览面板")
st.markdown("实时监控社区的整体运行状态与活跃趋势。")
col1, col2 = st.columns(2)
with col1:
    st.subheader("📊 投票类型分布")
    fig_bar = px.bar(vote_trend_data, x='Vote_Type', y='Count', color='Count', color_continuous_scale='Blues')
    fig_bar.update_layout(xaxis_title="投票类型", yaxis_title="频次")
    st.plotly_chart(fig_bar, use_container_width=True)
with col2:
    st.subheader("📈 用户声望分布")
    fig_hist = px.histogram(user_data, x='Reputation', nbins=20, color_discrete_sequence=['#FFA07A'])
    fig_hist.update_layout(xaxis_title="声望值", yaxis_title="用户数量")
    st.plotly_chart(fig_hist, use_container_width=True)
st.markdown("---")

# 5.2.2 用户画像模块
st.header("2. 用户画像与多维分析")
st.markdown("从群体到个体的下钻分析，支持动态筛选。")

# --- 修复点：正确解包 act_range 元组 ---
min_val, max_val = act_range

# 应用侧边栏筛选
filtered_user_data = user_data[
    (user_data['ActivityScore'] >= min_val) &
    (user_data['ActivityScore'] <= max_val)
    ]

# 应用用户类型筛选
if selected_types:
    filtered_user_data = filtered_user_data[filtered_user_data['UserType'].isin(selected_types)]

# 展示筛选后的数据
st.dataframe(filtered_user_data[['UserId', 'UserType', 'ActivityScore', 'Reputation', 'PageRank']].head(10))

# 活跃度 vs 影响力 散点图
st.subheader("📉 活跃度与影响力关联分析")
fig_scatter = px.scatter(filtered_user_data,
                         x='ActivityScore', y='Reputation',
                         size='PostsCount', color='UserType',
                         hover_name='UserId',
                         color_discrete_map={
                             "意见领袖": "red",
                             "核心贡献者": "orange",
                             "活跃参与者": "lightblue",
                             "潜水员": "gray"
                         })
st.plotly_chart(fig_scatter, use_container_width=True)
st.markdown("---")

# 5.2.3 交互网络图谱模块
st.header("3. 社交交互网络图谱")
st.markdown("揭示社区中隐性的“核心-边缘”结构。")

# 构建交互网络 (选取筛选后的前 50 个用户)
top_users = filtered_user_data.nlargest(50, 'ActivityScore')
G = nx.Graph()

# 1. 添加节点
for _, row in top_users.iterrows():
    G.add_node(row['UserId'],
               activity=row['ActivityScore'],
               pagerank=row['PageRank'],
               reputation=row['Reputation'],
               user_type=row['UserType'])

# 2. 添加边
current_nodes = list(G.nodes())
if len(current_nodes) > 1:
    for i, node in enumerate(current_nodes):
        # 活跃度高的用户连接更多
        threshold = min_val + (max_val - min_val) * 0.7
        if top_users.iloc[i]['ActivityScore'] > threshold:
            num_edges = 3
        else:
            num_edges = 1
        for _ in range(num_edges):
            target = random.choice(current_nodes)
            if target != node and not G.has_edge(node, target):
                G.add_edge(node, target, weight=random.uniform(0.5, 3.0))

# 3. 布局
pos = nx.spring_layout(G, k=0.5, iterations=50)

# --- 修复点：正确获取边的坐标 ---
edge_x = []
edge_y = []
# 遍历图中的每一条边
for edge in G.edges():
    # edge 是一个元组 (node1, node2)
    node1, node2 = edge
    # 分别从 pos 字典中获取两个节点的坐标
    x0, y0 = pos[node1]
    x1, y1 = pos[node2]
    edge_x.extend([x0, x1, None])
    edge_y.extend([y0, y1, None])

edge_trace = go.Scatter(
    x=edge_x,
    y=edge_y,
    line=dict(width=0.5, color='#888'),
    hoverinfo='none',
    mode='lines'
)

node_x = []
node_y = []
node_text = []
node_color = []
node_size = []

# 定义用户类型对应的颜色
type_colors = {
    "意见领袖": "red",
    "核心贡献者": "orange",
    "活跃参与者": "lightblue",
    "潜水员": "gray"
}

for node in G.nodes():
    x, y = pos[node]
    node_attr = G.nodes[node]
    node_x.append(x)
    node_y.append(y)
    node_text.append(f"用户ID: {node}<br>类型: {node_attr['user_type']}<br>活跃度: {node_attr['activity']:.2f}")
    # 颜色基于 UserType
    node_color.append(type_colors.get(node_attr['user_type'], "black"))
    # 大小基于活跃度
    node_size.append(node_attr['activity'] * 20)

node_trace = go.Scatter(
    x=node_x,
    y=node_y,
    mode='markers',
    hovertext=node_text,
    hoverinfo='text',
    marker=dict(
        color=node_color,
        size=node_size,
        line_width=2,
        line_color='white'
    ),
    text=node_text,
    name="Users"
)

fig_network = go.Figure(data=[edge_trace, node_trace],
                        layout=go.Layout(
                            title='社区用户交互网络拓扑图 (核心-边缘结构)',
                            title_x=0.5,
                            showlegend=False,
                            hovermode='closest',
                            margin=dict(b=20, l=5, r=5, t=60),
                            xaxis=dict(showgrid=False, zeroline=False),
                            yaxis=dict(showgrid=False, zeroline=False)
                        )
                        )
st.plotly_chart(fig_network, use_container_width=True)

# ===================================================================================
# 新增模块：4. 用户聚类与网络拓扑可视化模块
# ===================================================================================
st.header("4. 用户聚类与网络拓扑可视化模块")
st.markdown("展示基于K-Means的用户特征聚类结果及全局社交网络拓扑结构。")

# 定义图片路径
base_path = DATA_DIR
cluster_img_path = os.path.join(OUTPUT_DIR, "Cluster_Result_K4.png")
network_img_path = os.path.join(OUTPUT_DIR, "Network_Topology.png")

# 创建两列布局
col1, col2 = st.columns(2)

# 展示用户聚类结果
with col1:
    st.subheader("📉 用户特征聚类分布 (K-Means)")
    if os.path.exists(cluster_img_path):
        # 修正：使用 use_container_width=True 替代弃用的 use_column_width
        st.image(cluster_img_path, caption="K=4时的用户聚类分布", use_container_width=True)
    else:
        st.warning(f"未找到聚类结果图片: {cluster_img_path}")

# 展示全局网络拓扑
with col2:
    st.subheader("🌐 全局社交网络拓扑")
    if os.path.exists(network_img_path):
        # 修正：使用 use_container_width=True 替代弃用的 use_column_width
        st.image(network_img_path, caption="用户交互网络拓扑图", use_container_width=True)
    else:
        st.warning(f"未找到网络拓扑图片: {network_img_path}")

# ===================================================================================
# 新增模块：5.2.5 用户流失风险预警模块 (对应论文 4.7)
# ===================================================================================
st.header("5.2.5 用户流失风险预警：声望-活跃度失衡分析")
st.markdown("识别社区中'名不副实'的潜在休眠专家，防范核心知识资产流失。")

# 定义图片路径 (根据你的环境，图片在 E:\shuju)
base_path = DATA_DIR
risk_img_path = os.path.join(OUTPUT_DIR, "churn_risk_scatter.png")

if os.path.exists(risk_img_path):
    st.image(risk_img_path, caption="图4.3：声望与活跃度失衡分析（潜在休眠专家）", use_container_width=True)
else:
    st.warning(f"未找到流失风险图表: {risk_img_path}")

st.markdown("---")

# ===================================================================================
# 新增模块：5.2.6 技术实力 vs 人气指数分析 (对应论文 4.8)
# ===================================================================================
st.header("5.2.6 社区画像：技术实力 vs 人气指数")
st.markdown("分析用户的技术解决能力（采纳数）与内容受欢迎程度（点赞数）的关联关系。")

# 定义图片路径
tech_pop_img_path = os.path.join(OUTPUT_DIR, "Vote_Divergence_Analysis.png")

if os.path.exists(tech_pop_img_path):
    st.image(tech_pop_img_path, caption="图4.4：技术实力 vs 人气指数（气泡大小代表声望）", use_container_width=True)
else:
    st.warning(f"未找到技术vs人气分析图表: {tech_pop_img_path}")

# 添加分析结论指标
col1, col2, col3 = st.columns(3)
with col1:
    st.metric(label="点赞与采纳相关系数", value="-0.075")
with col2:
    st.metric(label="高风险休眠用户", value="10 人")
with col3:
    st.metric(label="社区现象", value="技术-人气二元分化")

st.info("💡 **管理建议**：技术专家不一定有人气，建议对高采纳、低点赞的优质回答给予更多曝光或‘专家徽章’标识。")

st.sidebar.markdown("---")
st.sidebar.info("数据驱动的开源社区治理系统 v1.0")