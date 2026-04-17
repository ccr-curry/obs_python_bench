# OBS Python Bench - 项目结构说明

## 📁 目录结构

```
obs_python_bench/
├── src/                          # 源代码目录
│   ├── __init__.py              # 包初始化文件
│   ├── main.py                  # 主程序入口
│   ├── config_loader.py         # 配置加载模块
│   ├── log.py                   # 日志系统模块
│   ├── obs_adapter.py           # OBS SDK 适配器
│   └── worker.py                # 工作线程模块
│
├── scripts/                      # 辅助脚本目录
│   ├── __init__.py              # 包初始化文件
│   ├── install_sdk.sh           # SDK 安装脚本
│   ├── merge_details.py         # 日志合并脚本
│   ├── plot_report.py           # 报告生成脚本
│   ├── gen_data.py              # 测试数据生成脚本
│   └── functional_test.py       # 功能测试脚本
│
├── logs/                         # 日志输出目录（运行时生成）
│   └── task_YYYYMMDD_HHMMSS/    # 单次任务日志目录
│       ├── brief.txt            # 汇总报告
│       ├── realtime.txt         # 实时监控数据
│       ├── detail_0_part0.csv   # 线程0详细日志
│       ├── detail_1_part0.csv   # 线程1详细日志
│       └── ...                  # 更多线程日志
│
├── upload_checkpoint/            # 断点续传检查点目录
│
├── config.dat                    # 主配置文件
├── users.dat                     # 用户凭证文件
│
├── README.md                     # 项目说明文档
├── QUICKSTART.md                 # 快速开始指南
├── PROJECT_STRUCTURE.md          # 本文件（项目结构说明）
├── LICENSE                       # 许可证文件
├── requirements.txt              # Python 依赖列表
├── setup.py                      # 安装脚本
└── .gitignore                    # Git 忽略文件配置
```

## 📄 核心文件说明

### 源代码模块

#### `src/main.py`
主程序入口，负责：
- 信号处理（SIGINT）
- 配置加载
- 用户凭证加载
- 线程池管理
- 监控线程启动
- 结果汇总和报告生成

#### `src/config_loader.py`
配置加载模块，提供：
- `Config` 类：存储所有配置参数
- `UserCredential` 类：存储用户凭证
- `load_config()` 函数：加载 config.dat
- `load_users_file()` 函数：加载 users.dat

#### `src/log.py`
日志系统模块，提供：
- `LogLevel` 枚举：DEBUG/INFO/WARN/ERROR/OFF
- `LOG_DEBUG()`, `LOG_INFO()`, `LOG_WARN()`, `LOG_ERROR()` 函数

#### `src/obs_adapter.py`
OBS SDK 适配器，封装华为云 OBS Python SDK：
- `OBSAdapter` 类：封装所有 OBS 操作
- 支持的操作：创建桶、删除桶、上传对象、下载对象、删除对象、分段上传、断点续传

#### `src/worker.py`
工作线程模块，负责：
- `WorkerArgs` 类：工作线程参数
- `ThreadStats` 类：线程统计信息
- `worker_routine()` 函数：工作线程主函数
- 模式缓冲区管理
- 对象键生成

### 辅助脚本

#### `scripts/install_sdk.sh`
SDK 安装脚本：
- 支持从源码安装华为云 OBS Python SDK
- 支持虚拟环境安装
- 自动检测 Python 版本

#### `scripts/merge_details.py`
日志合并脚本：
- 合并多个线程的 detail_*.csv 文件
- 生成统一的 detail.csv 文件

#### `scripts/plot_report.py`
报告生成脚本：
- 根据 detail.csv 生成可视化图表
- 生成统计摘要

#### `scripts/gen_data.py`
测试数据生成脚本：
- 生成用于断点续传测试的数据文件
- 支持指定文件大小

#### `scripts/functional_test.py`
功能测试脚本：
- 验证配置加载
- 验证日志系统
- 验证模式缓冲区
- 验证键生成
- 验证 OBS SDK 安装

### 配置文件

#### `config.dat`
主配置文件，包含：
- 网络与认证配置
- 存储与桶策略
- 对象属性配置
- 并发控制配置
- 混合模式配置
- 数据校验与日志配置

#### `users.dat`
用户凭证文件，格式：
```
username, access_key_id, secret_access_key
```

## 🔄 数据流程

```
main.py (主程序)
    ↓
加载配置 (config_loader.py)
    ↓
加载用户凭证 (config_loader.py)
    ↓
创建工作线程 (worker.py)
    ↓
    ├─ 线程 1 ─┐
    ├─ 线程 2 ─┤
    ├─ 线程 3 ─┼→ 执行 OBS 操作 (obs_adapter.py)
    ├─ ...   ─┤
    └─ 线程 N ─┘
    ↓
监控线程 (main.py)
    ↓
汇总统计 (main.py)
    ↓
生成报告 (main.py)
```

## 🎯 与 C 版本 (obs_c_bench) 的对应关系

| C 版本 | Python 版本 | 说明 |
|--------|-------------|------|
| `src/main.c` | `src/main.py` | 主程序入口 |
| `src/config_loader.c` | `src/config_loader.py` | 配置加载 |
| `src/log.c` | `src/log.py` | 日志系统 |
| `src/obs_adapter.c` | `src/obs_adapter.py` | OBS SDK 封装 |
| `src/worker.c` | `src/worker.py` | 工作线程 |
| `src/bench.h` | 模块间导入 | 头文件/模块定义 |
| `Makefile` | `scripts/install_sdk.sh` | 编译/安装 |
| `config.dat` | `config.dat` | 配置文件（格式相同） |
| `users.dat` | `users.dat` | 用户凭证（格式相同） |

## 🚀 使用流程

1. **安装 SDK**
   ```bash
   bash scripts/install_sdk.sh
   ```

2. **配置凭证**
   ```bash
   vi users.dat
   ```

3. **编辑配置**
   ```bash
   vi config.dat
   ```

4. **运行测试**
   ```bash
   python src/main.py
   ```

5. **查看结果**
   ```bash
   cat logs/task_XXXXXX_XXXXXX/brief.txt
   ```

6. **生成报告**（可选）
   ```bash
   python scripts/merge_details.py
   python scripts/plot_report.py
   ```

## 📝 开发说明

### 添加新的测试用例

1. 在 `Config` 类中添加测试用例常量
2. 在 `obs_adapter.py` 中实现对应的操作函数
3. 在 `worker_routine()` 中添加调用逻辑

### 扩展配置项

1. 在 `config_loader.py` 的 `load_config()` 中添加解析逻辑
2. 在 `Config` 类中添加对应的属性
3. 在 `config.dat` 中添加配置项
4. 在 README.md 中更新文档

### 自定义日志格式

修改 `src/log.py` 中的 `_log()` 函数，调整输出格式。

## 🔧 维护建议

1. **定期更新 SDK**: 运行 `install_sdk.sh` 更新到最新版本
2. **清理日志**: 定期清理 `logs/` 目录中的旧日志
3. **检查依赖**: 运行 `functional_test.py` 验证功能
4. **性能优化**: 根据实际测试结果调整线程数和并发配置
