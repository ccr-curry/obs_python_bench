#!/bin/bash
# -*- coding: utf-8 -*-

################################################################################
# OBS Python SDK 安装脚本
# 从指定的源码包中解压并通过 python setup.py install 安装
################################################################################

set -e

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 默认值
SDK_SOURCE_PATH="/code/huaweicloud-sdk-python-obs"
PYTHON_CMD="python3"
VENV_DIR="venv_sdk"

# 解析命令行参数
while [[ $# -gt 0 ]]; do
    case $1 in
        --source-path)
            SDK_SOURCE_PATH="$2"
            shift 2
            ;;
        --python)
            PYTHON_CMD="$2"
            shift 2
            ;;
        --venv)
            VENV_DIR="$2"
            shift 2
            ;;
        --help)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --source-path PATH    Path to OBS Python SDK source code (default: /code/huaweicloud-sdk-python-obs)"
            echo "  --python CMD          Python command to use (default: python3)"
            echo "  --venv DIR            Create virtual environment in specified directory"
            echo "  --help                Show this help message"
            echo ""
            echo "Example:"
            echo "  $0 --source-path /path/to/sdk --python python3"
            exit 0
            ;;
        *)
            log_error "Unknown option: $1"
            echo "Use --help to see available options"
            exit 1
            ;;
    esac
done

log_info "OBS Python SDK Installation Script"
log_info "======================================"

# 检查 Python 版本
log_info "Checking Python version..."
if ! command -v $PYTHON_CMD &> /dev/null; then
    log_error "Python command '$PYTHON_CMD' not found"
    exit 1
fi

PYTHON_VERSION=$($PYTHON_CMD --version 2>&1 | awk '{print $2}')
log_info "Python version: $PYTHON_VERSION"

# 检查 Python 版本是否 >= 3.7
MAJOR_VERSION=$(echo $PYTHON_VERSION | cut -d. -f1)
MINOR_VERSION=$(echo $PYTHON_VERSION | cut -d. -f2)

if [ "$MAJOR_VERSION" -lt 3 ] || ([ "$MAJOR_VERSION" -eq 3 ] && [ "$MINOR_VERSION" -lt 7 ]); then
    log_error "Python 3.7+ is required, but found $PYTHON_VERSION"
    exit 1
fi

# 创建虚拟环境（可选）
if [ -n "$VENV_DIR" ]; then
    log_info "Creating virtual environment in $VENV_DIR..."
    if [ -d "$VENV_DIR" ]; then
        log_warn "Virtual environment already exists, skipping creation"
    else
        $PYTHON_CMD -m venv "$VENV_DIR"
        log_info "Activating virtual environment..."
        source "$VENV_DIR/bin/activate"
        PYTHON_CMD="python"
    fi
fi

# 检查源码路径
log_info "Checking SDK source path: $SDK_SOURCE_PATH"
if [ ! -d "$SDK_SOURCE_PATH" ]; then
    log_error "SDK source path not found: $SDK_SOURCE_PATH"
    exit 1
fi

# 检查 setup.py 文件
if [ ! -f "$SDK_SOURCE_PATH/setup.py" ]; then
    log_error "setup.py not found in $SDK_SOURCE_PATH"
    exit 1
fi

# 检查是否为 ZIP 文件
if [ -f "$SDK_SOURCE_PATH" ]; then
    # 如果是 ZIP 文件，需要解压
    if [[ "$SDK_SOURCE_PATH" == *.zip ]]; then
        log_info "Detected ZIP archive, extracting..."
        EXTRACT_DIR=$(mktemp -d)
        log_info "Extracting to $EXTRACT_DIR..."
        unzip -q "$SDK_SOURCE_PATH" -d "$EXTRACT_DIR"

        # 查找解压后的目录
        SDK_DIR=$(find "$EXTRACT_DIR" -name "setup.py" -printf "%h\n" | head -1)
        if [ -z "$SDK_DIR" ]; then
            log_error "No setup.py found in extracted archive"
            exit 1
        fi
        SDK_SOURCE_PATH="$SDK_DIR"
        log_info "SDK extracted to: $SDK_SOURCE_PATH"
    else
        log_error "Source path is a file but not a ZIP archive"
        exit 1
    fi
fi

# 安装依赖
log_info "Installing build dependencies..."
$PYTHON_CMD -m pip install --upgrade pip setuptools wheel

# 安装 SDK
log_info "Installing OBS Python SDK from source..."
cd "$SDK_SOURCE_PATH"

# 先尝试开发模式安装（便于调试）
log_info "Installing in development mode..."
$PYTHON_CMD setup.py develop

# 检查安装是否成功
log_info "Verifying installation..."
if $PYTHON_CMD -c "import obs; print('OBS SDK version:', obs.__version__)" 2>/dev/null; then
    log_info "✓ OBS Python SDK installed successfully!"
    $PYTHON_CMD -c "import obs; print('OBS SDK version:', obs.__version__)"
else
    log_warn "Installation completed but verification failed"
    log_warn "Trying alternative installation method..."
    $PYTHON_CMD -m pip install -e .
fi

# 返回原目录
cd - > /dev/null

log_info "======================================"
log_info "Installation completed!"
log_info ""
log_info "You can now run the benchmark tool:"
log_info "  python src/main.py"
