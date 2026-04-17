# 最佳实践指南

本文档提供使用 obs_python_bench 工具的最佳实践建议。

## 🎯 测试场景设计

### 1. 性能基准测试

**目的**: 建立性能基线，对比不同配置的性能差异

**推荐配置**:
```properties
# 基准测试配置
TestCase=201
Users=1
ThreadsPerUser=10
RequestsPerThread=100
ObjectSize=1048576  # 1MB
EnableDetailLog=true
RunSeconds=0  # 固定请求数
```

**分析要点**:
- 记录平均 TPS
- 记录 P50/P90/P95/P99 时延
- 记录吞吐量
- 保存 brief.txt 作为基线数据

### 2. 容量规划测试

**目的**: 确定系统在不同负载下的性能表现

**测试步骤**:
1. 从低并发开始（ThreadsPerUser=1）
2. 逐步增加并发数（2, 5, 10, 20, 50, 100）
3. 观察性能拐点
4. 找到最大可支持的并发数

**关键指标**:
- 成功率（应保持 >99%）
- 时延 P99（应 <1000ms）
- TPS 峰值

### 3. 稳定性测试

**目的**: 验证系统长时间运行的稳定性

**推荐配置**:
```properties
TestCase=201
Users=1
ThreadsPerUser=10
RunSeconds=3600  # 运行1小时
RequestsPerThread=0  # 不限制请求数
EnableDetailLog=true
```

**监控要点**:
- 观察 TPS 是否平稳
- 检查是否有内存泄漏
- 验证错误率不随时间增加
- 检查日志文件大小

### 4. 极限压力测试

**目的**: 找到系统的性能极限

**方法**:
- 逐步增加并发数直到出现大量错误
- 或逐步增加对象大小直到网络饱和
- 记录极限值

## 📋 配置最佳实践

### 1. 并发配置

**小文件场景** (对象 < 100KB):
```properties
ThreadsPerUser=50  # 高并发
ObjectSize=10240
```

**大文件场景** (对象 > 10MB):
```properties
ThreadsPerUser=5   # 低并发
ObjectSize=10485760
```

**均衡配置**:
```properties
ThreadsPerUser=20
ObjectSize=1048576  # 1MB
```

### 2. 对象大小配置

**测试建议**:
- 小文件: 4KB - 100KB
- 中等文件: 1MB - 10MB
- 大文件: > 10MB

**动态范围测试**:
```properties
ObjectSize=1024~1048576  # 1KB ~ 1MB 随机
```

### 3. 日志配置

**性能测试** (关闭详细日志):
```properties
EnableDetailLog=false  # 减少I/O开销
```

**功能测试** (开启详细日志):
```properties
EnableDetailLog=true   # 便于问题诊断
```

### 4. 超时配置

**局域网环境**:
```properties
ConnectTimeoutSec=5
RequestTimeoutSec=10
```

**公网环境**:
```properties
ConnectTimeoutSec=10
RequestTimeoutSec=30
```

**高延迟环境**:
```properties
ConnectTimeoutSec=30
RequestTimeoutSec=60
```

## 🔧 运行环境优化

### 1. 系统配置

**提高文件句柄限制**:
```bash
# 临时修改
ulimit -n 655350

# 永久修改（需root）
echo "* soft nofile 655350" >> /etc/security/limits.conf
echo "* hard nofile 655350" >> /etc/security/limits.conf
```

**优化网络参数**:
```bash
# 增加本地端口范围
echo "net.ipv4.ip_local_port_range = 1024 65535" >> /etc/sysctl.conf
sysctl -p
```

### 2. 客户端机器选择

**推荐配置**:
- CPU: 4核以上
- 内存: 8GB 以上
- 网络: 千兆网卡
- 磁盘: SSD（如需记录详细日志）

**避免**:
- 虚拟机网络带宽受限
- 磁盘空间不足
- CPU 过载

## 📊 结果分析

### 1. 识别性能瓶颈

**网络瓶颈**:
- 吞吐量不再随并发增加而增长
- 时延随并发增加急剧上升

**服务端瓶颈**:
- TPS 达到上限后不再增长
- 出现大量 5xx 错误

**客户端瓶颈**:
- CPU 使用率 100%
- 网卡跑满

### 2. 时延分析

查看详细日志中的时延分布：
```bash
python scripts/merge_details.py logs/task_XXXXXX_XXXXXX
python scripts/plot_report.py logs/task_XXXXXX_XXXXXX
```

**关注要点**:
- P50 时延: 50% 请求的时延
- P90 时延: 90% 请求的时延
- P99 时延: 99% 请求的时延（长尾）
- 最大时延: 最坏情况

### 3. 错误分析

**常见错误模式**:
- 大量 404: 对象不存在或配置错误
- 大量 403: 权限不足
- 大量 503: 服务端过载
- 大量超时: 网络问题或服务端慢

## 🎯 不同场景的测试策略

### 1. 上传性能优化

**测试目标**: 最大化上传吞吐量

**策略**:
1. 使用分段上传（TestCase 216）
2. 适当增大段大小（PartSize）
3. 调整并发数找到最佳值

**测试配置**:
```properties
TestCase=216
ThreadsPerUser=10
PartSize=10485760  # 10MB 段大小
PartsForEachUploadID=10
```

### 2. 下载性能优化

**测试目标**: 最大化下载吞吐量和响应速度

**策略**:
1. 使用 Range 下载并行化
2. 增加并发数
3. 监控客户端网卡使用率

**测试配置**:
```properties
TestCase=202
ThreadsPerUser=20
Range=bytes=0-524288;bytes=524289-1048576
```

### 3. 删除性能测试

**注意事项**:
- 删除操作不可逆
- 建议在测试桶中进行
- 考虑批量删除的性能

## 🔄 持续集成

### CI/CD 集成

**自动化测试脚本**:
```bash
#!/bin/bash
export PYTHONPATH=/path/to/obs_python_bench/src:$PYTHONPATH

# 功能测试
python src/main.py config.dat 201
python src/main.py config.dat 202
python src/main.py config.dat 204

# 回归测试基准
python scripts/functional_test.py
```

### 性能回归检测

1. 建立性能基线
2. 定期运行相同测试
3. 对比 TPS 和时延指标
4. 识别性能退化

## 📝 测试报告

### 报告应包含的信息

1. **测试环境**
   - 客户端配置
   - 网络状况
   - OBS 区域

2. **测试配置**
   - 并发数
   - 对象大小
   - 运行时长

3. **测试结果**
   - TPS
   - 吞吐量
   - 时延分布
   - 成功率
   - 错误分类

4. **分析和建议**
   - 性能瓶颈分析
   - 优化建议
   - 风险评估

## 🚀 高级技巧

### 1. 混合场景测试

模拟真实业务场景的组合操作：
```properties
TestCase=900
MixOperation=201,202,204  # 上传、下载、删除
MixLoopCount=10
```

### 2. 数据一致性验证

启用数据校验验证上传下载的正确性：
```properties
EnableDataValidation=true
```

### 3. 热点打散

使用哈希前缀避免数据分布不均：
```properties
ObjNamePatternHash=true
```

### 4. 多租户测试

配置多个账户模拟多租户场景：
```properties
Users=5
ThreadsPerUser=10
```

在 `users.dat` 中配置多个账户。

## ⚠️ 常见错误

### 1. 忽略预热期

**错误**: 直接从测试开始记录数据

**正确**: 先预热一段时间，再记录数据

### 2. 忽略资源清理

**错误**: 测试后不清理数据

**正确**: 测试完成后清理测试数据
```bash
# 删除测试对象
python src/main.py config.dat 204
```

### 3. 忽略系统限制

**错误**: 不调整 ulimit 就进行高并发测试

**正确**: 测试前调整系统参数
```bash
ulimit -n 655350
```

### 4. 过度依赖平均值

**错误**: 只看平均时延

**正确**: 关注 P90/P99 长尾时延

## 📚 参考资料

- 华为云 OBS 文档: https://support.huaweicloud.com/obs/index.html
- Python SDK 文档: /path/to/huaweicloud-sdk-python-obs/README.md
- obs_c_bench 文档: /path/to/obs_c_bench/README.md
