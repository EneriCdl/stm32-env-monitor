/**
 * @file    adc.h
 * @brief   光敏电阻 ADC 采集模块
 * @note    ADC1_CH0 → PA0
 *           12 位分辨率, 采样周期 239.5 个时钟周期
 */

#ifndef __ADC_H
#define __ADC_H

#include "stm32f1xx_hal.h"

/* ==================== 用户配置区 ==================== */
#define ADC_HANDLE             hadc1
#define ADC_LIGHT_MAX          4095    /* 12-bit ADC 最大值 */

/* ==================== API ==================== */

/**
 * @brief  获取光敏电阻 ADC 原始值
 * @return 0 ~ 4095
 */
uint16_t ADC_ReadLight(void);

/**
 * @brief  将 ADC 原始值转换为光照百分比 (0~100)
 * @param  raw: ADC 原始值
 * @return 0 ~ 100 (%)
 * @note   光敏电阻: 光照越强电阻越小 → 电压越低 → ADC 值越小
 *         所以 低 ADC = 亮, 需要取反
 */
uint8_t ADC_ToPercent(uint16_t raw);

#endif /* __ADC_H */
