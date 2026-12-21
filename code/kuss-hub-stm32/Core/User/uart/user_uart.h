/* SPDX-License-Identifier: MIT */
#ifndef USER_UART_H
#define USER_UART_H

#ifdef __cplusplus
extern "C" {
#endif

#define UART_REPORT_RATE_HZ     (100U)
#define UART_REPORT_INTERVAL_MS (1000U / UART_REPORT_RATE_HZ)

void user_uart_report(void);

#ifdef __cplusplus
}
#endif
#endif /* USER_UART_H */
