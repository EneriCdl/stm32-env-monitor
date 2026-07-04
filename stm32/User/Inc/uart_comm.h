/**
 * @file    uart_comm.h
 * @brief   UART 通信模块 — DMA 发送 JSON 数据包到 PC 上位机
 * @note    使用 USART1: PA9-TX, PA10-RX
 *           波特率: 115200, 8N1
 */

#ifndef __UART_COMM_H
#define __UART_COMM_H

#include "stm32f1xx_hal.h"

/* ==================== 用户配置区 ==================== */
#define UART_HANDLE            huart1
#define UART_TX_BUF_SIZE       128    /* JSON 数据包最大长度 */

/* ==================== API ==================== */

/**
 * @brief  通过 UART DMA 发送数据
 * @param  data: 数据指针
 * @param  len: 数据长度 (字节)
 * @note   非阻塞，使用 DMA 发送
 */
void UART_Send(const uint8_t *data, uint16_t len);

/**
 * @brief  发送字符串
 * @param  str: 以 '\0' 结尾的字符串
 */
void UART_SendString(const char *str);

/**
 * @brief  检查上一次 DMA 发送是否完成
 * @return 1=完成, 0=忙
 */
uint8_t UART_TxDone(void);

#endif /* __UART_COMM_H */
