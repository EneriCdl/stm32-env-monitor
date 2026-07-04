"""
告警管理模块

功能:
- 阈值告警: 温度 > 35°C、湿度 > 90% 等
- 突变告警: 短时间内数值剧烈变化
- 从 config.json 加载阈值配置
"""

import time
from PyQt6.QtCore import QObject, pyqtSignal
from collections import deque
from config_loader import config


class AlertManager(QObject):
    """告警管理器"""

    alert_triggered = pyqtSignal(str, str)  # (告警类型, 消息)

    def __init__(self, parent=None):
        super().__init__(parent)
        # 从配置文件加载阈值
        alert_cfg = config.alert
        self.temp_high = alert_cfg.get("temp_high", 35.0)
        self.temp_low = alert_cfg.get("temp_low", 0.0)
        self.humi_high = alert_cfg.get("humi_high", 90.0)
        self.humi_low = alert_cfg.get("humi_low", 20.0)

        # 突变检测: 保存最近 10 条数据
        self.history = deque(maxlen=10)
        self.temp_spike = alert_cfg.get("temp_spike", 5.0)
        self.humi_spike = alert_cfg.get("humi_spike", 15.0)
        self.light_spike = alert_cfg.get("light_spike", 500)

        # 防重复告警: 同一类型至少间隔 N 秒
        self.cooldown = alert_cfg.get("cooldown_seconds", 60)
        self.last_alert_time: dict[str, float] = {}

    def check(self, data: dict):
        """检查数据是否触发告警"""
        now = time.time()

        temp = data.get("temp", 0)
        humi = data.get("humi", 0)
        light = data.get("light", 0)

        # -- 1. 阈值告警 --
        if temp > self.temp_high:
            self._emit("high_temp", f"⚠ 温度过高: {temp:.1f}°C (阈值 {self.temp_high}°C)", now)
        if temp < self.temp_low:
            self._emit("low_temp", f"⚠ 温度过低: {temp:.1f}°C (阈值 {self.temp_low}°C)", now)
        if humi > self.humi_high:
            self._emit("high_humi", f"⚠ 湿度过高: {humi:.1f}% (阈值 {self.humi_high}%)", now)
        if humi < self.humi_low:
            self._emit("low_humi", f"⚠ 湿度过低: {humi:.1f}% (阈值 {self.humi_low}%)", now)

        # -- 2. 突变告警 --
        if len(self.history) >= 2:
            prev = self.history[-1]
            prev_temp = prev.get("temp", temp)
            prev_humi = prev.get("humi", humi)
            prev_light = prev.get("light", light)

            if abs(temp - prev_temp) > self.temp_spike:
                self._emit("spike_temp", f"⚠ 温度突变: {prev_temp:.1f} → {temp:.1f}°C", now)
            if abs(humi - prev_humi) > self.humi_spike:
                self._emit("spike_humi", f"⚠ 湿度突变: {prev_humi:.1f} → {humi:.1f}%", now)
            if abs(light - prev_light) > self.light_spike:
                self._emit("spike_light", f"⚠ 光照突变: {prev_light} → {light}", now)

        self.history.append(data)

    def _emit(self, alert_type: str, message: str, now: float):
        """带防抖的告警发送"""
        last = self.last_alert_time.get(alert_type, 0)
        if now - last < self.cooldown:
            return  # cooldown 秒内不重复
        self.last_alert_time[alert_type] = now
        self.alert_triggered.emit(alert_type, message)
