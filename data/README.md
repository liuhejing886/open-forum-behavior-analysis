# 数据说明

本目录存放论文使用的**处理后数据**与中间结果，约 7 MB，可直接运行 `src/` 下的分析脚本。

## 文件清单

| 文件 | 行数 | 字段 | 生成脚本 / 用途 |
| --- | --- | --- | --- |
| `Final_Thesis_Dataset.csv` | 43,903 | PostId, PostTypeId, UserId, CreationDate, Score, ViewCount, AnswerCount, CommentCount, ParentId | 核心数据集，由 `01_filter_active_users.py` 生成 |
| `Processed_Users.csv` | 1,511 | UserId, Reputation, CreationDate, Views, UpVotes, DownVotes | 活跃用户属性，由 `02_extract_users.py` 从 Users.xml 提取 |
| `Processed_Votes.csv` | 65,104 | PostId, VoteTypeId | 点赞（2）与采纳（1）记录，由 `03_extract_votes.py` 从 Votes.xml 提取 |
| `User_Features.csv` | 1,511 | UserId, PostsCount, Regularity, ActivityScore, TotalScore, TotalUpVotes, AdoptionRate, PageRank, Reputation | 用户特征表，聚类与画像分析的输入（特征工程产物） |
| `User_Features_With_Cluster.csv` | 1,511 | 上述字段 + Cluster, UserType | 加入 K-Means 聚类标签，由 `01_kmeans_clustering.py` 生成 |
| `User_Centrality.csv` | 444 | UserId, InDegree, OutDegree, Betweenness, PageRank | 网络中心性指标，由 `01_build_network.py` 生成 |

> `Final_Thesis_Dataset_With_User_Labels.csv`（投票模式标签，43,903 行）由 `04_vote_pattern_label.py` 运行时生成，不入库。

字段含义：

- `PostTypeId`：1 表示提问，2 表示回答。
- `ParentId`：回答所对应问题的 PostId，用于构建"回答者 → 提问者"的交互网络。
- `VoteTypeId`：1 表示采纳（Accept），2 表示点赞（UpVote）。
- `ActivityScore`：活跃度得分，`0.7 × log10(PostsCount + 1) + 0.3 × Regularity`。
- `Regularity`：发帖时间分布标准差的倒数，衡量参与的持续性。

## 原始数据（未入库）

原始 Stack Exchange 数据转储体积达数十 GB，不纳入版本库。如需从零复现：

1. 从 <https://archive.org/details/stackexchange> 下载对应站点的 `Posts.xml`、`Users.xml`、`Votes.xml`。
2. 用 `xml.etree.ElementTree.iterparse` 流式解析 `Posts.xml`，按 `CreationDate` 截取 2023-01-01 至 2023-01-31，得到 `Sampled_Posts_202301.csv`（该前置抽取脚本未随仓库提供）。
3. 依次运行 `src/01_data_preprocess/` 下的三个脚本（`01_filter_active_users.py` 读取 `Sampled_Posts_202301.csv`）。

将上述 XML 或其他数据目录通过环境变量指向即可：

```bash
set BISHE_DATA_DIR=E:\shuju
```

## 数据许可

Stack Exchange 数据转储遵循 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 许可协议，使用时请保留来源署名。
