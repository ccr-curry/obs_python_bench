#!/bin/bash
# -*- coding: utf-8 -*-

"""
安装 obs_python_bench 的所有依赖
包括系统监控库 psutil
"""

set -e

echo "======================================"
echo "  obs_python_bench 依赖安装脚本"
echo "======================================"
echo ""

# 颜色输出
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检测 Python 版本
log_info "检查 Python 版本..."
if ! command -v python3 &> /dev/null; then
    log_error "Python 3 未安装"
    exit 1
fi

PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
log_info "Python 版本: $PYTHON_VERSION"

# 检查是否在虚拟环境中
if [ -n "$VIRTUAL_ENV" ]; then
    log_info "检测到虚拟环境: $VIRTUAL_ENV"
fi

# 安装 psutil
log_info "安装系统监控库 psutil..."
if python3 -c "import psutil" 2>/dev/null; then
    log_info "psutil 已安装，跳过"
else
    log_info "正在安装 psutil..."

    # 尝试不同的安装方法
    if python3 -m pip install --user psutil 2>/dev/null; then
        log_info "✓ psutil 安装成功 (用户模式)"
    elif python3 -m pip install psutil 2>/dev/null; then
        log_info "✓ psutil 安装成功"
    else
        log_warn "使用 pip 安装 psutil 失败，尝试使用系统包管理器..."

        # 检测系统类型
        if [ -f /etc/debian_version ]; then
            # Debian/Ubuntu
            log_info "检测到 Debian/Ubuntu 系统"
            if command -v apt-get &> /dev/null; then
                sudo apt-get update
                sudo apt-get install -y python3-psutil
            fi
        elif [ -f /etc/redhat-release ]; then
            # RHEL/CentOS
            log_info "检测到 RedHat/CentOS 系统"
            if command -v yum &> /dev/null; then
                sudo yum install -y python3-psutil
            fi
        fi
    fi
fi

# 验证安装
log_info "验证安装..."
if python3 -c "import psutil; print('psutil version:', psutil.__version__)" 2>/dev/null; then
    python3 -c "import psutil; print('✓ psutil 安装成功！版本:', psutil.__version__)"
else
    log_warn "psutil 未安装，资源监控功能将被禁用"
    log_warn "工具仍可正常使用，但不会显示 CPU 和内存使用率"
fi

# 安装数据处理库（可选）
log_info ""
log_info "安装数据处理库（可选）..."
if python3 -c "import pandas" 2>/dev/null; then
    log_info "pandas 已安装"
else
    log_info "正在安装 pandas 和 matplotlib..."
    python3 -m pip install --user pandas matplotlib 2>/dev/null || log_warn "数据处理库安装失败，不影响核心功能"
fi

echo ""
echo "======================================"
echo "  依赖安装完成！"
echo "======================================"
echo ""
echo "下一步："
echo "1. 配置用户凭证: vi users.dat"
echo "2. 编辑配置文件: vi config.dat"
echo "3. 运行测试: PYTHONPATH=/path/to/obs_python_bench/src python3 src/main.py 201"
echo ""
