#ifndef __USER_TIMER_H__
#define __USER_TIMER_H__

#ifdef __cplusplus
extern "C" {
#endif

#include <stdint.h>

void user_timer_init(void);
void user_timer_tick(void);
uint32_t user_timer_millis(void);
uint32_t user_timer_micros(void);

#ifdef __cplusplus
}
#endif

#endif /* __USER_TIMER_H__ */
