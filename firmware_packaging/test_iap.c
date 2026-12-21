/* Host test: cc -std=c11 -I.../Core/Inc test_iap.c .../Core/Src/iap.c */
#include "iap.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static uint8_t image[FW_LENGTH], flash[FW_WRITE_END - APPLICATION_ADDRESS];
static uint8_t frame[IAP_FRAME_SIZE + 1] = {0x06, 0x08, 0x00, 0x18, 0x00, 0, 0, 0xFF};

static void set_address(uint32_t addr)
{
    for (unsigned i = 0; i < 4; ++i) {
        frame[4 - i] = (uint8_t)(addr >> (8 * i));
    }
}

int main(int argc, char **argv)
{
    assert(argc == 2);
    FILE *f = fopen(argv[1], "rb");
    assert(f && fread(image, 1, sizeof(image), f) == sizeof(image));
    assert(fgetc(f) == EOF);
    fclose(f);
    uint32_t addr = 0;
    assert(iap_decode(frame, 7, &addr) == IAP_KEEPALIVE);
    assert(iap_decode(frame, 8, &addr) == IAP_KEEPALIVE);
    assert(iap_decode(frame, IAP_FRAME_SIZE, &addr) == IAP_INVALID);
    frame[5] = 8;
    for (unsigned i = 0; i < IAP_FRAME_SIZE; ++i) {
        assert(iap_decode(frame, i, &addr) == IAP_INVALID);
    }
    assert(iap_decode(frame, IAP_FRAME_SIZE + 1, &addr) == IAP_INVALID);
    const uint32_t bad[] = {0x08000000, 0x08001000, 0x08001801, 0x08001C00, 0x08010000, 0xFFFFF800};
    for (unsigned i = 0; i < sizeof(bad) / sizeof(bad[0]); ++i) {
        set_address(bad[i]);
        assert(iap_decode(frame, IAP_FRAME_SIZE, &addr) == IAP_INVALID);
    }
    memset(flash, 0xFF, sizeof(flash));
    for (unsigned offset = 0; offset < sizeof(flash); offset += IAP_BLOCK_SIZE) {
        set_address(APPLICATION_ADDRESS + offset);
        if (offset < FW_LENGTH) {
            memcpy(frame + IAP_HEADER_SIZE, image + offset, IAP_BLOCK_SIZE);
        } else {
            memset(frame + IAP_HEADER_SIZE, 0xFF, IAP_BLOCK_SIZE);
        }
        assert(iap_decode(frame, IAP_FRAME_SIZE, &addr) == IAP_WRITE);
        assert(addr == APPLICATION_ADDRESS + offset);
        memcpy(flash + (addr - APPLICATION_ADDRESS), frame + IAP_HEADER_SIZE, IAP_BLOCK_SIZE);
        assert(iap_app_valid(flash) == (offset + IAP_BLOCK_SIZE >= FW_LENGTH));
    }
    frame[0] = 0x77;
    assert(iap_decode(frame, 1, &addr) == IAP_JUMP);
    assert(iap_decode(frame, 2, &addr) == IAP_INVALID);
    assert(memcmp(flash, image, FW_LENGTH) == 0);
    flash[0x200] ^= 1;
    assert(!iap_app_valid(flash));
    flash[0x200] ^= 1;
    flash[FW_LENGTH - 1] ^= 1;
    assert(!iap_app_valid(flash));
    puts("PASS: keepalive, frame bounds, 21/29 blocks, incomplete image, jump and corruption");
}
