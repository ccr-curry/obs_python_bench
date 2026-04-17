#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
OBS Python Benchmark Tool - 功能测试脚本
验证所有基本功能是否正常工作
"""

import sys
import os

# 添加src目录到路径
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.join(current_dir, '..', 'src')
sys.path.insert(0, src_dir)

# 需要先修复相对导入问题，直接导入
import importlib.util

# 导入 log 模块
spec = importlib.util.spec_from_file_location("log", os.path.join(src_dir, "log.py"))
log_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(log_module)

Config = None
load_config = None

# 导入 config_loader 模块
spec2 = importlib.util.spec_from_file_location("config_loader", os.path.join(src_dir, "config_loader.py"))
config_loader_module = importlib.util.module_from_spec(spec2)
sys.modules['log'] = log_module  # 先注册 log 模块
spec2.loader.exec_module(config_loader_module)

Config = config_loader_module.Config
load_config = config_loader_module.load_config


def test_config_loader():
    """测试配置加载器"""
    print("Testing configuration loader...")

    config = Config()
    config_file = os.path.join(os.path.dirname(__file__), '..', 'config.dat')
    result = load_config(config_file, config)

    if result != 0:
        print("  ✗ Failed to load config")
        return False

    print(f"  ✓ Config loaded successfully")
    print(f"    Endpoint: {config.endpoint}")
    print(f"    TestCase: {config.test_case}")
    print(f"    Threads: {config.threads_per_user} per user")

    return True


def test_logger():
    """测试日志系统"""
    print("\nTesting logger...")

    LOG_DEBUG = log_module.LOG_DEBUG
    LOG_INFO = log_module.LOG_INFO
    LOG_WARN = log_module.LOG_WARN
    LOG_ERROR = log_module.LOG_ERROR

    log_module.set_log_level(log_module.LogLevel.DEBUG)

    LOG_DEBUG("This is a DEBUG message")
    LOG_INFO("This is an INFO message")
    LOG_WARN("This is a WARN message")
    LOG_ERROR("This is an ERROR message")

    print("  ✓ Logger test completed (check output above)")

    return True


def test_pattern_buffer():
    """测试模式缓冲区"""
    print("\nTesting pattern buffer...")

    # 导入 worker 模块
    spec = importlib.util.spec_from_file_location("worker", os.path.join(src_dir, "worker.py"))
    worker_module = importlib.util.module_from_spec(spec)
    sys.modules['log'] = log_module
    sys.modules['config_loader'] = config_loader_module
    # 需要导入 obs_adapter
    spec_obs = importlib.util.spec_from_file_location("obs_adapter", os.path.join(src_dir, "obs_adapter.py"))
    obs_adapter_module = importlib.util.module_from_spec(spec_obs)
    sys.modules['obs_adapter'] = obs_adapter_module
    spec_obs.loader.exec_module(obs_adapter_module)
    spec.loader.exec_module(worker_module)

    WorkerArgs = worker_module.WorkerArgs

    args = WorkerArgs(
        thread_id=0,
        config=Config(),
        stop_timestamp_ms=1e15,
        effective_ak="test_ak",
        effective_sk="test_sk",
        effective_token="",
        effective_bucket="test-bucket",
        username="test_user"
    )

    # 测试数据获取
    data1 = args.get_data(1024, 0)
    data2 = args.get_data(1024, 0)

    if len(data1) != 1024 or len(data2) != 1024:
        print("  ✗ Data size mismatch")
        return False

    if data1 != data2:
        print("  ✗ Data deterministic check failed")
        return False

    print(f"  ✓ Pattern buffer test passed")
    print(f"    Buffer size: {args.pattern_size} bytes")
    print(f"    Data determinism: OK")

    return True


def test_key_generation():
    """测试键生成"""
    print("\nTesting key generation...")

    # 重新导入所有必要的模块
    spec = importlib.util.spec_from_file_location("worker2", os.path.join(src_dir, "worker.py"))
    worker_module2 = importlib.util.module_from_spec(spec)
    sys.modules['log'] = log_module
    sys.modules['config_loader'] = config_loader_module
    # 确保导入 obs_adapter
    if 'obs_adapter_module' in locals():
        sys.modules['obs_adapter'] = obs_adapter_module
    spec.loader.exec_module(worker_module2)

    generate_key = worker_module2.generate_key

    config = Config()
    config.key_prefix = "test"
    config.obj_name_pattern_hash = False

    key1 = generate_key(config, "user1", 0, 100)
    key2 = generate_key(config, "user1", 0, 100)

    if key1 != key2:
        print("  ✗ Key determinism failed (without hash)")
        return False

    print(f"  ✓ Key generation test passed")
    print(f"    Example key: {key1}")

    # 测试哈希前缀
    config.obj_name_pattern_hash = True
    key_hashed = generate_key(config, "user1", 0, 100)

    print(f"    Hashed key: {key_hashed[:64]}...")

    return True


def test_obs_sdk():
    """测试 OBS SDK 是否可用"""
    print("\nTesting OBS SDK availability...")

    try:
        from obs import ObsClient
        print("  ✓ OBS SDK is installed")
        print(f"    ObsClient class: {ObsClient}")
        return True
    except ImportError:
        print("  ✗ OBS SDK not installed")
        print("    Please run: bash scripts/install_sdk.sh")
        return False


def main():
    """主函数"""
    print("=" * 60)
    print("OBS Python Benchmark Tool - Functional Test")
    print("=" * 60)

    tests = [
        ("Configuration Loader", test_config_loader),
        ("Logger", test_logger),
        ("Pattern Buffer", test_pattern_buffer),
        ("Key Generation", test_key_generation),
        ("OBS SDK", test_obs_sdk),
    ]

    passed = 0
    failed = 0

    for name, test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"  ✗ Test failed with exception: {e}")
            failed += 1

    print("\n" + "=" * 60)
    print(f"Test Results: {passed} passed, {failed} failed")
    print("=" * 60)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
