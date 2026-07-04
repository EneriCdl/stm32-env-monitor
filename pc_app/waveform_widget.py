"""
实时波形图组件

使用 pyqtgraph 绘制温湿度+光照三条实时曲线。
从 config.json 读取显示点数配置。
支持图例和采样点序号显示。
"""

import pyqtgraph as pg
from collections import deque
from datetime import datetime
from config_loader import config


class WaveformWidget(pg.GraphicsLayoutWidget):
    """实时多通道波形图"""

    def __init__(self, parent=None):
        super().__init__(parent)

        # 从配置读取最大点数
        max_points = config.display.get("max_points", 300)

        # 数据缓冲区
        self.time_data = deque(maxlen=max_points)
        self.temp_data = deque(maxlen=max_points)
        self.humi_data = deque(maxlen=max_points)
        self.light_data = deque(maxlen=max_points)
        self._counter = 0  # 用于横轴 (采样序号)

        # 深色背景
        self.setBackground("#1a1a2e")

        # --- 温度曲线 (红色) ---
        self.plot_temp = self.addPlot(row=0, col=0, title="🌡 温度 Temperature")
        self.plot_temp.showGrid(x=True, y=True, alpha=0.3)
        self.plot_temp.setLabel("left", "°C")
        self.curve_temp = self.plot_temp.plot(
            pen=pg.mkPen(color="#ff4757", width=2.5),
            name="温度 (°C)"
        )

        # --- 湿度曲线 (蓝色) ---
        self.plot_humi = self.addPlot(row=1, col=0, title="💧 湿度 Humidity")
        self.plot_humi.showGrid(x=True, y=True, alpha=0.3)
        self.plot_humi.setLabel("left", "%RH")
        self.curve_humi = self.plot_humi.plot(
            pen=pg.mkPen(color="#3742fa", width=2.5),
            name="湿度 (%)"
        )

        # --- 光照曲线 (绿色) ---
        self.plot_light = self.addPlot(row=2, col=0, title="☀ 光照 Light")
        self.plot_light.showGrid(x=True, y=True, alpha=0.3)
        self.plot_light.setLabel("left", "%")
        self.plot_light.setLabel("bottom", "采样点")
        self.curve_light = self.plot_light.plot(
            pen=pg.mkPen(color="#2ed573", width=2.5),
            name="光照 (%)"
        )

        # 同步 X 轴范围（三个图联动）
        self.plot_temp.setXLink(self.plot_light)
        self.plot_humi.setXLink(self.plot_light)

        # 配色: 标签颜色
        for plot, color in [
            (self.plot_temp, "#ff4757"),
            (self.plot_humi, "#3742fa"),
            (self.plot_light, "#2ed573"),
        ]:
            plot.setTitle(plot.titleLabel.text, color=color, size="12pt")
            plot.getAxis("left").setPen(pg.mkPen(color="#cccccc"))
            plot.getAxis("bottom").setPen(pg.mkPen(color="#cccccc"))

    def add_data(self, temp: float, humi: float, light: float, timestamp: str = None):
        """追加一个数据点并刷新波形

        Args:
            temp: 温度值
            humi: 湿度值
            light: 光照值（百分比）
            timestamp: 时间戳字符串（可选，用于日志）
        """
        self._counter += 1
        self.time_data.append(self._counter)
        self.temp_data.append(temp)
        self.humi_data.append(humi)
        self.light_data.append(light)

        # 更新曲线
        t = list(self.time_data)
        self.curve_temp.setData(t, list(self.temp_data))
        self.curve_humi.setData(t, list(self.humi_data))
        self.curve_light.setData(t, list(self.light_data))

    def clear(self):
        """清除所有波形数据"""
        self._counter = 0
        self.time_data.clear()
        self.temp_data.clear()
        self.humi_data.clear()
        self.light_data.clear()
        # 用空数据代替 clear(), 避免破坏绘图区域
        self.curve_temp.setData([], [])
        self.curve_humi.setData([], [])
        self.curve_light.setData([], [])
