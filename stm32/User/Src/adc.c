/**
 * @file    adc.c
 * @brief   光敏电阻 ADC 采集实现
 */

#include "adc.h"

/* ADC 句柄引用 (main.c 中定义) */
extern ADC_HandleTypeDef ADC_HANDLE;

uint16_t ADC_ReadLight(void) {
    HAL_ADC_Start(&ADC_HANDLE);
    if (HAL_ADC_PollForConversion(&ADC_HANDLE, 10) == HAL_OK) {
        return HAL_ADC_GetValue(&ADC_HANDLE);
    }
    return 0;
}

uint8_t ADC_ToPercent(uint16_t raw) {
    if (raw >= ADC_LIGHT_MAX) return 0;
    /* 反转: ADC_max - raw → 亮=高百分比 */
    uint32_t inv = ADC_LIGHT_MAX - raw;
    return (uint8_t)((inv * 100) / ADC_LIGHT_MAX);
}
