# STM32F103C8T6 引脚分析与使用说明（kuss-hub）

分析对象：`原理图/USB3.0_HUB_Power Meter_SCH_PDF.pdf`（8 页，KiCad 导出）
重点：第 4 页 MCU（U11 = STM32F103C8T6，LQFP48，64KB Flash / 20KB RAM）；第 5 页 Sample（电流采样 / 电源开关）。

## 交付文件

| 文件 | 内容 |
|---|---|
| [STM32F103C8T6_引脚功能标注与使用说明.pdf](./STM32F103C8T6_引脚功能标注与使用说明.pdf) | 4 页 A3：① 原图 MCU 页彩色标注 ② 48 脚速查表 ③ 接口与 I/O 扩展 ④ ADC 换算、设计核对、现有工程核对 |
| [STM32F103C8T6_引脚分配表.xlsx](./STM32F103C8T6_引脚分配表.xlsx) | 5 个工作表：引脚分配（可筛选）、接口与公式、设计核对、CubeMX 核对、可用性与空闲 |
| [01_原理图标注_MCU页.png](./01_原理图标注_MCU页.png) | PDF 第 1 页的无损 PNG 预览 |
| [02_引脚分配速查表.png](./02_引脚分配速查表.png) | PDF 第 2 页的 PNG 预览 |
| [03_使用说明_接口与IO扩展.png](./03_使用说明_接口与IO扩展.png) | PDF 第 3 页的 PNG 预览 |
| [04_使用说明_ADC与工程核对.png](./04_使用说明_ADC与工程核对.png) | PDF 第 4 页的 PNG 预览 |

## 先看结论

- **MCU**：STM32F103C8T6（U11），LQFP48，3.3V，外部 **16MHz HSE**（U12 + C5/C6 8pF），SWD 调试。
- **板上可直接用的接口**：J17 TFT 8P、TP1/TP2 SWD、K1–K3 按键、USART1↔CH340E、I2C1↔TCA9535；另有 7 路 USB 电流（PA0–PA6）和 1 路端口电压（PA7）采样。
- **没有通用 GPIO 排针**：9 个空闲脚（PC13–15、PB3–5、PB8、PB14、PA15）全部 NC、未引出；使用它们需要飞线。
- **引脚分组**：
  - 电流采样：PA0–PA6 = ADC1_IN0–IN6，其中 **PA0=USB7、PA1=USB6、…、PA6=USB1**（顺序反）。
  - 电压采样：PA7 = ADC1_IN7；`V端口 = 2 × V_ADC`。
  - 按键：PA8/PA11/PA12 = KEY1–3（低有效）。
  - 串口：PA9/PA10 = USART1_TX/RX ↔ CH340E。
  - I2C1：PB6/PB7 ↔ TCA9535（0x20）。
  - 模拟开关：PB0–PB2 = 74HC4051 S0–S2。
  - TFT/SPI2：PB9 BL、PB10 DC、PB11 RST、PB12 CS、PB13 SCK、PB15 MOSI。
  - SWD：PA13/PA14（TP1/TP2；TP1–TP3 标 DNP，无排针）。
- **原生 USB 不可用**：PA11/PA12 已占作 KEY2/KEY3。
- **没有 LSE**：PC14/PC15 未接 32.768kHz 晶振；RTC 只能用 LSI 或 HSE/128。

## 电流/电压公式（按本板元件值）

- 电流：10mΩ 分流 + INA180A3（100 V/V）→ **1 V/A**。
  - `I[A] = V_ADC[V] = raw × 3.3 / 4095`
  - `1 LSB ≈ 0.806mA`；1.45A 限流 ≈ 1.45V（raw ≈ 1799）。
  - 原图蓝字 `I = V_sample × 100` 中的 `V_sample` 是 10mΩ 分流器两端电压，**不是 ADC 引脚电压**；ADC 读数不要再乘 100。
- 电压：100k/100k 二分压 + U36 缓冲 → **V端口 = 2 × V_ADC**。
  - `1 LSB ≈ 1.61mV`；5V 端口 → PA7 约 2.5V。
  - 74HC4051 选择：PB2:PB0 = S2:S0 = n−1；111 = Y7（未连接，上电默认）。固件必须主动驱动。

## 5V 容忍速查

- **非 5V 容忍**：PA0–PA7（ADC）、PB0/PB1、PB5、PC13–PC15。当前这些脚上的信号都已经在 3.3V 域内（ADC 0–2.5V、按键 3.3V 上拉），正常使用没问题；但如果要外接 5V 信号，需要分压/电平转换。
- **5V 容忍（FT）**：PA8–PA15、PB2–PB4、PB6–PB15 等。仍建议以数据手册和实际 PCB 为准。
- **PD0/PD1**：16MHz 晶振脚，不作普通 I/O 使用；数据手册未按 FT 标注。

## 必须注意的硬件点

1. **PB0–PB2 / 74HC4051（高）**：U13 用 5V 供电，5V 时 74HC 的 VIH 约 3.5V，PB0–PB2 的 3.3V 高电平没有保证；R143–R145 是 10k **上拉到 5V**，不是下拉；PB0/PB1 非 5V 容忍。建议 U13 换 `74HCT4051PW`，R143–R145 改到 3.3V；不要用开漏把 5V 拉到 PB0/PB1。
2. **VBAT（1 脚）悬空（中）**：VBAT 是 VDD 掉电时的备份域供电，建议接 3.3V；悬空不推荐，掉电后 RTC/备份数据无法保持。
3. **SWD 只有测试点（中高）**：TP1/TP2/TP3 标 DNP，没有排针；首次烧录前确认焊盘可接触。
4. **CH340E 的 V3 悬空（中）**：CH340E 由 3.3V 供电，V3（10 脚）标 NC。按 CH340 系列常见接法，3.3V 供电时 V3 应接 VCC；若串口枚举异常，优先核对。
5. **PB9 直驱背光（中）**：BL 直连 J17-8，板内无三极管；确认屏模块背光电流/是否自带驱动。
6. **VDD 与 VDDA 不同源（低）**：VDD=VBUS_3V3（U4，5V_USB4-7），VDDA=32_VDDA（U35，5V_USB1-3）；两路 3.3V 都要正常，两路 5V（5V_USB1-3、5V_USB4-7）也都不能缺。

## 当前 CubeMX 工程核对（`code/kuss-hub-stm32`）

> 这个工程是在分析期间生成的（CubeMX 6.17.0，LL 库）；**我没有修改它**。如果这是你要用的版本，以下 3 项必须先改：

1. **HSE 按 8MHz 生成，实际会跑到 144MHz**
   - 板载 U12 是 16MHz，但 `.ioc` 没有 `RCC.HSE_VALUE`，CubeMX 按默认 8MHz 计算；`main.c` 目前是：
     `LL_RCC_PLL_ConfigDomain_SYS(LL_RCC_PLLSOURCE_HSE_DIV_1, LL_RCC_PLL_MUL_9);`
     → 16MHz × 9 = **144MHz**，超出 72MHz 上限；UART 波特率、ADC 时钟、延时都会错。
   - 修：CubeMX RCC 里 **HSE=16MHz**；PLL 选 **HSE/2**，×9 → 72MHz；确认 `HSE_VALUE=16000000`；ADC 预分频 /6 → 12MHz。
   - 当前 `cmake/stm32cubemx/CMakeLists.txt` 与编译命令里还是 `-DHSE_VALUE=8000000`；改完 CubeMX 后应变为 `HSE_VALUE=16000000`。生成后的 PLL 调用应为 `LL_RCC_PLL_ConfigDomain_SYS(LL_RCC_PLLSOURCE_HSE_DIV_2, LL_RCC_PLL_MUL_9);`。
2. **I2C 配成了 I2C2（PB10/PB11）**
   - 原理图 PB10/PB11 是 TFT 的 DC/RST；TCA9535 只挂在 **I2C1（PB6/PB7）**。
   - 修：关闭 I2C2；启用 I2C1；PB6=SCL、PB7=SDA、AF 开漏；地址 0x20；400kHz（或 100kHz）。
3. **SYS 选了 No Debug，SWD 被关闭**
   - `main.c` 目前有 `LL_GPIO_AF_DisableRemap_SWJ();` → SWD/JTAG 都关掉，烧一次后调试口就没了。
   - 修：SYS → Debug 选 **Serial Wire**；重新生成后确认没有 `DisableRemap_SWJ` 调用。

另外：目前只配置了少量引脚（`MX_GPIO_Init` 为空），需按 `01 引脚分配` 补齐；`.ioc` 的 `USBFreq=72MHz`、`ADCFreq=36MHz` 都不适用/超限，启用 ADC 时把 ADC 预分频设为 /6。

## 建议初始化顺序

1. 时钟：HSE 16MHz，PLL 72MHz，`HSE_VALUE=16000000`，ADC /6。
2. SYS/SWD：Serial Wire；不要禁用 SWJ；先确认 SWD 还能连。
3. 安全输出：TFT RST 拉低、CS 拉高、BL 拉低；TCA 输出锁存清零。
4. I2C1：初始化并探测 0x20；写 P0=0x00、P1=0xFF，再把 config 设为 0x00。
5. ADC：校准后扫描 IN0–IN7；先把 8 路读稳，再逐个开端口。
6. 逐路开端口：观察电流（1.45A 限流）和端口电压；异常立即关。
7. 最后初始化 USART1/CH340 与 SPI2/TFT；释放屏复位、开背光。

## 依据

- 原理图：`USB3.0_HUB_Power Meter_SCH_PDF.pdf`，第 3 页（Power）、第 4 页（MCU）、第 5 页（Sample）。
- 数据手册：STM32F103x8/xB（引脚定义 / 5V 容忍）、74HC4051（VIH）、INA180（A3=100 V/V）、CH340 系列（V3 接法）。
- 当前工程：`code/kuss-hub-stm32`（`.ioc`、`Core/Src/main.c`、`Core/Inc/main.h`、`Drivers/.../stm32f1xx_ll_rcc.h`）。
