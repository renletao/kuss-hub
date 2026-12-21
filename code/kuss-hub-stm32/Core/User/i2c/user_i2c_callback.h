/*
 * SPDX-FileCopyrightText: 2026 M5Stack Technology CO LTD
 *
 * SPDX-License-Identifier: MIT
 */
#ifndef __USER_I2C_CALLBACK_H__
#define __USER_I2C_CALLBACK_H__

#ifdef __cplusplus
extern "C" {
#endif

#include <stdint.h>
#include "user_i2c_reg.h"

#define I2C_STOP_TIMEOUT_MS       (50U)
#define I2C_STOP_TIMEOUT_CHECK_MS (5U)
#define USER_UID_LENGTH           (REG_UID_END - REG_UID_START + 1U)

/* 0xE0~0xEB, 0xF0 and 0xFF: UID and device information. */
extern volatile uint8_t uid_reg[USER_UID_LENGTH];
extern volatile uint8_t sw_reg;
extern volatile uint8_t iap_reset_update;
extern volatile uint8_t i2c_addr_reg;

/**
 * @brief I2C Transaction Complete Callback.
 *        I2C 事务完成回调。
 * @note  Handles both Read preparation (len=1) and Write processing (len>1).
 *        处理读准备 (len=1) 和写处理 (len>1)。
 *
 * @param rx_data Pointer to the received data buffer (first byte is reg addr).
 *                接收数据缓冲区的指针（第一个字节是寄存器地址）。
 * @param len Total length of received data.
 *            接收数据的总长度。
 */
void Slave_Complete_Callback(uint8_t *rx_data, uint16_t len);

/* Read address match, then each byte actually transferred (ACK or final NACK). */
void Slave_Read_Start_Callback(void);
void Slave_Read_Byte_Callback(uint16_t offset);

/**
 * @brief I2C Timeout Handler.
 *        I2C 超时处理程序。
 * @note  Resets the I2C peripheral if a bus lockup/timeout is detected.
 *        如果检测到总线死锁/超时，则复位 I2C 外设。
 */
void i2c_timeout_handler(void);

/* PT only: apply pending outputs and confirm them; 0 requests a delayed retry. */
uint8_t i2c_output_handler(void);

#ifdef __cplusplus
}
#endif

#endif /* __USER_I2C_CALLBACK_H__ */
