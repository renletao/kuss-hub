/* SPDX-License-Identifier: MIT */
#include "stm32f1xx.h"
#include "iap.h"

#define IAP_ADDRESS       0x54U
#define BUS_PINS          (GPIO_IDR_IDR10 | GPIO_IDR_IDR11)
#define ENTRY_WINDOW_MS   500U
#define SESSION_MS        500000U
#define RX_TIMEOUT_MS     100U
#define FLASH_PAGE_BYTES  1024U
#define FLASH_ERRORS      (FLASH_SR_PGERR | FLASH_SR_WRPRTERR)
#define BUS_ERRORS        (I2C_SR1_BERR | I2C_SR1_ARLO | I2C_SR1_OVR | I2C_SR1_TIMEOUT)

static volatile uint32_t ticks;
static volatile uint32_t last_activity;
static volatile uint32_t window_start;
static volatile uint32_t window_ms;
static volatile bool receiving;
static volatile bool recover;
static volatile iap_command_t pending;
static uint8_t frame[IAP_FRAME_SIZE];
static uint16_t received;
static uint32_t write_address;

void SysTick_Handler(void)
{
    ++ticks;
}

static bool flash_done(void)
{
    while (FLASH->SR & FLASH_SR_BSY) {
        /* No watchdog feed until the operation completes. */
    }
    uint32_t status = FLASH->SR;
    FLASH->SR = FLASH_ERRORS | FLASH_SR_EOP;
    return (status & (FLASH_ERRORS | FLASH_SR_EOP)) == FLASH_SR_EOP;
}

/* A wire block spans two medium-density F103 pages. Program halfwords only. */
static bool write_code(uint32_t addr, const uint8_t *data)
{
    if (FLASH->CR & FLASH_CR_LOCK) {
        FLASH->KEYR = FLASH_KEY1;
        FLASH->KEYR = FLASH_KEY2;
    }
    if (FLASH->CR & FLASH_CR_LOCK) {
        return false;
    }
    FLASH->SR = FLASH_ERRORS | FLASH_SR_EOP;
    bool ok = true;
    for (uint32_t offset = 0; ok && offset < IAP_BLOCK_SIZE; offset += FLASH_PAGE_BYTES) {
        FLASH->CR = FLASH_CR_PER;
        FLASH->AR = addr + offset;
        FLASH->CR |= FLASH_CR_STRT;
        ok = flash_done();
        FLASH->CR = 0U;
    }
    FLASH->CR = FLASH_CR_PG;
    for (uint32_t i = 0; ok && i < IAP_BLOCK_SIZE; i += 2U) {
        volatile uint16_t *dst = (volatile uint16_t *)(addr + i);
        uint16_t value = data[i] | (data[i + 1U] << 8);
        if (value != 0xFFFFU) {
            *dst = value;
            ok = flash_done();
        }
        ok = ok && (*dst == value);
    }
    FLASH->CR = FLASH_CR_LOCK;
    return ok;
}

static void i2c2_init(void)
{
    RCC->APB1RSTR |= RCC_APB1RSTR_I2C2RST;
    RCC->APB1RSTR &= ~RCC_APB1RSTR_I2C2RST;
    /* PB10/PB11: alternate function open drain, 50 MHz. */
    GPIOB->CRH |= GPIO_CRH_CNF10 | GPIO_CRH_MODE10 | GPIO_CRH_CNF11 | GPIO_CRH_MODE11;
    I2C2->CR2 = 32U | I2C_CR2_ITEVTEN | I2C_CR2_ITERREN;
    I2C2->OAR1 = (1U << 14) | (IAP_ADDRESS << 1);
    received = 0U;
    receiving = false;
    recover = false;
    NVIC_ClearPendingIRQ(I2C2_EV_IRQn);
    NVIC_ClearPendingIRQ(I2C2_ER_IRQn);
    NVIC_EnableIRQ(I2C2_EV_IRQn);
    NVIC_EnableIRQ(I2C2_ER_IRQn);
    I2C2->CR1 = I2C_CR1_PE;
    I2C2->CR1 |= I2C_CR1_ACK;
}

static void receive_byte(void)
{
    uint8_t data = I2C2->DR;
    if (received < sizeof(frame)) {
        frame[received++] = data;
    } else {
        received = sizeof(frame) + 1U;
    }
}

static void i2c2_irq_handler(void)
{
    uint32_t sr1 = I2C2->SR1;
    last_activity = ticks;
    if (sr1 & BUS_ERRORS) {
        I2C2->CR2 = 32U;
        recover = true;
        return;
    }
    if (sr1 & I2C_SR1_AF) {
        I2C2->SR1 = (uint16_t)~I2C_SR1_AF;
        I2C2->CR2 &= ~I2C_CR2_ITBUFEN;
    }
    if (sr1 & I2C_SR1_RXNE) {
        receive_byte();
        if (sr1 & I2C_SR1_BTF) {
            receive_byte();
        }
    }
    if (sr1 & I2C_SR1_STOPF) {
        I2C2->CR1 = I2C_CR1_PE | I2C_CR1_ACK;
        I2C2->CR2 &= ~I2C_CR2_ITBUFEN;
        if (receiving) {
            receiving = false;
            iap_command_t cmd = iap_decode(frame, received, &write_address);
            if (cmd == IAP_KEEPALIVE || cmd == IAP_WRITE) {
                window_start = ticks;
                window_ms = SESSION_MS;
            }
            /* Keepalive may be followed immediately by the next address match. */
            if (cmd == IAP_WRITE || cmd == IAP_JUMP) {
                I2C2->CR1 = 0U;
                I2C2->CR2 = 32U;
                pending = cmd;
                return;
            }
        }
    }
    if (sr1 & I2C_SR1_ADDR) {
        receiving = (I2C2->SR2 & I2C_SR2_TRA) == 0U;
        received = 0U;
        I2C2->CR2 |= I2C_CR2_ITBUFEN;
    } else if ((sr1 & I2C_SR1_TXE) && !(sr1 & I2C_SR1_AF)) {
        I2C2->DR = 0xFFU;
    }
}

void I2C2_EV_IRQHandler(void)
{
    i2c2_irq_handler();
}

void I2C2_ER_IRQHandler(void)
{
    i2c2_irq_handler();
}

static void jump_app(void)
{
    const uint32_t *vectors = (const uint32_t *)APPLICATION_ADDRESS;
    if (!iap_app_valid((const uint8_t *)vectors)) {
        return;
    }
    __disable_irq();
    SysTick->CTRL = 0U;
    SCB->ICSR = SCB_ICSR_PENDSTCLR_Msk;
    NVIC_DisableIRQ(I2C2_EV_IRQn);
    NVIC_DisableIRQ(I2C2_ER_IRQn);
    RCC->APB1RSTR |= RCC_APB1RSTR_I2C2RST;
    RCC->APB1RSTR &= ~RCC_APB1RSTR_I2C2RST;
    NVIC_ClearPendingIRQ(I2C2_EV_IRQn);
    NVIC_ClearPendingIRQ(I2C2_ER_IRQn);
    RCC->CFGR &= ~RCC_CFGR_SW;
    while ((RCC->CFGR & RCC_CFGR_SWS) != RCC_CFGR_SWS_HSI) {}
    RCC->CR &= ~RCC_CR_PLLON;
    while (RCC->CR & RCC_CR_PLLRDY) {}
    RCC->CFGR = 0U;
    SCB->VTOR = APPLICATION_ADDRESS;
    __DSB();
    __ISB();
    /* No compiler stack accesses after switching to the application's MSP. */
    __asm volatile ("msr msp, %0\n cpsie i\n bx %1" :: "r"(vectors[0]), "r"(vectors[1]) : "memory");
    __builtin_unreachable();
}

int main(void)
{
    /* HSI/2 x 8: independent of the application crystal, APB1 = 32 MHz. */
    FLASH->ACR = FLASH_ACR_LATENCY_0 | FLASH_ACR_PRFTBE;
    RCC->CFGR = RCC_CFGR_PLLMULL8;
    RCC->CR |= RCC_CR_PLLON;
    while (!(RCC->CR & RCC_CR_PLLRDY)) {}
    RCC->CFGR |= RCC_CFGR_SW_PLL;
    while ((RCC->CFGR & RCC_CFGR_SWS) != RCC_CFGR_SWS_PLL) {}
    SysTick_Config(32000U);
    RCC->APB2ENR |= RCC_APB2ENR_IOPBEN;
    RCC->APB1ENR |= RCC_APB1ENR_I2C2EN;
    GPIOB->BSRR = BUS_PINS;
    GPIOB->CRH = (GPIOB->CRH & ~(GPIO_CRH_CNF10 | GPIO_CRH_CNF11)) | GPIO_CRH_CNF10_1 | GPIO_CRH_CNF11_1;
    while (ticks < 30U) {}
    if ((GPIOB->IDR & BUS_PINS) == 0U) {
        window_start = ticks;
        window_ms = ENTRY_WINDOW_MS;
    } else {
        jump_app();
    }

    /* Avoid enabling the F1 I2C peripheral in the middle of the entry pulse. */
    while ((GPIOB->IDR & BUS_PINS) != BUS_PINS && ticks < 500U) {}
    uint32_t failed_blocks = 0U;
    i2c2_init();
    for (;;) {
        IWDG->KR = 0xAAAAU;
        __disable_irq();
        iap_command_t cmd = pending;
        pending = IAP_INVALID;
        if (cmd == IAP_INVALID && window_ms && (uint32_t)(ticks - window_start) >= window_ms && !receiving) {
            cmd = IAP_JUMP;
            I2C2->CR1 = 0U;
            I2C2->CR2 = 32U;
        }
        if (recover || (receiving && (uint32_t)(ticks - last_activity) >= RX_TIMEOUT_MS)) {
            i2c2_init();
        }
        __enable_irq();
        if (cmd == IAP_WRITE) {
            /* A failed erase can leave an old, CRC-valid image in place. Require
             * a successful rewrite of that block before accepting a jump. */
            uint32_t block = 1UL << ((write_address - APPLICATION_ADDRESS) / IAP_BLOCK_SIZE);
            if (write_code(write_address, frame + IAP_HEADER_SIZE)) {
                failed_blocks &= ~block;
            } else {
                failed_blocks |= block;
            }
            i2c2_init();
        } else if (cmd == IAP_JUMP) {
            window_ms = 0U;
            if (failed_blocks == 0U) {
                jump_app();
            }
            i2c2_init();  /* Invalid image: remain available for a retry. */
        }
    }
}
