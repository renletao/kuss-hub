/* SPDX-License-Identifier: MIT */
#include "user_key.h"
#include "main.h"
#include "user_timer.h"

#include <string.h>

/* 按键独立消抖。一次手势沿用首次按下时的时间参数。 */
typedef enum { IDLE, PRESSED, WAIT_DOUBLE, SECOND_PRESSED, LONG_PRESSED } key_state_t;
typedef struct {
    key_state_t state;
    uint8_t raw;
    uint32_t raw_since;
    uint32_t pressed_at;
    uint32_t released_at;
    uint16_t double_click_ms;
    uint16_t long_press_ms;
} key_t;

static key_t keys[3];
static uint8_t status;
static key_config_t config;
static uint8_t pending[KEY_EVENT_COUNT];
static uint8_t captured[KEY_EVENT_COUNT];

void user_key_init(void)
{
    memset(keys, 0, sizeof(keys));
    memset(pending, 0, sizeof(pending));
    memset(captured, 0, sizeof(captured));
    status                 = 0U;
    config.double_click_ms = KEY_DEFAULT_DOUBLE_CLICK_MS;
    config.long_press_ms   = KEY_DEFAULT_LONG_PRESS_MS;
    for (unsigned i = 0U; i < KEY_EVENT_COUNT; i++) {
        config.enable[i] = KEY_MASK;
    }
}

uint8_t user_key_get_status(void)
{
    return status;
}

key_config_t user_key_get_config(void)
{
    return config;
}

static void post_event(key_event_t event, uint8_t bit)
{
    pending[event] |= bit;
    /* 快照后同一按键再触发，旧读事务不能清掉这次新事件。 */
    captured[event] &= (uint8_t)~bit;
}

void user_key_snapshot(uint8_t events[KEY_EVENT_COUNT])
{
    for (unsigned i = 0U; i < KEY_EVENT_COUNT; i++) {
        captured[i] = pending[i];
        events[i]   = pending[i];
    }
}

void user_key_read_complete(key_event_t event)
{
    pending[event] &= (uint8_t)~captured[event];
    captured[event] = 0U;
}

/* Called by I2C IRQ. Cancel only the disabled recognizer, never the GPIO state. */
void user_key_set_config(const key_config_t *next)
{
    uint8_t disabled = config.enable[KEY_DOUBLE_CLICK] & ~next->enable[KEY_DOUBLE_CLICK];
    config = *next;
    for (unsigned i = 0U; i < KEY_EVENT_COUNT; i++) {
        config.enable[i] &= KEY_MASK;
        pending[i]       &= config.enable[i];
        captured[i]      &= config.enable[i];
    }
    for (unsigned i = 0U; i < 3U; i++) {
        uint8_t bit = (uint8_t)(1U << i);
        if ((disabled & bit) == 0U) {
            continue;
        }
        if (keys[i].state == WAIT_DOUBLE || keys[i].state == SECOND_PRESSED) {
            if (config.enable[KEY_CLICK] & bit) {
                post_event(KEY_CLICK, bit);
            }
            keys[i].state = (keys[i].state == WAIT_DOUBLE) ? IDLE : PRESSED;
        }
    }
}

static void scan_one(key_t *key, uint8_t bit, uint8_t raw, uint32_t now)
{
    if (raw != key->raw) {
        key->raw       = raw;
        key->raw_since = now;
    }
    uint8_t changed = ((status & bit) != raw) && ((now - key->raw_since) >= KEY_DEBOUNCE_TIME_MS);
    uint8_t click   = config.enable[KEY_CLICK] & bit;
    uint8_t dbl     = config.enable[KEY_DOUBLE_CLICK] & bit;
    uint8_t hold    = config.enable[KEY_LONG_PRESS] & bit;

    if (changed) {
        status ^= bit;
    }
    if ((click | dbl | hold) == 0U) {
        key->state = IDLE;
        return;
    }

    /* A second debounced press exactly at the deadline still qualifies. */
    if (dbl && key->state == WAIT_DOUBLE) {
        uint32_t gap = now - key->released_at;
        if (gap > key->double_click_ms || (gap == key->double_click_ms && !changed)) {
            if (click) {
                post_event(KEY_CLICK, bit);
            }
            key->state = IDLE;
        }
    }
    if (changed && raw) {
        if (dbl && key->state == WAIT_DOUBLE) {
            key->state = SECOND_PRESSED;
        } else {
            key->state           = PRESSED;
            key->double_click_ms = config.double_click_ms;
            key->long_press_ms   = config.long_press_ms;
        }
        key->pressed_at = now;
    }
    if (hold && (key->state == PRESSED || key->state == SECOND_PRESSED) &&
        (now - key->pressed_at >= key->long_press_ms)) {
        if (key->state == SECOND_PRESSED && click) {
            post_event(KEY_CLICK, bit);
        }
        post_event(KEY_LONG_PRESS, bit);
        key->state = LONG_PRESSED;
    }
    if (changed && !raw) {
        if (dbl && key->state == SECOND_PRESSED) {
            post_event(KEY_DOUBLE_CLICK, bit);
        } else if (key->state == PRESSED) {
            if (dbl) {
                key->released_at = now;
                key->state       = WAIT_DOUBLE;
                return;
            }
            if (click) {
                post_event(KEY_CLICK, bit);
            }
        }
        key->state = IDLE;
    }
}

void user_key_scan(void)
{
    uint32_t pins = LL_GPIO_ReadInputPort(GPIOA);
    uint32_t now  = user_timer_millis();
    uint8_t raw   = ((pins & KEY1_Pin) ? 0U : 1U) | ((pins & KEY2_Pin) ? 0U : 2U) |
                    ((pins & KEY3_Pin) ? 0U : 4U);

    /* Keep state transitions and event publication atomic to I2C callbacks. */
    uint32_t primask = __get_PRIMASK();
    __disable_irq();
    for (unsigned i = 0U; i < 3U; i++) {
        uint8_t bit = (uint8_t)(1U << i);
        scan_one(&keys[i], bit, raw & bit, now);
    }
    __set_PRIMASK(primask);
}
