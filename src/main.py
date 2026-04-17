#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
OBS Python 压测工具主程序
"""

import sys
import os
import signal
import time
import threading
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from log import LOG_INFO, LOG_ERROR, LOG_WARN, log_level_to_string, LogLevel, set_log_level
from config_loader import Config, load_config, load_users_file
from worker import WorkerArgs, worker_routine, set_graceful_stop, get_graceful_stop


class MonitorArgs:
    """监控线程参数"""

    def __init__(self):
        self.t_args = []  # WorkerArgs 列表
        self.thread_count = 0
        self.interval_sec = 3
        self.stop_flag = False
        self.task_log_dir = ""
        self.start_time = None
        self.enable_resource_monitor = True  # 是否启用资源监控


def signal_handler(signum, frame):
    """信号处理器"""
    if not get_graceful_stop():
        LOG_WARN("[WARN] Received SIGINT (1/2). Initiating graceful shutdown... Please wait.")
        LOG_WARN("       Press CTRL+C again to FORCE QUIT if it hangs.")
        set_graceful_stop(True)
    else:
        LOG_ERROR("[FATAL] Received SIGINT (2/2). Force quitting immediately!")
        sys.exit(1)


def print_usage():
    """打印使用说明"""
    usage_text = """
用法: python main.py [选项] [测试用例] [配置文件]

选项:
  -h, --help              显示此帮助信息

参数:
  测试用例                指定要执行的测试用例编号
  配置文件                指定配置文件路径 (默认: config.dat)

测试用例编号:
  101                     创建存储桶 (Create Bucket)
  104                     删除存储桶 (Delete Bucket)
  201                     上传对象 (Put Object)
  202                     下载对象 (Get Object)
  204                     删除对象 (Delete Object)
  216                     分段上传 (Multipart Upload)
  230                     断点续传 (Resumable Upload)
  900                     混合模式 (Mix Mode)

使用示例:
  # 使用默认配置文件运行测试用例 201 (上传对象)
  python main.py 201

  # 使用自定义配置文件
  python main.py 201 my_config.dat

  # 仅使用配置文件中的测试用例
  python main.py my_config.dat

  # 显示帮助信息
  python main.py -h
  python main.py --help

配置文件格式:
  工具使用键值对格式的配置文件，每行一个配置项
  例如: endpoint=obs.cn-south-1.myhuaweicloud.com

必需文件:
  - config.dat            配置文件 (或使用自定义配置文件)
  - users.dat             用户凭证文件 (AK/SK)

输出目录:
  - logs/                 测试日志和报告输出目录

更多信息请参考:
  - README.md             项目说明文档
  - TROUBLESHOOTING.md    故障排除指南
  - BEST_PRACTICES.md     最佳实践指南
"""
    print(usage_text)


def setup_signal_handlers():
    """设置信号处理器"""
    # 忽略 SIGPIPE
    signal.signal(signal.SIGPIPE, signal.SIG_IGN)
    # 处理 SIGINT
    signal.signal(signal.SIGINT, signal_handler)


def log_level_to_string(level):
    """将日志级别转换为字符串"""
    if level == LogLevel.DEBUG:
        return "DEBUG"
    elif level == LogLevel.INFO:
        return "INFO"
    elif level == LogLevel.WARN:
        return "WARN"
    elif level == LogLevel.ERROR:
        return "ERROR"
    elif level == LogLevel.OFF:
        return "OFF"
    else:
        return "UNKNOWN"


def save_benchmark_report(config, total, success, fail,
                         f403, f404, f409, f4other, f5xx, fother, fvalidate,
                         tps, throughput, enable_resource_monitor=False):
    """
    保存压测报告

    Args:
        config: 配置对象
        total, success, fail: 总计、成功、失败数
        f403, f404, f409, f4other, f5xx, fother, fvalidate: 各类失败数
        tps: 每秒请求数
        throughput: 吞吐量 (MB/s)
        enable_resource_monitor: 是否启用了资源监控
    """
    filepath = os.path.join(config.task_log_dir, "brief.txt")

    # 获取系统资源使用情况
    cpu_usage = 0.0
    memory_usage = 0.0
    memory_mb = 0.0
    num_threads = 0
    num_fds = 0

    if enable_resource_monitor:
        try:
            from worker import get_process_stats
            stats = get_process_stats()
            cpu_usage = stats['cpu_percent']
            memory_usage = stats['memory_percent']
            memory_mb = stats['memory_rss'] / 1024.0 / 1024.0
            num_threads = stats['num_threads']
            num_fds = stats['num_fds']
        except Exception:
            pass

    try:
        with open(filepath, 'w', encoding='utf-8') as fp:
            fp.write("===========================================\n")
            fp.write("      OBS Python SDK Benchmark Report     \n")
            fp.write("===========================================\n")

            now = datetime.now()
            fp.write(f"Execution Time:      {now.strftime('%Y-%m-%d %H:%M:%S')}\n")

            fp.write("---------------- Configuration ----------------\n")
            fp.write("[Environment]\n")
            fp.write(f"  Endpoint:          {config.endpoint}\n")
            fp.write(f"  LogLevel:          {log_level_to_string(config.log_level)}\n")
            fp.write(f"  Bucket(Fixed):     {config.bucket_name_fixed if config.bucket_name_fixed else 'N/A'}\n")
            fp.write(f"  Bucket(Prefix):    {config.bucket_name_prefix if config.bucket_name_prefix else 'N/A'}\n")
            fp.write(f"  STS Auth Mode:     {'true' if config.is_temporary_token else 'false'}\n")

            fp.write("[Network]\n")
            fp.write(f"  Protocol:          {config.protocol}\n")
            fp.write(f"  KeepAlive:         {'true' if config.keep_alive else 'false'}\n")
            fp.write(f"  ConnectTimeout:    {config.connect_timeout_sec} sec\n")
            fp.write(f"  RequestTimeout:    {config.request_timeout_sec} sec\n")

            fp.write("[TestPlan]\n")
            fp.write(f"  Total Threads:     {config.threads} ({config.loaded_user_count} Users x {config.threads_per_user} Threads/User)\n")
            if config.run_seconds > 0:
                fp.write(f"  RunSeconds:        {config.run_seconds} (Time Limited)\n")
            else:
                fp.write(f"  RunSeconds:        {config.run_seconds} (No Limit)\n")

            if config.use_mix_mode:
                fp.write(f"  TestMode:          Mixed Operations (900)\n")
                fp.write(f"  MixLoopCount:      {config.mix_loop_count}\n")
            else:
                fp.write(f"  TestMode:          Standard TestCase ({config.test_case})\n")

            fp.write(f"  Reqs/Thread:       {config.requests_per_thread}\n")

            fp.write("[ObjectSettings]\n")
            if config.is_dynamic_size:
                fp.write(f"  ObjectSize:        {config.object_size_min} ~ {config.object_size_max} bytes (Dynamic)\n")
            else:
                fp.write(f"  ObjectSize:        {config.object_size_max} bytes\n")
            fp.write(f"  PartSize:          {config.part_size} bytes\n")
            fp.write(f"  Parts/Upload:      {config.parts_for_each_upload_id}\n")
            fp.write(f"  KeyPrefix:         {config.key_prefix}\n")
            fp.write(f"  KeyHashPrefix:     {'true' if config.obj_name_pattern_hash else 'false'}\n")

            fp.write("[Resumable & Validation]\n")
            fp.write(f"  EnableCheckpoint:  {'true' if config.enable_checkpoint else 'false'}\n")
            fp.write(f"  ResumableTaskNum:  {config.resumable_task_num}\n")
            fp.write(f"  UploadFilePath:    {config.upload_file_path if config.upload_file_path else 'N/A'}\n")
            fp.write(f"  DataValidation:    {'true' if config.enable_data_validation else 'false'}\n")

            fp.write("[Logging]\n")
            fp.write(f"  DetailLog:         {'true' if config.enable_detail_log else 'false'}\n")

            fp.write("---------------- Statistics -------------------\n")
            fp.write(f"Total Requests:      {total}\n")
            fp.write(f"Success:             {success}\n")
            fp.write(f"Failed:              {fail}\n")
            fp.write(f"  |- 403 (Forbidden):  {f403}\n")
            fp.write(f"  |- 404 (NotFound):   {f404}\n")
            fp.write(f"  |- 409 (Conflict):   {f409}\n")
            fp.write(f"  |- 4xx (Other):      {f4other}\n")
            fp.write(f"  |- 5xx (Server):     {f5xx}\n")
            fp.write(f"  |- Other (Net/SDK):  {fother}\n")
            fp.write(f"  |- Internal Validation Fail: {fvalidate}\n")

            fp.write("\nPerformance:\n")
            fp.write(f"  Final TPS:           {tps:.2f}\n")
            fp.write(f"  Final Throughput:    {throughput:.2f} MB/s\n")

            if enable_resource_monitor:
                fp.write("\n[System Resource]\n")
                fp.write(f"  CPU %%:              {cpu_usage:.1f}\n")
                fp.write(f"  Memory %%:           {memory_usage:.1f}\n")
                fp.write(f"  Memory MB:          {memory_mb:.1f}\n")
                fp.write(f"  Threads:            {num_threads}\n")
                fp.write(f"  File Descriptors:   {num_fds}\n")

            fp.write("===========================================\n")

        LOG_INFO("Execution report saved to: %s", filepath)

    except Exception as e:
        LOG_ERROR("Failed to save report: %s", str(e))


def monitor_routine(m_args):
    """
    监控线程主函数

    Args:
        m_args: MonitorArgs 监控参数
    """
    # 导入系统资源监控函数
    from worker import get_process_stats

    rt_filepath = os.path.join(m_args.task_log_dir, "realtime.txt")

    try:
        if m_args.enable_resource_monitor:
            rt_fp = open(rt_filepath, 'w', encoding='utf-8')
            rt_fp.write("RunTime(s),Process(%),Cumul_TPS,Cumul_BW(MB/s),Success_Rate(%),Total_Reqs,CPU(%),Memory(%),Threads,FDs\n")
            rt_fp.flush()
        else:
            rt_fp = open(rt_filepath, 'w', encoding='utf-8')
            rt_fp.write("RunTime(s),Process(%),Cumul_TPS,Cumul_BW(MB/s),Success_Rate(%),Total_Reqs\n")
            rt_fp.flush()
    except Exception as e:
        LOG_ERROR("Failed to open realtime file: %s", str(e))
        rt_fp = None

    while not m_args.stop_flag and not get_graceful_stop():
        # 等待指定间隔
        for _ in range(m_args.interval_sec * 10):
            if m_args.stop_flag or get_graceful_stop():
                break
            time.sleep(0.1)

        if m_args.stop_flag or get_graceful_stop():
            break

        # 收集统计信息
        current_success = 0
        current_fail = 0
        current_bytes = 0

        for args in m_args.t_args:
            current_success += args.stats.success_count
            current_bytes += args.stats.total_success_bytes
            current_fail += (
                args.stats.fail_403_count +
                args.stats.fail_404_count +
                args.stats.fail_409_count +
                args.stats.fail_4xx_other_count +
                args.stats.fail_5xx_count +
                args.stats.fail_other_count +
                args.stats.fail_validation_count
            )

        current_total = current_success + current_fail
        total_elapsed_s = time.time() - m_args.start_time.timestamp()

        # 获取系统资源使用情况
        cpu_percent = 0.0
        memory_percent = 0.0
        memory_mb = 0.0
        num_threads = 0
        num_fds = 0

        if m_args.enable_resource_monitor:
            try:
                stats = get_process_stats()
                cpu_percent = stats['cpu_percent']
                memory_percent = stats['memory_percent']
                memory_mb = stats['memory_rss'] / 1024.0 / 1024.0
                num_threads = stats['num_threads']
                num_fds = stats['num_fds']
            except Exception as e:
                LOG_DEBUG("Failed to get resource stats: %s", str(e))

        if total_elapsed_s > 0:
            cumul_tps = current_total / total_elapsed_s
            cumul_throughput = (current_bytes / 1024.0 / 1024.0) / total_elapsed_s
            success_rate = (current_success / current_total * 100.0) if current_total > 0 else 0.0

            # 计算进度
            progress_pct = -1.0
            cfg = m_args.t_args[0].config if m_args.t_args else None

            if cfg and cfg.run_seconds > 0:
                progress_pct = (total_elapsed_s / cfg.run_seconds) * 100.0
            elif cfg and cfg.requests_per_thread > 0:
                reqs_per_op = cfg.requests_per_thread if cfg.requests_per_thread > 0 else 1
                expected_total_reqs = 0

                if cfg.use_mix_mode:
                    expected_total_reqs = cfg.threads * cfg.mix_op_count * cfg.mix_loop_count * reqs_per_op
                else:
                    expected_total_reqs = cfg.threads * reqs_per_op

                if expected_total_reqs > 0:
                    progress_pct = (current_total / expected_total_reqs) * 100.0

            if progress_pct > 100.0:
                progress_pct = 100.0

            # 输出监控信息
            if m_args.enable_resource_monitor:
                LOG_INFO("[Monitor] RunTime: %8.1fs | Process: %6.2f%% | TPS: %6.2f | BW: %6.2f MB/s | CPU: %5.1f%% | Mem: %5.1f%% (%.1fMB) | Threads: %d | Reqs: %d",
                        total_elapsed_s, progress_pct, cumul_tps, cumul_throughput,
                        cpu_percent, memory_percent, memory_mb, num_threads, current_total)
            else:
                if progress_pct >= 0.0:
                    LOG_INFO("[Monitor] RunTime: %8.1fs | Process: %6.2f%% | Cumul TPS: %8.2f | Cumul BW: %8.2f MB/s | Success Rate: %7.3f%% | Total Reqs: %d",
                            total_elapsed_s, progress_pct, cumul_tps, cumul_throughput, success_rate, current_total)
                else:
                    LOG_INFO("[Monitor] RunTime: %8.1fs | Process:    N/A | Cumul TPS: %8.2f | Cumul BW: %8.2f MB/s | Success Rate: %7.3f%% | Total Reqs: %d",
                            total_elapsed_s, cumul_tps, cumul_throughput, success_rate, current_total)

            # 写入实时文件
            if rt_fp:
                if m_args.enable_resource_monitor:
                    rt_fp.write(f"{total_elapsed_s:.1f},{max(progress_pct, 0.0):.2f},{cumul_tps:.2f},"
                               f"{cumul_throughput:.2f},{success_rate:.3f},{current_total},"
                               f"{cpu_percent:.1f},{memory_percent:.1f},{num_threads},{num_fds}\n")
                else:
                    rt_fp.write(f"{total_elapsed_s:.1f},{max(progress_pct, 0.0):.2f},{cumul_tps:.2f},"
                               f"{cumul_throughput:.2f},{success_rate:.3f},{current_total}\n")
                rt_fp.flush()

    if rt_fp:
        rt_fp.close()


def main():
    """主函数"""
    # 设置信号处理器
    setup_signal_handlers()

    # 创建必要的目录
    os.makedirs("logs", exist_ok=True)
    os.makedirs("upload_checkpoint", exist_ok=True)

    # 初始化配置
    config = Config()

    # 创建任务日志目录
    now = datetime.now()
    config.task_log_dir = f"logs/task_{now.strftime('%Y%m%d_%H%M%S')}"
    os.makedirs(config.task_log_dir, exist_ok=True)

    # 解析命令行参数
    config_file = "config.dat"
    cli_test_case = 0

    # 处理帮助选项
    if len(sys.argv) > 1 and sys.argv[1] in ['-h', '--help']:
        print_usage()
        return 0

    # 解析测试用例和配置文件参数
    if len(sys.argv) > 1:
        arg = sys.argv[1]
        if arg.isdigit():
            cli_test_case = int(arg)
            # 如果提供了第二个参数，作为配置文件
            if len(sys.argv) > 2:
                config_file = sys.argv[2]
        elif not arg.startswith('-'):
            # 第一个参数不是数字也不是选项，作为配置文件
            config_file = arg
        else:
            # 未知的选项
            LOG_ERROR("Unknown option: %s", arg)
            print_usage()
            return 1

    # 加载配置文件
    if load_config(config_file, config) != 0:
        LOG_ERROR("Failed to load config file: %s", config_file)
        return 1

    # CLI 参数覆盖 TestCase
    if cli_test_case > 0:
        # 验证测试用例是否有效
        valid_test_cases = [
            Config.TEST_CASE_CREATE_BUCKET,    # 101
            Config.TEST_CASE_DELETE_BUCKET,    # 104
            Config.TEST_CASE_PUT,              # 201
            Config.TEST_CASE_GET,              # 202
            Config.TEST_CASE_DELETE,           # 204
            Config.TEST_CASE_MULTIPART,        # 216
            Config.TEST_CASE_RESUMABLE,        # 230
            Config.TEST_CASE_MIX               # 900
        ]

        if cli_test_case not in valid_test_cases:
            LOG_ERROR("Invalid test case: %d", cli_test_case)
            LOG_ERROR("Valid test cases are: 101, 104, 201, 202, 204, 216, 230, 900")
            print_usage()
            return 1

        config.test_case = cli_test_case
        if cli_test_case == Config.TEST_CASE_MIX and config.mix_op_count > 0:
            config.use_mix_mode = True
        else:
            config.use_mix_mode = False

    # 初始化日志
    set_log_level(config.log_level)
    LOG_INFO("--- OBS Python SDK Benchmark Tool ---")
    LOG_INFO("Task Output Dir: %s", config.task_log_dir)

    # 多段上传必须配置 PartsForEachUploadID
    if config.test_case == Config.TEST_CASE_MULTIPART:
        if config.parts_for_each_upload_id <= 0:
            LOG_ERROR("FATAL: TestCase 216 (Multipart Upload) requires 'PartsForEachUploadID' to be explicitly set.")
            return 1

    # 加载用户凭证
    if config.is_temporary_token:
        LOG_INFO("IsTemporaryToken enabled. Fetching STS tokens for %d users...", config.target_user_count)
        # TODO: 实现临时凭证生成
        # 这里需要调用 generate_temp_ak_sk.py
        if load_users_file("temptoken.dat", config, is_temp_mode=True) < 0:
            return 1
    else:
        if load_users_file("users.dat", config, is_temp_mode=False) < 0:
            return 1

    # 计算线程数
    if config.threads_per_user <= 0:
        config.threads_per_user = 1
    config.threads = config.loaded_user_count * config.threads_per_user

    LOG_INFO("Multi-User Mode: %d Users Loaded. %d Threads/User. Total Threads: %d",
            config.loaded_user_count, config.threads_per_user, config.threads)

    if config.enable_data_validation:
        LOG_INFO("Data Validation: ENABLED")
    if config.enable_detail_log:
        LOG_INFO("Detail Request Log: ENABLED")

    # 计算停止时间
    start_time = datetime.now()
    stop_timestamp_ms = (start_time.timestamp() + config.run_seconds) * 1000.0 if config.run_seconds > 0 else 1e15

    # 创建工作线程参数
    t_args = []
    global_thread_idx = 0

    for user in config.user_list:
        # 确定目标桶名
        if config.bucket_name_fixed:
            target_bucket = config.bucket_name_fixed
        else:
            ak_lower = user.original_ak.lower() if user.original_ak else ""
            if config.bucket_name_prefix:
                if ak_lower:
                    target_bucket = f"{ak_lower}.{config.bucket_name_prefix}"
                else:
                    target_bucket = config.bucket_name_prefix
            elif ak_lower:
                target_bucket = ak_lower
            else:
                target_bucket = "default-bench-bucket"

        # 为每个用户创建多个线程
        for t_idx in range(config.threads_per_user):
            if global_thread_idx >= config.threads:
                break

            args = WorkerArgs(
                thread_id=global_thread_idx,
                config=config,
                stop_timestamp_ms=stop_timestamp_ms,
                effective_ak=user.ak,
                effective_sk=user.sk,
                effective_token=user.security_token,
                effective_bucket=target_bucket,
                username=user.username
            )
            t_args.append(args)
            global_thread_idx += 1

    # 启动监控线程
    m_args = MonitorArgs()
    m_args.t_args = t_args
    m_args.thread_count = config.threads
    m_args.interval_sec = 3
    m_args.stop_flag = False
    m_args.task_log_dir = config.task_log_dir
    m_args.start_time = start_time

    # 尝试启用资源监控
    try:
        import psutil
        m_args.enable_resource_monitor = True
        LOG_INFO("Resource monitoring enabled (CPU/Memory)")
    except ImportError:
        m_args.enable_resource_monitor = False
        LOG_WARN("psutil not installed, resource monitoring disabled")

    monitor_thread = threading.Thread(target=monitor_routine, args=(m_args,))
    monitor_thread.start()

    # 启动工作线程
    LOG_INFO("Starting %d worker threads...", config.threads)

    start_timestamp = time.perf_counter()

    with ThreadPoolExecutor(max_workers=config.threads) as executor:
        futures = [executor.submit(worker_routine, args) for args in t_args]

        # 等待所有线程完成
        for future in as_completed(futures):
            try:
                future.result()
            except Exception as e:
                LOG_ERROR("Worker thread failed: %s", str(e))

    end_timestamp = time.perf_counter()
    actual_time_s = end_timestamp - start_timestamp

    # 停止监控线程
    m_args.stop_flag = True
    monitor_thread.join()

    # 汇总统计
    total_success = 0
    t_403 = 0
    t_404 = 0
    t_409 = 0
    t_4xx = 0
    t_5xx = 0
    t_other = 0
    t_val = 0
    total_bytes = 0

    for args in t_args:
        total_success += args.stats.success_count
        total_bytes += args.stats.total_success_bytes
        t_403 += args.stats.fail_403_count
        t_404 += args.stats.fail_404_count
        t_409 += args.stats.fail_409_count
        t_4xx += args.stats.fail_4xx_other_count
        t_5xx += args.stats.fail_5xx_count
        t_other += args.stats.fail_other_count
        t_val += args.stats.fail_validation_count

    total_fail = t_403 + t_404 + t_409 + t_4xx + t_5xx + t_other + t_val
    total_reqs = total_success + total_fail

    tps = total_reqs / actual_time_s if actual_time_s > 0 else 0.0
    throughput_mb = (total_bytes / 1024.0 / 1024.0) / actual_time_s if actual_time_s > 0 else 0.0

    if get_graceful_stop():
        LOG_WARN("\nBenchmark interrupted by user (Graceful Stop).")

    # 输出结果
    print("\n--- Test Result ---")
    print(f"Actual Duration: {actual_time_s:.2f} s")
    print(f"Total Requests:  {total_reqs}")
    print(f"Success:         {total_success}")
    print(f"Failed:          {total_fail}")
    print(f"  |- 403 (Forbidden):  {t_403}")
    print(f"  |- 404 (NotFound):   {t_404}")
    print(f"  |- 409 (Conflict):   {t_409}")
    print(f"  |- 4xx (Other):      {t_4xx}")
    print(f"  |- 5xx (Server):     {t_5xx}")
    print(f"  |- Other (Net/SDK):  {t_other}")
    print(f"  |- Internal Validation Fail: {t_val}")
    print(f"TPS:             {tps:.2f}")
    print(f"Throughput:      {throughput_mb:.2f} MB/s")

    # 保存报告
    save_benchmark_report(config, total_reqs, total_success, total_fail,
                         t_403, t_404, t_409, t_4xx, t_5xx, t_other, t_val,
                         tps, throughput_mb)

    return 0


if __name__ == "__main__":
    sys.exit(main())
