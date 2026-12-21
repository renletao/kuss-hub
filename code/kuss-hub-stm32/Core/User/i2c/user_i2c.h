/*
 * SPDX-FileCopyrightText: 2026 M5Stack Technology CO LTD
 *
 * SPDX-License-Identifier: MIT
 */
#ifndef __USER_I2C_H__
#define __USER_I2C_H__

#ifdef __cplusplus
extern "C" {
#endif

#include <stdint.h>

/* I2C receive/transmit buffer size / I2C 接收、发送缓冲区大小。 */
#define I2C_RECEIVE_BUFFER_LEN (600U)
#define I2C_INVALID_DATA       (0xFFU)

extern volatile uint32_t i2c_stop_timeout_flag;
extern volatile uint32_t i2c_last_activity_ms;
extern volatile uint32_t i2c2_recovery_pending;

/**
 * @brief Initialize the I2C2 slave transfer state.
 *        初始化 I2C2 从机收发状态。
 */
void user_i2c_init(void);

/**
 * @brief Enable I2C2 interrupts (ADDR, NACK, ERR, STOP).
 *        启用 I2C2 中断 (ADDR, NACK, ERR, STOP)。
 */
void i2c2_it_enable(void);

/**
 * @brief Disable I2C2 interrupts.
 *        禁用 I2C2 中断。
 */
void i2c2_it_disable(void);

/**
 * @brief Recover I2C2 after an incomplete transaction.
 *        未完成事务超时后恢复 I2C2。
 */
void i2c2_recover(void);

/**
 * @brief Prepare data to be sent to the Master.
 *        准备发送给主机的数据。
 * @param tx_ptr Pointer to data. / 数据指针。
 * @param len Length of data. / 数据长度。
 */
void i2c2_set_send_data(const volatile uint8_t *tx_ptr, uint16_t len);

/* STM32F103 peripheral and interrupt entry points / 外设重初始化和中断入口。 */
void i2c2_reinit(void);
void I2C2_EV_IRQHandler(void);
void I2C2_ER_IRQHandler(void);
void Slave_Reception_Callback(void);
void Slave_Ready_To_Transmit_Callback(void);
void Error_Callback(void);

#ifdef __cplusplus
}
#endif

#endif /* __USER_I2C_H__ */
