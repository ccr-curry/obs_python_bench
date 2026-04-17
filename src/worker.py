#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
工作线程模块
执行具体的压测任务
"""

import time
import threading
import random
from datetime import datetime
from log import LOG_DEBUG, LOG_INFO, LOG_WARN, LOG_ERROR
from obs_adapter import OBSAdapter


# 请求记录结构
class ReqRecord:
    """请求记录"""

    def __init__(self):
        self.timestamp_s = 0.0
        self.op_type = 0
        self.key = ""
        self.latency_ms = 0.0
        self.status_code = 0
        self.http_code = 0
        self.bytes = 0
        self.request_id = "-"


# 线程统计结构
class ThreadStats:
    """线程统计"""

    def __init__(self):
        self.success_count = 0
        self.fail_403_count = 0
        self.fail_404_count = 0
        self.fail_409_count = 0
        self.fail_4xx_other_count = 0
        self.fail_5xx_count = 0
        self.fail_other_count = 0
        self.fail_validation_count = 0
        self.total_success_bytes = 0
        self.total_latency_ms = 0.0
        self.max_latency_ms = 0.0
        self.min_latency_ms = float('inf')


# 工作参数结构
class WorkerArgs:
    """工作线程参数"""

    def __init__(self, thread_id, config, stop_timestamp_ms,
                effective_ak, effective_sk, effective_token, effective_bucket, username):
        self.thread_id = thread_id
        self.config = config
        self.stop_timestamp_ms = stop_timestamp_ms
        self.effective_ak = effective_ak
        self.effective_sk = effective_sk
        self.effective_token = effective_token
        self.effective_bucket = effective_bucket
        self.username = username

        # 统计信息
        self.stats = ThreadStats()

        # 模式缓冲区
        self.pattern_size = 1024 * 1024  # 1MB
        self.pattern_mask = self.pattern_size - 1
        self.pattern_buffer = bytearray(self.pattern_size)

        # 填充模式缓冲区
        self._fill_pattern_buffer()

        # 数据获取方法（供OBS适配器使用）
        self.get_data = self._get_data_from_buffer

        # OBS客户端（延迟初始化）
        self.obs_client = None
        self._lock = threading.Lock()

    def _fill_pattern_buffer(self, seed=0):
        """填充模式缓冲区（确定性数据）"""
        A = 1664525
        C = 1013904223
        s = seed
        for i in range(self.pattern_size):
            self.pattern_buffer[i] = (i * A + C + s) % 255

    def _get_data_from_buffer(self, size, offset=0):
        """从模式缓冲区获取数据"""
        if offset + size <= self.pattern_size:
            return bytes(self.pattern_buffer[offset:offset + size])
        else:
            # 环形访问
            data = bytearray(size)
            bytes_copied = 0
            current_offset = offset & self.pattern_mask
            while bytes_copied < size:
                available = self.pattern_size - current_offset
                to_copy = min(size - bytes_copied, available)
                data[bytes_copied:bytes_copied + to_copy] = self.pattern_buffer[current_offset:current_offset + to_copy]
                bytes_copied += to_copy
                current_offset = (current_offset + to_copy) & self.pattern_mask
            return bytes(data)

    def init_obs_client(self):
        """初始化OBS客户端（线程安全）"""
        with self._lock:
            if self.obs_client is None:
                self.obs_client = OBSAdapter(self)

    def get_obs_client(self):
        """获取OBS客户端"""
        if self.obs_client is None:
            self.init_obs_client()
        return self.obs_client


# 全局优雅退出标志
g_graceful_stop = False
g_stop_lock = threading.Lock()


def get_process_stats():
    """
    获取进程的系统资源使用情况

    Returns:
        dict: 包含 CPU 和内存使用率的字典
    """
    try:
        import psutil
        process = psutil.Process()

        # CPU 使用率（百分比）
        cpu_percent = process.cpu_percent(interval=0.1)

        # 内存使用情况
        memory_info = process.memory_info()
        memory_percent = process.memory_percent()

        # 线程数
        num_threads = process.num_threads()

        # 文件描述符数量
        try:
            num_fds = process.num_fds() if hasattr(process, 'num_fds') else 0
        except:
            num_fds = 0

        return {
            'cpu_percent': cpu_percent,
            'memory_rss': memory_info.rss,  # 物理内存（字节）
            'memory_vms': memory_info.vms,  # 虚拟内存（字节）
            'memory_percent': memory_percent,
            'num_threads': num_threads,
            'num_fds': num_fds
        }
    except ImportError:
        # psutil 未安装，返回默认值
        return {
            'cpu_percent': 0,
            'memory_rss': 0,
            'memory_vms': 0,
            'memory_percent': 0,
            'num_threads': 0,
            'num_fds': 0
        }
    except Exception as e:
        LOG_DEBUG("Failed to get process stats: %s", str(e))
        return {
            'cpu_percent': 0,
            'memory_rss': 0,
            'memory_vms': 0,
            'memory_percent': 0,
            'num_threads': 0,
            'num_fds': 0
        }


def set_graceful_stop(value):
    """设置优雅退出标志"""
    global g_graceful_stop
    with g_stop_lock:
        g_graceful_stop = value


def get_graceful_stop():
    """获取优雅退出标志"""
    global g_graceful_stop
    with g_stop_lock:
        return g_graceful_stop


# SplitMix64 快速混合算法
def fast_mix64(z):
    """SplitMix64 快速混合算法"""
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9
    z = (z ^ (z >> 27)) * 0x94d049bb133111eb
    return z ^ (z >> 31)


def fast_u128_to_hex32(v1, v2):
    """将128位整数转换为32字符十六进制字符串"""
    hex_chars = "0123456789abcdef"
    result = []
    for i in range(16):
        result.append(hex_chars[v2 & 0xf])
        v2 >>= 4
        result.append(hex_chars[v1 & 0xf])
        v1 >>= 4
    return ''.join(reversed(result))


def infer_http_code(status):
    """根据SDK状态码推断HTTP状态码"""
    # 简化版本，根据实际情况扩展
    if status >= 200 and status < 300:
        return 200
    elif status == 403:
        return 403
    elif status == 404:
        return 404
    elif status == 409:
        return 409
    elif status >= 400 and status < 500:
        return 400
    elif status >= 500:
        return 500
    else:
        return 0


def generate_key(config, username, thread_id, object_seq_id):
    """生成对象键"""
    if config.obj_name_pattern_hash:
        # 使用哈希前缀
        seed = (thread_id << 32) ^ object_seq_id
        part1 = fast_mix64(seed + 0x9e3779b97f4a7c15)
        part2 = fast_mix64(part1 + 0x9e3779b97f4a7c15)
        hex_prefix = fast_u128_to_hex32(part1, part2)
        return f"{hex_prefix}-{config.key_prefix}-{username}-{thread_id}-{object_seq_id}"
    else:
        # 不使用哈希前缀
        return f"{config.key_prefix}-{username}-{thread_id}-{object_seq_id}"


def worker_routine(args):
    """
    工作线程主函数

    Args:
        args: WorkerArgs 参数
    """
    # 初始化OBS客户端
    obs = args.get_obs_client()

    # 计算总请求数
    reqs_per_op = args.config.requests_per_thread if args.config.requests_per_thread > 0 else 1
    if args.config.use_mix_mode:
        total_planned_requests = args.config.mix_loop_count * args.config.mix_op_count * reqs_per_op
    else:
        total_planned_requests = args.config.requests_per_thread

    # 初始化随机种子
    random.seed(int(time.time()) ^ args.thread_id)

    # 详情日志文件
    detail_fp = None
    batch_buffer = []
    batch_count = 0
    file_part_idx = 0
    total_written_rows = 0
    BATCH_SIZE = 1000
    MAX_ROWS_PER_FILE = 1000000

    if args.config.enable_detail_log:
        import os
        detail_filename = os.path.join(
            args.config.task_log_dir,
            f"detail_{args.thread_id}_part{file_part_idx}.csv"
        )
        detail_fp = open(detail_filename, 'w', encoding='utf-8')
        detail_fp.write("Timestamp(s),OpType,Bucket,Key,Latency(ms),SDKStatus,HTTPCode,Bytes,RequestID\n")

    op_index = 0

    while not get_graceful_stop():
        # 检查时间限制
        current_ms = time.time() * 1000.0
        if current_ms >= args.stop_timestamp_ms:
            break

        # 检查请求数限制
        if total_planned_requests > 0 and op_index >= total_planned_requests:
            break

        # 确定当前操作类型
        current_case = args.config.test_case
        selected_range = None
        object_seq_id = op_index

        if args.config.use_mix_mode:
            current_block_idx = op_index // reqs_per_op
            mix_idx = current_block_idx % args.config.mix_op_count
            current_case = args.config.mix_ops[mix_idx]
            current_loop_iteration = op_index // (args.config.mix_op_count * reqs_per_op)
            current_req_in_block = op_index % reqs_per_op
            object_seq_id = current_loop_iteration * reqs_per_op + current_req_in_block

        # 生成对象键
        key = generate_key(args.config, args.username, args.thread_id, object_seq_id)

        # 确定对象大小
        if args.config.is_dynamic_size:
            current_req_size = random.randint(args.config.object_size_min, args.config.object_size_max)
        else:
            current_req_size = args.config.object_size_max

        # 多段上传时计算实际大小
        if current_case == args.config.TEST_CASE_MULTIPART:
            p_size = args.config.part_size if args.config.part_size > 0 else (5 * 1024 * 1024)
            current_req_size = args.config.parts_for_each_upload_id * p_size

        # 记录开始时间
        abs_timestamp = time.time()
        start_time = time.perf_counter()

        # 执行操作
        status = 0
        request_id = "-"

        try:
            if current_case == args.config.TEST_CASE_CREATE_BUCKET:
                status, request_id = obs.run_create_bucket()

            elif current_case == args.config.TEST_CASE_DELETE_BUCKET:
                status, request_id = obs.run_delete_bucket()

            elif current_case == args.config.TEST_CASE_PUT:
                data = args.get_data(current_req_size)
                status, request_id = obs.run_put_object(key, data)

            elif current_case == args.config.TEST_CASE_GET:
                if args.config.range_count > 0:
                    r_idx = random.randint(0, args.config.range_count - 1)
                    selected_range = args.config.range_options[r_idx]
                status, request_id, _ = obs.run_get_object(key, selected_range)

            elif current_case == args.config.TEST_CASE_DELETE:
                status, request_id = obs.run_delete_object(key)

            elif current_case == args.config.TEST_CASE_MULTIPART:
                part_size = args.config.part_size if args.config.part_size > 0 else (5 * 1024 * 1024)
                status, request_id = obs.run_multipart_upload(
                    key, part_size, args.config.parts_for_each_upload_id
                )

            elif current_case == args.config.TEST_CASE_RESUMABLE:
                if args.config.upload_file_path:
                    status, request_id = obs.run_resumable_upload(
                        key, args.config.upload_file_path, args.config.resumable_task_num
                    )
                else:
                    status = -1

        except Exception as e:
            LOG_ERROR("Operation failed: %s, Error: %s", key, str(e))
            status = -1

        # 计算时延
        end_time = time.perf_counter()
        latency_ms = (end_time - start_time) * 1000.0

        # 确定HTTP状态码
        if status == 200:
            if current_case == args.config.TEST_CASE_GET and selected_range is not None:
                http_code = 206
            elif current_case in [args.config.TEST_CASE_DELETE, args.config.TEST_CASE_DELETE_BUCKET]:
                http_code = 204
            else:
                http_code = 200
        else:
            http_code = infer_http_code(status)
            # 只有当服务端返回明确的5xx且有RequestID时，才计入5xx失败
            if http_code >= 500 and http_code < 600:
                if request_id == '-' or not request_id:
                    http_code = 0

        # 记录详情
        if detail_fp is not None:
            record = ReqRecord()
            record.timestamp_s = abs_timestamp
            record.op_type = current_case
            record.key = key
            record.latency_ms = latency_ms
            record.status_code = status
            record.http_code = http_code
            record.bytes = current_req_size
            record.request_id = request_id

            batch_buffer.append(record)
            batch_count += 1

            # 批量写入
            if batch_count >= BATCH_SIZE:
                for rec in batch_buffer:
                    detail_fp.write(
                        f"{rec.timestamp_s:.3f},{rec.op_type},{args.effective_bucket},"
                        f"{rec.key},{rec.latency_ms:.2f},{rec.status_code},"
                        f"{rec.http_code},{rec.bytes},{rec.request_id}\n"
                    )
                total_written_rows += batch_count
                batch_buffer.clear()
                batch_count = 0

                # 文件滚动
                if total_written_rows >= MAX_ROWS_PER_FILE:
                    detail_fp.close()
                    file_part_idx += 1
                    total_written_rows = 0
                    detail_filename = f"{args.config.task_log_dir}/detail_{args.thread_id}_part{file_part_idx}.csv"
                    detail_fp = open(detail_filename, 'w', encoding='utf-8')
                    detail_fp.write("Timestamp(s),OpType,Bucket,Key,Latency(ms),SDKStatus,HTTPCode,Bytes,RequestID\n")

        # 更新统计
        if status == 200:
            args.stats.success_count += 1
            args.stats.total_success_bytes += current_req_size
            args.stats.total_latency_ms += latency_ms
            if latency_ms > args.stats.max_latency_ms:
                args.stats.max_latency_ms = latency_ms
            if latency_ms < args.stats.min_latency_ms:
                args.stats.min_latency_ms = latency_ms
        else:
            if http_code == 403:
                args.stats.fail_403_count += 1
            elif http_code == 404:
                args.stats.fail_404_count += 1
            elif http_code == 409:
                args.stats.fail_409_count += 1
            elif 400 <= http_code < 500:
                args.stats.fail_4xx_other_count += 1
            elif 500 <= http_code < 600:
                args.stats.fail_5xx_count += 1
            else:
                args.stats.fail_other_count += 1

            # 错误时短暂休眠
            time.sleep(0.05)

        op_index += 1

    # 关闭详情日志文件
    if detail_fp is not None:
        if batch_buffer:
            for rec in batch_buffer:
                detail_fp.write(
                    f"{rec.timestamp_s:.3f},{rec.op_type},{args.effective_bucket},"
                    f"{rec.key},{rec.latency_ms:.2f},{rec.status_code},"
                    f"{rec.http_code},{rec.bytes},{rec.request_id}\n"
                )
        detail_fp.close()

    # 关闭OBS客户端
    obs.close()

    LOG_DEBUG("Worker thread %d completed, processed %d requests", args.thread_id, op_index)
