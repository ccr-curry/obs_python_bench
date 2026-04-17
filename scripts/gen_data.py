#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
生成测试数据文件
用于断点续传测试
"""

import os
import sys
import argparse


def generate_test_data(file_path, size_mb):
    """
    生成指定大小的测试数据文件

    Args:
        file_path: 输出文件路径
        size_mb: 文件大小 (MB)
    """
    size_bytes = size_mb * 1024 * 1024

    print(f"Generating test data file: {file_path}")
    print(f"Size: {size_mb} MB ({size_bytes} bytes)")

    # 使用确定性模式生成数据
    chunk_size = 1024 * 1024  # 1MB chunks
    chunks = size_bytes // chunk_size

    with open(file_path, 'wb') as f:
        for i in range(chunks):
            # 生成 1MB 的模式化数据
            data = bytearray(chunk_size)
            A = 1664525
            C = 1013904223
            s = i
            for j in range(chunk_size):
                data[j] = (j * A + C + s) % 255
            f.write(data)

            if (i + 1) % 10 == 0:
                print(f"Progress: {i + 1}/{chunks} chunks ({(i + 1) * 100 // chunks}%)")

        # 写入剩余部分
        remaining = size_bytes % chunk_size
        if remaining > 0:
            data = bytearray(remaining)
            A = 1664525
            C = 1013904223
            s = chunks
            for j in range(remaining):
                data[j] = (j * A + C + s) % 255
            f.write(data)

    actual_size = os.path.getsize(file_path)
    print(f"\nTest data file created successfully!")
    print(f"File: {file_path}")
    print(f"Actual size: {actual_size} bytes ({actual_size / 1024 / 1024:.2f} MB)")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='Generate test data file for resumable upload')
    parser.add_argument('output', nargs='?', default='test_data.bin',
                       help='Output file path (default: test_data.bin)')
    parser.add_argument('--size', type=int, default=10,
                       help='File size in MB (default: 10)')

    args = parser.parse_args()

    if os.path.exists(args.output):
        response = input(f"File {args.output} already exists. Overwrite? (y/N): ")
        if response.lower() != 'y':
            print("Cancelled")
            return 1

    try:
        generate_test_data(args.output, args.size)
        return 0
    except Exception as e:
        print(f"Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
