/**
 * @file    uart_comm.c
 * @brief   UART 通信模块 — DMA 发送 JSON 数据包
 */

#include "uart_comm.h"
#include <string.h>

/* UART 句柄引用 */
extern UART_HandleTypeDef UART_HANDLE;

/* DMA 发送完成标志 (在 DMA 传输完成回调中置位) */
static volatile uint8_t tx_complete = 1;

void UART_Send(const uint8_t *data, uint16_t len) {
    tx_complete = 0;
    HAL_UART_Transmit_DMA(&UART_HANDLE, (uint8_t *)data, len);
}

void UART_SendString(const char *str) {
    UART_Send((const uint8_t *)str, strlen(str));
}

uint8_t UART_TxDone(void) {
    return tx_complete;
}

/* ==================== HAL 回调 ==================== */

/**
 * @brief  DMA 发送完成回调 (由 HAL 库中断调用)
 * @note   此函数需要在 stm32f1xx_it.c 中被 HAL_UART_TxCpltCallback 调用
 *         或者用户需要在 main.c 中实现 HAL_UART_TxCpltCallback 并调用此函数
 */
void UART_TxCompleteCallback(void) {
    tx_complete = 1;
}

/* 如果用户不想在 main.c 中写回调, 可以直接在这里覆盖弱定义 */
void HAL_UART_TxCpltCallback(UART_HandleTypeDef *huart) {
    if (huart->Instance == USART1) {
        tx_complete = 1;
    }
}
