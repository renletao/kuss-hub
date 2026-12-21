/* SPDX-License-Identifier: MIT */
#ifndef USER_I2C1_MASTER_H
#define USER_I2C1_MASTER_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define USER_I2C1_TIMEOUT_MS (5U)

/* 7-bit address. Blocking transfers, main/PT context only (SysTick required). */
uint8_t user_i2c1_write(uint8_t address, const uint8_t *data, uint8_t length);
uint8_t user_i2c1_read_pair(uint8_t address, uint8_t reg, uint8_t data[2]);
void user_i2c1_reset(void);

#ifdef __cplusplus
}
#endif
#endif /* USER_I2C1_MASTER_H */
