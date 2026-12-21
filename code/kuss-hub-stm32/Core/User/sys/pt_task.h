#ifndef __PT_TASK_H__
#define __PT_TASK_H__

#ifdef __cplusplus
extern "C" {
#endif

#define PT_USE_TIMER
#include "pt.h"

void pt_task_init(void);
void pt_task_run(void);

#ifdef __cplusplus
}
#endif

#endif /* __PT_TASK_H__ */
