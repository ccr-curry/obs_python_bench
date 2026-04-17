#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
配置加载模块
负责加载和管理配置文件
"""

import os
from log import LOG_INFO, LOG_WARN, LOG_ERROR, log_level_from_string


class UserCredential:
    """用户凭证类"""

    def __init__(self):
        self.username = ""
        self.ak = ""
        self.sk = ""
        self.security_token = ""
        self.original_ak = ""


class Config:
    """配置类，存储所有配置参数"""

    # TestCase 编号定义
    TEST_CASE_CREATE_BUCKET = 101
    TEST_CASE_DELETE_BUCKET = 104
    TEST_CASE_PUT = 201
    TEST_CASE_GET = 202
    TEST_CASE_DELETE = 204
    TEST_CASE_MULTIPART = 216
    TEST_CASE_RESUMABLE = 230
    TEST_CASE_MIX = 900

    def __init__(self):
        """初始化配置，设置默认值"""
        # 网络与认证
        self.endpoint = ""
        self.protocol = "https"
        self.keep_alive = True
        self.connect_timeout_sec = 10
        self.request_timeout_sec = 30
        self.is_temporary_token = False

        # 存储与桶策略
        self.bucket_name_fixed = ""
        self.bucket_name_prefix = ""
        self.bucket_location = ""

        # 测试计划
        self.test_case = 0
        self.requests_per_thread = 1
        self.run_seconds = 0

        # 对象属性
        self.key_prefix = ""
        self.object_size = 1024
        self.object_size_min = 1024
        self.object_size_max = 1024
        self.is_dynamic_size = False
        self.part_size = 5 * 1024 * 1024  # 5MB
        self.parts_for_each_upload_id = 0
        self.obj_name_pattern_hash = False

        # Range 下载配置
        self.range_options = []
        self.range_count = 0

        # 断点续传
        self.enable_checkpoint = True
        self.upload_file_path = ""
        self.resumable_task_num = 5

        # 并发控制
        self.target_user_count = 1
        self.threads_per_user = 1
        self.threads = 0
        self.loaded_user_count = 0

        # 混合操作
        self.mix_ops = []
        self.mix_op_count = 0
        self.mix_loop_count = 0
        self.use_mix_mode = False

        # 日志与数据校验
        self.log_level = log_level_from_string("INFO")
        self.enable_data_validation = False
        self.enable_detail_log = False
        self.task_log_dir = ""

        # 用户列表
        self.user_list = []


def trim_both(s):
    """去除字符串两端的空白字符"""
    if not s:
        return s
    return s.strip()


def parse_mix_ops(val, max_ops=32):
    """
    解析混合操作配置

    Args:
        val: 混合操作字符串，如 "201,202,204"
        max_ops: 最大操作数量

    Returns:
        操作列表
    """
    ops = []
    if not val:
        return ops

    parts = val.split(',')
    for token in parts:
        clean_token = trim_both(token)
        if not clean_token:
            continue
        try:
            op = int(clean_token)
            if op == Config.TEST_CASE_MIX:
                continue
            if op > 0 and len(ops) < max_ops:
                ops.append(op)
        except ValueError:
            continue

    return ops


def load_users_file(filename, config, is_temp_mode=False):
    """
    加载用户凭证文件

    Args:
        filename: 用户文件路径
        config: 配置对象
        is_temp_mode: 是否为临时凭证模式

    Returns:
        加载的用户数量，-1 表示失败
    """
    if not os.path.exists(filename):
        LOG_ERROR("Cannot open users file: %s.", filename)
        return -1

    if config.target_user_count <= 0:
        config.target_user_count = 1

    config.user_list = []

    try:
        with open(filename, 'r', encoding='utf-8') as f:
            for line in f:
                if len(config.user_list) >= config.target_user_count:
                    break

                clean_line = trim_both(line)
                if not clean_line or clean_line.startswith('#'):
                    continue

                parts = clean_line.split(',')
                if len(parts) < 3:
                    continue

                user = UserCredential()
                user.username = trim_both(parts[0])
                user.ak = trim_both(parts[1])
                user.sk = trim_both(parts[2])

                if is_temp_mode:
                    if len(parts) >= 4:
                        user.security_token = trim_both(parts[3])
                    if len(parts) >= 5:
                        user.original_ak = trim_both(parts[4])
                else:
                    user.original_ak = user.ak

                config.user_list.append(user)

    except Exception as e:
        LOG_ERROR("Failed to load users file: %s", str(e))
        return -1

    config.loaded_user_count = len(config.user_list)
    LOG_INFO("Loaded %d users from %s", config.loaded_user_count, filename)
    return config.loaded_user_count


def load_config(filename, config):
    """
    加载配置文件

    Args:
        filename: 配置文件路径
        config: 配置对象

    Returns:
        0 表示成功，-1 表示失败
    """
    if not os.path.exists(filename):
        LOG_ERROR("Cannot open config file: %s", filename)
        return -1

    try:
        with open(filename, 'r', encoding='utf-8') as f:
            for line in f:
                clean_line = trim_both(line)
                if not clean_line or clean_line.startswith('#') or clean_line.startswith('['):
                    continue

                eq_pos = clean_line.find('=')
                if eq_pos == -1:
                    continue

                key = trim_both(clean_line[:eq_pos])
                val = trim_both(clean_line[eq_pos + 1:])

                # 解析各种配置项
                if key == "Endpoint":
                    config.endpoint = val
                elif key == "Protocol":
                    config.protocol = val.lower()
                elif key == "KeepAlive":
                    config.keep_alive = val.lower() in ('true', '1', 'yes')
                elif key == "ConnectTimeoutSec":
                    config.connect_timeout_sec = int(val)
                    if config.connect_timeout_sec <= 0:
                        LOG_ERROR("'ConnectTimeoutSec' must be > 0. Invalid value: %s", val)
                        return -1
                elif key == "RequestTimeoutSec":
                    config.request_timeout_sec = int(val)
                    if config.request_timeout_sec <= 0:
                        LOG_ERROR("'RequestTimeoutSec' must be > 0. Invalid value: %s", val)
                        return -1
                elif key == "LogLevel":
                    config.log_level = log_level_from_string(val)
                elif key == "ObjNamePatternHash":
                    config.obj_name_pattern_hash = val.lower() in ('true', '1', 'yes')
                elif key == "EnableCheckpoint":
                    config.enable_checkpoint = val.lower() in ('true', '1', 'yes')
                elif key == "UploadFilePath":
                    config.upload_file_path = val
                elif key == "BucketNamePrefix":
                    config.bucket_name_prefix = val
                elif key == "BucketNameFixed":
                    config.bucket_name_fixed = val
                elif key == "BucketLocation":
                    config.bucket_location = val
                elif key == "IsTemporaryToken":
                    config.is_temporary_token = val.lower() in ('true', '1', 'yes')
                elif key == "Users":
                    config.target_user_count = int(val)
                elif key == "ThreadsPerUser":
                    config.threads_per_user = int(val)
                elif key == "RequestsPerThread":
                    config.requests_per_thread = int(val)
                elif key == "TestCase":
                    config.test_case = int(val)
                elif key == "ObjectSize":
                    if '~' in val:
                        min_val, max_val = val.split('~')
                        config.object_size_min = int(min_val)
                        config.object_size_max = int(max_val)
                        if config.object_size_min > config.object_size_max:
                            LOG_ERROR("Invalid ObjectSize range.")
                            return -1
                        config.is_dynamic_size = True
                        config.object_size = config.object_size_max
                    else:
                        config.object_size_min = config.object_size_max = int(val)
                        config.is_dynamic_size = False
                        config.object_size = config.object_size_max
                elif key == "Range":
                    config.range_options = [trim_both(r) for r in val.split(';') if trim_both(r)]
                    config.range_count = len(config.range_options)
                elif key == "PartSize":
                    config.part_size = int(val)
                elif key == "PartsForEachUploadID":
                    config.parts_for_each_upload_id = int(val)
                    if config.parts_for_each_upload_id < 0:
                        config.parts_for_each_upload_id = 0
                    elif config.parts_for_each_upload_id > 10000:
                        LOG_WARN("PartsForEachUploadID (%d) exceeds OBS max limit. Capped to 10000.",
                                config.parts_for_each_upload_id)
                        config.parts_for_each_upload_id = 10000
                elif key == "KeyPrefix":
                    config.key_prefix = val
                elif key == "MixOperation":
                    config.mix_ops = parse_mix_ops(val)
                    config.mix_op_count = len(config.mix_ops)
                elif key == "MixLoopCount":
                    config.mix_loop_count = int(val)
                elif key == "RunSeconds":
                    config.run_seconds = int(val)
                elif key == "EnableDataValidation":
                    config.enable_data_validation = val.lower() in ('true', '1', 'yes')
                elif key == "EnableDetailLog":
                    config.enable_detail_log = val.lower() in ('true', '1', 'yes')
                elif key == "ResumableTaskNum":
                    config.resumable_task_num = int(val)

    except Exception as e:
        LOG_ERROR("Failed to parse config file: %s", str(e))
        return -1

    # 参数校验
    if config.part_size <= 0:
        config.part_size = 5 * 1024 * 1024

    if config.target_user_count <= 0:
        LOG_ERROR("'Users' must be greater than 0.")
        return -1

    if config.test_case == Config.TEST_CASE_MIX:
        if config.mix_op_count > 0:
            config.use_mix_mode = True
    else:
        config.use_mix_mode = False

    return 0


if __name__ == "__main__":
    # 测试代码
    cfg = Config()
    result = load_config("../config.dat", cfg)
    if result == 0:
        print("Config loaded successfully")
        print(f"Endpoint: {cfg.endpoint}")
        print(f"TestCase: {cfg.test_case}")
    else:
        print("Failed to load config")
