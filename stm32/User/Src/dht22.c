/**
 * @file    dht22.c
 * @brief   DHT22 温湿度传感器驱动实现
 *
 * @note    单总线协议时序 (DHT22 数据手册):
 *          - 起始信号: 主机拉低 > 1ms, 再拉高 20-40us
 *          - 响应信号: DHT22 拉低 80us, 再拉高 80us
 *          - 数据位 0: 50us 低电平 + 26-28us 高电平
 *          - 数据位 1: 50us 低电平 + 70us 高电平
 *          - 数据格式: 湿度高8 + 湿度低8 + 温度高8 + 温度低8 + 校验8 = 40bit
 *
 *         温度: (温度高8 << 8 | 温度低8) / 10.0  (°C)
 *         湿度: (湿度高8 << 8 | 湿度低8) / 10.0  (%RH)
 *
 * @note    使用 DWT (Data Watchpoint and Trace) 计数器实现微秒级延时
 *          Cortex-M3 内核自带 DWT，无需额外定时器资源
 */

#include "dht22.h"

/* ==================== 内部宏定义 ==================== */
/* 设置 GPIO 方向 */
#define DHT22_OUT()   do { \
    GPIO_InitTypeDef g = {0}; \
    g.Pin = DHT22_GPIO_PIN; \
    g.Mode = GPIO_MODE_OUTPUT_OD; \
    g.Pull = GPIO_NOPULL; \
    g.Speed = GPIO_SPEED_FREQ_HIGH; \
    HAL_GPIO_Init(DHT22_GPIO_PORT, &g); \
} while(0)

#define DHT22_IN()    do { \
    GPIO_InitTypeDef g = {0}; \
    g.Pin = DHT22_GPIO_PIN; \
    g.Mode = GPIO_MODE_INPUT; \
    g.Pull = GPIO_NOPULL; \
    HAL_GPIO_Init(DHT22_GPIO_PORT, &g); \
} while(0)

/* GPIO 电平操作 */
#define DHT22_WRITE_H()   HAL_GPIO_WritePin(DHT22_GPIO_PORT, DHT22_GPIO_PIN, GPIO_PIN_SET)
#define DHT22_WRITE_L()   HAL_GPIO_WritePin(DHT22_GPIO_PORT, DHT22_GPIO_PIN, GPIO_PIN_RESET)
#define DHT22_READ()      HAL_GPIO_ReadPin(DHT22_GPIO_PORT, DHT22_GPIO_PIN)

/* ==================== DWT 微秒延时 ==================== */

/* DWT 寄存器地址 */
#define DWT_BASE        (0xE0001000UL)
#define DWT_CTRL        (*(volatile uint32_t *)(DWT_BASE + 0x00))
#define DWT_CYCCNT      (*(volatile uint32_t *)(DWT_BASE + 0x04))

/* Core Debug 寄存器 (使能 DWT 需要先开这个) */
#define COREDBG_BASE    (0xE000EDF0UL)
#define DEMCR           (*(volatile uint32_t *)(COREDBG_BASE + 0x1C))

static uint32_t cpu_freq_us;  /* CPU 每微秒的时钟周期数, 72MHz = 72 */

static void DWT_Init(void) {
    DEMCR |= 0x01000000;      /* 使能 DWT (DEMCR bit 24) */
    DWT_CYCCNT = 0;
    DWT_CTRL |= 1;            /* 使能 CYCCNT */
    cpu_freq_us = HAL_RCC_GetHCLKFreq() / 1000000;  /* 72 */
}

static void DWT_DelayUs(uint32_t us) {
    uint32_t start = DWT_CYCCNT;
    uint32_t ticks = us * cpu_freq_us;
    while ((DWT_CYCCNT - start) < ticks);
}

/* ==================== 内部函数 ==================== */

/**
 * @brief  等待 DHT22 响应指定电平，带超时
 * @param  level: 期望的电平 (GPIO_PIN_SET 或 GPIO_PIN_RESET)
 * @param  timeout_us: 超时时间 (微秒)
 * @return 1=成功等到, 0=超时
 */
static uint8_t DHT22_WaitLevel(uint8_t level, uint32_t timeout_us) {
    uint32_t start = DWT_CYCCNT;
    uint32_t ticks = timeout_us * cpu_freq_us;
    while (DHT22_READ() != level) {
        if ((DWT_CYCCNT - start) >= ticks) {
            return 0;  /* 超时 */
        }
    }
    return 1;
}

/**
 * @brief  发送起始信号并等待 DHT22 响应
 * @return 1=成功, 0=失败
 */
static uint8_t DHT22_StartSignal(void) {
    /* 1. 主机拉低至少 1ms (数据手册要求 >1ms, 我们用 2ms 保险) */
    DHT22_OUT();
    DHT22_WRITE_L();
    DWT_DelayUs(2000);

    /* 2. 主机释放总线 (上拉电阻拉高), 等待 20-40us */
    DHT22_WRITE_H();
    DWT_DelayUs(30);

    /* 3. 切换到输入模式, 等待 DHT22 响应 */
    DHT22_IN();

    /* 4. DHT22 应该拉低 80us 作为响应 */
    if (!DHT22_WaitLevel(GPIO_PIN_RESET, 120)) {
        return 0;  /* 未检测到响应低电平 */
    }

    /* 5. DHT22 拉高 80us */
    if (!DHT22_WaitLevel(GPIO_PIN_SET, 120)) {
        return 0;  /* 未检测到响应高电平 */
    }

    return 1;
}

/**
 * @brief  读取一个 bit
 * @return 0 或 1
 */
static uint8_t DHT22_ReadBit(void) {
    uint32_t high_time;

    /* 等待 50us 低电平结束 */
    if (!DHT22_WaitLevel(GPIO_PIN_HIGH, 80)) {
        return 0xFF;  /* 错误 */
    }

    /* 测量高电平持续时间 */
    uint32_t start = DWT_CYCCNT;
    if (!DHT22_WaitLevel(GPIO_PIN_LOW, 120)) {
        return 0xFF;  /* 超时 */
    }
    high_time = (DWT_CYCCNT - start) / cpu_freq_us;

    /* 高电平 > 45us → bit=1, < 45us → bit=0
     * DHT22 标准: 0=26~28us, 1=70us */
    return (high_time > 45) ? 1 : 0;
}

/**
 * @brief  读取一个字节 (MSB first)
 * @param  byte: 输出
 * @return 1=成功, 0=失败
 */
static uint8_t DHT22_ReadByte(uint8_t *byte) {
    uint8_t val = 0;
    for (int i = 0; i < 8; i++) {
        val <<= 1;
        uint8_t bit = DHT22_ReadBit();
        if (bit == 0xFF) return 0;
        val |= bit;
    }
    *byte = val;
    return 1;
}

/* ==================== 公开 API ==================== */

void DHT22_Init(void) {
    DWT_Init();
    /* 上电后至少等 1 秒让传感器稳定 */
    HAL_Delay(1000);
}

HAL_StatusTypeDef DHT22_Read(DHT22_Data *data) {
    uint8_t buf[5] = {0};

    if (data == NULL) return HAL_ERROR;

    /* --- 发送起始信号 --- */
    if (!DHT22_StartSignal()) {
        data->checksum_ok = 0;
        return HAL_ERROR;
    }

    /* --- 读取 40 位数据 (5 字节) --- */
    for (int i = 0; i < 5; i++) {
        if (!DHT22_ReadByte(&buf[i])) {
            data->checksum_ok = 0;
            return HAL_ERROR;
        }
    }

    /* --- 校验: 前 4 字节之和 == 第 5 字节 --- */
    uint8_t sum = buf[0] + buf[1] + buf[2] + buf[3];
    if (sum != buf[4]) {
        data->checksum_ok = 0;
        data->temperature = 0;
        data->humidity = 0;
        return HAL_ERROR;
    }

    /* --- 解析数据 --- */
    int16_t hum_raw  = ((int16_t)buf[0] << 8) | buf[1];
    int16_t temp_raw = ((int16_t)buf[2] << 8) | buf[3];

    /* 温度最高位为 1 表示负温度 */
    if (temp_raw & 0x8000) {
        data->temperature = -(temp_raw & 0x7FFF) / 10.0f;
    } else {
        data->temperature = temp_raw / 10.0f;
    }

    data->humidity = hum_raw / 10.0f;
    data->checksum_ok = 1;

    return HAL_OK;
}
