/* SPDX-License-Identifier: MIT */
#include "user_uart.h"
#include "user_adc.h"
#include "main.h"
#include <string.h>

#define VOLTAGE_PREFIX "{\"voltage_mV\":["
#define CURRENT_PREFIX "],\"current_mA\":["
#define FRAME_END      "]}\r\n"

/* One optional resync LF plus five digits and a separator per uint16_t. */
static uint8_t tx_frame[sizeof(VOLTAGE_PREFIX CURRENT_PREFIX FRAME_END) + 2U * ADC_USB_PORTS * 6U];
static uint8_t transmitting;

static uint8_t *append_values(uint8_t *out, const uint16_t *values)
{
    for (uint8_t port = 0U; port < ADC_USB_PORTS; ++port) {
        if (port != 0U) {
            *out++ = ',';
        }
        uint16_t value = values[port];
        uint8_t digits[5];
        uint8_t count = 0U;
        do {
            digits[count++] = '0' + value % 10U;
            value /= 10U;
        } while (value != 0U);
        while (count != 0U) {
            *out++ = digits[--count];
        }
    }
    return out;
}

void user_uart_report(void)
{
    uint8_t *out = tx_frame;
    if (transmitting) {
        uint32_t error = LL_DMA_IsActiveFlag_TE4(DMA1);
        if (!error && !LL_DMA_IsActiveFlag_TC4(DMA1)) {
            return; /* Never overwrite the frame while DMA is reading it. */
        }
        LL_USART_DisableDMAReq_TX(USART1);
        LL_DMA_DisableChannel(DMA1, LL_DMA_CHANNEL_4);
        transmitting = 0U;
        if (error) {
            *out++ = '\n'; /* Terminate a truncated line before the next frame. */
        }
    }

    adc_report_t report;
    if (!user_adc_report_snapshot(&report)) {
        return;
    }
    memcpy(out, VOLTAGE_PREFIX, sizeof(VOLTAGE_PREFIX) - 1U);
    out = append_values(out + sizeof(VOLTAGE_PREFIX) - 1U, report.voltage_mv);
    memcpy(out, CURRENT_PREFIX, sizeof(CURRENT_PREFIX) - 1U);
    out = append_values(out + sizeof(CURRENT_PREFIX) - 1U, report.current_ma);
    memcpy(out, FRAME_END, sizeof(FRAME_END) - 1U);
    out += sizeof(FRAME_END) - 1U;

    LL_DMA_ClearFlag_GI4(DMA1);
    LL_DMA_ConfigAddresses(DMA1, LL_DMA_CHANNEL_4, (uint32_t)tx_frame, (uint32_t)&USART1->DR,
                           LL_DMA_DIRECTION_MEMORY_TO_PERIPH);
    LL_DMA_SetDataLength(DMA1, LL_DMA_CHANNEL_4, (uint32_t)(out - tx_frame));
    __DMB();
    LL_DMA_EnableChannel(DMA1, LL_DMA_CHANNEL_4);
    LL_USART_EnableDMAReq_TX(USART1);
    transmitting = 1U;
}
