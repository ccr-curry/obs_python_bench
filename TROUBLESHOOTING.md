# 故障排查指南

本文档提供常见问题的解决方案。

## 🔧 环境配置问题

### 1. ModuleNotFoundError: No module named 'obs'

**错误信息**:
```
ModuleNotFoundError: No module named 'obs'
```

**原因**: OBS Python SDK 未安装

**解决方案**:
```bash
# 方法1: 使用安装脚本
bash scripts/install_sdk.sh --source-path /path/to/huaweicloud-sdk-python-obs

# 方法2: 手动安装
cd /path/to/huaweicloud-sdk-python-obs/src
python3 setup.py develop

# 验证安装
python3 -c "import obs; print('OBS SDK 已安装')"
```

### 2. ImportError: attempted relative import with no known parent package

**错误信息**:
```
ImportError: attempted relative import with no known parent package
```

**原因**: PYTHONPATH 环境变量未设置

**解决方案**:
```bash
# 设置 PYTHONPATH 指向 src 目录
export PYTHONPATH=/path/to/obs_python_bench/src:$PYTHONPATH

# 或者每次运行时指定
PYTHONPATH=/path/to/obs_python_bench/src python src/main.py 201
```

## 🔐 认证和权限问题

### 3. 403 Forbidden

**错误信息**:
```
Put object failed: xxx, Status: 403
|- 403 (Forbidden):  XX
```

**可能原因**:
1. AK/SK 错误
2. 桶权限不足
3. 账户余额不足或欠费

**解决方案**:
1. 检查 `users.dat` 中的 AK/SK 是否正确
2. 确认账户有相应权限（如 OBS 操作权限）
3. 检查账户状态和余额
4. 确认桶策略允许当前账户操作

### 4. 签名不匹配

**错误信息**:
```
SignatureDoesNotMatch
```

**可能原因**:
1. SK 错误
2. 系统时间不准

**解决方案**:
1. 重新检查 SK 是否正确
2. 同步系统时间
```bash
ntpdate ntp.aliyun.com
```

## 📦 桶和对象问题

### 5. 404 Not Found

**错误信息**:
```
Get object failed: xxx, Status: 404
|- 404 (NotFound):  XX
```

**可能原因**:
1. 对象不存在
2. 桶不存在

**解决方案**:
1. **桶不存在**:
   - 先运行 TestCase 101 创建桶
   - 或使用固定桶名（BucketNameFixed）
   - 或在 OBS 控制台手动创建桶

2. **对象不存在**:
   - 确认上传测试已完成
   - 检查对象键前缀（KeyPrefix）是否正确
   - 确认操作顺序（先上传再下载）

### 6. 409 Conflict

**错误信息**:
```
Create bucket failed: xxx, Status: 409
|- 409 (Conflict):  XX
```

**可能原因**:
1. 桶已存在
2. 桶不为空（删除时）

**解决方案**:
1. 创建桶失败：桶已存在是正常的，可以继续使用
2. 删除桶失败：先清空桶中的对象，再删除桶

## 🌐 网络连接问题

### 7. 连接超时

**错误信息**:
```
Connection timeout
RequestTimeout
```

**可能原因**:
1. 网络不通
2. Endpoint 配置错误
3. 防火墙阻止

**解决方案**:
1. 检查网络连通性
```bash
ping obs.cn-north-4.myhuaweicloud.com
telnet obs.cn-north-4.myhuaweicloud.com 443
```

2. 确认 Endpoint 配置正确
3. 增加超时时间
```properties
ConnectTimeoutSec=30
RequestTimeoutSec=60
```

4. 检查防火墙设置

### 8. DNS 解析失败

**错误信息**:
```
Name lookup error
Failed to connect
```

**解决方案**:
1. 检查 DNS 配置
```bash
cat /etc/resolv.conf
```

2. 尝试使用其他 DNS 服务器
3. 检查 `/etc/hosts` 文件

## 📊 性能问题

### 9. TPS 很低

**可能原因**:
1. 并发数过低
2. 网络带宽瓶颈
3. 服务端性能限制

**解决方案**:
1. 增加并发数
```properties
ThreadsPerUser=10  # 增加线程数
```

2. 检查客户端网卡使用率
```bash
sar -n DEV 1
```

3. 检查服务端性能限制（如带宽限制、QoS）

### 10. 时延很高

**可能原因**:
1. 网络延迟
2. 服务端处理慢
3. 对象过大

**解决方案**:
1. 检查网络延迟
```bash
ping obs.cn-north-4.myhuaweicloud.com
```

2. 减小对象大小
```properties
ObjectSize=4096  # 减小对象大小
```

3. 检查服务端性能

## 🔍 调试技巧

### 启用详细日志

```properties
LogLevel=DEBUG
EnableDetailLog=true
```

### 查看详细日志

```bash
# 查看特定线程的日志
cat logs/task_XXXXXX_XXXXXX/detail_0_part0.csv

# 合并所有线程日志
python scripts/merge_details.py logs/task_XXXXXX_XXXXXX

# 生成可视化报告
python scripts/plot_report.py logs/task_XXXXXX_XXXXXX
```

### 功能测试

运行功能测试脚本验证安装：

```bash
python3 scripts/functional_test.py
```

## 📞 获取帮助

如果以上方案都无法解决问题：

1. 检查日志文件：`logs/task_XXXXXX_XXXXXX/brief.txt`
2. 查看详细日志：`logs/task_XXXXXX_XXXXXX/detail_*.csv`
3. 参考华为云 OBS 文档：https://support.huaweicloud.com/obs/index.html
4. 提交 Issue：请附上配置文件和错误日志

## 📝 常用命令

### 检查环境

```bash
# Python 版本
python3 --version

# OBS SDK 安装
python3 -c "import obs; print('OBS SDK 已安装')"

# 系统限制
ulimit -n

# 网络连通性
ping obs.cn-north-4.myhuaweicloud.com
```

### 清理测试数据

```bash
# 清理日志
rm -rf logs/*

# 清理检查点
rm -rf upload_checkpoint/*
```
