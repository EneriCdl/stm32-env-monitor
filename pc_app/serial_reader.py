"""
串口数据读取线程

在独立线程中运行，通过信号把数据传给主界面。
STM32 每 2 秒发一包 JSON:
    {"temp":25.3,"humi":68.2,"light":512}\r\n
"""

import json
import serial
import serial.tools.list_ports
from PyQt6.QtCore import QThread, pyqtSignal
from logger import log


class SerialReader(QThread):
    """串口读取线程 — 负责从 STM32 接收 JSON 数据包"""

    # 信号: 收到新数据 (data_dict, raw_line)
    data_received = pyqtSignal(dict, str)
    # 信号: 收到原始 JSON 行（用于命令响应、告警等）
    raw_line_received = pyqtSignal(dict)
    # 信号: 连接状态变化
    connection_changed = pyqtSignal(bool, str)
    # 信号: 错误信息
    error_occurred = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.serial_port: serial.Serial | None = None
        self.is_running = False
        self.port_name = ""
        self.baud_rate = 115200

    def connect(self, port: str, baud: int = 115200) -> bool:
        """打开串口"""
        try:
            self.serial_port = serial.Serial(
                port=port,
                baudrate=baud,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=1.0
            )
            self.port_name = port
            self.baud_rate = baud
            self.is_running = True
            log.info(f"串口已打开: {port} @ {baud}")
            self.connection_changed.emit(True, f"已连接 {port} @ {baud}")
            return True
        except serial.SerialException as e:
            log.error(f"串口打开失败: {e}")
            self.error_occurred.emit(f"串口打开失败: {e}")
            return False

    def disconnect(self):
        """关闭串口（不 emit 信号，避免循环调用）"""
        self.is_running = False
        # 先关闭串口，使 readline() 立即抛出异常，线程快速退出
        if self.serial_port:
            try:
                if self.serial_port.is_open:
                    self.serial_port.close()
                    log.info("串口已关闭")
            except Exception:
                pass  # 忽略关闭时的异常
        self.serial_port = None

    def run(self):
        """线程主循环 — 不断读取串口数据"""
        while self.is_running:
            if not self.serial_port or not self.serial_port.is_open:
                self.msleep(100)
                continue

            try:
                if self.serial_port.in_waiting > 0:
                    line = self.serial_port.readline()
                    self._parse_line(line)
            except serial.SerialException:
                # 串口被关闭（disconnect() 调用）或断开
                if self.is_running:
                    # 如果不是主动断开，说明是意外错误
                    self.error_occurred.emit("串口连接断开")
                break
            except Exception:
                # 其他异常（包括串口关闭时的 ValueError）
                if self.is_running:
                    self.error_occurred.emit("串口读取异常")
                break

            self.msleep(10)  # 10ms 轮询一次

    def _parse_line(self, line: bytes):
        """解析一行 JSON 数据"""
        try:
            text = line.decode("utf-8", errors="ignore").strip()
            if not text:
                return

            # 尝试解析 JSON
            data = json.loads(text)

            # 传感器数据（有 temp/humi/light 字段）
            required = ["temp", "humi", "light"]
            if all(k in data for k in required):
                self.data_received.emit(data, text)
            else:
                # 其他类型的数据（告警、命令响应等）
                self.raw_line_received.emit(data)
        except json.JSONDecodeError:
            # 非 JSON 数据，忽略 (可能是调试输出)
            pass

    def send_command(self, cmd: str):
        """发送命令到STM32"""
        if self.serial_port and self.serial_port.is_open:
            try:
                self.serial_port.write(cmd.encode("utf-8"))
                log.debug(f"发送命令: {cmd.strip()}")
            except Exception as e:
                log.error(f"发送命令失败: {e}")

    @staticmethod
    def list_ports() -> list[str]:
        """列出所有可用串口"""
        ports = serial.tools.list_ports.comports()
        return [p.device for p in ports]
