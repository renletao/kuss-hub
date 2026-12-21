# -*- coding: utf-8 -*-
from PIL import Image, ImageDraw
from render_utils import *
from notes_helpers import *

OUT = "/Users/renletao/M5Stack/kuss-hub/STM32引脚分析/03_使用说明_接口与IO扩展.png"
W, H = 4960, 3508
X0, X1, CW = 100, 2540, 2320
TOP = 265

canvas = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(canvas)

# header
d.rectangle((0, 0, W, 215), fill=NAVY)
d.text((100, 28), "使用说明（一）：板载接口与 I/O 扩展", font=font(60, "semibold"), fill="white")
d.text((102, 122), "先确认哪些引脚已经引出、哪些只在板上；所有网络均按原图核对", font=font(28), fill="#C7D2E2")
d.text((W-330, 42), "第 3 / 4 页", font=font(25), fill="#94A3B8")

# ============ LEFT ============
x, y = X0, TOP
y = draw_bullet_card(d, x, y, CW, "一句话结论", [
    "U11 = STM32F103C8T6（LQFP48，64KB Flash / 20KB RAM），HSE 16MHz，3.3V。",
    "板上没有通用 GPIO 排针；9 个空闲脚（PC13–15、PB3–5、PB8、PB14、PA15）全部未连接、未引出。",
    "能直接用的板载接口：J17 TFT、TP1/TP2 SWD、K1–K3、USART1→CH340E、I2C1→TCA9535。",
    "调板主通道：SWD + 串口 + I2C。",
], color="#1D4ED8", fill="#EFF6FF", outline="#BFDBFE", size=26, line_h=35, gap=5, title_size=32)
y += 34

y = section(d, x, y, CW, "可直接使用的板载接口", "#15803D", size=34)
y = table(d, x, y, CW, ["接口", "MCU 引脚", "说明"], [
    ("J17 TFT", "PB13 / PB15 / PB12 / PB10 / PB11 / PB9", "8P 2.54mm，只写"),
    ("SWD", "PA13 / PA14", "TP1 / TP2，DNP，无排针"),
    ("按键", "PA8 / PA11 / PA12", "K1–K3，低有效"),
    ("串口", "PA9 / PA10", "CH340E，3.3V，无流控"),
    ("I2C", "PB6 / PB7", "TCA9535，地址 0x20"),
    ("ADC", "PA0–PA7", "7 路电流 + 1 路电压"),
    ("模拟开关", "PB0–PB2", "74HC4051 选择"),
], [270, 980, 1070], size=24, row_h=50, header_h=48) + 36

y = section(d, x, y, CW, "J17 TFT 8P（2.54mm）", "#B91C1C", size=34)
y = table(d, x, y, CW, ["脚", "网络", "MCU", "说明"], [
    ("1", "GND", "—", "地"),
    ("2", "VBUS_3V3", "—", "3.3V 输出（C47 10uF 去耦）"),
    ("3", "SPI2_SCK", "PB13", "SPI2 默认映射，无需重映射"),
    ("4", "SPI2_SDA", "PB15", "实际是 SPI2_MOSI"),
    ("5", "RST", "PB11", "屏复位，不是 MCU NRST"),
    ("6", "DC", "PB10", "命令 / 数据选择"),
    ("7", "SPI2_CS", "PB12", "建议 GPIO 软件片选"),
    ("8", "BL", "PB9", "背光直连，板内无三极管"),
], [80, 300, 180, 1760], size=24, row_h=46, header_h=44) + 12
d.text((x, y), "SPI2 只发不收：PB14（MISO）未连接；CS 由软件控制。", font=font(23), fill=MUTED)
y += 44

y = draw_bullet_card(d, x, y, CW, "SWD / 按键 / 串口", [
    "SWD：PA13=SWDIO（TP1）、PA14=SWCLK（TP2）、TP3=GND；原理图标 DNP，没有标准排针。",
    "按键：PA8=K1、PA11=K2、PA12=K3；10k 上拉 + 100nF；低有效，可用 EXTI8/11/12。",
    "串口：PA9=TX→CH340E RXD、PA10=RX←CH340E TXD；3.3V 电平，无 CTS/RTS。",
], color="#7E22CE", size=26, line_h=35, gap=4, title_size=32)

# ============ RIGHT ============
x, y = X1, TOP
y = section(d, x, y, CW, "I2C1 + TCA9535（端口电源 / 指示灯）", "#0E7490", size=34)
d.text((x, y), "PB6=SCL，PB7=SDA；R47/R48 4.7k 上拉到 3.3V；7-bit 地址 0x20（A2=A1=A0=0）。", font=font(24), fill=BODY)
y += 40
d.text((x, y), "INT 未连接 → 只能轮询；不要等中断。", font=font(24), fill=BODY)
y += 50
y = table(d, x, y, CW, ["TCA 端口", "网络", "作用", "有效电平"], [
    ("P00–P06", "VUSB1–7_5V_CTL", "SY6280 EN（端口 1–7）", "高 = 开"),
    ("P10–P16", "D13–D19", "绿色状态 LED", "低 = 亮"),
    ("P07 / P17", "—", "未使用", "—"),
], [280, 560, 1000, 480], size=24, row_h=50, header_h=48) + 26
d.text((x, y), "寄存器（TCA9535）", font=font(26, "semibold"), fill=INK)
y += 42
y = table(d, x, y, CW, ["寄存器", "用途"], [
    ("0x00 / 0x01", "输入端口 0 / 1"),
    ("0x02 / 0x03", "输出端口 0 / 1"),
    ("0x06 / 0x07", "配置 0 / 1（0=输出，1=输入）"),
], [520, 1800], size=24, row_h=44, header_h=42) + 26
y = numbered_card(d, x, y, CW, "建议初始化顺序（避免上电误开端口）", [
    "先写输出锁存：P0=0x00（端口全关），P1=0xFF（灯全灭）。",
    "再写配置：config0/config1=0x00，把 P0/P1 设为输出。",
    "开端口 n：P0 的 bit(n-1) 置 1；点亮灯：P1 的 bit(n-1) 清 0。",
    "每个 SY6280 有 10k EN 下拉；TCA 复位默认输入，上电端口是关的。",
], color="#0E7490", size=25, line_h=34, title_size=29)
y += 26
y = draw_text_card(d, x, y, CW, "不要配成 I2C2！",
    "PB10/PB11 在本板是 TFT 的 DC/RST，不是 I2C；TCA9535 只挂在 I2C1（PB6/PB7）。把 PB10/PB11 配成 I2C2，TCA 不会响应，屏幕也会失控。",
    color="#EA580C", fill="#FFF7ED", outline="#FDBA74", size=26, line_h=35, title_size=30)
y += 30

y = draw_bullet_card(d, x, y, CW, "SPI2 / TFT 控制要点", [
    "SPI2 默认映射：PB13=SCK、PB15=MOSI、PB14=MISO（NC）、PB12=NSS；CS 建议用 GPIO 软件片选。",
    "DC=PB10、RST=PB11、BL=PB9；J17 引脚顺序见左栏。",
    "SPI 通常 8-bit、MSB-first；模式和最高时钟按屏模块规格书设置。",
    "RST 是屏复位：上电保持低再拉高；BL 直连 PB9，注意背光电流。",
], color="#B91C1C", size=26, line_h=35, gap=4)
y += 30

y = draw_bullet_card(d, x, y, CW, "时钟 / 复位 / 启动", [
    "HSE：U12 16MHz（9pF）+ C5/C6 8pF 接 PD0/PD1；HSE_VALUE 必须设 16000000。",
    "PLL：HSE/2 × 9 = 72MHz；当前工程按 8MHz 生成，是 144MHz，必须改。",
    "NRST：R51 10k 上拉、C46 100nF、K4 按键；SWD 烧录可接 NRST。",
    "BOOT0：R49 10k 下拉 → 主 Flash 启动；没有 ISP 跳线，烧录走 SWD。",
], color="#6D28D9", size=26, line_h=35, gap=4)
right_bottom = y
print("right_bottom", right_bottom)

# ---------------- bottom board interface diagram ----------------
DIAG_Y = 1970
DIAG_H = 1330
card(d, 100, DIAG_Y, W-200, DIAG_H, fill="#F8FAFC", outline="#E2E8F0")
d.text((132, DIAG_Y+18), "板级接口关系图", font=font(38, "semibold"), fill=NAVY)
d.text((134, DIAG_Y+72), "只画与 STM32 相关的接口；详细连线见第 1 页原图标注。", font=font(24), fill=MUTED)

def arrow(d, x0, y0, x1, y1, color="#475569", width=4, head=16):
    d.line((x0, y0, x1, y1), fill=color, width=width)
    import math
    ang = math.atan2(y1-y0, x1-x0)
    p1 = (x1 - head*math.cos(ang-0.45), y1 - head*math.sin(ang-0.45))
    p2 = (x1 - head*math.cos(ang+0.45), y1 - head*math.sin(ang+0.45))
    d.polygon([(x1, y1), p1, p2], fill=color)

mcu_x0, mcu_x1 = 1850, 3110
mcu_y0, mcu_y1 = 2140, 3175
card(d, mcu_x0, mcu_y0, mcu_x1-mcu_x0, mcu_y1-mcu_y0, fill=NAVY, outline="#0B1F3A")
d.text(((mcu_x0+mcu_x1)/2, mcu_y0+48), "STM32F103C8T6", font=font(42, "semibold"), fill="white", anchor="mm")
d.text(((mcu_x0+mcu_x1)/2, mcu_y0+104), "U11 · LQFP48 · 16MHz · 3.3V", font=font(24), fill="#C7D2E2", anchor="mm")
d.line((mcu_x0+60, mcu_y0+140, mcu_x1-60, mcu_y0+140), fill="#334155", width=2)
left_lines = [
    ("TFT", "PB9–PB13, PB15"),
    ("USART1", "PA9 / PA10"),
    ("KEY1–3", "PA8 / PA11 / PA12"),
    ("I2C1", "PB6 / PB7"),
]
right_lines = [
    ("ADC1", "PA0–PA7"),
    ("MUX", "PB0–PB2"),
    ("SWD", "PA13 / PA14"),
    ("PWR", "VDD / VDDA / VBAT"),
]
for i, (k, v) in enumerate(left_lines):
    yy = mcu_y0 + 200 + i*105
    d.text((mcu_x0+60, yy), k, font=font(25, "semibold"), fill="#93C5FD")
    d.text((mcu_x0+60, yy+38), v, font=font(23), fill="#E2E8F0")
for i, (k, v) in enumerate(right_lines):
    yy = mcu_y0 + 200 + i*105
    d.text((mcu_x0+650, yy), k, font=font(25, "semibold"), fill="#93C5FD")
    d.text((mcu_x0+650, yy+38), v, font=font(23), fill="#E2E8F0")

# boxes left
left_boxes = [
    ("J17 TFT 8P", "SPI2 + GPIO", "SCK PB13 · MOSI PB15 · CS PB12", "DC PB10 · RST PB11 · BL PB9", "#B91C1C", 2110),
    ("CH340E", "USB-UART", "USART1：PA9 TX → RXD；PA10 RX ← TXD", "3.3V，无流控", "#15803D", 2380),
    ("TCA9535", "I2C I/O 扩展", "I2C1：PB6 SCL / PB7 SDA，地址 0x20", "P0→7 路电源开关；P1→状态 LED", "#0E7490", 2650),
    ("K1 / K2 / K3", "按键输入", "PA8 / PA11 / PA12", "低有效；10k 上拉 + 100nF", "#C2410C", 2920),
]
for title, sub, l1, l2, color, by in left_boxes:
    card(d, 140, by, 1380, 220, fill="#FFFFFF", outline="#CBD5E1", accent=color)
    d.text((176, by+20), title, font=font(30, "semibold"), fill=INK)
    d.text((176+ d.textlength(title, font=font(30, "semibold")) + 18, by+28), sub, font=font(22), fill=MUTED)
    d.text((176, by+78), l1, font=font(23), fill=BODY)
    d.text((176, by+122), l2, font=font(23), fill=BODY)
    arrow(d, 1520, by+110, 1842, by+110, color="#475569", width=4)

# boxes right
right_boxes = [
    ("7 × INA180A3", "电流采样", "PA0–PA6 → ADC1_IN0–IN6", "I = V_ADC × 1A/V；10mΩ × 100", "#1D4ED8", 2110),
    ("74HC4051", "端口电压选择", "PB0–PB2 → S0–S2；PA7 → ADC1_IN7", "V端口 = 2 × V_ADC", "#0F766E", 2380),
    ("SWD", "调试接口", "PA13 SWDIO / PA14 SWCLK", "TP1 / TP2 / TP3，标 DNP，无排针", "#7E22CE", 2650),
    ("电源", "VDD / VDDA / VBAT", "VDD=VBUS_3V3（U4，5V_USB4-7）", "VDDA=32_VDDA（U35，5V_USB1-3）；VBAT NC", "#334155", 2920),
]
for title, sub, l1, l2, color, by in right_boxes:
    card(d, 3440, by, 1380, 220, fill="#FFFFFF", outline="#CBD5E1", accent=color)
    d.text((3476, by+20), title, font=font(30, "semibold"), fill=INK)
    d.text((3476+ d.textlength(title, font=font(30, "semibold")) + 18, by+28), sub, font=font(22), fill=MUTED)
    d.text((3476, by+78), l1, font=font(23), fill=BODY)
    d.text((3476, by+122), l2, font=font(23), fill=BODY)
    arrow(d, 3440, by+110, 3118, by+110, color="#475569", width=4)

d.text((132, DIAG_Y+DIAG_H-44), "注：本图只表示主要信号/控制关系；电源去耦、上拉电阻、USB HUB 等未展开。", font=font(22), fill=MUTED)

# footer
d.line((100, 3410, W-100, 3410), fill="#CBD5E1", width=2)
d.text((100, 3425), "来源：USB3.0_HUB_Power Meter_SCH_PDF.pdf（第 4 页 MCU、第 5 页 Sample）｜详细引脚表见第 2 页", font=font(22), fill=MUTED)
d.text((W-360, 3425), "2026-12-21", font=font(22), fill=MUTED)

canvas.save(OUT, optimize=True)
print("saved", OUT, "left bottom", y)
