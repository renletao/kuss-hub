/* SPDX-License-Identifier: MIT */
#ifndef USER_KEY_H
#define USER_KEY_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define KEY_SCAN_INTERVAL_MS        (5U)
#define KEY_DEBOUNCE_TIME_MS        (20U)
#define KEY_DEFAULT_DOUBLE_CLICK_MS (300U)
#define KEY_DEFAULT_LONG_PRESS_MS   (1000U)
#define KEY_MASK                    (0x07U)

typedef enum {
    KEY_CLICK,
    KEY_DOUBLE_CLICK,
    KEY_LONG_PRESS,
    KEY_EVENT_COUNT
} key_event_t;

typedef struct {
    uint8_t enable[KEY_EVENT_COUNT];
    uint16_t double_click_ms;
    uint16_t long_press_ms;
} key_config_t;

void user_key_init(void);
void user_key_scan(void);
uint8_t user_key_get_status(void);
key_config_t user_key_get_config(void);
void user_key_set_config(const key_config_t *config);

/* Capture on read address match; consume only bytes clocked by the host. */
void user_key_snapshot(uint8_t events[KEY_EVENT_COUNT]);
void user_key_read_complete(key_event_t event);

#ifdef __cplusplus
}
#endif
#endif /* USER_KEY_H */
