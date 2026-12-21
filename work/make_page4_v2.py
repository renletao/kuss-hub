# -*- coding: utf-8 -*-
from PIL import Image, ImageDraw
from render_utils import *
from notes_helpers import *

OUT = "/Users/renletao/M5Stack/kuss-hub/STM32引脚分析/04_使用说明_ADC与工程核对.png"
W, H = 4960, 3508
X0, X1, CW = 100, 2540, 2320
TOP = 265

canvas = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(canvas)

d.rectangle((0, 0, W, 215), fill=NAVY)
d.text((100, 28), "使用说明（二）：ADC 换算、设计核对与现有工程", font=font(58, "semibold"), fill="white")
d.text((102, 122), "7 路电流 + 1 路电压；公式按本板元件值推导；附当前 CubeMX 工程必须先改的问题", font=font(27), fill="#C7D2E2")
d.text((W-330, 42), "第 4 / 4 页", font=font(25), fill="#94A3B8")

# ============ LEFT ============
x, y = X0, TOP
y = section(d, x, y, CW, "USB 电流采样（PA0–PA6）", "#1D4ED8", size=34)
y = draw_text_card(d, x, y, CW, "换算关系（按本板元件值）",
    "V_ADC = I × 0.01Ω × 100 = I × 1 V/A\nI[A] = V_ADC[V] = ADC_raw × 3.3 / 4095\n1 LSB ≈ 0.806mA；1.45A 限流 ≈ 1.45V（raw ≈ 1799）",
    color="#1D4ED8", fill="#EFF6FF", outline="#BFDBFE", size=27, line_h=40, title_size=30)
y += 26

d.text((x, y), "ADC 引脚 ↔ USB 端口（注意顺序是反的）", font=font(27, "semibold"), fill=INK)
y += 44
y = table(d, x, y, CW, ["引脚", "ADC 通道", "USB 端口"], [
    ("PA6", "ADC1_IN6", "USB1"), ("PA5", "ADC1_IN5", "USB2"), ("PA4", "ADC1_IN4", "USB3"),
    ("PA3", "ADC1_IN3", "USB4"), ("PA2", "ADC1_IN2", "USB5"), ("PA1", "ADC1_IN1", "USB6"),
    ("PA0", "ADC1_IN0", "USB7"),
], [340, 600, 1380], size=25, row_h=45, header_h=44) + 24

y = draw_text_card(d, x, y, CW, "别把 ADC 读数再乘 100！",
    "原图蓝字「I = V_sample × 100」里的 V_sample 指 10mΩ 分流器两端电压，不是 ADC 引脚电压。ADC 引脚上已经是放大后的 1V/A；再乘 100 会把电流放大 100 倍。",
    color="#EA580C", fill="#FFF7ED", outline="#FDBA74", size=25, line_h=34, title_size=30)
y += 38

y = section(d, x, y, CW, "端口电压采样（PA7）", "#0369A1", size=34)
y = draw_text_card(d, x, y, CW, "采样路径",
    "74HC4051 选一路 USB 端口电压（分流器之后）→ ADC_V → R52/R53 100k 二分压 → U36 TLV9061 缓冲 → PA7（ADC1_IN7）。",
    color="#0369A1", fill="#F0F9FF", outline="#BAE6FD", size=25, line_h=34, title_size=29,
    extra_text="V端口 = 2 × V_ADC；1 LSB ≈ 1.61mV；5V 端口 → PA7 约 2.5V", extra_size=25)
y += 26

d.text((x, y), "端口选择：PB2:PB0 = S2:S0 = n−1", font=font(27, "semibold"), fill=INK)
y += 44
y = table(d, x, y, CW, ["S2:S0", "通道", "端口"], [
    ("000", "Y0", "USB1"), ("001", "Y1", "USB2"), ("010", "Y2", "USB3"), ("011", "Y3", "USB4"),
    ("100", "Y4", "USB5"), ("101", "Y5", "USB6"), ("110", "Y6", "USB7"), ("111", "Y7", "未连接（上电默认）"),
], [360, 420, 1540], size=25, row_h=42, header_h=42) + 30

# ADC config card
y = draw_bullet_card(d, x, y, CW, "ADC 配置要点", [
    "只用 ADC1，12-bit；IN0–IN7 扫描 8 路；参考电压 = VDDA = 3.3V。",
    "ADC 时钟 ≤ 14MHz：72MHz 下 PCLK2/6 = 12MHz，或 /8 = 9MHz。",
    "采样时间建议 ≥ 55.5 cycles；电流通道有 1k/100nF，PA7 有运放缓冲。",
    "可用 DMA 循环搬运，或轮询；上电先做 ADC 校准。",
], color="#15803D", fill="#F0FDF4", outline="#BBF7D0", size=25, line_h=34, gap=3, title_size=30)
y += 30

# Free pins
y = draw_text_card(d, x, y, CW, "空闲引脚（均未引出）",
    "PC13 / PC14 / PC15 / PB3 / PB4 / PB5 / PB8 / PB14 / PA15，共 9 脚。PC13–15、PB5 非 5V 容忍；PA15/PB3/PB4 默认 JTAG，作 GPIO 要关闭 JTAG（保留 SWD）；PB14 是 SPI2 MISO。TCA9535 的 P07/P17 也未用，但同样未引出。",
    color="#6B7280", size=24, line_h=33, title_size=28)

left_bottom = y

# ============ RIGHT ============
x, y = X1, TOP
y = section(d, x, y, CW, "设计核对清单", "#B91C1C", size=34)
y = issue_card(d, x, y, CW, "高", "74HC4051 控制电平与 5V 上拉",
    "U13 由 5V_USB4-7 供电；5V 时 74HC 的 VIH 约 3.5V，PB0–PB2 的 3.3V 高电平没有保证。R143–R145 是 10k 上拉到 5V，不是下拉；PB0/PB1 非 5V 容忍。",
    "U13 换 74HCT4051PW，R143–R145 改到 3.3V；不要用开漏把 5V 拉到 PB0/PB1。",
    size=23, line_h=32, title_size=27, fix_size=23)
y += 16
y = issue_card(d, x, y, CW, "中高", "SWD 只有测试点",
    "TP1/TP2/TP3 标 DNP，没有排针；烧录/调试前确认焊盘可接触，必要时焊线；接上 NRST 会更稳。",
    "引线到 2.54mm 排针，或在 PCB 上留可焊接测试点。",
    level_color="#EA580C", fill="#FFF7ED", outline="#FDBA74", size=23, line_h=32, title_size=27, fix_size=23)
y += 16
y = issue_card(d, x, y, CW, "中", "VBAT（1 脚）悬空",
    "VBAT 是 VDD 掉电时的备份域供电。建议接 3.3V；悬空不推荐，掉电后 RTC/备份数据无法保持。",
    "飞线/改板把 1 脚接到 3.3V（VBUS_3V3）。",
    level_color="#D97706", fill="#FFFBEB", outline="#FDE68A", size=23, line_h=32, title_size=27, fix_size=23)
y += 16
y = issue_card(d, x, y, CW, "中", "CH340E 的 V3 悬空",
    "CH340E 由 3.3V 供电（VCC=VBUS_3V3），V3（10 脚）标 NC。按 CH340 系列常见接法，3.3V 供电时 V3 应接 VCC；若串口枚举异常，优先核对/飞线这一点。",
    "确认 CH340E 规格书；通常把 10 脚 V3 接到 7 脚 VCC。",
    level_color="#D97706", fill="#FFFBEB", outline="#FDE68A", size=23, line_h=32, title_size=27, fix_size=23)
y += 16
y = issue_card(d, x, y, CW, "中", "PB9 直接驱动背光",
    "BL 直连 J17-8，板内无三极管；请确认屏模块背光电流/是否自带驱动，避免超出 GPIO 能力。",
    "若电流较大，在背光支路加三极管/MOS 管；或确认屏模块自带驱动。",
    level_color="#D97706", fill="#FFFBEB", outline="#FDE68A", size=23, line_h=32, title_size=27, fix_size=23)
y += 16
y = issue_card(d, x, y, CW, "低", "VDD 与 VDDA 不同源",
    "VDD 来自 U4（5V_USB4-7），VDDA 来自 U35（5V_USB1-3）；两路 3.3V 都要正常，且上电/掉电应同步。",
    "上电时同时测 VBUS_3V3 与 32_VDDA；不要只给一路。",
    level_color="#64748B", fill="#F8FAFC", outline="#E2E8F0", size=23, line_h=32, title_size=27, fix_size=23)
y += 16
y = issue_card(d, x, y, CW, "信息", "PA11/PA12 已做按键",
    "STM32 原生 USB 不可用；不要配置 USB 外设。没有 LSE，RTC 只能用 LSI 或 HSE/128。",
    "需要 USB 功能时换方案；RTC 用 LSI/HSE/128 需评估精度。",
    level_color="#64748B", fill="#F8FAFC", outline="#E2E8F0", size=23, line_h=32, title_size=27, fix_size=23)
y += 40

y = section(d, x, y, CW, "当前 CubeMX 工程核对", "#DC2626", size=34)
d.text((x, y), "路径：code/kuss-hub-stm32（CubeMX 6.17.0，LL 库，已生成 build）", font=font(23), fill=MUTED)
y += 40
y = issue_card(d, x, y, CW, "高", "HSE 按 8MHz 生成，实际会跑到 144MHz",
    "板上 U12 是 16MHz，但 .ioc 没有 RCC.HSE_VALUE，CubeMX 按默认 8MHz 生成。main.c 目前是 LL_RCC_PLL_ConfigDomain_SYS(LL_RCC_PLLSOURCE_HSE_DIV_1, LL_RCC_PLL_MUL_9); 16MHz × 9 = 144MHz，超出 72MHz 上限；UART 波特率、ADC 时钟也会跟着错。",
    "RCC 里 HSE=16MHz；PLL 选 HSE/2，×9 → 72MHz；确认 HSE_VALUE=16000000；ADC 预分频 /6 → 12MHz。",
    size=23, line_h=32, title_size=27, fix_size=23)
y += 16
y = issue_card(d, x, y, CW, "高", "I2C 配成了 I2C2（PB10/PB11）",
    "原理图上 PB10/PB11 是 TFT 的 DC/RST；TCA9535 只挂在 I2C1（PB6/PB7）。当前 .ioc：PB10=I2C2_SCL、PB11=I2C2_SDA，PB6/PB7 还没有配置。",
    "关闭 I2C2；启用 I2C1；PB6=SCL、PB7=SDA、AF 开漏；地址 0x20；400kHz（或 100kHz）。",
    size=23, line_h=32, title_size=27, fix_size=23)
y += 16
y = issue_card(d, x, y, CW, "高", "SYS 选了 No Debug，SWD 被关闭",
    "main.c 目前有 LL_GPIO_AF_DisableRemap_SWJ(); —— 这会把 SWD/JTAG 都关掉，烧一次之后调试口就没了。",
    "CubeMX SYS → Debug 选 Serial Wire；重新生成后确认没有 DisableRemap_SWJ 调用；PA13/PA14 保持 SWD。",
    size=23, line_h=32, title_size=27, fix_size=23)
y += 16
y = draw_bullet_card(d, x, y, CW, "另外还要补", [
    "目前只配了 6 个引脚；MX_GPIO_Init 还是空的，按第 2 页表补齐。",
    ".ioc 里 USBFreq=72MHz 是无效的；本板没有 STM32 原生 USB。",
    "RCC.ADCFreqValue=36MHz 也超限；用 ADC 时把 ADC 预分频设为 /6。",
], color="#475569", size=23, line_h=32, gap=2, title_size=27)

right_bottom = y

# ============ BOTTOM: init order (full width) ============
# place under the shorter column? Use full width below max of both if room
bottom_start = max(left_bottom, right_bottom) + 24
print("left_bottom", left_bottom, "right_bottom", right_bottom, "bottom_start", bottom_start)
# If there is enough vertical room, put full-width init order; otherwise skip for now.
if bottom_start < 3170:
    yb = bottom_start
    # draw full-width numbered card with 2 columns of steps? numbered_card is single column; use custom full width
    steps = [
        "时钟：HSE 16MHz，PLL 72MHz，HSE_VALUE=16000000，ADC /6。",
        "SYS/SWD：Serial Wire；不要禁用 SWJ；先确认 SWD 还能连。",
        "安全输出：TFT RST 拉低、CS 拉高、BL 拉低；TCA 输出锁存清零。",
        "I2C1：初始化并探测 0x20；写 P0=0x00、P1=0xFF，再把 config 设为 0x00。",
        "ADC：校准后扫描 IN0–IN7；先把 8 路读稳，再逐个开端口。",
        "逐路开端口：观察电流（1.45A 限流）和端口电压；异常立即关。",
        "最后初始化 USART1/CH340 与 SPI2/TFT；释放屏复位、开背光。",
    ]
    # two-column card, full width
    h = 20 + 44 + 4*42 + 22
    card(d, 100, yb, W-200, h, fill="#F0FDF4", outline="#BBF7D0", accent="#15803D")
    d.text((130, yb+16), "建议初始化顺序", font=font(30, "semibold"), fill=INK)
    for i, s in enumerate(steps):
        col = i // 4
        row = i % 4
        cx = 160 + col * 2350
        cy = yb + 66 + row * 42
        d.ellipse((cx, cy+2, cx+32, cy+34), fill="#15803D")
        d.text((cx+16, cy+18), str(i+1), font=font(19, "semibold"), fill="white", anchor="mm")
        d.text((cx+44, cy+18), s, font=font(23), fill=BODY, anchor="lm")

# ============ BOTTOM: signal chains / clock ============
import math
def arrow(d, x0, y0, x1, y1, color="#475569", width=4, head=14):
    d.line((x0, y0, x1, y1), fill=color, width=width)
    ang = math.atan2(y1-y0, x1-x0)
    p1 = (x1 - head*math.cos(ang-0.45), y1 - head*math.sin(ang-0.45))
    p2 = (x1 - head*math.cos(ang+0.45), y1 - head*math.sin(ang+0.45))
    d.polygon([(x1, y1), p1, p2], fill=color)

DIAG_Y = 2780
DIAG_H = 575
panels = [
    (130, "电流采样链（1 V/A）", "#1D4ED8", [
        ("USBx 5V", "经 SY6280 开关"),
        ("10mΩ", "Rshunt"),
        ("INA180A3", "×100 V/V"),
        ("1k / 100nF", "RC 滤波"),
        ("PA0–PA6", "ADC1_IN0–6"),
    ]),
    (1705, "电压采样链（×2）", "#0369A1", [
        ("USBx_5V", "分流器之后"),
        ("74HC4051", "Y0–Y6"),
        ("100k / 100k", "÷2"),
        ("U36 缓冲", "×1"),
        ("PA7", "ADC1_IN7"),
    ]),
    (3280, "时钟树（HSE 16MHz）", "#6D28D9", [
        ("HSE 16MHz", "U12 晶振"),
        ("÷2", "PLLXTPRE"),
        ("×9", "PLLMUL"),
        ("72MHz", "SYSCLK"),
        ("ADC ÷6", "12MHz；APB1 36"),
    ]),
]
for px, title, color, steps in panels:
    card(d, px, DIAG_Y, 1530, DIAG_H, fill="#FFFFFF", outline="#E2E8F0", accent=color)
    d.text((px+34, DIAG_Y+18), title, font=font(30, "semibold"), fill=INK)
    # boxes
    n = len(steps)
    gap = 26
    bw = (1530 - 68 - gap*(n-1)) / n
    by = DIAG_Y + 150
    bh = 190
    for i, (k, v) in enumerate(steps):
        bx = px + 34 + i*(bw+gap)
        d.rounded_rectangle((bx, by, bx+bw, by+bh), radius=14, fill="#F8FAFC", outline="#CBD5E1", width=2)
        # main text
        fs = 28 if len(k) <= 8 else 23
        d.text((bx+bw/2, by+70), k, font=font(fs, "semibold"), fill=INK, anchor="mm")
        d.text((bx+bw/2, by+120), v, font=font(21), fill=MUTED, anchor="mm")
        if i < n-1:
            arrow(d, bx+bw+4, by+bh/2, bx+bw+gap-6, by+bh/2, color="#64748B", width=4, head=13)
    # extra notes with formulas
    if "电流" in title:
        note = "V_ADC = I × 1V/A；12-bit @3.3V：1 LSB ≈ 0.806mA"
    elif "电压" in title:
        note = "V端口 = 2 × V_ADC；5V 端口 → PA7 约 2.5V；1 LSB ≈ 1.61mV"
    else:
        note = "72MHz 下 ADC 时钟 = 12MHz（≤14MHz）；USB 未使用，可不管 48MHz 分频"
    d.text((px+34, DIAG_Y+DIAG_H-68), note, font=font(22), fill=BODY)

# footer
d.line((100, 3410, W-100, 3410), fill="#CBD5E1", width=2)
d.text((100, 3425), "公式依据：10mΩ 分流 + INA180A3 (100 V/V)、R52/R53 100k 二分压、U36 缓冲、12-bit ADC @ VDDA 3.3V｜工程核对针对 code/kuss-hub-stm32", font=font(21), fill=MUTED)
d.text((W-360, 3425), "2026-12-21", font=font(21), fill=MUTED)

canvas.save(OUT, optimize=True)
print("saved", OUT)
