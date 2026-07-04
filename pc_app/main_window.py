"""
主窗口

布局:
┌─────────────────────────────────────────────┐
│  工具栏: [串口选择 ▼] [波特率 ▼] [连接][断开]  │
├──────────┬──────────────────────────────────┤
│ 数据面板  │  实时波形图                         │
│          │                                   │
│  🌡 温度  │  ┌──────────────────────────┐    │
│  25.3°C  │  │  温度曲线                  │    │
│          │  │                           │    │
│  💧 湿度  │  ├──────────────────────────┤    │
│  68.2%   │  │  湿度曲线                  │    │
│          │  │                           │    │
│  ☀ 光照  │  ├──────────────────────────┤    │
│  512     │  │  光照曲线                  │    │
│          │  └──────────────────────────┘    │
│ ──────── │                                   │
│ 状态栏    │                                   │
└──────────┴──────────────────────────────────┘
"""

import sys
import json
from datetime import datetime
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QComboBox, QPushButton, QFrame, QStatusBar,
    QSplitter, QMessageBox, QListWidget, QListWidgetItem,
    QGroupBox, QSlider, QSpinBox, QDoubleSpinBox
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QColor, QPalette

from serial_reader import SerialReader
from waveform_widget import WaveformWidget
from data_store import DataStore
from alert_manager import AlertManager
from config_loader import config
from logger import log


# ==================== 深色主题样式表 ====================
DARK_STYLE = """
QMainWindow {
    background-color: #0f0f23;
}
QFrame#dataPanel {
    background-color: #16163a;
    border: 1px solid #2a2a5a;
    border-radius: 10px;
    padding: 15px;
}
QLabel#valueLabel {
    font-size: 36px;
    font-weight: bold;
    color: #ffffff;
}
QLabel#unitLabel {
    font-size: 14px;
    color: #8888cc;
}
QLabel#titleLabel {
    font-size: 12px;
    color: #8888cc;
    letter-spacing: 2px;
}
QComboBox, QPushButton {
    background-color: #1a1a3e;
    border: 1px solid #3a3a6a;
    border-radius: 5px;
    padding: 6px 12px;
    color: #ddddff;
    font-size: 13px;
}
QComboBox:hover, QPushButton:hover {
    border-color: #5a5a9a;
}
QPushButton#connectBtn {
    background-color: #2ed573;
    color: #0f0f23;
    font-weight: bold;
}
QPushButton#disconnectBtn {
    background-color: #ff4757;
    color: #ffffff;
    font-weight: bold;
}
QStatusBar {
    background-color: #0a0a1a;
    color: #6666aa;
    border-top: 1px solid #2a2a5a;
}
QComboBox QAbstractItemView {
    background-color: #1a1a3e;
    color: #ddddff;
    selection-background-color: #3a3a6a;
}
"""


class DataCard(QFrame):
    """单个数据卡片 (温度/湿度/光照)

    功能:
    - 显示当前值 + 单位
    - 显示趋势箭头 (↑上升 ↓下降 →持平)
    - 显示统计值 (最小/最大/平均)
    - 自适应宽度，数值不会被遮挡
    """

    def __init__(self, icon: str, title: str, unit: str, color: str, parent=None):
        super().__init__(parent)
        self.setObjectName("dataPanel")
        self.setMinimumWidth(160)  # 保证最小宽度

        # 统计数据
        self.values: list[float] = []
        self.max_history = 100

        layout = QVBoxLayout(self)
        layout.setSpacing(2)
        layout.setContentsMargins(12, 8, 12, 8)

        # 标题行 (图标 + 标题 + 趋势箭头)
        title_row = QHBoxLayout()
        title_label = QLabel(f"{icon}  {title}")
        title_label.setObjectName("titleLabel")
        title_row.addWidget(title_label)

        self.trend_label = QLabel("→")
        self.trend_label.setStyleSheet(f"color: {color}; font-size: 14px;")
        self.trend_label.setFixedWidth(20)
        self.trend_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        title_row.addWidget(self.trend_label)
        layout.addLayout(title_row)

        # 数值 + 单位（同一行，节省空间）
        value_row = QHBoxLayout()
        value_row.setSpacing(4)

        self.value_label = QLabel("--")
        self.value_label.setObjectName("valueLabel")
        self.value_label.setStyleSheet(f"color: {color};")
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom)
        value_row.addWidget(self.value_label)

        unit_label = QLabel(unit)
        unit_label.setObjectName("unitLabel")
        unit_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom)
        value_row.addWidget(unit_label)
        value_row.addStretch()
        layout.addLayout(value_row)

        # 统计值（垂直排列，避免水平挤不下）
        self.stats_label = QLabel("最小: -- | 最大: -- | 平均: --")
        self.stats_label.setStyleSheet("color: #8888cc; font-size: 10px;")
        self.stats_label.setWordWrap(True)
        layout.addWidget(self.stats_label)

    def set_value(self, value: float, value_str: str = None):
        """更新数值、趋势和统计

        Args:
            value: 数值（用于计算）
            value_str: 显示字符串（可选，默认用 value 格式化）
        """
        # 更新值
        if value_str is None:
            value_str = f"{value:.1f}" if isinstance(value, float) else str(value)
        self.value_label.setText(value_str)

        # 计算趋势
        if self.values:
            prev = self.values[-1]
            if value > prev * 1.02:
                self.trend_label.setText("↑")
                self.trend_label.setStyleSheet("color: #ff4757; font-size: 14px;")
            elif value < prev * 0.98:
                self.trend_label.setText("↓")
                self.trend_label.setStyleSheet("color: #2ed573; font-size: 14px;")
            else:
                self.trend_label.setText("→")
                self.trend_label.setStyleSheet("color: #8888cc; font-size: 14px;")

        # 更新统计
        self.values.append(value)
        if len(self.values) > self.max_history:
            self.values.pop(0)

        if len(self.values) >= 2:
            min_val = min(self.values)
            max_val = max(self.values)
            avg_val = sum(self.values) / len(self.values)
            self.stats_label.setText(
                f"最小: {min_val:.1f} | 最大: {max_val:.1f} | 平均: {avg_val:.1f}"
            )


class MainWindow(QMainWindow):
    """主窗口"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("环境监测仪 — 数据可视化平台")
        self.setMinimumSize(1100, 680)
        self.resize(1280, 750)

        # 核心组件
        self.serial = SerialReader()
        self.datastore = DataStore()
        self.alert_mgr = AlertManager()

        # 统计
        self.packet_count = 0
        self.start_time = datetime.now()

        # 告警队列（从配置读取最大数量）
        self.alert_queue: list[str] = []
        self.max_alerts = config.alert.get("max_display", 3)

        # 阈值（从配置读取默认值）
        self.thresholds = {
            "temp_high": config.alert.get("temp_high", 35.0),
            "temp_low": config.alert.get("temp_low", 0.0),
            "humi_high": config.alert.get("humi_high", 90.0),
            "humi_low": config.alert.get("humi_low", 20.0),
        }

        self._init_ui()
        self._connect_signals()

    # ==================== UI 构建 ====================

    def _init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(8)

        # -- 工具栏 --
        main_layout.addWidget(self._build_toolbar())

        # -- 主体: 数据面板 + 波形图 --
        splitter = QSplitter(Qt.Orientation.Horizontal)

        data_panel = self._build_data_panel()
        data_panel.setMinimumWidth(200)  # 保证最小宽度
        splitter.addWidget(data_panel)
        splitter.addWidget(self._build_waveform_panel())
        splitter.setStretchFactor(0, 1)  # 面板 1
        splitter.setStretchFactor(1, 3)  # 波形 3
        splitter.setSizes([280, 900])  # 初始宽度比例

        main_layout.addWidget(splitter, stretch=1)

        # -- 状态栏 --
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪 — 请选择串口并连接")

        # -- 告警日志 (底部) --
        self.alert_label = QLabel("")
        self.alert_label.setStyleSheet(
            "color: #ffaa00; font-size: 12px; padding: 4px; "
            "background-color: #1a1a10; border-radius: 4px;"
        )
        self.alert_label.setMaximumHeight(60)  # 增加高度以显示多条
        self.alert_label.setWordWrap(True)  # 允许换行
        main_layout.addWidget(self.alert_label)

    def _build_toolbar(self) -> QWidget:
        """构建顶部工具栏"""
        bar = QWidget()
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(0, 0, 0, 0)

        # 串口选择
        layout.addWidget(QLabel("串口:"))
        self.cb_port = QComboBox()
        self.cb_port.setMinimumWidth(120)
        self._refresh_ports()
        layout.addWidget(self.cb_port)

        # 刷新按钮
        btn_refresh = QPushButton("🔄")
        btn_refresh.setMaximumWidth(40)
        btn_refresh.clicked.connect(self._refresh_ports)
        layout.addWidget(btn_refresh)

        # 波特率
        layout.addWidget(QLabel("波特率:"))
        self.cb_baud = QComboBox()
        self.cb_baud.addItems(["9600", "38400", "115200", "230400", "460800"])
        self.cb_baud.setCurrentText("115200")
        layout.addWidget(self.cb_baud)

        layout.addSpacing(20)

        # 连接/断开按钮
        self.btn_connect = QPushButton("▶ 连接")
        self.btn_connect.setObjectName("connectBtn")
        self.btn_connect.clicked.connect(self._on_connect)
        layout.addWidget(self.btn_connect)

        self.btn_disconnect = QPushButton("⏹ 断开")
        self.btn_disconnect.setObjectName("disconnectBtn")
        self.btn_disconnect.setEnabled(False)
        self.btn_disconnect.clicked.connect(self._on_disconnect)
        layout.addWidget(self.btn_disconnect)

        layout.addSpacing(15)

        # 状态灯
        self.status_dot = QLabel("●")
        self.status_dot.setStyleSheet("color: #666666; font-size: 16px;")
        self.status_dot.setToolTip("未连接")
        layout.addWidget(self.status_dot)

        self.status_text = QLabel("未连接")
        self.status_text.setStyleSheet("color: #888888; font-size: 12px;")
        layout.addWidget(self.status_text)

        layout.addStretch()

        # 统计信息
        self.label_stats = QLabel("收到: 0 包 | 运行: --")
        self.label_stats.setStyleSheet("color: #6666aa; font-size: 12px;")
        layout.addWidget(self.label_stats)

        return bar

    def _build_data_panel(self) -> QWidget:
        """构建左侧数据面板"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setSpacing(12)

        # 标题
        title = QLabel("📡 实时数据")
        title.setStyleSheet("color: #ffffff; font-size: 16px; font-weight: bold;")
        layout.addWidget(title)

        # 温度卡片
        self.card_temp = DataCard("🌡", "温度", "°C", "#ff4757")
        layout.addWidget(self.card_temp)

        # 湿度卡片
        self.card_humi = DataCard("💧", "湿度", "%RH", "#3742fa")
        layout.addWidget(self.card_humi)

        # 光照卡片（显示百分比）
        self.card_light = DataCard("☀", "光照", "% (百分比)", "#2ed573")
        layout.addWidget(self.card_light)

        # DHT22 状态
        self.label_dht_status = QLabel("等待数据...")
        self.label_dht_status.setStyleSheet("color: #6666aa; font-size: 11px;")
        layout.addWidget(self.label_dht_status)

        layout.addSpacing(10)

        # 告警历史列表
        alert_group = QGroupBox("⚠ 告警历史")
        alert_group.setStyleSheet("""
            QGroupBox {
                color: #ffaa00;
                font-size: 12px;
                border: 1px solid #3a3a6a;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 15px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        alert_layout = QVBoxLayout(alert_group)

        self.alert_list = QListWidget()
        self.alert_list.setStyleSheet("""
            QListWidget {
                background-color: #0f0f23;
                border: none;
                color: #ff6b6b;
                font-size: 11px;
            }
            QListWidget::item {
                padding: 2px;
                border-bottom: 1px solid #1a1a3e;
            }
        """)
        self.alert_list.setMaximumHeight(120)
        alert_layout.addWidget(self.alert_list)

        # 清除告警按钮
        btn_clear_alerts = QPushButton("清除告警")
        btn_clear_alerts.setStyleSheet("""
            QPushButton {
                background-color: #2a2a5a;
                color: #8888cc;
                font-size: 11px;
                padding: 4px;
            }
            QPushButton:hover {
                background-color: #3a3a6a;
            }
        """)
        btn_clear_alerts.clicked.connect(self._clear_alerts)
        alert_layout.addWidget(btn_clear_alerts)

        layout.addWidget(alert_group)

        layout.addSpacing(10)

        # 阈值设置面板
        thresh_group = QGroupBox("⚙ 阈值设置")
        thresh_group.setStyleSheet("""
            QGroupBox {
                color: #8888cc;
                font-size: 12px;
                border: 1px solid #3a3a6a;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 15px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        thresh_layout = QVBoxLayout(thresh_group)
        thresh_layout.setSpacing(6)

        # 温度上限
        temp_high_row = QHBoxLayout()
        temp_high_row.addWidget(QLabel("温度上限:"))
        self.spin_temp_high = QDoubleSpinBox()
        self.spin_temp_high.setRange(-20, 80)
        self.spin_temp_high.setValue(self.thresholds["temp_high"])
        self.spin_temp_high.setSuffix(" °C")
        self.spin_temp_high.setStyleSheet("color: #ff4757;")
        temp_high_row.addWidget(self.spin_temp_high)
        thresh_layout.addLayout(temp_high_row)

        # 温度下限
        temp_low_row = QHBoxLayout()
        temp_low_row.addWidget(QLabel("温度下限:"))
        self.spin_temp_low = QDoubleSpinBox()
        self.spin_temp_low.setRange(-20, 80)
        self.spin_temp_low.setValue(self.thresholds["temp_low"])
        self.spin_temp_low.setSuffix(" °C")
        self.spin_temp_low.setStyleSheet("color: #ff4757;")
        temp_low_row.addWidget(self.spin_temp_low)
        thresh_layout.addLayout(temp_low_row)

        # 湿度上限
        humi_high_row = QHBoxLayout()
        humi_high_row.addWidget(QLabel("湿度上限:"))
        self.spin_humi_high = QDoubleSpinBox()
        self.spin_humi_high.setRange(0, 100)
        self.spin_humi_high.setValue(self.thresholds["humi_high"])
        self.spin_humi_high.setSuffix(" %")
        self.spin_humi_high.setStyleSheet("color: #3742fa;")
        humi_high_row.addWidget(self.spin_humi_high)
        thresh_layout.addLayout(humi_high_row)

        # 湿度下限
        humi_low_row = QHBoxLayout()
        humi_low_row.addWidget(QLabel("湿度下限:"))
        self.spin_humi_low = QDoubleSpinBox()
        self.spin_humi_low.setRange(0, 100)
        self.spin_humi_low.setValue(self.thresholds["humi_low"])
        self.spin_humi_low.setSuffix(" %")
        self.spin_humi_low.setStyleSheet("color: #3742fa;")
        humi_low_row.addWidget(self.spin_humi_low)
        thresh_layout.addLayout(humi_low_row)

        # 按钮行
        btn_row = QHBoxLayout()

        btn_apply = QPushButton("📤 发送到STM32")
        btn_apply.setStyleSheet("""
            QPushButton {
                background-color: #2ed573;
                color: #0f0f23;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #26c066;
            }
        """)
        btn_apply.clicked.connect(self._send_thresholds)
        btn_row.addWidget(btn_apply)

        btn_query = QPushButton("📥 读取阈值")
        btn_query.clicked.connect(self._query_thresholds)
        btn_row.addWidget(btn_query)

        thresh_layout.addLayout(btn_row)

        # 停止蜂鸣器按钮
        self.btn_stop_buzzer = QPushButton("🔔 停止蜂鸣器")
        self.btn_stop_buzzer.setStyleSheet("""
            QPushButton {
                background-color: #ff4757;
                color: #ffffff;
                font-weight: bold;
                font-size: 14px;
                padding: 8px;
            }
            QPushButton:hover {
                background-color: #e83a4a;
            }
        """)
        self.btn_stop_buzzer.clicked.connect(self._stop_buzzer)
        self.btn_stop_buzzer.setEnabled(False)
        thresh_layout.addWidget(self.btn_stop_buzzer)

        layout.addWidget(thresh_group)
        layout.addStretch()

        return panel

    def _build_waveform_panel(self) -> QWidget:
        """构建右侧波形图面板"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        # 图例行（独立于曲线图，放在上方）
        legend_row = QHBoxLayout()
        legend_row.setContentsMargins(8, 4, 8, 4)

        legend_items = [
            ("🌡 温度 (°C)", "#ff4757"),
            ("💧 湿度 (%)", "#3742fa"),
            ("☀ 光照 (%)", "#2ed573"),
        ]
        for text, color in legend_items:
            dot = QLabel("●")
            dot.setStyleSheet(f"color: {color}; font-size: 14px;")
            dot.setFixedWidth(20)
            dot.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            legend_row.addWidget(dot)

            label = QLabel(text)
            label.setStyleSheet(f"color: {color}; font-size: 12px;")
            legend_row.addWidget(label)

            legend_row.addSpacing(15)

        legend_row.addStretch()
        layout.addLayout(legend_row)

        self.waveform = WaveformWidget()
        layout.addWidget(self.waveform)

        # 操作按钮
        btn_row = QHBoxLayout()
        btn_clear = QPushButton("清除波形")
        btn_clear.clicked.connect(self.waveform.clear)
        btn_row.addWidget(btn_clear)

        btn_row.addStretch()

        self.label_update = QLabel("上次更新: --")
        self.label_update.setStyleSheet("color: #5555aa; font-size: 11px;")
        btn_row.addWidget(self.label_update)

        layout.addLayout(btn_row)

        return panel

    # ==================== 信号连接 ====================

    def _connect_signals(self):
        self.serial.data_received.connect(self._on_data)
        self.serial.connection_changed.connect(self._on_connection_changed)
        self.serial.error_occurred.connect(self._on_error)
        self.serial.raw_line_received.connect(self._on_raw_line)
        self.alert_mgr.alert_triggered.connect(self._on_alert)

    # ==================== 事件处理 ====================

    def _on_connect(self):
        port = self.cb_port.currentText()
        if not port or port == "(无可用串口)":
            QMessageBox.warning(self, "提示", "请先选择有效串口\n\n点击 🔄 按钮刷新串口列表")
            return

        baud = int(self.cb_baud.currentText())
        if self.serial.connect(port, baud):
            self.serial.start()  # 启动接收线程
            self.btn_connect.setEnabled(False)
            self.btn_disconnect.setEnabled(True)
            self.cb_port.setEnabled(False)
            self.cb_baud.setEnabled(False)
            self.start_time = datetime.now()
            self.packet_count = 0
            # 更新状态灯
            self._update_status("connected")

    def _on_disconnect(self):
        self.serial.disconnect()
        self.serial.wait(1000)  # 等待线程退出
        self.btn_connect.setEnabled(True)
        self.btn_disconnect.setEnabled(False)
        self.cb_port.setEnabled(True)
        self.cb_baud.setEnabled(True)
        self.status_bar.showMessage("已断开连接")
        # 更新状态灯
        self._update_status("disconnected")

    def _update_status(self, state: str):
        """更新状态灯显示

        Args:
            state: "connected" | "disconnected" | "error"
        """
        if state == "connected":
            self.status_dot.setStyleSheet("color: #2ed573; font-size: 16px;")  # 绿色
            self.status_text.setStyleSheet("color: #2ed573; font-size: 12px;")
            self.status_text.setText("已连接")
            self.status_dot.setToolTip("串口已连接")
        elif state == "disconnected":
            self.status_dot.setStyleSheet("color: #666666; font-size: 16px;")  # 灰色
            self.status_text.setStyleSheet("color: #888888; font-size: 12px;")
            self.status_text.setText("未连接")
            self.status_dot.setToolTip("未连接")
        elif state == "error":
            self.status_dot.setStyleSheet("color: #ff4757; font-size: 16px;")  # 红色
            self.status_text.setStyleSheet("color: #ff4757; font-size: 12px;")
            self.status_text.setText("错误")
            self.status_dot.setToolTip("连接错误")

    def _on_data(self, data: dict, raw: str):
        """收到新数据"""
        self.packet_count += 1

        # 更新卡片（带趋势和统计）
        temp = data.get('temp', 0)
        humi = data.get('humi', 0)
        light = data.get('light', 0)

        self.card_temp.set_value(temp, f"{temp:.1f}")
        self.card_humi.set_value(humi, f"{humi:.1f}")
        self.card_light.set_value(light, str(light))

        # 更新波形
        self.waveform.add_data(
            data.get("temp", 0),
            data.get("humi", 0),
            data.get("light", 0)
        )

        # 存入 CSV
        self.datastore.append(data)

        # 告警检查
        self.alert_mgr.check(data)

        # 更新状态
        elapsed = (datetime.now() - self.start_time).total_seconds()
        self.label_stats.setText(
            f"收到: {self.packet_count} 包 | 运行: {int(elapsed)}s"
        )
        self.label_update.setText(
            f"上次更新: {datetime.now().strftime('%H:%M:%S')}"
        )
        self.label_dht_status.setText(
            f"DHT22 数据: OK | 数据库记录: {self.packet_count}"
        )

    def _on_connection_changed(self, connected: bool, msg: str):
        self.status_bar.showMessage(msg)
        # 连接成功后自动查询阈值
        if connected:
            QTimer.singleShot(500, self._query_thresholds)

    def _on_raw_line(self, data: dict):
        """处理STM32发来的非传感器数据（告警、命令响应等）"""
        # 告警信息
        if "alert" in data:
            alert_type = data["alert"]
            if alert_type == "cleared":
                log.info("STM32: 告警解除")
                self.btn_stop_buzzer.setEnabled(False)
                self._on_alert("cleared", "✅ 告警已解除")
            else:
                value = data.get("value", 0)
                thresh = data.get("thresh", 0)
                msg = f"🚨 STM32告警: {alert_type} = {value} (阈值 {thresh})"
                log.warning(msg)
                self.btn_stop_buzzer.setEnabled(True)
                self._on_alert(alert_type, msg)

        # 命令响应
        elif "resp" in data:
            resp_type = data["resp"]
            if resp_type == "threshold" or resp_type == "threshold_set":
                # 更新UI中的阈值显示
                self.spin_temp_high.setValue(data.get("temp_high", 35))
                self.spin_temp_low.setValue(data.get("temp_low", 0))
                self.spin_humi_high.setValue(data.get("humi_high", 90))
                self.spin_humi_low.setValue(data.get("humi_low", 20))
                self.thresholds = {
                    "temp_high": data.get("temp_high", 35),
                    "temp_low": data.get("temp_low", 0),
                    "humi_high": data.get("humi_high", 90),
                    "humi_low": data.get("humi_low", 20),
                }
                log.info(f"阈值已更新: {self.thresholds}")
                self.status_bar.showMessage(f"阈值已同步: T={self.thresholds['temp_high']}°C, H={self.thresholds['humi_high']}%", 3000)
            elif resp_type == "buzzer_stopped":
                log.info("STM32: 蜂鸣器已停止")
                self.btn_stop_buzzer.setEnabled(False)
                self.status_bar.showMessage("蜂鸣器已停止", 3000)

        # 按键停止蜂鸣器通知
        elif "cmd" in data and data["cmd"] == "buzzer_stopped_by_button":
            log.info("STM32: 按键停止了蜂鸣器")
            self.btn_stop_buzzer.setEnabled(False)
            self.status_bar.showMessage("蜂鸣器已被按键停止", 3000)

    def _send_thresholds(self):
        """发送阈值到STM32"""
        cmd = {
            "cmd": "set_threshold",
            "temp_high": self.spin_temp_high.value(),
            "temp_low": self.spin_temp_low.value(),
            "humi_high": self.spin_humi_high.value(),
            "humi_low": self.spin_humi_low.value(),
        }
        cmd_str = json.dumps(cmd) + "\r\n"
        self.serial.send_command(cmd_str)
        log.info(f"发送阈值命令: {cmd}")
        self.status_bar.showMessage("阈值已发送到STM32", 3000)

    def _query_thresholds(self):
        """查询STM32当前阈值"""
        cmd = '{"cmd":"get_threshold"}\r\n'
        self.serial.send_command(cmd)
        log.info("查询STM32阈值")

    def _stop_buzzer(self):
        """发送停止蜂鸣器命令"""
        cmd = '{"cmd":"stop_buzzer"}\r\n'
        self.serial.send_command(cmd)
        log.info("发送停止蜂鸣器命令")
        self.btn_stop_buzzer.setEnabled(False)

    def _on_error(self, msg: str):
        self.status_bar.showMessage(f"错误: {msg}")
        QMessageBox.critical(self, "错误", msg)
        # 错误发生后断开连接并更新 UI
        self._update_status("error")
        self._on_disconnect()

    def _on_alert(self, alert_type: str, message: str):
        """显示告警（队列模式，最多显示 max_alerts 条）"""
        # 添加到队列
        self.alert_queue.append(message)
        # 只保留最近的几条
        if len(self.alert_queue) > self.max_alerts:
            self.alert_queue.pop(0)

        # 更新底部告警显示
        display_text = "\n".join(self.alert_queue)
        self.alert_label.setText(display_text)
        self.alert_label.setStyleSheet(
            "color: #ff6b6b; font-size: 12px; font-weight: bold; padding: 6px; "
            "background-color: #1a1010; border-radius: 4px;"
        )

        # 添加到告警历史列表（带时间戳）
        timestamp = datetime.now().strftime("%H:%M:%S")
        alert_item = QListWidgetItem(f"[{timestamp}] {message}")
        self.alert_list.insertItem(0, alert_item)  # 插入到顶部
        # 限制历史列表最多 50 条
        if self.alert_list.count() > 50:
            self.alert_list.takeItem(self.alert_list.count() - 1)

        # 10 秒后移除这条告警
        QTimer.singleShot(10000, lambda: self._remove_alert(message))
        self.status_bar.showMessage(message, 5000)

    def _remove_alert(self, message: str):
        """从队列中移除指定告警"""
        if message in self.alert_queue:
            self.alert_queue.remove(message)
            if self.alert_queue:
                self.alert_label.setText("\n".join(self.alert_queue))
            else:
                self.alert_label.setText("")

    def _clear_alerts(self):
        """清除所有告警"""
        self.alert_queue.clear()
        self.alert_label.setText("")
        self.alert_list.clear()

    def _refresh_ports(self):
        """刷新串口列表（保留选中状态）"""
        # 保存当前选中项
        current_port = self.cb_port.currentText()

        self.cb_port.clear()
        ports = SerialReader.list_ports()
        log.debug(f"扫描到 {len(ports)} 个串口: {ports}")

        if ports:
            self.cb_port.addItems(ports)
            # 恢复之前的选中项（如果还在列表中）
            index = self.cb_port.findText(current_port)
            if index >= 0:
                self.cb_port.setCurrentIndex(index)
        else:
            self.cb_port.addItem("(无可用串口)")

    def closeEvent(self, event):
        """窗口关闭时断开串口并关闭文件"""
        self._on_disconnect()
        self.datastore.close()
        event.accept()
