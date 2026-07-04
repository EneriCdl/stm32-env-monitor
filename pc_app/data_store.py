"""
数据存储模块

功能:
- 将接收到的数据写入 CSV 文件 (带时间戳)
- 提供历史数据查询接口
- 保持文件句柄打开，减少频繁 I/O
- 从 config.json 加载存储路径配置
"""

import csv
import os
from datetime import datetime
from pathlib import Path
from config_loader import config


class DataStore:
    """CSV 数据存储"""

    CSV_HEADER = ["timestamp", "temperature", "humidity", "light_raw"]

    def __init__(self):
        # 从配置读取数据目录
        data_dir = config.storage.get("data_dir", "./data")
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.csv_path = self.data_dir / f"env_data_{datetime.now().strftime('%Y%m%d')}.csv"
        self._file = None
        self._writer = None
        self._init_csv()

    def _init_csv(self):
        """初始化 CSV 文件（如果不存在则创建并写入表头）"""
        file_exists = self.csv_path.exists()
        # 打开文件句柄（追加模式）
        self._file = open(self.csv_path, "a", newline="", encoding="utf-8")
        self._writer = csv.writer(self._file)
        if not file_exists:
            self._writer.writerow(self.CSV_HEADER)
            self._file.flush()

    def append(self, data: dict):
        """追加一条数据记录"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        row = [
            timestamp,
            data.get("temp", 0),
            data.get("humi", 0),
            data.get("light", 0),
        ]

        # 跨天自动切换文件
        new_path = self.data_dir / f"env_data_{datetime.now().strftime('%Y%m%d')}.csv"
        if new_path != self.csv_path:
            self._close()  # 关闭旧文件
            self.csv_path = new_path
            self._init_csv()

        self._writer.writerow(row)
        self._file.flush()  # 确保数据写入磁盘

    def _close(self):
        """关闭文件句柄"""
        if self._file and not self._file.closed:
            self._file.close()
        self._file = None
        self._writer = None

    def close(self):
        """外部调用：关闭文件（程序退出时）"""
        self._close()

    def get_recent(self, count: int = 300) -> list[dict]:
        """读取最近的 N 条记录"""
        records = []
        if not self.csv_path.exists():
            return records

        with open(self.csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        for row in rows[-count:]:
            records.append({
                "time": row["timestamp"],
                "temp": float(row["temperature"]),
                "humi": float(row["humidity"]),
                "light": int(row["light_raw"]),
            })
        return records

    def __del__(self):
        """析构时关闭文件"""
        self._close()
