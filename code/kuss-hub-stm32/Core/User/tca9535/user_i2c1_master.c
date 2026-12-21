/* SPDX-License-Identifier: MIT */
#include "user_i2c1_master.h"
#include "main.h"
#include "user_timer.h"
#include <stddef.h>

#define I2C1_ERRORS (I2C_SR1_AF | I2C_SR1_BERR | I2C_SR1_ARLO | I2C_SR1_OVR | I2C_SR1_TIMEOUT)

static uint8_t user_i2c1_timed_out(uint32_t start)
{
    return (user_timer_millis() - start) >= USER_I2C1_TIMEOUT_MS;
}

static uint8_t user_i2c1_wait_idle(uint32_t start)
{
    while ((I2C1->CR1 & I2C_CR1_STOP) || LL_I2C_IsActiveFlag_BUSY(I2C1)) {
        if (user_i2c1_timed_out(start)) {
            return 0U;
        }
    }
    return 1U;
}

static uint8_t user_i2c1_wait_flag(uint32_t flag, uint32_t start)
{
    for (;;) {
        uint32_t status = I2C1->SR1;
        if ((status & I2C1_ERRORS) || user_i2c1_timed_out(start)) {
            return 0U;
        }
        if (status & flag) {
            return 1U;
        }
    }
}

static uint8_t user_i2c1_start(uint8_t address_byte, uint32_t start)
{
    LL_I2C_GenerateStartCondition(I2C1);
    if (!user_i2c1_wait_flag(I2C_SR1_SB, start)) {
        return 0U;
    }
    LL_I2C_TransmitData8(I2C1, address_byte);
    return user_i2c1_wait_flag(I2C_SR1_ADDR, start);
}

static uint8_t user_i2c1_send(uint8_t address, const uint8_t *data, uint8_t length, uint32_t start)
{
    if (!user_i2c1_wait_idle(start) || !user_i2c1_start(address << 1, start)) {
        return 0U;
    }
    LL_I2C_ClearFlag_ADDR(I2C1);
    for (uint8_t i = 0U; i < length; i++) {
        LL_I2C_TransmitData8(I2C1, data[i]);
        if (!user_i2c1_wait_flag(I2C_SR1_BTF, start)) {
            return 0U;
        }
    }
    return 1U;
}

static uint8_t user_i2c1_abort(void)
{
    if (LL_I2C_IsActiveFlag_MSL(I2C1) && !(I2C1->CR1 & (I2C_CR1_STOP | I2C_CR1_START))) {
        LL_I2C_GenerateStopCondition(I2C1);
        (void)user_i2c1_wait_idle(user_timer_millis());
    }
    user_i2c1_reset();
    return 0U;
}

uint8_t user_i2c1_write(uint8_t address, const uint8_t *data, uint8_t length)
{
    uint32_t start = user_timer_millis();
    if (address > 0x7FU || data == NULL || length == 0U) {
        return 0U;
    }
    if (!user_i2c1_send(address, data, length, start)) {
        return user_i2c1_abort();
    }
    LL_I2C_GenerateStopCondition(I2C1);
    return user_i2c1_wait_idle(start) ? 1U : user_i2c1_abort();
}

uint8_t user_i2c1_read_pair(uint8_t address, uint8_t reg, uint8_t data[2])
{
    uint32_t start = user_timer_millis();
    if (address > 0x7FU || data == NULL) {
        return 0U;
    }
    if (!user_i2c1_send(address, &reg, 1U, start) || !user_i2c1_start((address << 1) | 1U, start)) {
        return user_i2c1_abort();
    }

    /* STM32F1 two-byte receive: NACK the second byte. Keep both timing
     * windows short; I2C2 and SysTick remain enabled during every wait. */
    LL_I2C_EnableBitPOS(I2C1);
    uint32_t primask = __get_PRIMASK();
    __disable_irq();
    LL_I2C_ClearFlag_ADDR(I2C1);
    LL_I2C_AcknowledgeNextData(I2C1, LL_I2C_NACK);
    __set_PRIMASK(primask);
    if (!user_i2c1_wait_flag(I2C_SR1_BTF, start)) {
        return user_i2c1_abort();
    }
    __disable_irq();
    LL_I2C_GenerateStopCondition(I2C1);
    data[0] = LL_I2C_ReceiveData8(I2C1);
    data[1] = LL_I2C_ReceiveData8(I2C1);
    __set_PRIMASK(primask);
    if (!user_i2c1_wait_idle(start)) {
        return user_i2c1_abort();
    }
    LL_I2C_DisableBitPOS(I2C1);
    LL_I2C_AcknowledgeNextData(I2C1, LL_I2C_ACK);
    return 1U;
}
