/* SPDX-License-Identifier: MIT */
#include "tca9535.h"
#include "user_i2c1_master.h"
#include <stddef.h>

#define TCA9535_OUTPUT_0 (0x02U)
#define TCA9535_OUTPUT_1 (0x03U)
#define TCA9535_CONFIG_0 (0x06U)
#define TCA9535_UNUSED   (0x80U)

static uint8_t ready;
static uint8_t startup_complete;

static uint8_t tca9535_write(uint8_t reg, uint8_t value)
{
    const uint8_t data[] = {reg, value};
    return user_i2c1_write(TCA9535_I2C_ADDRESS, data, sizeof(data));
}

/* Also usable during reset if a previous read cleared the ready flag. */
uint8_t tca9535_all_off(void)
{
    const uint8_t off[] = {TCA9535_OUTPUT_0, 0x00U, 0xFFU};
    return user_i2c1_write(TCA9535_I2C_ADDRESS, off, sizeof(off));
}

uint8_t tca9535_init(void)
{
    uint8_t config[2];
    uint8_t output[2];
    const uint8_t direction[] = {TCA9535_CONFIG_0, TCA9535_UNUSED, TCA9535_UNUSED};

    ready = 0U;
    if (!startup_complete) {
        /* U1 may still drive the previous outputs after an MCU-only reset.
         * Set P0 low and P1 high before enabling outputs on a cold start. */
        /* Confirm the latch values before enabling any previously high-Z pin. */
        if (!tca9535_all_off() ||
            !user_i2c1_read_pair(TCA9535_I2C_ADDRESS, TCA9535_OUTPUT_0, output) ||
            output[0] != 0x00U || output[1] != 0xFFU ||
            !user_i2c1_write(TCA9535_I2C_ADDRESS, direction, sizeof(direction)) ||
            !user_i2c1_read_pair(TCA9535_I2C_ADDRESS, TCA9535_CONFIG_0, config) ||
            config[0] != TCA9535_UNUSED || config[1] != TCA9535_UNUSED) {
            return 0U;
        }
        startup_complete = 1U;
        ready = 1U;
        return 1U;
    }

    /* Runtime bus recovery must not cycle ports that are already on. */
    if (!user_i2c1_read_pair(TCA9535_I2C_ADDRESS, TCA9535_CONFIG_0, config) ||
        !user_i2c1_read_pair(TCA9535_I2C_ADDRESS, TCA9535_OUTPUT_0, output)) {
        return 0U;
    }

    /* Preload newly enabled pins before switching direction. P0 drives
     * active-high SY6280 EN, P1 sinks LED current. P07/P17 stay inputs. */
    uint8_t power = output[0] & ~config[0];
    uint8_t leds = output[1] | config[1];
    if ((power != output[0] && !tca9535_write(TCA9535_OUTPUT_0, power)) ||
        (leds != output[1] && !tca9535_write(TCA9535_OUTPUT_1, leds))) {
        return 0U;
    }
    if (config[0] != TCA9535_UNUSED || config[1] != TCA9535_UNUSED) {
        if (!user_i2c1_write(TCA9535_I2C_ADDRESS, direction, sizeof(direction))) {
            return 0U;
        }
    }
    ready = 1U;
    return 1U;
}

uint8_t tca9535_is_ready(void)
{
    return ready;
}

uint8_t tca9535_read_outputs(uint8_t *power_mask, uint8_t *led_mask)
{
    uint8_t output[2];
    if (!ready || power_mask == NULL || led_mask == NULL) {
        return 0U;
    }
    if (!user_i2c1_read_pair(TCA9535_I2C_ADDRESS, TCA9535_OUTPUT_0, output)) {
        ready = 0U;
        return 0U;
    }
    *power_mask = output[0] & TCA9535_PORT_MASK;
    *led_mask = ~output[1] & TCA9535_PORT_MASK;
    return 1U;
}

uint8_t tca9535_set_power_mask(uint8_t mask)
{
    if (!ready || (mask & TCA9535_UNUSED)) {
        return 0U;
    }
    ready = tca9535_write(TCA9535_OUTPUT_0, mask);
    return ready;
}

uint8_t tca9535_set_led_mask(uint8_t mask)
{
    if (!ready || (mask & TCA9535_UNUSED)) {
        return 0U;
    }
    ready = tca9535_write(TCA9535_OUTPUT_1, (uint8_t)~mask);
    return ready;
}

static uint8_t tca9535_set_port(uint8_t reg, uint8_t port, uint8_t enabled)
{
    uint8_t power, leds;
    if (port < 1U || port > 7U || !tca9535_read_outputs(&power, &leds)) {
        return 0U;
    }
    uint8_t bit = 1U << (port - 1U);
    uint8_t mask = (reg == TCA9535_OUTPUT_0) ? power : leds;
    mask = enabled ? (mask | bit) : (mask & ~bit);
    return (reg == TCA9535_OUTPUT_0) ? tca9535_set_power_mask(mask) : tca9535_set_led_mask(mask);
}

uint8_t tca9535_set_power(uint8_t port, uint8_t enabled)
{
    return tca9535_set_port(TCA9535_OUTPUT_0, port, enabled);
}

uint8_t tca9535_set_led(uint8_t port, uint8_t on)
{
    return tca9535_set_port(TCA9535_OUTPUT_1, port, on);
}
