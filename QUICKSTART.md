# OBS Python Bench - 快速开始指南

本文档将帮助您快速上手使用 `obs_python_bench` 工具。

## 📋 前置条件

1. **Python 环境**: Python 3.7 或更高版本
2. **华为云账号**: 需要有效的 AK/SK 凭证
3. **Linux 环境**: 推荐在 Linux 系统上运行

## 🚀 快速安装

### 1. 克隆或下载项目

```bash
cd /path/to/obs_python_bench
```

### 2. 安装 OBS Python SDK

```bash
# 使用默认设置安装
bash scripts/install_sdk.sh

# 或者指定自定义源码路径
bash scripts/install_sdk.sh --source-path /path/to/huaweicloud-sdk-python-obs
```

### 3. 安装 Python 依赖（可选，用于生成报告）

```bash
pip install -r requirements.txt
```

## ⚙️ 配置

### 1. 编辑用户凭证文件

创建或编辑 `users.dat` 文件：

```bash
# 格式: username, access_key_id, secret_access_key
user1, YOUR_ACCESS_KEY_1, YOUR_SECRET_KEY_1
```

⚠️ **重要**: 请勿将包含真实 AK/SK 的 `users.dat` 文件提交到代码仓库！

### 2. 编辑配置文件

根据需要编辑 `config.dat` 文件：

```properties
# 基础配置
Endpoint=obs.cn-north-4.myhuaweicloud.com
Protocol=https
TestCase=201

# 并发配置
Users=1
ThreadsPerUser=10
RequestsPerThread=1000

# 对象配置
ObjectSize=4096
KeyPrefix=bench-test
```

## 🎯 运行测试

### 基本用法

```bash
# 使用 config.dat 中的配置运行
python src/main.py

# 或指定测试用例
python src/main.py 201  # 上传对象
python src/main.py 202  # 下载对象
python src/main.py 204  # 删除对象
```

### 支持的测试用例

- **101**: 创建桶
- **104**: 删除桶
- **201**: 上传对象
- **202**: 下载对象
- **204**: 删除对象
- **216**: 分段上传
- **230**: 断点续传
- **900**: 混合模式

### 示例场景

#### 1. 简单上传测试

```properties
# config.dat
TestCase=201
Users=1
ThreadsPerUser=10
RequestsPerThread=100
ObjectSize=1024
EnableDetailLog=true
```

```bash
python src/main.py 201
```

#### 2. 高并发下载测试

```properties
# config.dat
TestCase=202
Users=5
ThreadsPerUser=100
RunSeconds=300
ObjectSize=1048576
EnableDetailLog=true
```

```bash
python src/main.py 202
```

#### 3. 分段上传测试

```properties
# config.dat
TestCase=216
Users=1
ThreadsPerUser=5
RequestsPerThread=100
PartSize=5242880
PartsForEachUploadID=100
```

```bash
python src/main.py 216
```

#### 4. 混合模式测试

```properties
# config.dat
TestCase=900
MixOperation=201,202,204
MixLoopCount=10
Users=1
ThreadsPerUser=10
RequestsPerThread=1000
```

```bash
python src/main.py 900
```

## 📊 查看结果

### 1. 实时监控

工具会每 3 秒在终端输出实时监控信息：

```
[Monitor] RunTime:    10.2s | Process:   3.40% | Cumul TPS:    100.23 | Cumul BW:     0.39 MB/s | Success Rate: 100.000% | Total Reqs: 1024
```

### 2. 查看汇总报告

测试完成后，查看 `logs/task_XXXXXX_XXXXXX/brief.txt`：

```bash
cat logs/task_20240417_123456/brief.txt
```

### 3. 合并详细日志

如果有多个线程的详细日志文件，可以合并：

```bash
python scripts/merge_details.py logs/task_20240417_123456
```

### 4. 生成可视化报告

生成图表和统计报告：

```bash
python scripts/plot_report.py logs/task_20240417_123456
```

这将生成：
- `dashboard.png`: 可视化图表（时延分布、CDF、状态码分布等）
- `statistics.txt`: 详细统计信息

## 🔧 功能测试

运行功能测试以验证安装：

```bash
python scripts/functional_test.py
```

## 📝 生成测试数据

如需测试断点续传功能，先生成测试数据：

```bash
# 生成 10MB 测试文件
python scripts/gen_data.py test_data.bin --size 10

# 然后在 config.dat 中配置
UploadFilePath=test_data.bin
```

## ⚠️ 注意事项

### 运行环境准备

1. **安装 OBS SDK**: 首次使用必须先安装
```bash
bash scripts/install_sdk.sh --source-path /path/to/huaweicloud-sdk-python-obs
```

2. **设置环境变量**: 每次运行前设置
```bash
export PYTHONPATH=/path/to/obs_python_bench/src:$PYTHONPATH
```

3. **文件句柄限制**: 高并发测试前，请调整系统限制
```bash
ulimit -n 655350
```

### 桶配置

4. **桶不存在问题**: 如果使用动态桶名前缀（BucketNamePrefix），需要先创建桶

解决方案：
- 方案1: 先运行 TestCase 101 创建桶
- 方案2: 使用固定桶名（BucketNameFixed）
- 方案3: 手动在 OBS 控制台创建桶

5. **网络带宽**: 监控客户端网卡使用情况
```bash
sar -n DEV 1
```

6. **磁盘空间**: 开启详细日志会占用大量磁盘空间，请确保有足够空间。

7. **桶权限**: 确保使用的 AK/SK 对目标桶有足够的权限。

## 🆘 故障排查

### 问题 1: 导入 obs 模块失败

```
ModuleNotFoundError: No module named 'obs'
```

**解决方案**: 运行 SDK 安装脚本

```bash
bash scripts/install_sdk.sh
```

### 问题 2: 连接超时

**解决方案**:
1. 检查网络连接
2. 确认 Endpoint 配置正确
3. 增加 `ConnectTimeoutSec` 和 `RequestTimeoutSec` 值

### 问题 3: 权限错误 (403)

**解决方案**:
1. 检查 AK/SK 是否正确
2. 确认账户有相应权限
3. 检查桶策略设置

### 问题 4: 文件句柄耗尽

**解决方案**: 增加系统文件句柄限制

```bash
ulimit -n 655350
```

## 📚 更多信息

- 完整文档: [README.md](README.md)
- 配置详解: [README.md#-参数配置指南-configuration](README.md#-参数配置指南-configuration)
- 华为云 OBS 文档: https://support.huaweicloud.com/obs/index.html

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

Apache License 2.0
