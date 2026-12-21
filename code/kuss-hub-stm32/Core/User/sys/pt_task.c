#include "pt_task.h"
#include "main.h"
#include "user_timer.h"
#include "user_i2c_callback.h"
#include "user_key.h"
#include "user_uart.h"
#include "tca9535.h"

static struct pt iap_reset_task_pt;

static struct pt i2c_timeout_task_pt;
static struct pt key_scan_task_pt;
static struct pt tca9535_task_pt;
static struct pt uart_task_pt;

/* 0xFD: finish the I2C2 transaction first. Keep SysTick running for I2C1. */
static PT_THREAD(pt_task_iap_reset(struct pt *pt))
{
    PT_BEGIN(pt);
    PT_WAIT_UNTIL(pt, iap_reset_update != 0U);
    if (!tca9535_all_off()) {
        (void)tca9535_all_off();
    }
    __disable_irq();
    NVIC_SystemReset();
    PT_END(pt);
}

static PT_THREAD(pt_task_uart(struct pt *pt))
{
    static uint32_t last_slot_ms;
    uint32_t elapsed_ms;

    PT_BEGIN(pt);
    last_slot_ms = user_timer_millis();
    while (1) {
        PT_YIELD_UNTIL(pt, (uint32_t)(user_timer_millis() - last_slot_ms) >= UART_REPORT_INTERVAL_MS);
        /* Keep the original 10 ms phase. Skip missed slots instead of bursting old frames. */
        elapsed_ms = user_timer_millis() - last_slot_ms;
        last_slot_ms += elapsed_ms - (elapsed_ms % UART_REPORT_INTERVAL_MS);
        user_uart_report();
    }
    PT_END(pt);
}

static PT_THREAD(pt_task_tca9535(struct pt *pt))
{
    PT_BEGIN(pt);

    while (1) {
        if (!i2c_output_handler()) {
            PT_TIMER_DELAY(pt, 500U);
        }
        PT_YIELD(pt);
    }

    PT_END(pt);
}

static PT_THREAD(pt_task_key_scan(struct pt *pt))
{
    PT_BEGIN(pt);

    while (1) {
        user_key_scan();
        PT_TIMER_DELAY(pt, KEY_SCAN_INTERVAL_MS);
        PT_YIELD(pt);
    }

    PT_END(pt);
}

static PT_THREAD(pt_task_i2c_timeout(struct pt *pt))
{
    PT_BEGIN(pt);

    while (1) {
        i2c_timeout_handler();
        PT_YIELD(pt);
    }

    PT_END(pt);
}

void pt_task_init(void)
{
    PT_INIT(&iap_reset_task_pt);
    PT_INIT(&i2c_timeout_task_pt);
    PT_INIT(&key_scan_task_pt);
    PT_INIT(&tca9535_task_pt);
    PT_INIT(&uart_task_pt);
}

void pt_task_run(void)
{
    uint32_t last_feed_ms = user_timer_millis();

    while (1) {
        (void)PT_SCHEDULE(pt_task_iap_reset(&iap_reset_task_pt));
        (void)PT_SCHEDULE(pt_task_i2c_timeout(&i2c_timeout_task_pt));
        (void)PT_SCHEDULE(pt_task_key_scan(&key_scan_task_pt));
        (void)PT_SCHEDULE(pt_task_tca9535(&tca9535_task_pt));
        (void)PT_SCHEDULE(pt_task_uart(&uart_task_pt));

        /* Feed only after a full scheduler pass. A stalled tick also stops feeding. */
        uint32_t now = user_timer_millis();
        if ((uint32_t)(now - last_feed_ms) >= IWDG_FEED_INTERVAL_MS) {
            LL_IWDG_ReloadCounter(IWDG);
            last_feed_ms = now;
        }
    }
}
