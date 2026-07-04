/**
 * @file    sensor_mgr.c
 * @brief   传感器数据管理器 — 采集所有传感器并打包 JSON
 */

#include "sensor_mgr.h"
#include "dht22.h"
#include "adc.h"
#include <stdio.h>

/* ==================== 公开 API ==================== */

void SensorMgr_Collect(SensorData *data) {
    if (data == NULL) return;

    /* --- 1. 读取 DHT22 --- */
    DHT22_Data dht;
    if (DHT22_Read(&dht) == HAL_OK) {
        data->temperature = dht.temperature;
        data->humidity    = dht.humidity;
        data->dht22_valid = 1;
    } else {
        /* 读取失败时保持上一次的值 */
        data->dht22_valid = 0;
    }
    /* 延迟一小段时间让传感器恢复 (DHT22 读取间隔建议 > 2s, 但这里只等 100ms) */
    HAL_Delay(100);

    /* --- 2. 读取光敏电阻 --- */
    uint16_t raw = ADC_ReadLight();
    data->light = raw;
    data->light_percent = ADC_ToPercent(raw);
}

void SensorMgr_ToJSON(const SensorData *data, char *buf, uint16_t buf_size) {
    if (data == NULL || buf == NULL) return;

    snprintf(buf, buf_size,
        "{\"temp\":%.1f,\"humi\":%.1f,\"light\":%d}\r\n",
        data->temperature,
        data->humidity,
        data->light
    );
}
