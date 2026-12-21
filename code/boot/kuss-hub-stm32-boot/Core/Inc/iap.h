/* SPDX-License-Identifier: MIT */
#ifndef KUSS_IAP_H
#define KUSS_IAP_H

#include <stdbool.h>
#include <stdint.h>

#define APPLICATION_ADDRESS 0x08001800U
#define FW_LENGTH           0xA800U
#define FW_WRITE_END        0x08010000U
#define IAP_BLOCK_SIZE      2048U
#define IAP_HEADER_SIZE     8U
#define IAP_FRAME_SIZE      (IAP_HEADER_SIZE + IAP_BLOCK_SIZE)

typedef enum { IAP_INVALID, IAP_KEEPALIVE, IAP_WRITE, IAP_JUMP } iap_command_t;

iap_command_t iap_decode(const uint8_t *frame, uint16_t size, uint32_t *address);
bool iap_app_valid(const uint8_t *image);

#endif
