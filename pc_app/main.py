"""
环境监测仪 PC 上位机 — 入口文件

启动方式:
    python main.py

依赖安装:
    python -m pip install -r requirements.txt
"""

import sys
from PyQt6.QtWidgets import QApplication
from main_window import MainWindow, DARK_STYLE
from logger import log


def main():
    log.info("=" * 50)
    log.info("环境监测仪启动")
    log.info("=" * 50)

    app = QApplication(sys.argv)
    app.setStyleSheet(DARK_STYLE)
    app.setApplicationName("环境监测仪")

    window = MainWindow()
    window.show()

    log.info("主窗口已显示，等待用户操作")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
