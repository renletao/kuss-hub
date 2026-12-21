/*
 * SPDX-FileCopyrightText: 2026 M5Stack Technology CO LTD
 *
 * SPDX-License-Identifier: MIT
 */
/* Includes ------------------------------------------------------------------*/
#include "user_i2c.h"
#include "main.h"
#include "user_i2c_callback.h"
#include "user_timer.h"
#include <stddef.h>

#define I2C_BUS_ERRORS (I2C_SR1_BERR | I2C_SR1_ARLO | I2C_SR1_OVR | I2C_SR1_TIMEOUT)

typedef enum { IDLE, RX_DATA, TX_DATA } i2c_state_t;

/* Rx/Tx buffers / 从机收发缓冲区。 */
static uint8_t aReceiveBuffer[I2C_RECEIVE_BUFFER_LEN];
static uint8_t tx_buffer[I2C_RECEIVE_BUFFER_LEN];
static uint16_t ubReceiveIndex  = 0U;
static uint16_t tx_buffer_index = 0U;
static uint16_t tx_len          = 0U;
static uint16_t tx_completed    = 0U;
static uint8_t rx_overflow      = 0U;
static i2c_state_t state        = IDLE;

/* IRQ updates these fields; the PT task checks them before recovery. */
volatile uint32_t i2c_stop_timeout_flag = 0U;
volatile uint32_t i2c_last_activity_ms  = 0U;
volatile uint32_t i2c2_recovery_pending = 0U;

/**
 * @brief Weak implementation of the callback. Should be defined in user code.
 *        回调的弱实现。应在用户代码中定义。
 */
__WEAK void Slave_Complete_Callback(uint8_t *rx_data, uint16_t len)
{
    /* Prevent unused argument(s) compilation warning */
    (void)rx_data;
    (void)len;
}

__WEAK void Slave_Read_Start_Callback(void)
{
}

__WEAK void Slave_Read_Byte_Callback(uint16_t offset)
{
    (void)offset;
}

void user_i2c_init(void)
{
    state                 = IDLE;
    ubReceiveIndex        = 0U;
    rx_overflow           = 0U;
    tx_buffer_index       = 0U;
    tx_len                = 0U;
    i2c_stop_timeout_flag = 0U;
    i2c2_recovery_pending = 0U;
    NVIC_ClearPendingIRQ(I2C2_EV_IRQn);
    NVIC_ClearPendingIRQ(I2C2_ER_IRQn);
}

void i2c2_it_enable(void)
{
    LL_I2C_EnableIT_ERR(I2C2);
    LL_I2C_EnableIT_EVT(I2C2);
}

void i2c2_it_disable(void)
{
    LL_I2C_DisableIT_BUF(I2C2);
    LL_I2C_DisableIT_EVT(I2C2);
    LL_I2C_DisableIT_ERR(I2C2);
}

void Error_Callback(void)
{
    /* Defer peripheral reset to PT / 中断内停止应答，由 PT 任务恢复。 */
    i2c2_it_disable();
    LL_I2C_Disable(I2C2);
    i2c2_recovery_pending = 1U;
}

void i2c2_recover(void)
{
    i2c2_it_disable();
    i2c2_reinit();
    user_i2c_init();
    i2c2_it_enable();
}

void i2c2_set_send_data(const volatile uint8_t *tx_ptr, uint16_t len)
{
    uint16_t index;

    if (len > I2C_RECEIVE_BUFFER_LEN) {
        len = I2C_RECEIVE_BUFFER_LEN;
    }

    if (len == 0U || tx_ptr == NULL) {
        tx_buffer_index = 0U;
        tx_len          = 0U;
        return;
    }
    for (index = 0U; index < len; index++) {
        tx_buffer[index] = tx_ptr[index];
    }
    tx_buffer_index = 0;
    tx_len          = len;
}

void Slave_Reception_Callback(void)
{
    uint8_t data = LL_I2C_ReceiveData8(I2C2);

    if (ubReceiveIndex < I2C_RECEIVE_BUFFER_LEN) {
        aReceiveBuffer[ubReceiveIndex++] = data;
    } else {
        rx_overflow = 1U;
    }
}

void Slave_Ready_To_Transmit_Callback(void)
{
    uint8_t data = I2C_INVALID_DATA;

    if (tx_buffer_index < tx_len) {
        data = tx_buffer[tx_buffer_index++];
    }

    LL_I2C_TransmitData8(I2C2, data);
}

/* Only BTF (ACK) or AF (final NACK) confirms the byte, never TXE. */
static void i2c2_byte_complete(void)
{
    if (tx_completed < tx_len) {
        Slave_Read_Byte_Callback(tx_completed++);
    }
}

/* STOP and repeated START share the same transaction boundary. */
static void i2c2_complete_receive(void)
{
    if (state != RX_DATA) {
        return;
    }
    if (rx_overflow != 0U) {
        i2c2_set_send_data(NULL, 0U);
    } else if (ubReceiveIndex != 0U) {
        Slave_Complete_Callback(aReceiveBuffer, ubReceiveIndex);
    }
    ubReceiveIndex = 0U;
    rx_overflow    = 0U;
}

/* EV 和 ER 同优先级，先处理主机结束读取的 NACK，再检查 TXE。 */
static void i2c2_irq_handler(void)
{
    uint32_t sr1 = I2C2->SR1;

    if (i2c2_recovery_pending != 0U) {
        return;
    }
    i2c_last_activity_ms = user_timer_millis();
    if ((sr1 & I2C_BUS_ERRORS) != 0U) {
        Error_Callback();
        return;
    }
    if ((sr1 & I2C_SR1_AF) != 0U) {
        LL_I2C_ClearFlag_AF(I2C2);
        if (state == TX_DATA) {
            i2c2_byte_complete();
        }
        LL_I2C_DisableIT_BUF(I2C2);
        state = IDLE;
    }

    /* Drain RX before ending a write / 末字节可能与 STOP 或 ADDR 同时到达。 */
    if ((sr1 & I2C_SR1_RXNE) != 0U) {
        Slave_Reception_Callback();
        if ((sr1 & I2C_SR1_BTF) != 0U) {
            Slave_Reception_Callback();
        }
    }
    if ((sr1 & (I2C_SR1_STOPF | I2C_SR1_ADDR)) != 0U) {
        i2c2_complete_receive();
    }
    if ((sr1 & I2C_SR1_STOPF) != 0U) {
        LL_I2C_ClearFlag_STOP(I2C2);
        LL_I2C_DisableIT_BUF(I2C2);
        state = IDLE;
    }
    if ((sr1 & I2C_SR1_ADDR) != 0U) {
        uint32_t sr2 = I2C2->SR2; /* Clear ADDR / 读取传输方向。 */
        if ((sr2 & I2C_SR2_TRA) != 0U) {
            /* No TXE prefetch: stretch SCL at BTF so a partial read cannot
             * consume the next register. RXNE still needs buffer interrupts. */
            LL_I2C_DisableIT_BUF(I2C2);
            state           = TX_DATA;
            tx_buffer_index = 0U;
            tx_completed    = 0U;
            if (tx_len != 0U) {
                Slave_Read_Start_Callback();
            }
            Slave_Ready_To_Transmit_Callback();
        } else {
            state = RX_DATA;
            LL_I2C_EnableIT_BUF(I2C2);
        }
    } else if ((state == TX_DATA) && ((sr1 & I2C_SR1_BTF) != 0U)) {
        i2c2_byte_complete();
        Slave_Ready_To_Transmit_Callback();
    }
    i2c_stop_timeout_flag = (state != IDLE) ? 1U : 0U;
}

void I2C2_EV_IRQHandler(void)
{
    i2c2_irq_handler();
}

void I2C2_ER_IRQHandler(void)
{
    i2c2_irq_handler();
}
