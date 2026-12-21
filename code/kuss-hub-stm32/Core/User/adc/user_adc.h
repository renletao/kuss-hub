/* SPDX-License-Identifier: MIT */
#ifndef USER_ADC_H
#define USER_ADC_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define ADC_USB_PORTS (7U)

typedef struct {
    uint16_t average_ma[ADC_USB_PORTS];
    uint16_t peak_ma[ADC_USB_PORTS];
} adc_current_t;

typedef struct {
    uint16_t voltage_mv[ADC_USB_PORTS];
    uint16_t current_ma[ADC_USB_PORTS];
} adc_report_t;

/* PT snapshot: latest complete voltage sweep and current averages. */
uint8_t user_adc_report_snapshot(adc_report_t *report);
void user_adc_init(void);
void user_adc_snapshot(adc_current_t *current);
/* Last complete sweep, USB1..USB7. Read from the I2C2 callback. */
void user_adc_voltage_snapshot(uint16_t mv[ADC_USB_PORTS]);
void DMA1_Channel1_IRQHandler(void);

#ifdef __cplusplus
}
#endif
#endif /* USER_ADC_H */
