/**
 * @file    dht22.h
 * @brief   DHT22 温湿度传感器驱动 (单总线协议)
 * @note    使用 GPIO 位带操作 + DWT 延时实现微秒级时序控制
 *          适用于 STM32F103C8T6, 72MHz 主频
 */

#ifndef __DHT22_H
#define __DHT22_H

#include "stm32f1xx_hal.h"

/* ==================== 用户配置区 ==================== */
#define DHT22_GPIO_PORT        GPIOA
#define DHT22_GPIO_PIN         GPIO_PIN_1

/* ==================== 数据结构 ==================== */
typedef struct {
    float temperature;    /* 温度 (°C) */
    float humidity;       /* 湿度 (%RH) */
    uint8_t checksum_ok;  /* 校验是否通过: 1=通过, 0=失败 */
} DHT22_Data;

/* ==================== API ==================== */

/**
 * @brief  初始化 DHT22
 * @note   配置 GPIO 为开漏输出模式，上电后需要等待 1 秒让传感器稳定
 */
void DHT22_Init(void);

/**
 * @brief  读取一次温湿度数据
 * @param  data: 数据指针，读取结果存入此结构体
 * @return HAL_OK = 成功, HAL_ERROR = 失败 (超时/校验错)
 */
HAL_StatusTypeDef DHT22_Read(DHT22_Data *data);

#endif /* __DHT22_H */
