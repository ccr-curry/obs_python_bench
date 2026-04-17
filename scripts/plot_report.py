#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
生成可视化报告脚本
根据 detail.csv 生成图表和统计分析
"""

import os
import sys
import pandas as pd
import matplotlib
matplotlib.use('Agg')  # 使用非交互式后端
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime


def create_plots(detail_csv_path, output_dir):
    """
    创建可视化图表

    Args:
        detail_csv_path: detail.csv 文件路径
        output_dir: 输出目录
    """
    # 读取数据
    print(f"Reading data from: {detail_csv_path}")
    df = pd.read_csv(detail_csv_path)

    if df.empty:
        print("No data found in detail.csv")
        return False

    print(f"Total records: {len(df)}")

    # 数据预处理
    df['Latency(ms)'] = pd.to_numeric(df['Latency(ms)'], errors='coerce')
    df['Bytes'] = pd.to_numeric(df['Bytes'], errors='coerce')
    df['OpType'] = df['OpType'].astype(int)

    # 创建图表
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    fig.suptitle('OBS Python Benchmark Report', fontsize=16)

    # 1. 时延散点分布与移动平均
    ax1 = axes[0, 0]
    ax1.scatter(df.index, df['Latency(ms)'], alpha=0.5, s=1)
    if len(df) > 100:
        window = max(100, len(df) // 100)
        rolling_mean = df['Latency(ms)'].rolling(window=window).mean()
        ax1.plot(df.index, rolling_mean, color='red', linewidth=2, label=f'MA({window})')
        ax1.legend()
    ax1.set_xlabel('Request Index')
    ax1.set_ylabel('Latency (ms)')
    ax1.set_title('Latency Distribution')
    ax1.grid(True, alpha=0.3)

    # 2. CDF 长尾分布
    ax2 = axes[0, 1]
    sorted_latency = np.sort(df['Latency(ms)'].dropna())
    cdf = np.arange(1, len(sorted_latency) + 1) / len(sorted_latency)
    ax2.plot(sorted_latency, cdf * 100, linewidth=2)
    ax2.set_xlabel('Latency (ms)')
    ax2.set_ylabel('CDF (%)')
    ax2.set_title('Latency CDF (Long-tail Distribution)')
    ax2.grid(True, alpha=0.3)

    # 添加关键水位线
    for p in [50, 90, 95, 99]:
        if len(sorted_latency) > 0:
            idx = int(len(sorted_latency) * p / 100) - 1
            if idx >= 0 and idx < len(sorted_latency):
                latency_val = sorted_latency[idx]
                ax2.axhline(y=p, color='red', linestyle='--', alpha=0.5, linewidth=1)
                ax2.axvline(x=latency_val, color='red', linestyle='--', alpha=0.5, linewidth=1)
                ax2.text(latency_val, p, f' P{p}: {latency_val:.2f}ms',
                        fontsize=8, verticalalignment='bottom')

    # 3. HTTP 状态码占比
    ax3 = axes[1, 0]
    status_counts = df['HTTPCode'].value_counts().sort_index()
    ax3.pie(status_counts.values, labels=status_counts.index, autopct='%1.1f%%', startangle=90)
    ax3.set_title('HTTP Status Code Distribution')

    # 4. 操作类型分布
    ax4 = axes[1, 1]
    op_counts = df['OpType'].value_counts().sort_index()
    op_labels = {
        101: 'CreateBucket',
        104: 'DeleteBucket',
        201: 'PutObject',
        202: 'GetObject',
        204: 'DeleteObject',
        216: 'MultipartUpload',
        230: 'ResumableUpload'
    }
    op_names = [op_labels.get(op, f'Op{op}') for op in op_counts.index]
    ax4.bar(range(len(op_counts)), op_counts.values, tick_label=op_names)
    ax4.set_xlabel('Operation Type')
    ax4.set_ylabel('Count')
    ax4.set_title('Operation Type Distribution')
    ax4.tick_params(axis='x', rotation=45)

    plt.tight_layout()

    # 保存图表
    output_path = os.path.join(output_dir, 'dashboard.png')
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    print(f"Dashboard saved to: {output_path}")

    # 生成统计摘要
    summary_path = os.path.join(output_dir, 'statistics.txt')
    with open(summary_path, 'w', encoding='utf-8') as f:
        f.write("=" * 50 + "\n")
        f.write("OBS Python Benchmark - Statistical Summary\n")
        f.write("=" * 50 + "\n\n")

        f.write(f"Total Requests: {len(df)}\n")
        f.write(f"Total Bytes: {df['Bytes'].sum():.2f} MB\n\n")

        f.write("Latency Statistics (ms):\n")
        f.write(f"  Mean:   {df['Latency(ms)'].mean():.2f}\n")
        f.write(f"  Median: {df['Latency(ms)'].median():.2f}\n")
        f.write(f"  Std:    {df['Latency(ms)'].std():.2f}\n")
        f.write(f"  Min:    {df['Latency(ms)'].min():.2f}\n")
        f.write(f"  Max:    {df['Latency(ms)'].max():.2f}\n\n")

        f.write("Percentiles (ms):\n")
        for p in [50, 75, 90, 95, 99, 99.9]:
            val = df['Latency(ms)'].quantile(p / 100)
            f.write(f"  P{p:5.1f}: {val:.2f}\n")

    print(f"Statistical summary saved to: {summary_path}")

    return True


def main():
    """主函数"""
    if len(sys.argv) < 2:
        # 尝试自动查找最新的任务目录
        logs_dir = "logs"
        if not os.path.exists(logs_dir):
            print("Usage: python plot_report.py <task_log_dir>")
            print("Example: python plot_report.py logs/task_20240417_123456")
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

    detail_csv_path = os.path.join(task_log_dir, "detail.csv")

    if not os.path.exists(detail_csv_path):
        print(f"Error: detail.csv not found in {task_log_dir}")
        print("Please run merge_details.py first to merge detail files")
        return 1

    try:
        create_plots(detail_csv_path, task_log_dir)
        return 0
    except Exception as e:
        print(f"Error creating plots: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
