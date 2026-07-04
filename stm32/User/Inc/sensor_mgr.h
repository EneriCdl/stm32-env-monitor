/**
 * @file    sensor_mgr.h
 * @brief   传感器数据管理器 — 统一管理所有传感器数据并提供 JSON 打包
 */

#ifndef __SENSOR_MGR_H
#define __SENSOR_MGR_H

#include "stm32f1xx_hal.h"

/* ==================== 数据结构 ==================== */
typedef struct {
    float temperature;
    float humidity;
    uint16_t light;          /* ADC 原始值 (0 ~ 4095) */
    uint8_t light_percent;   /* 百分比 (0 ~ 100) */
    uint8_t dht22_valid;     /* DHT22 数据是否有效 */
} SensorData;

/* ==================== API ==================== */

/**
 * @brief  采集所有传感器数据
 * @param  data: 数据指针
 */
void SensorMgr_Collect(SensorData *data);

/**
 * @brief  将传感器数据打包为 JSON 字符串
 * @param  data: 传感器数据
 * @param  buf: 输出缓冲区
 * @param  buf_size: 缓冲区大小
 * @note   格式: {"temp":25.3,"humi":68.2,"light":512}\n
 */
void SensorMgr_ToJSON(const SensorData *data, char *buf, uint16_t buf_size);

#endif /* __SENSOR_MGR_H */
