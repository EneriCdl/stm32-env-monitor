"""
日志模块

功能:
- 同时输出到控制台和文件
- 支持不同日志级别
- 自动生成带日期的日志文件
"""

import logging
import sys
from datetime import datetime
from pathlib import Path


def setup_logger(name: str = "env_monitor", log_dir: str = "./logs") -> logging.Logger:
    """设置日志记录器

    Args:
        name: 日志记录器名称
        log_dir: 日志文件存放目录

    Returns:
        配置好的 Logger 实例
    """
    # 创建日志目录
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)

    # 创建 logger
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    # 避免重复添加 handler
    if logger.handlers:
        return logger

    # 日志格式
    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # 1. 控制台 handler（INFO 级别以上）
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # 2. 文件 handler（DEBUG 级别以上，按日期分文件）
    today = datetime.now().strftime("%Y%m%d")
    log_file = log_path / f"app_{today}.log"
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger


# 全局 logger 实例
log = setup_logger()
