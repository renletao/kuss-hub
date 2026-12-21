/*
 * SPDX-FileCopyrightText: 2026 M5Stack Technology CO LTD
 *
 * SPDX-License-Identifier: MIT
 */
#include "user_i2c_callback.h"
#include "main.h"
#include "user_i2c.h"
#include "user_key.h"
#include "tca9535.h"
#include "user_sys.h"
#include "user_timer.h"

#include <stddef.h>

static uint32_t i2c_stop_timeout_delay = 0U;

/* 0xE0~0xEB: MCU unique device ID. */
volatile uint8_t uid_reg[USER_UID_LENGTH] = {0U};

/* 0xF0: firmware version; 0xFF: I2C slave address. */
volatile uint8_t sw_reg       = USER_I2C_SW_VERSION;
volatile uint8_t i2c_addr_reg = USER_I2C_DEFAULT_ADDR;

/* A register pointer can be selected long before the actual read. */
static uint8_t selected_reg = I2C_INVALID_DATA;

/* 0xFF cannot be a seven-port mask. Until the first readback, distinguish
 * an untouched target from an explicit all-off command received during boot. */
static volatile uint8_t power_ctrl = I2C_INVALID_DATA;
static volatile uint8_t led_ctrl   = I2C_INVALID_DATA;
static volatile uint8_t power_status;
static volatile uint8_t led_status;

static uint8_t output_readback(void)
{
    uint8_t power, leds;
    if (!tca9535_read_outputs(&power, &leds)) {
        return 0U;
    }

    /* Preserve any I2C2 write that arrived during the I2C1 transfer. */
    uint32_t primask = __get_PRIMASK();
    __disable_irq();
    power_status = power;
    led_status   = leds;
    if (power_ctrl == I2C_INVALID_DATA) {
        power_ctrl = power;
    }
    if (led_ctrl == I2C_INVALID_DATA) {
        led_ctrl = leds;
    }
    __set_PRIMASK(primask);
    return 1U;
}

/* PT context only. Never wait on I2C1 from an I2C2 interrupt. */
uint8_t i2c_output_handler(void)
{
    if (!tca9535_is_ready() && (!tca9535_init() || !output_readback())) {
        return 0U;
    }

    uint8_t power = power_ctrl;
    uint8_t leds  = led_ctrl;
    if (power == power_status && leds == led_status) {
        return 1U;
    }
    if (power != power_status && !tca9535_set_power_mask(power)) {
        return 0U;
    }
    if (leds != led_status && !tca9535_set_led_mask(leds)) {
        return 0U;
    }
    return output_readback() && power == power_status && leds == led_status;
}

static void output_prepare_read(uint8_t offset, uint8_t ctrl, uint8_t status)
{
    uint8_t tx_buf[2] = {ctrl == I2C_INVALID_DATA ? 0U : ctrl, status};
    i2c2_set_send_data(&tx_buf[offset], 2U - offset);
}

static void key_prepare_read(uint8_t reg)
{
    uint8_t tx_buf[REG_KEY_END + 1U];
    key_config_t config = user_key_get_config();

    tx_buf[REG_KEY_STATUS] = user_key_get_status();
    user_key_snapshot(&tx_buf[REG_KEY_CLICK]);
    tx_buf[REG_KEY_CLICK_EN]          = config.enable[KEY_CLICK];
    tx_buf[REG_KEY_DOUBLE_CLICK_EN]   = config.enable[KEY_DOUBLE_CLICK];
    tx_buf[REG_KEY_LONG_PRESS_EN]     = config.enable[KEY_LONG_PRESS];
    tx_buf[REG_KEY_RESERVED]          = I2C_INVALID_DATA;
    tx_buf[REG_KEY_DOUBLE_CLICK_TIME] = (uint8_t)config.double_click_ms;
    tx_buf[REG_KEY_DOUBLE_CLICK_TIME + 1U] = (uint8_t)(config.double_click_ms >> 8);
    tx_buf[REG_KEY_LONG_PRESS_TIME]       = (uint8_t)config.long_press_ms;
    tx_buf[REG_KEY_LONG_PRESS_TIME + 1U]  = (uint8_t)(config.long_press_ms >> 8);
    i2c2_set_send_data(&tx_buf[reg], (uint16_t)(REG_KEY_END - reg + 1U));
}

void Slave_Read_Start_Callback(void)
{
    if (selected_reg <= REG_KEY_END) {
        key_prepare_read(selected_reg);
    } else if (selected_reg == REG_USB_POWER_CTRL || selected_reg == REG_USB_POWER_STATUS) {
        output_prepare_read(selected_reg - REG_USB_POWER_CTRL, power_ctrl, power_status);
    } else if (selected_reg == REG_LED_CTRL || selected_reg == REG_LED_STATUS) {
        output_prepare_read(selected_reg - REG_LED_CTRL, led_ctrl, led_status);
    }
}

void Slave_Read_Byte_Callback(uint16_t offset)
{
    uint16_t reg = selected_reg + offset;
    if ((reg >= REG_KEY_CLICK) && (reg <= REG_KEY_LONG_PRESS)) {
        user_key_read_complete((key_event_t)(reg - REG_KEY_CLICK));
    }
}

/* Validate the whole write before publishing. Never apply half a time value. */
static void key_write_config(const uint8_t *rx_data, uint16_t len)
{
    uint8_t reg = rx_data[0];
    uint16_t size = len - 1U;
    key_config_t next = user_key_get_config();

    if ((reg >= REG_KEY_CLICK_EN) && (reg <= REG_KEY_LONG_PRESS_EN) &&
        (reg + size <= REG_KEY_RESERVED)) {
        for (uint16_t i = 0U; i < size; i++) {
            next.enable[reg - REG_KEY_CLICK_EN + i] = rx_data[1U + i] & KEY_MASK;
        }
    } else if (((reg == REG_KEY_DOUBLE_CLICK_TIME) && ((size == 2U) || (size == 4U))) ||
               ((reg == REG_KEY_LONG_PRESS_TIME) && (size == 2U))) {
        for (uint16_t i = 0U; i < size; i += 2U) {
            uint16_t value = (uint16_t)(rx_data[i + 1U] | (rx_data[i + 2U] << 8));
            if (reg + i == REG_KEY_DOUBLE_CLICK_TIME) {
                if ((value < 100U) || (value > 1000U)) {
                    return;
                }
                next.double_click_ms = value;
            } else {
                if ((value < 200U) || (value > 10000U)) {
                    return;
                }
                next.long_press_ms = value;
            }
        }
    } else {
        return;
    }
    user_key_set_config(&next);
}

/**
 * @brief Main Callback for I2C Transaction Completion.
 *        I2C 事务完成的主回调函数。
 *
 * Served registers:
 *   0x00~0x0B  key status, read-clear events, enables and timing
 *   0x10~0x11  USB power target and confirmed output
 *   0x20~0x21  LED target and confirmed output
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

    selected_reg = I2C_INVALID_DATA;
    /* 未命中的地址统一回 0xFF */
    i2c2_set_send_data(&invalid_data, 1U);

    if ((rx_data == NULL) || (len == 0U)) {
        return;
    }

    if (len == 1U) { /* 读请求 / Read request */
        uint8_t reg = rx_data[0];

        /* Snapshot live registers at read address match, not at pointer selection. */
        if (reg <= REG_KEY_END || reg == REG_USB_POWER_CTRL || reg == REG_USB_POWER_STATUS ||
            reg == REG_LED_CTRL || reg == REG_LED_STATUS) {
            selected_reg = reg;
        }
        /* 0xE0~0xEB: MCU unique device ID, read-only. */
        else if ((reg >= REG_UID_START) && (reg <= REG_UID_END)) {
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
        uint8_t reg = rx_data[0];

        if ((reg >= REG_KEY_CLICK_EN) && (reg <= REG_KEY_END)) {
            key_write_config(rx_data, len);
        } else if (len == 2U && reg == REG_USB_POWER_CTRL) {
            power_ctrl = rx_data[1] & TCA9535_PORT_MASK;
        } else if (len == 2U && reg == REG_LED_CTRL) {
            led_ctrl = rx_data[1] & TCA9535_PORT_MASK;
        }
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
