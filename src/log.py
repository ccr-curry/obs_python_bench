#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
日志系统模块
提供多级别日志输出功能
"""

import sys
import threading
from datetime import datetime
from enum import Enum


class LogLevel(Enum):
    """日志级别枚举"""
    DEBUG = 0
    INFO = 1
    WARN = 2
    ERROR = 3
    OFF = 4


# 全局日志级别配置
_current_log_level = LogLevel.INFO
_log_lock = threading.Lock()


def log_level_from_string(level_str):
    """
    将字符串转换为日志级别

    Args:
        level_str: 日志级别字符串 (DEBUG/INFO/WARN/ERROR/OFF)

    Returns:
        LogLevel 枚举值
    """
    level_map = {
        'DEBUG': LogLevel.DEBUG,
        'INFO': LogLevel.INFO,
        'WARN': LogLevel.WARN,
        'WARNING': LogLevel.WARN,
        'ERROR': LogLevel.ERROR,
        'OFF': LogLevel.OFF
    }
    return level_map.get(level_str.upper(), LogLevel.INFO)


def log_level_to_string(level):
    """
    将日志级别转换为字符串

    Args:
        level: LogLevel 枚举值

    Returns:
        日志级别字符串
    """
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


def set_log_level(level):
    """
    设置全局日志级别

    Args:
        level: LogLevel 枚举值或整数
    """
    global _current_log_level
    _current_log_level = level if isinstance(level, LogLevel) else LogLevel(level)


def get_log_level():
    """
    获取当前日志级别

    Returns:
        当前 LogLevel 枚举值
    """
    return _current_log_level if isinstance(_current_log_level, LogLevel) else LogLevel(_current_log_level)


def _log(level, level_str, format_str, *args):
    """
    内部日志输出函数

    Args:
        level: 日志级别
        level_str: 日志级别字符串
        format_str: 格式化字符串
        *args: 格式化参数
    """
    current_level_value = _current_log_level.value if isinstance(_current_log_level, LogLevel) else _current_log_level
    level_value = level.value if isinstance(level, LogLevel) else level

    if level_value < current_level_value:
        return

    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    message = format_str % args if args else format_str

    with _log_lock:
        line = f"[{timestamp}] [{level_str}] {message}\n"
        sys.stderr.write(line)
        sys.stderr.flush()


def LOG_DEBUG(format_str, *args):
    """输出 DEBUG 级别日志"""
    _log(LogLevel.DEBUG, "DEBUG", format_str, *args)


def LOG_INFO(format_str, *args):
    """输出 INFO 级别日志"""
    _log(LogLevel.INFO, "INFO", format_str, *args)


def LOG_WARN(format_str, *args):
    """输出 WARN 级别日志"""
    _log(LogLevel.WARN, "WARN", format_str, *args)


def LOG_ERROR(format_str, *args):
    """输出 ERROR 级别日志"""
    _log(LogLevel.ERROR, "ERROR", format_str, *args)
