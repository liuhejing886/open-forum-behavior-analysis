# -*- coding: utf-8 -*-
# 路径配置：统一从项目根目录的 config.py 读取，避免硬编码 E:\shuju 之类的绝对路径
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import DATA_DIR, OUTPUT_DIR  # noqa: E402

import xml.etree.ElementTree as ET
import pandas as pd


def process_users_xml(users_xml_path, final_posts_csv_path, output_csv_path):
    print("1. 正在加载最终论文数据集的 UserId 列表...")
    # 读取最终筛选好的 Posts 数据，获取活跃用户 ID
    df_final_posts = pd.read_csv(final_posts_csv_path)

    # 【修改点1】统一数据类型
    # 确保这里的 ID 是整数，防止 XML 里的 '123' 和 CSV 里的 123 匹配不上
    target_user_ids = set(df_final_posts['UserId'].astype(int))

    print(f"   目标活跃用户数: {len(target_user_ids)} 人")

    records = []
    count = 0

    print("2. 正在流式解析 Users.xml...")
    try:
        context = ET.iterparse(users_xml_path, events=('end',))

        for event, elem in context:
            if elem.tag == 'row':
                count += 1
                # 每处理 5万行打印一次进度
                if count % 50000 == 0:
                    print(f"   已扫描 {count} 行...")

                # 【修改点2】增加容错处理
                raw_id = elem.get('Id')
                if not raw_id:
                    elem.clear()
                    continue

                # 尝试将 ID 转为整数进行匹配
                try:
                    user_id = int(raw_id)
                except ValueError:
                    elem.clear()
                    continue

                # 核心逻辑：只保留目标活跃用户的信息
                if user_id in target_user_ids:
                    # 使用 elem.get(key, default) 防止字段缺失报错
                    record = {
                        'UserId': user_id,
                        'Reputation': elem.get('Reputation', '0'),
                        'CreationDate': elem.get('CreationDate', ''),
                        'Views': elem.get('Views', '0'),
                        'UpVotes': elem.get('UpVotes', '0'),
                        'DownVotes': elem.get('DownVotes', '0')
                    }
                    records.append(record)

                # 必须清理内存
                elem.clear()

    except ET.ParseError as e:
        print(f"XML 解析错误: {e}")
        return None

    # 保存结果
    if records:
        df_users = pd.DataFrame(records)

        # 【修改点3】再次确保类型正确并保存
        df_users['UserId'] = df_users['UserId'].astype(int)

        df_users.to_csv(output_csv_path, index=False)
        print(f"\n✅ Users.xml 处理完成！")
        print(f"   筛选出有效用户: {len(df_users)} 人")
        print(f"   文件保存至: {output_csv_path}")
        return df_users
    else:
        print("❌ 未筛选到用户数据，请检查 UserId 匹配逻辑。")
        return None


# --- 执行入口 ---
users_xml_file = DATA_DIR / 'Users.xml'
final_posts_file = DATA_DIR / 'Final_Thesis_Dataset.csv'
output_users_file = DATA_DIR / 'Processed_Users.csv'

# 运行函数
df_processed_users = process_users_xml(users_xml_file, final_posts_file, output_users_file)