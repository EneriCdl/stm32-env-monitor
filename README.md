# STM32 环境监测系统

> 五邑大学电子信息工程专业大一暑期项目 — STM32 环境数据采集与可视化系统

![Platform](https://img.shields.io/badge/platform-STM32F103C8T6-blue)
![IDE](https://img.shields.io/badge/IDE-Keil5-green)
![Python](https://img.shields.io/badge/Python-3.14-yellow)

## 项目简介

基于 STM32F103C8T6 的环境数据采集系统，分为下位机（STM32 固件）和上位机（Python 桌面应用）。

- **下位机**：采集温湿度、光照数据，OLED 本地显示，蜂鸣器告警，串口发送 JSON
- **上位机**：PyQt6 桌面应用，实时波形显示、数据存储、异常告警

## 实物照片

![硬件实物照片](实物图.jpg)

## 功能特性

### 下位机功能

| 功能 | 说明 |
|------|------|
| 温湿度采集 | DHT22 传感器，单总线协议，5次重试校验 |
| 光照采集 | 光敏电阻 + ADC1，0-100% 输出 |
| OLED 显示 | I2C1 接口，3屏切换：实时数据/今日极值/系统状态 |
| 蜂鸣器告警 | 4种模式：上电OK/故障/阈值告警/按键反馈 |
| 按键控制 | 短按切换 OLED 显示模式 |
| LED 心跳 | 上电快闪3次 + 每2秒心跳一次 |
| 串口通信 | USART1 115200bps，每2秒发送 JSON 数据包 |

### 上位机功能

| 功能 | 说明 |
|------|------|
| 实时波形 | pyqtgraph 三通道实时波形显示 |
| 数据卡片 | 温度、湿度、光照数值显示 |
| 异常告警 | 阈值检测 + 突变检测，60秒防抖 |
| 数据存储 | CSV 按日分文件存储 |
| 深色主题 | PyQt6 深色主题界面 |

## 硬件清单

| 模块 | 型号 | 用途 |
|------|------|------|
| 主控板 | STM32F103C8T6 | 核心控制 |
| 温湿度传感器 | DHT22 | 温湿度采集 |
| 光敏模块 | 光敏电阻 | 光照采集 |
| OLED 显示屏 | 0.96寸 I2C | 本地显示 |
| 蜂鸣器 | 有源蜂鸣器 | 声音告警 |
| 按键 | 轻触按键 | 用户交互 |
| USB 转串口 | CH340 | 与 PC 通信 |

## 引脚分配

| STM32 引脚 | 功能 | 连接目标 |
|-----------|------|---------|
| PA0 | ADC1_CH0 | 光敏模块 AO |
| PA1 | GPIO (开漏) | DHT22 DATA |
| PA2 | GPIO (推挽) | 蜂鸣器 I/O |
| PA4 | GPIO (上拉输入) | 按键 → GND |
| PA9 | USART1_TX | CH340 RX |
| PA10 | USART1_RX | CH340 TX |
| PB6 | I2C1_SCL | OLED SCL |
| PB7 | I2C1_SDA | OLED SDA |
| PC13 | GPIO (推挽) | 板载 LED |

## 软件架构

```
stm32环境监测/
├── stm32/                    # 下位机代码
│   ├── User/
│   │   ├── Src/              # 源文件
│   │   │   ├── main.c        # 主程序
│   │   │   ├── dht22.c       # DHT22 驱动
│   │   │   ├── adc.c         # ADC 光照采集
│   │   │   ├── uart_comm.c   # 串口通信
│   │   │   └── sensor_mgr.c  # 传感器管理
│   │   └── Inc/              # 头文件
│   └── CubeMX_Config_Guide.md
├── pc_app/                   # 上位机代码
│   ├── main.py               # 入口
│   ├── main_window.py        # 主窗口
│   ├── serial_reader.py      # 串口读取
│   ├── waveform_widget.py    # 波形显示
│   ├── data_store.py         # 数据存储
│   ├── alert_manager.py      # 告警管理
│   ├── config.json           # 配置文件
│   └── requirements.txt      # Python 依赖
├── 文档/                     # 项目文档
│   ├── 环境监测仪-完整操作手册.md
│   ├── 面包板接线详细教程.md
│   ├── 面包板接线v2-OLED蜂鸣器扩展.md
│   └── 项目总结与后续方向.md
└── README.md                 # 本文件
```

## 快速开始

### 下位机（STM32）

1. **环境准备**
   - 安装 Keil5 (MDK-ARM)
   - 安装 ST-Link 驱动

2. **编译下载**
   - 打开 `stm32/env_monitor.uvprojx`
   - 按 F7 编译
   - 按 F8 下载到 STM32

3. **硬件连接**
   - 参考 `文档/面包板接线详细教程.md`

### 上位机（Python）

1. **安装依赖**
   ```bash
   cd pc_app
   pip install -r requirements.txt
   ```

2. **启动程序**
   ```bash
   python main.py
   ```

3. **使用说明**
   - 选择串口（通常为 COM3 或 COM4）
   - 点击"打开串口"开始接收数据
   - 波形图实时显示温湿度和光照数据

## 串口协议

STM32 每 2 秒发送一行 JSON 数据：

```json
{"temp":25.3,"humi":68.2,"light":85}
```

| 字段 | 类型 | 范围 | 说明 |
|------|------|------|------|
| temp | float | -40~80 | 温度 (°C) |
| humi | float | 0-100 | 湿度 (%) |
| light | int | 0-100 | 光照 (%) |

## 开发环境

| 工具 | 版本 | 用途 |
|------|------|------|
| Keil5 | MDK-ARM, Compiler V5.06 | STM32 开发 |
| Python | 3.14 | 上位机开发 |
| PyQt6 | >=6.5 | GUI 框架 |
| pyqtgraph | >=0.13 | 波形显示 |
| pyserial | >=3.5 | 串口通信 |

## 关键技术点

### DHT22 调试经验

1. **内部上拉必须开启** — `GPIO_Mode_IPU`
2. **StartSignal 必须同步到第一个数据位** — 否则 40 位整体错位
3. **串口调试不能放在关中断临界区** — 会错过 DHT22 数据帧
4. **推挽输出不可用于 DHT22** — 必须开漏输出
5. **内部重试 5 次** — 取校验通过的结果

### OLED 架构

- 使用回调模式：`OLED_InitTypeDef.i2c_write_cb`
- 绘制后必须调用 `OLED_SendBuffer()`
- `clear()` 须用 `setData([],[])` 非 `curve.clear()`

## 后续扩展方向

- [ ] WiFi 联网（ESP8266/ESP32）
- [ ] SD 卡数据记录
- [ ] 电池供电 + 低功耗模式
- [ ] 更多传感器（BMP280、CCS811）
- [ ] FPGA 化（Verilog 实现）

## 项目文档

- 📖 [环境监测仪-完整操作手册](文档/环境监测仪-完整操作手册.md)
- 🔌 [面包板接线详细教程](文档/面包板接线详细教程.md)
- 📊 [项目总结与后续方向](文档/项目总结与后续方向.md)

## 作者

- **学校**：五邑大学
- **专业**：电子信息工程（集成电路）
- **年级**：大一
- **GitHub**：[EneriCdl](https://github.com/EneriCdl)

## 致谢

- 铁头山羊 STM32 课程模板
- 五邑大学电子信息工程专业

---

*项目创建于 2025-07-02*
