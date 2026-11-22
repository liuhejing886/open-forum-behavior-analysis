# -*- coding: utf-8 -*-
# 路径配置：统一从项目根目录的 config.py 读取，避免硬编码 E:\shuju 之类的绝对路径
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import DATA_DIR, OUTPUT_DIR  # noqa: E402

import xml.etree.ElementTree as ET
import pandas as pd
import os


def process_votes_xml(votes_xml_path, final_posts_csv_path, output_csv_path):
    """
    流式处理 Votes.xml，仅保留与最终论文数据集相关的 UpVote 和 Accept 记录
    """
    print("1. 正在加载最终论文数据集的 PostId 列表...")
    # 读取最终筛选好的 Posts 数据
    df_final_posts = pd.read_csv(final_posts_csv_path)

    # 【优化点1】统一数据类型
    # 确保 PostId 是字符串集合，因为 XML 读取出来通常是字符串，这样匹配最快且不出错
    target_post_ids = set(df_final_posts['PostId'].astype(str))

    print(f"   目标 Post 数量: {len(target_post_ids)} 个")

    records = []
    total_count = 0
    valid_count = 0

    # 【优化点2】分块保存设置
    # 防止内存溢出，每收集 10万条 数据就写入一次文件
    BATCH_SIZE = 100000

    print("2. 正在流式解析 Votes.xml (这可能需要几分钟)...")

    # 如果输出文件已存在，先删除，避免追加模式导致数据重复
    if os.path.exists(output_csv_path):
        os.remove(output_csv_path)

    try:
        # 使用 iterparse 进行流式处理
        context = ET.iterparse(votes_xml_path, events=('end',))

        for event, elem in context:
            total_count += 1

            if elem.tag == 'row':
                # 【优化点3】增加容错处理，防止字段缺失
                post_id = elem.get('PostId')
                vote_type_id = elem.get('VoteTypeId')

                # 如果关键字段缺失，直接跳过
                if not post_id or not vote_type_id:
                    elem.clear()
                    continue

                # 核心逻辑：
                # 1. 检查 PostId 是否在我们的目标列表中
                # 2. 检查 VoteType 是否为 2 (UpVote) 或 1 (Accept)
                if post_id in target_post_ids and vote_type_id in ['1', '2']:
                    record = {
                        'PostId': post_id,
                        'VoteTypeId': vote_type_id
                    }
                    records.append(record)
                    valid_count += 1

                    # 【优化点2】分块写入逻辑
                    if len(records) >= BATCH_SIZE:
                        df_temp = pd.DataFrame(records)
                        # mode='a' 表示追加模式，header=True 仅在第一块写入时生效（这里简化处理，每次都写header，最后去重或接受多次header）
                        # 更好的做法是判断文件是否存在，不存在则写header
                        df_temp.to_csv(output_csv_path, mode='a', index=False,
                                       header=not os.path.exists(output_csv_path))
                        records = []  # 清空内存列表

                # 必须清理内存，防止 XML 树无限增长
                elem.clear()

            # 进度打印
            if total_count % 500000 == 0:
                print(f"   已扫描 {total_count} 行投票，筛选出 {valid_count} 条有效记录...")

    except ET.ParseError as e:
        print(f"XML 解析错误: {e}")
    except KeyboardInterrupt:
        print("用户中断")

    # 【优化点2】保存最后剩余的数据
    if records:
        df_temp = pd.DataFrame(records)
        df_temp.to_csv(output_csv_path, mode='a', index=False, header=not os.path.exists(output_csv_path))

    # 最终统计
    if valid_count > 0:
        print(f"\n✅ Votes.xml 处理完成！")
        print(f"   原始扫描行数: {total_count}")
        print(f"   筛选后有效行数: {valid_count}")
        print(f"   文件保存至: {output_csv_path}")

        # 简单的统计
        # 重新读取一小部分来展示类型分布（因为是大文件，这里只统计刚才的变量）
        print(f"\n--- 投票类型统计 ---")
        # 这里简单打印，实际分布需要读取文件，为了速度这里略过详细读取
        print("数据已写入 CSV，请使用 Excel 或 Pandas 查看具体分布。")

        return True
    else:
        print("❌ 未筛选到任何投票数据，请检查 PostId 匹配逻辑。")
        return None


# --- 执行入口 ---
votes_xml_file = DATA_DIR / 'Votes.xml'
final_posts_file = DATA_DIR / 'Final_Thesis_Dataset.csv'
output_votes_file = DATA_DIR / 'Processed_Votes.csv'

# 运行函数
process_votes_xml(votes_xml_file, final_posts_file, output_votes_file)