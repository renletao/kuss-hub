# -*- coding: utf-8 -*-
from PIL import Image, ImageDraw
import json, os
from render_utils import *
from pin_data import CATEGORIES

SRC = "/tmp/sch_pages/mcu450-4.png"
OUT_PNG = "/Users/renletao/M5Stack/kuss-hub/STM32引脚分析/01_原理图标注_MCU页.png"

W, H = 4960, 3508
CROP = (300, 250, 7350, 4250)          # 450-dpi pixel crop of page 4
IMG_H = 2620
S = IMG_H / (CROP[3] - CROP[1])
IMG_W = (CROP[2] - CROP[0]) * S
IMG_X = (W - IMG_W) / 2
IMG_Y = 265

def mx(x):  # PDF pt -> canvas px
    return (x * 6.25 - CROP[0]) * S + IMG_X

def my(y):
    return (y * 6.25 - CROP[1]) * S + IMG_Y

def box_pts(x0, y0, x1, y1):
    return (mx(x0), my(y0), mx(x1), my(y1))

# Load source and crop
src = Image.open(SRC).convert("RGB")
crop = src.crop(CROP).resize((round(IMG_W), IMG_H), Image.LANCZOS)

canvas = Image.new("RGB", (W, H), "#FFFFFF")
canvas.paste(crop, (round(IMG_X), round(IMG_Y)))
d = ImageDraw.Draw(canvas)

# ---------------- header ----------------
NAVY = "#0B1F3A"
d.rectangle((0, 0, W, 240), fill=NAVY)
d.text((100, 32), "STM32F103C8T6 引脚功能标注", font=font(70, "semibold"), fill="white")
d.text((104, 128), "U11 · LQFP48 · 64KB Flash / 20KB RAM · 原理图 MCU 页（第 4 页）· HSE 16 MHz", font=font(29), fill="#C7D2E2")

# pills on the right
pill_f = font(25, "medium")
pills = [
    ("HSE 16 MHz · 非 8 MHz", "#1E3A5F"),
    ("VDDA 3.3 V（独立 LDO）", "#1E3A5F"),
    ("SWD 仅 TP1 / TP2（DNP）", "#5B2A0A"),
    ("I2C1 = PB6 / PB7 · 0x20", "#0B3B36"),
]
px = 3150
py = 42
for i, (txt, bg) in enumerate(pills):
    tw = d.textlength(txt, font=pill_f)
    if i == 2:
        px = 3150; py = 132
    if i == 3:
        px = 3150 + 820
    draw_w = int(tw + 40)
    d.rounded_rectangle((px, py, px + draw_w, py + 48), radius=24, fill=bg)
    d.text((px + 20, py + 8), txt, font=pill_f, fill="#E8F0FA")
    px += draw_w + 24

# ---------------- annotation overlay ----------------
overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
od = ImageDraw.Draw(overlay)

def annotate_box(x0, y0, x1, y1, cat, pad=0, radius=16, width=5):
    c = CATEGORIES[cat]["color"]
    box = box_pts(x0, y0, x1, y1)
    box = (box[0]-pad*S*6.25, box[1]-pad*S*6.25, box[2]+pad*S*6.25, box[3]+pad*S*6.25)
    od.rounded_rectangle(box, radius=radius, fill=rgba(c, 26), outline=rgba(c, 230), width=width)

# group 1: current ADC labels (PA0..PA6)
annotate_box(606.5, 212.8, 643.5, 266.2, "adc")
# group 2: PA7 voltage label
annotate_box(580.8, 259.2, 601.8, 267.0, "voltage")
# group 3: keys
annotate_box(588.8, 267.2, 605.7, 274.8, "key")
annotate_box(588.8, 289.2, 605.7, 304.3, "key")
# group 4: UART
annotate_box(572.4, 275.2, 605.0, 288.9, "uart")
# group 5: SWD
annotate_box(584.6, 303.0, 606.0, 318.4, "swd")
# group 6: mux select (MCU side)
annotate_box(426.0, 288.4, 457.0, 311.6, "mux")
# group 7: I2C (MCU side)
annotate_box(426.2, 332.0, 454.0, 347.2, "i2c")
# group 8: TFT labels (MCU side + J17)
annotate_box(426.2, 353.3, 454.2, 405.4, "tft")
annotate_box(184.2, 540.4, 214.0, 585.0, "tft")
# group 9: HSE labels + crystal
annotate_box(426.2, 238.0, 466.0, 254.0, "clock")
annotate_box(124.0, 136.0, 294.0, 212.0, "clock")
# group 10: reset/boot and power labels
annotate_box(426.2, 209.4, 469.5, 232.4, "system")
annotate_box(502.0, 200.0, 541.0, 226.0, "system")
annotate_box(505.5, 398.0, 528.5, 425.5, "system")
# group 11: VBAT warning
annotate_box(504.5, 208.0, 513.0, 225.0, "vbat")

canvas = Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")
d = ImageDraw.Draw(canvas)

# ---------------- numbered badges ----------------
def badge_pt(x, y, label, cat, r=19):
    color = CATEGORIES[cat]["color"]
    badge(d, (mx(x), my(y)), str(label), color, r=r, f=font(22, "semibold"))

a = {
    1: (646.5, 213.5, "adc"), 2: (604.2, 260.2, "voltage"), 3: (607.6, 267.4, "key"),
    4: (607.4, 274.8, "uart"), 5: (608.6, 303.8, "swd"), 6: (422.0, 289.2, "mux"),
    7: (422.0, 332.4, "i2c"), 8: (422.0, 354.4, "tft"), 9: (422.0, 239.4, "clock"),
    10: (422.0, 210.8, "system"),
}
for n, (x, y, cat) in a.items():
    badge_pt(x, y, n, cat)
# VBAT warning badge
badge(d, (mx(499.5), my(204.5)), "!", "#B45309", r=20, f=font(28, "semibold"))
# destination markers
for n, x, y, cat in [
    (4, 967.0, 421.0, "uart"),
    (6, 1110.0, 198.0, "mux"),
    (7, 913.0, 522.0, "i2c"),
    (8, 118.0, 524.0, "tft"),
    (9, 119.0, 139.0, "clock"),
    (10, 700.0, 129.0, "system"),
]:
    badge(d, (mx(x), my(y)), str(n), CATEGORIES[cat]["color"], r=16, f=font(19, "semibold"))

# ---------------- legend ----------------
LEGEND_ITEMS = [
    ("1", "adc", "电流采样", "PA0–PA6 → ADC1_IN0–6", "PA0=USB7 … PA6=USB1；I = V_ADC × 1 A/V"),
    ("2", "voltage", "端口电压", "PA7 → ADC1_IN7", "V端口 = 2 × V_ADC；U36 缓冲输出"),
    ("3", "key", "按键", "PA8 / PA11 / PA12 → KEY1–3", "低有效；10k 上拉 + 100nF 硬件消抖"),
    ("4", "uart", "串口", "PA9 TX / PA10 RX → USART1", "接 CH340E；3.3V；无流控；PB10/11 不是 I2C"),
    ("5", "swd", "SWD 调试", "PA13 SWDIO / PA14 SWCLK", "仅测试点 TP1/TP2，原理图标 DNP；无排针"),
    ("6", "mux", "模拟开关", "PB0–PB2 → 74HC4051 S0–S2", "R143–R145 上拉到 5V；注意电平与 PB0/PB1 耐压"),
    ("7", "i2c", "I2C1", "PB6 SCL / PB7 SDA → TCA9535", "地址 0x20；4.7k 上拉；INT 未接"),
    ("8", "tft", "TFT / SPI2", "PB9–PB13、PB15 → J17", "只写屏，无 MISO；PB10/11 是 DC/RST"),
    ("9", "clock", "HSE 时钟", "PD0 / PD1 → 16MHz 晶振", "U12 16MHz；HSE_VALUE = 16000000"),
    ("10", "system", "系统 / 电源", "NRST / BOOT0 / VDD / VDDA", "VDD=VBUS_3V3；VDDA=32_VDDA；VBAT 未接"),
    ("11", "vbat", "VBAT 注意", "1 脚 VBAT 原理图悬空", "建议接 3.3V；悬空不推荐，掉电后无法保持"),
    ("12", "free", "空闲 / 未引出", "PC13–15 / PB3–5 / PB8 / PB14 / PA15", "共 9 脚；未连接、未引出，需飞线"),
]
d.text((100, 2905), "分组图例（彩色框 / 编号对应原图）", font=font(34, "semibold"), fill=NAVY)
start_x, start_y = 100, 2965
col_w, row_h = 1580, 96
for i, (num, cat, title, l1, l2) in enumerate(LEGEND_ITEMS):
    col = i % 3
    row = i // 3
    x = start_x + col * col_w
    y = start_y + row * row_h
    color = CATEGORIES[cat]["color"]
    if num == "!":
        badge(d, (x+26, y+32), "!", color, r=22, f=font(28, "semibold"))
    else:
        badge(d, (x+26, y+32), num, color, r=22, f=font(23, "semibold"))
    d.text((x+62, y+4), title, font=font(28, "semibold"), fill="#0F172A")
    d.text((x+62, y+43), l1, font=font(23), fill="#334155")
    d.text((x+62, y+73), l2, font=font(20), fill="#64748B")

# footer
d.line((100, 3405, W-100, 3405), fill="#CBD5E1", width=2)
d.text((100, 3420), "来源：USB3.0_HUB_Power Meter_SCH_PDF.pdf（第 4 页 MCU）｜网络名按原图提取｜设计核对与固件配置见后续页", font=font(22), fill="#64748B")
d.text((W-470, 3420), "第 1 / 4 页", font=font(22), fill="#64748B")
d.text((W-280, 3420), "2026-12-21", font=font(22), fill="#64748B")

canvas.save(OUT_PNG, optimize=True)
print("saved", OUT_PNG, canvas.size)
