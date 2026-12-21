/* SPDX-License-Identifier: MIT */
#include "user_adc.h"
#include "main.h"
#include "user_timer.h"

#define ADC_BLOCK_SAMPLES (16U)
#define ADC_SCAN_WORDS    (ADC_USB_PORTS + 1U)
#define ADC_HALF_WORDS    (ADC_BLOCK_SAMPLES * ADC_SCAN_WORDS)
#define ADC_VOLTAGE_TAPS  (8U)
#define MUX_PINS          (MUX_S0_Pin | MUX_S1_Pin | MUX_S2_Pin)
#define ADC_VDDA_MV       (3300U)
#define ADC_FULL_SCALE    (4095U)

/* TIM3 update: 72 MHz / 1800 = 40 kHz. One trigger converts IN0..IN7. */
static volatile uint16_t samples[2][ADC_BLOCK_SAMPLES][ADC_SCAN_WORDS];
static adc_current_t result[2];
static volatile uint8_t published;

/* PB2:PB0 selects Y0..Y6 (USB1..USB7). GPIO init starts at Y0. */
static uint8_t mux_port;
static uint8_t mux_settling = 1U;
static uint16_t voltage_mv[2][ADC_USB_PORTS];
static volatile uint8_t voltage_published;
static volatile uint8_t voltage_ready;

uint8_t user_adc_report_snapshot(adc_report_t *report)
{
    if (!voltage_ready) {
        return 0U;
    }
    /* Only protect the 28-byte copy; encode and transmit with IRQs enabled. */
    uint32_t primask = __get_PRIMASK();
    __disable_irq();
    uint8_t voltage = voltage_published;
    uint8_t current = published;
    for (uint8_t i = 0U; i < ADC_USB_PORTS; ++i) {
        report->voltage_mv[i] = voltage_mv[voltage][i];
        report->current_ma[i] = result[current].average_ma[i];
    }
    __set_PRIMASK(primask);
    return 1U;
}

void user_adc_voltage_snapshot(uint16_t mv[ADC_USB_PORTS])
{
    uint8_t index = voltage_published;
    __DMB();
    for (uint8_t i = 0U; i < ADC_USB_PORTS; ++i) {
        mv[i] = voltage_mv[index][i];
    }
}

static void adc_update_voltage(uint32_t sum)
{
    /* Ignore the first DMA block after switching. Use only the last eight
     * PA7 samples in the next block, after the divider and buffer settle. */
    if (mux_settling) {
        mux_settling = 0U;
        return;
    }
    const uint32_t divisor = ADC_FULL_SCALE * ADC_VOLTAGE_TAPS;
    uint8_t next = voltage_published ^ 1U;
    voltage_mv[next][mux_port] = (sum * (2U * ADC_VDDA_MV) + divisor / 2U) / divisor;
    if (++mux_port == ADC_USB_PORTS) {
        __DMB();
        voltage_published = next;
        voltage_ready = 1U;
        mux_port = 0U;
    }
    /* One BSRR write changes all three selection bits without touching I2C. */
    GPIOB->BSRR = ((MUX_PINS & ~((uint32_t)mux_port)) << 16U) | mux_port;
    mux_settling = 1U;
}

void user_adc_snapshot(adc_current_t *current)
{
    /* I2C2 has higher priority than DMA1. A read sees one complete block. */
    uint8_t index = published;
    __DMB();
    *current = result[index];
}

static void adc_process_block(uint8_t half)
{
    uint8_t next = published ^ 1U;
    for (uint8_t channel = 0U; channel < ADC_USB_PORTS; ++channel) {
        uint32_t sum = 0U;
        uint32_t peak = 0U;
        for (uint8_t i = 0U; i < ADC_BLOCK_SAMPLES; ++i) {
            uint16_t sample = samples[half][i][channel];
            sum += sample;
            if (sample > peak) {
                peak = sample;
            }
        }
        /* PA0 = USB7, PA6 = USB1. 10 mOhm x 100 V/V gives 1 mV/mA. */
        uint8_t port = ADC_USB_PORTS - 1U - channel;
        const uint32_t divisor = ADC_FULL_SCALE * ADC_BLOCK_SAMPLES;
        result[next].average_ma[port] = (sum * ADC_VDDA_MV + divisor / 2U) / divisor;
        result[next].peak_ma[port] = (peak * ADC_VDDA_MV + ADC_FULL_SCALE / 2U) / ADC_FULL_SCALE;
    }
    uint32_t voltage_sum = 0U;
    if (!mux_settling) {
        for (uint8_t i = ADC_BLOCK_SAMPLES - ADC_VOLTAGE_TAPS; i < ADC_BLOCK_SAMPLES; ++i) {
            voltage_sum += samples[half][i][ADC_USB_PORTS];
        }
    }
    /* Discard the block if DMA caught up while a higher-priority IRQ ran. */
    if (!(DMA1->ISR & (DMA_ISR_HTIF1 | DMA_ISR_TCIF1 | DMA_ISR_TEIF1))) {
        __DMB();
        published = next;
        adc_update_voltage(voltage_sum);
    }
}

void DMA1_Channel1_IRQHandler(void)
{
    uint32_t flags = DMA1->ISR;
    if (flags & DMA_ISR_TEIF1) {
        LL_TIM_DisableCounter(TIM3);
        LL_DMA_DisableChannel(DMA1, LL_DMA_CHANNEL_1);
        LL_DMA_ClearFlag_GI1(DMA1);
        return;
    }
    if (flags & DMA_ISR_HTIF1) {
        LL_DMA_ClearFlag_HT1(DMA1);
    }
    if (flags & DMA_ISR_TCIF1) {
        LL_DMA_ClearFlag_TC1(DMA1);
    }
    if (flags & (DMA_ISR_HTIF1 | DMA_ISR_TCIF1)) {
        uint32_t remaining = LL_DMA_GetDataLength(DMA1, LL_DMA_CHANNEL_1);
        adc_process_block((remaining == 0U || remaining > ADC_HALF_WORDS) ? 1U : 0U);
    }
}

void user_adc_init(void)
{
    LL_ADC_Enable(ADC1);
    uint32_t start = user_timer_micros();
    while ((uint32_t)(user_timer_micros() - start) < 2U) {
    }
    SET_BIT(ADC1->CR2, ADC_CR2_RSTCAL);
    while (READ_BIT(ADC1->CR2, ADC_CR2_RSTCAL)) {
        if ((uint32_t)(user_timer_micros() - start) >= 1000U) {
            return;
        }
    }
    LL_ADC_StartCalibration(ADC1);
    while (LL_ADC_IsCalibrationOnGoing(ADC1)) {
        if ((uint32_t)(user_timer_micros() - start) >= 2000U) {
            return;
        }
    }

    LL_DMA_ConfigAddresses(DMA1, LL_DMA_CHANNEL_1, (uint32_t)&ADC1->DR,
                           (uint32_t)samples, LL_DMA_DIRECTION_PERIPH_TO_MEMORY);
    LL_DMA_SetDataLength(DMA1, LL_DMA_CHANNEL_1, 2U * ADC_HALF_WORDS);
    LL_DMA_ClearFlag_GI1(DMA1);
    LL_DMA_EnableIT_HT(DMA1, LL_DMA_CHANNEL_1);
    LL_DMA_EnableIT_TC(DMA1, LL_DMA_CHANNEL_1);
    LL_DMA_EnableIT_TE(DMA1, LL_DMA_CHANNEL_1);
    LL_DMA_EnableChannel(DMA1, LL_DMA_CHANNEL_1);
    LL_ADC_REG_StartConversionExtTrig(ADC1, LL_ADC_REG_TRIG_EXT_RISING);
    LL_TIM_EnableCounter(TIM3);
}
