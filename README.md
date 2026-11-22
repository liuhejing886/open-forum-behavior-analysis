# 开源论坛活跃用户行为分析及其可视化

**用 1 个月、4.4 万条交互数据，给一个技术社区做一次「体检」：谁在贡献、结构健不健康、谁快要流失。**

![Python](https://img.shields.io/badge/Python-3.10-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-2.3-150458?logo=pandas&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.7-F7931E?logo=scikitlearn&logoColor=white)
![NetworkX](https://img.shields.io/badge/NetworkX-3.4-2C6EAF)
![Streamlit](https://img.shields.io/badge/Streamlit-1.57-FF4B4B?logo=streamlit&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-3DA639)

![仪表盘预览](figures/dashboard.png)

## 这个项目做了什么

Stack Exchange 的完整数据转储有几十 GB，个人电脑根本跑不动。所以第一步不是建模，而是**设计一套能落地的抽样方案**：时间上截取 2023 年 1 月，用户上按贡献度（回答 > 10 条或提问 > 20 条，且总得分 > 0）筛选，并用 `iterparse` 流式解析几个 GB 的 XML，把数据压到 **1,511 名活跃用户、43,903 条交互记录**——既保留代表性，又能在 16 GB 内存的笔记本上算完。

在此基础上回答三个运营层面的问题：

| 问题 | 做法 | 结论 |
| --- | --- | --- |
| 社区靠谁撑着？ | 设计「活跃度 / 影响力 / 专业度」三维指标 + K-Means 聚类 | 前 20% 用户贡献 **51.19%** 的优质内容；用户呈金字塔结构 |
| 社区结构健康吗？ | NetworkX 构建回答关系有向图，算密度、路径、中心性 | 典型**核心—边缘 + 小世界**，信息依赖少数节点中转 |
| 谁最可能流失？ | 声望与活跃度的标准化差值（失衡系数） | Top 10「休眠专家」声望合计约 **970 万**，占样本 12% |

还有一个反直觉的发现：**点赞数与采纳数相关系数只有 −0.075**——技术强和有人气在这个社区里几乎是两回事。

## 关键数字

| 指标 | 结果 |
| --- | --- |
| 样本规模 | 1,511 名活跃用户 / 43,903 条交互记录 |
| 活跃度分布 | 右偏，约 66.7% 用户集中在低活跃区间（2.0–2.5） |
| 帕累托验证 | 前 20% 核心用户贡献 51.19% 的高质量内容 |
| 社交网络 | 444 节点 / 476 边；密度 0.00242；平均路径 10.29；直径 22；聚类系数 0.0285 |
| 用户分层 | 潜水员 1,008｜活跃参与者 406｜意见领袖 57｜核心贡献者 40 |
| 流失风险 | Top 10 休眠专家声望合计约 970 万，约占样本 12% |
| 投票反馈 | 65,104 条（采纳 18,793 / 点赞 46,311），赞成率均值 0.314，反馈环境偏审慎 |
| 技术 vs 人气 | 相关系数 −0.075，「技术—人气」二元分化 |

## 仪表盘

Streamlit 单页应用，6 个模块，侧边栏可按用户类型和活跃度区间实时下钻：

1. 社区健康概览（投票构成 + 声望分布）
2. 用户画像（活跃度 × 声望散点，气泡大小 = 发帖数，颜色 = 用户类型）
3. 交互网络图谱（力导向布局，节点大小 = 活跃度）
4. 聚类与拓扑（K-Means 四类散点 + 全局网络拓扑）
5. 流失风险预警（失衡系数 Top 10 标注）
6. 社区画像（技术实力 vs 人气指数，气泡 = 声望）

```bash
streamlit run src/05_dashboard/app.py
```

## 快速开始

```bash
python -m venv venv
venv\Scripts\activate            # macOS / Linux: source venv/bin/activate
pip install -r requirements.txt

# 一键复现论文全部结果（图表输出到 outputs/）
python src/02_feature_analysis/01_dataset_stats.py
python src/02_feature_analysis/02_activity_distribution.py
python src/03_clustering_profiling/01_kmeans_clustering.py
python src/03_clustering_profiling/02_churn_risk.py
python src/03_clustering_profiling/03_vote_divergence.py
python src/03_clustering_profiling/04_vote_pattern_label.py
python src/04_network_analysis/01_build_network.py
```

`data/` 已包含论文使用的全部处理后数据，无需下载原始 XML 即可跑通分析。要指向别处的数据，用环境变量：

```bash
set BISHE_DATA_DIR=E:\shuju
set BISHE_OUTPUT_DIR=E:\shuju_out
```

## 目录结构

```
src/
├── 01_data_preprocess/      # 第3章：贡献度筛选、Users.xml / Votes.xml 流式解析
├── 02_feature_analysis/     # 4.3–4.4：描述性统计、帕累托验证
├── 03_clustering_profiling/ # 4.6–4.9：K-Means、流失风险、技术vs人气、投票模式
├── 04_network_analysis/     # 4.5：交互网络构建与中心性
└── 05_dashboard/            # 第5章：Streamlit 仪表盘
data/      # 处理后数据集（见 data/README.md）
docs/      # 论文 DOCX / PDF
figures/   # 论文插图与看板截图
outputs/   # 运行时生成的图表
```

## 方法与实现要点

<details>
<summary>展开看细节</summary>

**抽样（时空双重）**：按 `CreationDate` 截取 2023-01 全月；再统计每人提问/回答数与总得分，保留「回答 > 10 或提问 > 20 且总得分 > 0」的用户。Votes.xml 约 2.4 亿行，用 `xml.etree.ElementTree.iterparse` 边读边丢，只保留命中 PostId 的点赞（2）与采纳（1）记录。

**活跃度**：`Activity = 0.7 × log10(PostsCount + 1) + 0.3 × Regularity`。对数变换压头部效应，`Regularity` 取发帖时间间隔标准差的倒数，用来奖励「发得不多但很稳」的用户。

**影响力**：采纳率、获赞数、PageRank 三者结合，兼顾内容质量与网络结构位置。

**网络**：回答者 → 提问者的有向边（用 `ParentId` 回连问题），只保留唯一交互。密度、平均路径、直径、聚类系数、度/介数/PageRank 中心性一次算齐。

**聚类**：`ActivityScore`、`TotalScore`、`PageRank`、`Reputation` 标准化后 PCA 降到二维，K-Means（K=4），再按簇内 TotalScore 从高到低命名四类用户。

**投票模式**：以 PostId 关联帖子与投票，按用户聚合赞成率/反对率，阈值（≥0.5 正向 / ≥0.2 争议）打标签。

</details>

## 已知限制与后续计划

- `User_Features.csv`（活跃度、Regularity、PageRank 等）由特征工程脚本生成，该脚本暂未入库，仓库直接提供其产物；下一步补齐，使链路可以从原始 XML 端到端重跑。
- 4.8 节图表的气泡大小（声望）目前按样本近似映射，严格做法是先 `PostId → UserId` 关联再取声望，重算后相关系数可能微调。
- 计划部署 Streamlit Community Cloud 提供在线 Demo。

## 作者

[@liuhejing886](https://github.com/liuhejing886) — 数据分析 / BI 方向，欢迎 issue 交流。

论文全文见 [docs/](docs/)（已脱敏：去除封面姓名、学号、导师与院校信息及致谢）。

## 许可

- 代码：[MIT](LICENSE)
- 数据：Stack Exchange 数据转储，遵循 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)，来源见 [NOTICE](NOTICE)。
