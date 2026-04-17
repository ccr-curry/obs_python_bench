#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
OBS Python Benchmark Tool - 安装脚本
"""

from setuptools import setup, find_packages
import os


# 读取 README
def read_file(filename):
    """读取文件内容"""
    with open(os.path.join(os.path.dirname(__file__), filename), encoding='utf-8') as f:
        return f.read()


setup(
    name='obs-python-bench',
    version='1.0.0',
    author='Your Name',
    author_email='your.email@example.com',
    description='华为云 OBS Python SDK 压测工具',
    long_description=read_file('README.md'),
    long_description_content_type='text/markdown',
    url='https://github.com/yourusername/obs_python_bench',
    packages=find_packages(),
    classifiers=[
        'Development Status :: 4 - Beta',
        'Intended Audience :: Developers',
        'Topic :: Software Development :: Testing',
        'License :: OSI Approved :: Apache Software License',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.7',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
    ],
    python_requires='>=3.7',
    install_requires=[
        # 核心依赖
        # 注意: 华为云 OBS SDK 需要从源码安装
    ],
    extras_require={
        'dev': [
            'pytest>=6.0',
            'pytest-cov>=2.10',
        ],
        'report': [
            'pandas>=1.3.0',
            'matplotlib>=3.3.0',
            'numpy>=1.20.0',
        ],
    },
    entry_points={
        'console_scripts': [
            'obs-python-bench=src.main:main',
        ],
    },
    include_package_data=True,
    zip_safe=False,
)
