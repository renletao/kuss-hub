#ifndef __USER_I2C_REG_H__
#define __USER_I2C_REG_H__

#ifdef __cplusplus
extern "C" {
#endif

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

/* Device information / 设备信息，只读。 */
#define REG_SW_VER   (0xF0U)
#define REG_I2C_ADDR (0xFFU)

#ifdef __cplusplus
}
#endif

#endif /* __USER_I2C_REG_H__ */
