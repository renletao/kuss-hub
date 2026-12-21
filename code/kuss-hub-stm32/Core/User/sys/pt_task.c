#include "pt_task.h"
#include "user_i2c_callback.h"

static struct pt i2c_timeout_task_pt;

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
}

void pt_task_run(void)
{
    while (1) {
        (void)PT_SCHEDULE(pt_task_i2c_timeout(&i2c_timeout_task_pt));
    }
}
