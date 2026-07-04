# CubeMX 配置指南 (精简版 — 无 OLED)

## 1. 新建工程

- 打开 STM32CubeMX
- `File → New Project`
- 搜索 `STM32F103C8T6`，双击选中

---

## 2. Pinout 引脚配置

| 引脚 | 功能 | 说明 |
|------|------|------|
| **PA0** | `ADC1_IN0` | 光敏电阻模块 AO 引脚 |
| **PA1** | `GPIO_Output` | DHT22 数据引脚 |
| **PA4** | `GPIO_Input` | 按键 (内部上拉, 按下接地) |
| **PA9** | `USART1_TX` | UART 发送 (连 CH340 RX) |
| **PA10** | `USART1_RX` | UART 接收 (连 CH340 TX) |
| **PC13** | `GPIO_Output` | 板载 LED |

> **不需要 I2C 和 OLED，PB6/PB7 不用配置。**

---

## 3. 时钟配置

```
HSE: 8MHz (外部晶振 / Crystal/Ceramic Resonator)
PLL Source: HSE
PLL Mul: ×9
SYSCLK: 72 MHz
AHB: 72 MHz
APB1: 36 MHz
APB2: 72 MHz
```

---

## 4. 外设详细配置

### 4.1 USART1

```
Mode: Asynchronous
Baud Rate: 115200
Word Length: 8 Bits
Parity: None
Stop Bits: 1

→ DMA Settings 标签页:
  点 [Add] → 选 USART1_TX
  Direction: Memory To Peripheral
  Priority: Low
  Mode: Normal
  Data Width: Byte
```

### 4.2 ADC1

```
→ 勾选 IN0 (PA0)

ADC_Settings:
  Clock Prescaler: PCLK2 divided by 6
  Resolution: 12 bits
  Data Alignment: Right alignment
  Scan Conversion Mode: Disabled
  Continuous Conversion Mode: Disabled

ADC_Regular_ConversionMode:
  Number of Conversion: 1
  Rank 1: Channel 0, Sampling Time: 239.5 Cycles
```

### 4.3 DMA

CubeMX 添加 USART1_TX DMA 时会自动创建 DMA1 Channel 4。
无需额外配置。

---

## 5. 生成代码

```
Project Manager → Project → Toolchain/IDE: MDK-ARM (Keil5)
Project Name: env_monitor
Min Version: V5

Code Generator 标签页:
  ☑ Copy only the necessary library files
  ☑ Generate peripheral initialization as a pair of '.c/.h' files

点右上角 [GENERATE CODE]
```

---

## 6. 将我们的代码加入 Keil5 工程

CubeMX 生成代码后，在工程目录下你会看到 `Core/Inc/` 和 `Core/Src/`。

1. 把 `User/Inc/` 下**所有 .h 文件**复制到 `Core/Inc/`
2. 把 `User/Src/` 下**所有 .c 文件**复制到 `Core/Src/`
3. 打开 Keil5 工程 → 左侧 Project 窗口 → 右键 `User` 分组 → Add Existing Files → 添加：
   - `dht22.c`
   - `adc.c`
   - `uart_comm.c`
   - `sensor_mgr.c`
   - `main.c` (覆盖 CubeMX 生成的 main.c)

4. 编译 (F7)，确保 0 Error 0 Warning
