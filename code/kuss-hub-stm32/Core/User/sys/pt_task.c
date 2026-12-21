#include "pt_task.h"
#include "user_i2c_callback.h"
#include "user_key.h"

static struct pt i2c_timeout_task_pt;
static struct pt key_scan_task_pt;
static struct pt tca9535_task_pt;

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
    PT_INIT(&i2c_timeout_task_pt);
    PT_INIT(&key_scan_task_pt);
    PT_INIT(&tca9535_task_pt);
}

void pt_task_run(void)
{
    while (1) {
        (void)PT_SCHEDULE(pt_task_i2c_timeout(&i2c_timeout_task_pt));
        (void)PT_SCHEDULE(pt_task_key_scan(&key_scan_task_pt));
        (void)PT_SCHEDULE(pt_task_tca9535(&tca9535_task_pt));
    }
}
