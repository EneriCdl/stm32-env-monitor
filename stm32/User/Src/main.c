/**
 * @file    main.c
 * @brief   环境监测仪 v2.0 — OLED显示 + 蜂鸣器 + 上位机
 *
 * @note    OLED: I2C1 (PB6-SCL, PB7-SDA) 蜂鸣器: PA2
 *          按键短按 → 循环OLED显示模式 (实时/极值/系统)
 *          PC上位机不受影响, JSON数据照常发送
 */
Build started: Project: env_monitor
*** Using Compiler 'V5.06 update 7 (build 960)', folder: 'D:\keil5\core\ARM\ARMCC\Bin'
Build target 'default'
compiling main.c...
main.c(173): warning:  #188-D: enumerated type mixed with another type
              disp_mode = (disp_mode + 1) % DISP_MAX;
main.c: 1 warning, 0 errors
linking...
Program Size: Code=13364 RO-data=6212 RW-data=76 ZI-data=8268  
FromELF: creating hex file...
".\Objects\template.axf" - 0 Error(s), 1 Warning(s).
#include "stm32f10x.h"
#include "dht22.h"
#include "adc.h"
#include "uart_comm.h"
#include "sensor_mgr.h"
#include "buzzer.h"
#include "delay.h"
#include "i2c.h"
#include "oled.h"
#include <stdio.h>
#include <string.h>

/* ── 引脚 ── */
#define LED_PIN     GPIO_Pin_13
#define LED_PORT    GPIOC
#define BTN_PIN     GPIO_Pin_4
#define BTN_PORT    GPIOA

/* ── OLED显示模式 ── */
typedef enum { DISP_REALTIME = 0, DISP_STATS, DISP_SYSTEM, DISP_MAX } DispMode;
static DispMode disp_mode = DISP_REALTIME;
static OLED_TypeDef oled;
static uint8_t last_alert_state = 0;

/* ── 函数声明 ── */
static void I2C1_Init(void);
static void OLED_Display_Init(void);
static void GPIO_All_Init(void);
static void USART1_Init(void);
static void CheckButton(void);
static void LED_Flash(uint8_t times, uint32_t ms);
static void UpdateDisplay(const SensorData *data, const SysStats *st);
static void CheckAlerts(const SensorData *data);

/* ── I2C写回调 ── */
static int i2c_write_cb(uint8_t addr, const uint8_t *pdata, uint16_t size) {
    return My_I2C_SendBytes(I2C1, addr, (uint8_t *)pdata, size);
}

/* ==================== 主函数 ==================== */
int main(void) {
    Delay_Init();
    GPIO_All_Init();
    USART1_Init();
    I2C1_Init();
    ADC_Init_Light();
    Buzzer_Init();
    OLED_Display_Init();
    DHT22_Init();

    LED_Flash(3, 100);
    Buzzer_Beep(BUZZ_OK);
    UART_SendString("{\"status\":\"ready\"}\r\n");

    SensorData sdata;
    SysStats   stats;
    uint32_t   last_tick = 0, last_btn = 0;

    while (1) {
        uint32_t now = GetTick();
        if (now - last_btn >= 50) { last_btn = now; CheckButton(); }
        if (now - last_tick >= 2000) {
            last_tick = now;
            SensorMgr_Collect(&sdata);
            SensorMgr_GetStats(&stats);
            UpdateDisplay(&sdata, &stats);
            CheckAlerts(&sdata);
            char json[128];
            SensorMgr_ToJSON(&sdata, json, sizeof(json));
            UART_SendString(json);
            GPIO_ResetBits(LED_PORT, LED_PIN);
            Delay(50);
            GPIO_SetBits(LED_PORT, LED_PIN);
        }
    }
}

/* ==================== 告警 ==================== */
static void CheckAlerts(const SensorData *data) {
    uint8_t alert = 0;
    if (data->dht22_valid) {
        if (data->temperature > 35.0f || data->humidity > 90.0f) alert = 1;
    }
    if (alert && !last_alert_state) {
        Buzzer_Beep(BUZZ_ALERT);
        last_alert_state = 1;
    } else if (!alert) {
        last_alert_state = 0;
    }

    static uint8_t err_beeped = 0;
    if (!data->dht22_valid && !err_beeped) {
        Buzzer_Beep(BUZZ_ERROR);
        err_beeped = 1;
    }
    if (data->dht22_valid) err_beeped = 0;
}

/* ==================== OLED 更新 ==================== */
static void UpdateDisplay(const SensorData *data, const SysStats *st) {
    OLED_Clear(&oled);
    switch (disp_mode) {
    case DISP_REALTIME:
        OLED_SetFont(&oled, &default_font);
        OLED_SetCursor(&oled, 0, 8);
        OLED_Printf(&oled, "T: %.1f C", data->temperature);
        OLED_SetCursor(&oled, 0, 20);
        OLED_Printf(&oled, "H: %.1f %%", data->humidity);
        OLED_SetCursor(&oled, 0, 32);
        OLED_Printf(&oled, "Light: %d%%", data->light_percent);
        OLED_SetPen(&oled, PEN_COLOR_WHITE, 1);
        OLED_SetCursor(&oled, 0, 48);
        OLED_DrawRect(&oled, 120, 8);
        {
            uint16_t bw = (uint16_t)(data->light_percent * 118 / 100);
            if (bw > 0) {
                OLED_SetBrush(&oled, BRUSH_WHITE);
                OLED_SetCursor(&oled, 1, 49);
                OLED_DrawRect(&oled, bw, 6);
                OLED_SetBrush(&oled, BRUSH_TRANSPARENT);
            }
        }
        break;

    case DISP_STATS:
        OLED_SetFont(&oled, &default_font);
        OLED_SetCursor(&oled, 0, 8);
        OLED_Printf(&oled, "--- Stats ---");
        OLED_SetCursor(&oled, 0, 20);
        OLED_Printf(&oled, "T: %.1f~%.1fC", st->temp_min, st->temp_max);
        OLED_SetCursor(&oled, 0, 32);
        OLED_Printf(&oled, "H: %.1f~%.1f%%", st->humi_min, st->humi_max);
        OLED_SetCursor(&oled, 0, 44);
        OLED_Printf(&oled, "L: %d~%d", st->light_min, st->light_max);
        break;

    case DISP_SYSTEM:
        OLED_SetFont(&oled, &default_font);
        OLED_SetCursor(&oled, 0, 8);
        OLED_Printf(&oled, "--- System ---");
        OLED_SetCursor(&oled, 0, 20);
        OLED_Printf(&oled, "Up: %lum%lus", st->uptime / 60, st->uptime % 60);
        OLED_SetCursor(&oled, 0, 32);
        OLED_Printf(&oled, "Pkts: %lu", st->packet_count);
        OLED_SetCursor(&oled, 0, 44);
        OLED_Printf(&oled, "DHT22: %s", data->dht22_valid ? "OK" : "ERR");
        OLED_SetCursor(&oled, 0, 56);
        OLED_Printf(&oled, "Btn: mode");
        break;

    default: break;
    }
    OLED_SendBuffer(&oled);
}

/* ==================== 按键 ==================== */
static void CheckButton(void) {
    static uint8_t  prev = 1;
    static uint32_t press_tm = 0;
    uint8_t now = GPIO_ReadInputDataBit(BTN_PORT, BTN_PIN);
    if (prev == 1 && now == 0) press_tm = GetTick();
    if (prev == 0 && now == 1) {
        if (GetTick() - press_tm > 30 && GetTick() - press_tm < 1000) {
            disp_mode = (disp_mode + 1) % DISP_MAX;
            Buzzer_Beep(BUZZ_OK);
        }
    }
    prev = now;
}

/* ==================== OLED 初始化 ==================== */
static void OLED_Display_Init(void) {
    OLED_InitTypeDef init;
    init.i2c_write_cb = i2c_write_cb;
    OLED_Init(&oled, &init);
    OLED_SetFont(&oled, &default_font);
    OLED_Clear(&oled);
    OLED_SetCursor(&oled, 10, 20);
    OLED_DrawString(&oled, "Env Monitor v2.0");
    OLED_SendBuffer(&oled);
    Delay(800);
}

/* ==================== I2C1 ==================== */
static void I2C1_Init(void) {
    RCC_APB1PeriphClockCmd(RCC_APB1Periph_I2C1, ENABLE);
    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOB, ENABLE);
    GPIO_InitTypeDef g;
    g.GPIO_Pin = GPIO_Pin_6 | GPIO_Pin_7;
    g.GPIO_Mode = GPIO_Mode_AF_OD;
    g.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(GPIOB, &g);
    I2C_InitTypeDef i2c;
    i2c.I2C_Mode = I2C_Mode_I2C;
    i2c.I2C_DutyCycle = I2C_DutyCycle_2;
    i2c.I2C_OwnAddress1 = 0x00;
    i2c.I2C_Ack = I2C_Ack_Enable;
    i2c.I2C_AcknowledgedAddress = I2C_AcknowledgedAddress_7bit;
    i2c.I2C_ClockSpeed = 400000;
    I2C_Init(I2C1, &i2c);
    I2C_Cmd(I2C1, ENABLE);
}

/* ==================== GPIO ==================== */
static void GPIO_All_Init(void) {
    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOA | RCC_APB2Periph_GPIOC, ENABLE);
    GPIO_InitTypeDef g;

    g.GPIO_Pin = LED_PIN;
    g.GPIO_Mode = GPIO_Mode_Out_PP;
    g.GPIO_Speed = GPIO_Speed_2MHz;
    GPIO_Init(LED_PORT, &g);
    GPIO_SetBits(LED_PORT, LED_PIN);

    g.GPIO_Pin = BTN_PIN;
    g.GPIO_Mode = GPIO_Mode_IPU;
    GPIO_Init(BTN_PORT, &g);

    g.GPIO_Pin = GPIO_Pin_1;
    g.GPIO_Mode = GPIO_Mode_Out_OD;
    g.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(GPIOA, &g);
    GPIO_SetBits(GPIOA, GPIO_Pin_1);
}

/* ==================== USART1 ==================== */
static void USART1_Init(void) {
    RCC_APB2PeriphClockCmd(RCC_APB2Periph_USART1 | RCC_APB2Periph_GPIOA, ENABLE);
    GPIO_InitTypeDef g;
    g.GPIO_Pin = GPIO_Pin_9;
    g.GPIO_Mode = GPIO_Mode_AF_PP;
    g.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(GPIOA, &g);
    g.GPIO_Pin = GPIO_Pin_10;
    g.GPIO_Mode = GPIO_Mode_IN_FLOATING;
    GPIO_Init(GPIOA, &g);
    USART_InitTypeDef u;
    u.USART_BaudRate = 115200;
    u.USART_WordLength = USART_WordLength_8b;
    u.USART_StopBits = USART_StopBits_1;
    u.USART_Parity = USART_Parity_No;
    u.USART_HardwareFlowControl = USART_HardwareFlowControl_None;
    u.USART_Mode = USART_Mode_Rx | USART_Mode_Tx;
    USART_Init(USART1, &u);
    USART_Cmd(USART1, ENABLE);
}

/* ==================== LED ==================== */
static void LED_Flash(uint8_t times, uint32_t ms) {
    for (uint8_t i = 0; i < times; i++) {
        GPIO_ResetBits(LED_PORT, LED_PIN);
        Delay(ms);
        GPIO_SetBits(LED_PORT, LED_PIN);
        Delay(ms);
    }
}

void HardFault_Handler(void) { while (1); }
