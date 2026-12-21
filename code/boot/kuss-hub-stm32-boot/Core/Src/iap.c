/* SPDX-License-Identifier: MIT */
#include "iap.h"

#define OPC_WREN  0x06U
#define OPC_USRCD 0x77U

iap_command_t iap_decode(const uint8_t *frame, uint16_t size, uint32_t *address)
{
    if (size == 1U && frame[0] == OPC_USRCD) {
        return IAP_JUMP;
    }
    if (size < 7U || frame[0] != OPC_WREN) {
        return IAP_INVALID;
    }
    uint32_t addr = ((uint32_t)frame[1] << 24) | ((uint32_t)frame[2] << 16) |
                    ((uint32_t)frame[3] << 8) | frame[4];
    uint16_t length = (frame[5] << 8) | frame[6];
    if (length == 0U && (size == 7U || size == IAP_HEADER_SIZE)) {
        return IAP_KEEPALIVE;
    }
    /* Byte 7 is padding. A short or oversized transaction must never erase a page. */
    if (size != IAP_FRAME_SIZE || length != IAP_BLOCK_SIZE || addr < APPLICATION_ADDRESS ||
        addr > FW_WRITE_END - IAP_BLOCK_SIZE || addr % IAP_BLOCK_SIZE != 0U) {
        return IAP_INVALID;
    }
    *address = addr;
    return IAP_WRITE;
}

static uint32_t read_le32(const uint8_t *p)
{
    return p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

bool iap_app_valid(const uint8_t *image)
{
    uint32_t sp = read_le32(image);
    uint32_t reset = read_le32(image + 4U);
    if (sp <= 0x20000000U || sp > 0x20005000U || (sp & 3U) != 0U ||
        (reset & 1U) == 0U || reset < APPLICATION_ADDRESS || reset >= APPLICATION_ADDRESS + FW_LENGTH - 4U) {
        return false;
    }

    /* Reflected CRC-32/ISO-HDLC over the padded APP, excluding its little-endian CRC. */
    uint32_t crc = UINT32_MAX;
    for (uint32_t i = 0; i < FW_LENGTH - 4U; ++i) {
        crc ^= image[i];
        for (unsigned bit = 0; bit < 8U; ++bit) {
            crc = (crc >> 1) ^ ((crc & 1U) ? 0xEDB88320U : 0U);
        }
    }
    return ~crc == read_le32(image + FW_LENGTH - 4U);
}
