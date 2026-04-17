#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
合并详细日志脚本
将多个 detail_X_partY.csv 文件合并为一个统一的 detail.csv 文件
"""

import os
import sys
import glob
import csv


def merge_detail_files(task_log_dir, output_file="detail.csv"):
    """
    合并详细日志文件

    Args:
        task_log_dir: 任务日志目录
        output_file: 输出文件名
    """
    # 查找所有 detail 文件
    pattern = os.path.join(task_log_dir, "detail_*.csv")
    files = sorted(glob.glob(pattern))

    if not files:
        print(f"No detail files found in {task_log_dir}")
        return False

    print(f"Found {len(files)} detail files")

    # 输出文件路径
    output_path = os.path.join(task_log_dir, output_file)

    # 合并文件
    header_written = False
    total_rows = 0

    with open(output_path, 'w', newline='', encoding='utf-8') as out_f:
        writer = None

        for file_path in files:
            print(f"Processing: {os.path.basename(file_path)}")

            try:
                with open(file_path, 'r', encoding='utf-8') as in_f:
                    reader = csv.reader(in_f)
                    header = next(reader, None)

                    # 写入表头（只写一次）
                    if not header_written and header:
                        writer = csv.writer(out_f)
                        writer.writerow(header)
                        header_written = True

                    # 写入数据行
                    if writer is None:
                        writer = csv.writer(out_f)

                    row_count = 0
                    for row in reader:
                        if row:  # 跳过空行
                            writer.writerow(row)
                            row_count += 1
                            total_rows += 1

                    print(f"  Merged {row_count} rows")

            except Exception as e:
                print(f"  Error processing {file_path}: {e}")

    print(f"\nMerge completed!")
    print(f"Output: {output_path}")
    print(f"Total rows: {total_rows}")

    return True


def main():
    """主函数"""
    if len(sys.argv) < 2:
        # 尝试自动查找最新的任务目录
        logs_dir = "logs"
        if not os.path.exists(logs_dir):
            print("Usage: python merge_details.py <task_log_dir>")
            print("Example: python merge_details.py logs/task_20240417_123456")
            return 1

        # 查找最新的任务目录
        task_dirs = sorted([d for d in os.listdir(logs_dir) if d.startswith("task_")])
        if not task_dirs:
            print("No task directories found in logs/")
            return 1

        task_log_dir = os.path.join(logs_dir, task_dirs[-1])
        print(f"Using latest task directory: {task_log_dir}")
    else:
        task_log_dir = sys.argv[1]

    if not os.path.exists(task_log_dir):
        print(f"Error: Task log directory not found: {task_log_dir}")
        return 1

    output_file = "detail.csv"
    if len(sys.argv) > 2:
        output_file = sys.argv[2]

    success = merge_detail_files(task_log_dir, output_file)
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
