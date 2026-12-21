/*
 * SPDX-FileCopyrightText: 2026 M5Stack Technology CO LTD
 *
 * SPDX-License-Identifier: MIT
 */
#include "user_uid.h"

#include "main.h"
#include "user_i2c_callback.h"

void user_uid_init(void)
{
    uint32_t uid0 = LL_GetUID_Word0();
    uint32_t uid1 = LL_GetUID_Word1();
    uint32_t uid2 = LL_GetUID_Word2();

    uid_reg[0]  = (uint8_t)(uid0 & 0xFFU);
    uid_reg[1]  = (uint8_t)((uid0 >> 8) & 0xFFU);
    uid_reg[2]  = (uint8_t)((uid0 >> 16) & 0xFFU);
    uid_reg[3]  = (uint8_t)((uid0 >> 24) & 0xFFU);
    uid_reg[4]  = (uint8_t)(uid1 & 0xFFU);
    uid_reg[5]  = (uint8_t)((uid1 >> 8) & 0xFFU);
    uid_reg[6]  = (uint8_t)((uid1 >> 16) & 0xFFU);
    uid_reg[7]  = (uint8_t)((uid1 >> 24) & 0xFFU);
    uid_reg[8]  = (uint8_t)(uid2 & 0xFFU);
    uid_reg[9]  = (uint8_t)((uid2 >> 8) & 0xFFU);
    uid_reg[10] = (uint8_t)((uid2 >> 16) & 0xFFU);
    uid_reg[11] = (uint8_t)((uid2 >> 24) & 0xFFU);
}
