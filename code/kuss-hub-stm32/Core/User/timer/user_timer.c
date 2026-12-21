#include "user_timer.h"
#include "main.h"

static volatile uint32_t ticks_ms;

void user_timer_init(void)
{
    /* SystemClock_Config has already configured the 1 ms reload. */
    LL_SYSTICK_EnableIT();
}

void user_timer_tick(void)
{
    ++ticks_ms;
}

uint32_t user_timer_millis(void)
{
    return ticks_ms;
}

uint32_t user_timer_micros(void)
{
    uint32_t ms, count;
    do {
        ms = ticks_ms;
        count = SysTick->VAL;
    } while (ms != ticks_ms);
    return ms * 1000U + (SysTick->LOAD - count) / (SystemCoreClock / 1000000U);
}
