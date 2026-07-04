"""
配置加载模块

功能:
- 从 config.json 加载配置
- 提供默认值（配置文件缺失时）
- 支持运行时修改配置
"""

import json
import os
from pathlib import Path

# 默认配置（当 config.json 缺失时使用）
DEFAULT_CONFIG = {
    "serial": {
        "default_baud": 115200,
        "timeout": 1.0,
        "auto_reconnect": True,
        "reconnect_interval": 3
    },
    "display": {
        "max_points": 300,
        "update_interval_ms": 100
    },
    "alert": {
        "temp_high": 35.0,
        "temp_low": 0.0,
        "humi_high": 90.0,
        "humi_low": 20.0,
        "temp_spike": 5.0,
        "humi_spike": 15.0,
        "light_spike": 500,
        "cooldown_seconds": 60,
        "max_display": 3
    },
    "storage": {
        "data_dir": "./data",
        "flush_interval": 5
    }
}


class Config:
    """配置管理器（单例模式）"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._loaded = False
        return cls._instance

    def __init__(self):
        if not self._loaded:
            self._config = DEFAULT_CONFIG.copy()
            self._config_path = Path(__file__).parent / "config.json"
            self.load()
            self._loaded = True

    def load(self):
        """从文件加载配置"""
        if self._config_path.exists():
            try:
                with open(self._config_path, "r", encoding="utf-8") as f:
                    user_config = json.load(f)
                # 深度合并（用户配置覆盖默认配置）
                self._deep_merge(self._config, user_config)
            except Exception as e:
                print(f"[WARN] 配置文件加载失败，使用默认配置: {e}")

    def _deep_merge(self, base: dict, override: dict):
        """深度合并字典"""
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value

    def save(self):
        """保存配置到文件"""
        try:
            with open(self._config_path, "w", encoding="utf-8") as f:
                json.dump(self._config, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"[WARN] 配置文件保存失败: {e}")

    def get(self, *keys, default=None):
        """获取配置值，支持多级键名

        用法:
            config.get("serial", "default_baud")
            config.get("alert", "temp_high")
        """
        current = self._config
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return default
        return current

    def set(self, *keys_and_value):
        """设置配置值

        用法:
            config.set("alert", "temp_high", 40.0)
        """
        if len(keys_and_value) < 2:
            raise ValueError("需要至少一个键和一个值")

        *keys, value = keys_and_value
        current = self._config
        for key in keys[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        current[keys[-1]] = value

    @property
    def serial(self):
        """串口配置"""
        return self._config.get("serial", {})

    @property
    def display(self):
        """显示配置"""
        return self._config.get("display", {})

    @property
    def alert(self):
        """告警配置"""
        return self._config.get("alert", {})

    @property
    def storage(self):
        """存储配置"""
        return self._config.get("storage", {})


# 全局配置实例
config = Config()
