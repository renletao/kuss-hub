#ifndef __USER_I2C_REG_H__
#define __USER_I2C_REG_H__

#ifdef __cplusplus
extern "C" {
#endif

/* 0x00~0x0B: KEY1/2/3 use bits 0/1/2. Times are little-endian milliseconds. */
#define REG_KEY_STATUS            (0x00U)
#define REG_KEY_CLICK             (0x01U)
#define REG_KEY_DOUBLE_CLICK      (0x02U)
#define REG_KEY_LONG_PRESS        (0x03U)
#define REG_KEY_CLICK_EN          (0x04U)
#define REG_KEY_DOUBLE_CLICK_EN   (0x05U)
#define REG_KEY_LONG_PRESS_EN     (0x06U)
#define REG_KEY_RESERVED          (0x07U)
#define REG_KEY_DOUBLE_CLICK_TIME (0x08U)
#define REG_KEY_LONG_PRESS_TIME   (0x0AU)
#define REG_KEY_END               (0x0BU)

/* Bits 0..6: USB1..7 and their green LEDs. */
#define REG_USB_POWER_CTRL   (0x10U)
#define REG_USB_POWER_STATUS (0x11U)
#define REG_LED_CTRL         (0x20U)
#define REG_LED_STATUS       (0x21U)

/* USB1..7: little-endian uint16_t, current in mA and voltage in mV. */
#define REG_CURRENT_AVG_START  (0x30U)
#define REG_CURRENT_AVG_END    (0x3DU)
#define REG_VOLTAGE_START     (0x40U)
#define REG_VOLTAGE_END       (0x4DU)
#define REG_CURRENT_PEAK_START (0x50U)
#define REG_CURRENT_PEAK_END   (0x5DU)

/* 0xE0~0xEB: MCU unique ID / 芯片唯一标识，只读。 */
#define REG_UID_BYTE0  (0xE0U)
#define REG_UID_BYTE1  (0xE1U)
#define REG_UID_BYTE2  (0xE2U)
#define REG_UID_BYTE3  (0xE3U)
#define REG_UID_BYTE4  (0xE4U)
#define REG_UID_BYTE5  (0xE5U)
#define REG_UID_BYTE6  (0xE6U)
#define REG_UID_BYTE7  (0xE7U)
#define REG_UID_BYTE8  (0xE8U)
#define REG_UID_BYTE9  (0xE9U)
#define REG_UID_BYTE10 (0xEAU)
#define REG_UID_BYTE11 (0xEBU)
#define REG_UID_START  REG_UID_BYTE0
#define REG_UID_END    REG_UID_BYTE11

/* Firmware upgrade / 固件升级。 */
#define REG_IAP_UPDATE_ADDR (0xFDU)
#define REG_IAP_INFO        (0xFEU)  /* read version and address together */

/* Device information / 设备信息，只读。 */
#define REG_SW_VER   (0xF0U)
#define REG_I2C_ADDR (0xFFU)

#ifdef __cplusplus
}
#endif

#endif /* __USER_I2C_REG_H__ */
