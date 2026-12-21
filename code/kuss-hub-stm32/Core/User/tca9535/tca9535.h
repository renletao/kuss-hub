/* SPDX-License-Identifier: MIT */
#ifndef TCA9535_H
#define TCA9535_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define TCA9535_I2C_ADDRESS (0x20U)
#define TCA9535_PORT_MASK   (0x7FU)

/* Call from main/PT only. Return 1 on success, 0 on failure.
 * First init after any MCU reset: all off. Preserve outputs during bus recovery. */
uint8_t tca9535_init(void);
uint8_t tca9535_all_off(void);
uint8_t tca9535_is_ready(void);

/* Port numbers 1..7, or masks with bit 0 = USB1 ... bit 6 = USB7.
 * Logical 1 = enabled/lit. Power and LEDs are independent. */
uint8_t tca9535_set_power(uint8_t port, uint8_t enabled);
uint8_t tca9535_set_led(uint8_t port, uint8_t on);
uint8_t tca9535_set_power_mask(uint8_t mask);
uint8_t tca9535_set_led_mask(uint8_t mask);
/* Read output latches, not measured USB voltages. */
uint8_t tca9535_read_outputs(uint8_t *power_mask, uint8_t *led_mask);

#ifdef __cplusplus
}
#endif
#endif /* TCA9535_H */
