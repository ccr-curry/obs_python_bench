# OBS Python SDK Benchmark Tool (obs_python_bench)

![Python](https://img.shields.io/badge/Python-3.7%2B-blue.svg)
![License](https://img.shields.io/badge/License-Apache_2.0-green.svg)

`obs_python_bench` 是一款专为华为云对象存储服务 (OBS) 打造的工业级 Python 压测工具。它基于官方 OBS Python SDK 开发，与 C 版本 (`obs_c_bench`) 功能完全一致，采用了高性能并发架构，旨在帮助开发者、架构师和测试工程师准确评估云存储后端的极限 TPS、吞吐带宽以及长尾时延表现。

---

## 🌟 核心特性 (Key Features)

* **高性能并发架构**: 基于 `concurrent.futures.ThreadPoolExecutor` 实现多线程并发，工作线程执行请求及本地统计数据收集。
* **确定性极速哈希打散**: 内置高性能 SplitMix64 位混合算法。开启 `ObjNamePatternHash=true` 后，会自动计算出一个 32 位十六进制字符的随机前缀，**彻底消除云存储底层分片的热点瓶颈**。算法具备极高性能与强确定性，确保先执行 PUT 压测后，再次执行 GET 压测能够 100% 精确命中已上传的对象。
* **零拷贝异构数据校验**: 支持 `EnableDataValidation=true`。工具在内存中预分配 1MB 的确定性特征环形缓冲区（Pattern Buffer）。下载过程实时计算绝对偏移量，进行异构比对。即使并发 Range 下载，也能在极低 CPU 消耗下完成严格的**数据一致性校验**，精准捕获静默错误 (DataConsistencyError)。
* **智能多租户桶路由**: 支持 `users.dat` 批量加载多账户。动态桶名拼接策略：自动按照 `{ak_lowercase}.{BucketNamePrefix}` 的格式将流量路由至各账户的专属桶，或通过 `BucketNameFixed` 强制打向固定桶。
* **防爆内存的海量流水落盘**: 开启 `EnableDetailLog=true` 后，支持请求级明细流水落盘。工具自动按任务时间戳创建独立隔离目录。单线程流水文件达到大记录数自动滚动切分（Rotation），防范长时间高并发测试导致的磁盘爆满与后处理 OOM。

---

## 🛠️ 安装与配置 (Installation)

### 1. 环境要求

* Python 3.7+
* Linux 环境 (CentOS / Ubuntu 等)

### 2. 安装 Python SDK

使用提供的脚本从源码安装华为云 OBS Python SDK：

```bash
bash scripts/install_sdk.sh
```

或者手动安装：

```bash
cd /path/to/huaweicloud-sdk-python-obs
python setup.py install
```

### 3. 配置文件

#### `config.dat` (压测场景参数)

```properties
# ==================== 网络与认证 =====================
Endpoint=obs.cn-north-4.myhuaweicloud.com   # 目标区域地址
Protocol=https                              # 协议选择 (http/https)
IsTemporaryToken=false                      # 是否启用 STS 临时凭证

# ==================== 存储与桶策略 =====================
BucketNameFixed=zengyu-test-0405            # 固定桶名 (最高优先级)
BucketNamePrefix=bench-bucket               # 动态前缀 (若 Fixed 为空，格式为 {ak_lowercase}.prefix)
BucketLocation=cn-north-4                   # 桶所在区域 (Case 101/104 必填)

# ==================== 对象属性 =====================
TestCase=201                                # 压测动作指令 (详见下方列表)
KeyPrefix=python-bench-test                 # 对象名前缀
ObjectSize=4096                             # 单个对象大小 (字节)，支持范围配置如 1024~4096
PartSize=5242880                            # 分段上传单段大小 (字节)
EnableDataValidation=false                  # 是否开启强一致性数据校验
EnableDetailLog=true                        # 是否开启详细请求日志记录 (detail.csv)
UploadFilePath=test_data.bin                # 断点续传本地文件路径 (Case 230 必填)

# ==================== 并发控制 =====================
Users=1                                     # 并发用户数 (加载 users.dat 中的前几个账户)
ThreadsPerUser=1000                         # 单一用户压测线程数
RequestsPerThread=10000                     # 单线程发流请求数上限 (达到即退出)
RunSeconds=300                              # 全局运行时间上限 (秒)
```

**支持的 `TestCase` 列表**：
- `101`: **创建桶** (`CreateBucket`)
- `104`: **删除桶** (`DeleteBucket`)
- `201`: **上传对象** (`PutObject`)
- `202`: **下载对象** (`GetObject`)
- `204`: **删除对象** (`DeleteObject`)
- `216`: **分段上传** (`MultipartUpload`)
- `230`: **断点续传** (`ResumableUploadFile`)
- `900`: **混合模式** (`MixMode`)

#### `users.dat` (多租户凭证)

⚠️ **安全警告**：由于此处包含真实 AK/SK，请勿将此文件提交到代码仓库。
```csv
# username, ak, sk
user1, YOUR_AK_1, YOUR_SK_1
user2, YOUR_AK_2, YOUR_SK_2
```

---

## 🚀 执行与自动化 (Execution)

### 执行压测

工具默认读取当前目录下的 `config.dat`：

```bash
python src/main.py
```

可通过 CLI 参数覆盖 TestCase 实现串联执行：

```bash
python src/main.py 201
python src/main.py 202
```

---

## 📈 日志与数据看板 (Reporting)

开启 `EnableDetailLog=true` 后，每次运行会在 `logs/` 目录下生成任务文件夹。目录结构如下：
* `brief.txt`: 全局配置与汇总报告（总 TPS、带宽及长尾时延快照）。
* `realtime.txt`: 每 3 秒一采样的运行监控状态。
* `detail_X_partY.csv`: 高性能、多线程切割的底层请求明细流水。

---

## ⚠️ 注意事项 (Notes)

1. **PYTHONPATH 设置**: 运行前必须设置 `PYTHONPATH` 环境变量指向 `src` 目录
2. **桶不存在**: 如果使用动态桶名前缀，需要先创建桶或使用固定桶名
3. **ULIMIT 限制**：在进行高并发（如 >1000 线程）压测前，请确保操作系统已提升文件句柄上限（`ulimit -n 655350`），否则由于套接字枯竭会导致大量错误。
4. **网卡与带宽**：压测极致吞吐时，请监控压测机本地的网卡带宽使用率（通过 `sar -n DEV 1`），避免因客户端网卡跑满导致的时延虚高。
5. **大容量日志**：长稳压测开启流水落盘会占用显著磁盘空间，请提前预留足够存储容量。
6. **SDK 版本**: 确保使用华为云 OBS Python SDK 3.26.2 或更高版本
