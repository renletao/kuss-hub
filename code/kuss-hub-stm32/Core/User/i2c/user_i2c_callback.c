/*
 * SPDX-FileCopyrightText: 2026 M5Stack Technology CO LTD
 *
 * SPDX-License-Identifier: MIT
 */
#include "user_i2c_callback.h"
#include "main.h"
#include "user_i2c.h"
#include "user_sys.h"
#include "user_timer.h"

#include <stddef.h>

static uint32_t i2c_stop_timeout_delay = 0U;

/* 0xE0~0xEB: MCU unique device ID. */
volatile uint8_t uid_reg[USER_UID_LENGTH] = {0U};

/* 0xF0: firmware version; 0xFF: I2C slave address. */
volatile uint8_t sw_reg       = USER_I2C_SW_VERSION;
volatile uint8_t i2c_addr_reg = USER_I2C_DEFAULT_ADDR;

/**
 * @brief Main Callback for I2C Transaction Completion.
 *        I2C 事务完成的主回调函数。
 *
 * Served registers:
 *   0xE0~0xEB  MCU unique device ID, read-only
 *   0xF0       firmware version, read-only
 *   0xFF       I2C slave address, read-only
 *
 * @param rx_data Received buffer, rx_data[0] is the register address.
 * @param len     Total received length (address + data).
 */
void Slave_Complete_Callback(uint8_t *rx_data, uint16_t len)
{
    uint8_t invalid_data = I2C_INVALID_DATA;

    /* 未命中的地址统一回 0xFF */
    i2c2_set_send_data(&invalid_data, 1U);

    if ((rx_data == NULL) || (len == 0U)) {
        return;
    }

    if (len == 1U) { /* 读请求 / Read request */
        uint8_t reg = rx_data[0];

        /* 0xE0~0xEB: MCU unique device ID, read-only. */
        if ((reg >= REG_UID_START) && (reg <= REG_UID_END)) {
            uint8_t offset = (uint8_t)(reg - REG_UID_START);

            i2c2_set_send_data(&uid_reg[offset], (uint16_t)(USER_UID_LENGTH - offset));
        }
        /* 0xF0: firmware version, read-only. */
        else if (reg == REG_SW_VER) {
            i2c2_set_send_data(&sw_reg, 1U);
        }
        /* 0xFF: I2C slave address, read-only. */
        else if (reg == REG_I2C_ADDR) {
            i2c2_set_send_data(&i2c_addr_reg, 1U);
        }
    } else { /* 写请求 / Write request */
        /* All registers are read-only. 当前寄存器均只读，忽略写入。 */
        return;
    }
}

/**
 * @brief Recover I2C2 on a bus error or an incomplete transaction.
 *        总线错误立即恢复；传输期间按最后一次活动时间检查超时。
 */
void i2c_timeout_handler(void)
{
    uint32_t now;
    uint32_t primask;

    if (i2c2_recovery_pending == 0U) {
        if (i2c_stop_timeout_flag == 0U) {
            return;
        }
        now = user_timer_millis();
        if ((uint32_t)(now - i2c_stop_timeout_delay) < I2C_STOP_TIMEOUT_CHECK_MS) {
            return;
        }
        i2c_stop_timeout_delay = now;
        if ((uint32_t)(now - i2c_last_activity_ms) < I2C_STOP_TIMEOUT_MS) {
            return;
        }
    }

    /* Recheck after masking IRQs / 防止把刚开始的新事务当成超时事务。 */
    primask = __get_PRIMASK();
    __disable_irq();
    if ((i2c2_recovery_pending != 0U) ||
        ((i2c_stop_timeout_flag != 0U) && ((uint32_t)(user_timer_millis() - i2c_last_activity_ms) >= I2C_STOP_TIMEOUT_MS))) {
        i2c2_recover();
        i2c_stop_timeout_delay = 0U;
    }
    __set_PRIMASK(primask);
}
