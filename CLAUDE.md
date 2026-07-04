# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

五邑大学电子信息工程（集成电路）专业大一学生的暑期项目——STM32 环境数据采集与可视化系统。项目分两部分：STM32 下位机（传感器采集+串口发送）和 Python PyQt6 PC 上位机（波形显示+数据存储）。

## Key Paths

| Path | Content |
|------|---------|
| `D:\wyuxzh2025\code\stm32\env_monitor\` | **Keil5 工程目录** — 所有 STM32 源文件在这里 |
| `d:\wyuxzh2025\徐志浩\暑期项目开发\stm32\User\` | 原始代码参考副本（与工程目录可能不同步，以 Keil5 工程为准） |
| `d:\wyuxzh2025\徐志浩\暑期项目开发\pc_app\` | PC 上位机 Python 代码 |
| `d:\wyuxzh2025\徐志浩\简历\简历2026.7\` | 最新简历 |

## STM32 Firmware (下位机)

- **Platform:** STM32F103C8T6, 72MHz
- **IDE:** Keil5 (MDK-ARM), Compiler V5.06
- **Library:** Standard Peripheral Library (SPL), **NOT HAL** — 项目基于铁头山羊课程模板，所有 API 用 `stm32f10x_*.h` 系列
- **Build:** Open `.uvprojx` in Keil5 → F7 (compile) → F8 (download via ST-Link)
- **Key drivers:**
  - `dht22.c` — 单总线协议，DWT 硬件计数器做微秒延时，内部重试 5 次取校验通过结果
  - `adc.c` — ADC1 CH0 (PA0) 读光敏电阻
  - `uart_comm.c` — 包装模板自带的 `my_lib/usart.c` 阻塞串口发送
  - `sensor_mgr.c` — 采集所有传感器，JSON 打包
  - `main.c` — 主循环：2s 间隔采集→JSON→UART 发送，按键切换间隔，LED 心跳
- **Template dependencies:** `my_lib/delay.c`（延时）, `my_lib/usart.c`（串口）, `system_stm32f10x.c`（时钟）, `stm32f10x_it.c`（中断）
- **DHT22 debugging notes:** 调试过程发现三个关键问题——①需启用 PA1 内部上拉 (`GPIO_Mode_IPU`) ②StartSignal 返回前必须等响应高电平结束进入第一个数据位（否则 40 位整体错位）③串口调试输出不能放在关中断临界区内（会错过 DHT22 数据帧）

## PC App (上位机)

- **Stack:** Python 3.14 + PyQt6 + pyqtgraph + pyserial
- **Launch:** `cd pc_app && python main.py`
- **Key modules:**
  - `serial_reader.py` — QThread 串口读取，JSON 解析
  - `main_window.py` — 主窗口，深色主题，数据卡片 + 波形 + 告警
  - `waveform_widget.py` — pyqtgraph 三通道实时波形，`clear()` 用 `setData([],[])` 代替 `curve.clear()` 避免破坏绘图区域
  - `data_store.py` — CSV 按日分文件存储
  - `alert_manager.py` — 阈值+突变检测，60s 防抖
- **Dependencies:** `pyserial`, `PyQt6`, `pyqtgraph`（可用清华镜像 `-i https://pypi.tuna.tsinghua.edu.cn/simple` 加速）
- **Serial protocol:** STM32 每 2s 发一行 JSON `{"temp":25.3,"humi":68.2,"light":85}\r\n`，`light` 字段是 0-100 百分比（已翻转，亮=高值）

## Resumes (简历生成)

- 用 Edge headless `--print-to-pdf` 将 HTML 转 PDF，再用 PyMuPDF (`fitz`) 渲染为 300 DPI JPG
- 简历修改时同步更新 HTML → PDF → JPG，保持三者内容一致

## User Context

- 五邑大学大一学生，电子信息工程（集成电路）专业
- 目标是进学校实验室，后续想做 FPGA 项目（手写数字识别 MNIST）
- 已有铁头山羊 STM32 课程板 (F103C8T6)，使用 SPL 库
- Keil5 装在 `D:\keil5\`，操作系统 Windows 11
