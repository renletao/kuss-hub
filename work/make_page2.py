# -*- coding: utf-8 -*-
from PIL import Image, ImageDraw
import os
from render_utils import *
from pin_data import PINS, CATEGORIES, STATUS_COLORS, LEGEND_ORDER

OUT_PNG = "/Users/renletao/M5Stack/kuss-hub/STM32引脚分析/02_引脚分配速查表.png"
W, H = 4960, 3508
NAVY = "#0B1F3A"

canvas = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(canvas)

# header
d.rectangle((0, 0, W, 220), fill=NAVY)
d.text((100, 30), "STM32F103C8T6 引脚分配速查表", font=font(62, "semibold"), fill="white")
d.text((103, 122), "U11 · LQFP48 · 按原图网络整理 · 已用 28 / SWD 2 / 电源 8 / 空闲 9 / VBAT 待接 1", font=font(27), fill="#C7D2E2")
pills = [
    ("HSE = 16 MHz", "#1E3A5F"),
    ("ADC 12 bit · VDDA 3.3 V", "#1E3A5F"),
    ("I = V_ADC × 1 A/V", "#0B3B36"),
    ("V端口 = 2 × V_ADC", "#0B3B36"),
]
px, py = 3270, 36
for i, (txt, bg) in enumerate(pills):
    f = font(24, "medium")
    tw = d.textlength(txt, font=f)
    if i == 2:
        px = 3270; py = 112
    if i == 3:
        px = 3270 + 620
    d.rounded_rectangle((px, py, px + tw + 38, py + 46), radius=23, fill=bg)
    d.text((px + 19, py + 8), txt, font=f, fill="#E8F0FA")
    px += tw + 62

# table
x0 = 130
top = 255
cols = [
    ("引脚", 92),
    ("引脚名", 205),
    ("原理图网络", 325),
    ("功能 / 连接对象", 835),
    ("方向", 150),
    ("状态", 180),
    ("使用要点 / 注意事项", 2893),
]
# fit table width
table_w = sum(w for _, w in cols)
assert table_w == 4680, table_w
row_h = 60
head_h = 64
body = [p for p in PINS]

# table background
d.rounded_rectangle((x0-2, top-2, x0+table_w+2, top+head_h+row_h*48+2), radius=14, fill="white", outline="#CBD5E1", width=2)
d.rounded_rectangle((x0, top, x0+table_w, top+head_h), radius=0, fill="#16263D")
# header text
xx = x0
hf = font(25, "semibold")
for title, cw in cols:
    if title == "引脚":
        d.text((xx+cw/2, top+head_h/2), title, font=hf, fill="#F8FAFC", anchor="mm")
    else:
        d.text((xx+16, top+head_h/2), title, font=hf, fill="#F8FAFC", anchor="lm")
    xx += cw
# vertical separators header
xx = x0
for _, cw in cols[:-1]:
    xx += cw
    d.line((xx, top, xx, top+head_h), fill="#334155", width=2)

# rows
for i, p in enumerate(body):
    y0 = top + head_h + i*row_h
    y1 = y0 + row_h
    # alternate background
    if i % 2 == 0:
        d.rectangle((x0, y0, x0+table_w, y1), fill="#FFFFFF")
    else:
        d.rectangle((x0, y0, x0+table_w, y1), fill="#F8FAFC")
    # category tint on pin cell
    cat = CATEGORIES[p["cat"]]
    d.rectangle((x0, y0, x0+cols[0][1], y1), fill=cat["bg"])
    d.rectangle((x0, y0, x0+7, y1), fill=cat["color"])
    # row bottom line
    d.line((x0, y1, x0+table_w, y1), fill="#E2E8F0", width=1)

# vertical separators
xx = x0
for _, cw in cols[:-1]:
    xx += cw
    d.line((xx, top+head_h, xx, top+head_h+row_h*48), fill="#E2E8F0", width=1)

# text
for i, p in enumerate(body):
    y0 = top + head_h + i*row_h
    cy = y0 + row_h/2
    xx = x0
    # pin
    d.text((xx + cols[0][1]/2, cy), str(p["pin"]), font=font(26, "semibold"), fill="#0F172A", anchor="mm")
    xx += cols[0][1]
    # name
    d.text((xx+16, cy), p["name"], font=font(24, "medium", mono=True), fill="#0F172A", anchor="lm")
    xx += cols[1][1]
    # net
    net = p["net"] if p["net"] != "—" else "—"
    d.text((xx+16, cy), net, font=font(22, "regular", mono=True), fill="#334155", anchor="lm")
    xx += cols[2][1]
    # function
    d.text((xx+16, cy), p["func"], font=font(24), fill="#0F172A", anchor="lm")
    xx += cols[3][1]
    # direction
    d.text((xx+16, cy), p["direction"], font=font(23), fill="#334155", anchor="lm")
    xx += cols[4][1]
    # status pill
    st = p["status"]
    bg, fg = STATUS_COLORS[st]
    sf = font(21, "medium")
    tw = d.textlength(st, font=sf)
    pill_w = tw + 28
    pill_x = xx + (cols[5][1] - pill_w)/2
    d.rounded_rectangle((pill_x, cy-17, pill_x+pill_w, cy+17), radius=17, fill=bg)
    d.text((pill_x+pill_w/2, cy), st, font=sf, fill=fg, anchor="mm")
    xx += cols[5][1]
    # notes
    d.text((xx+16, cy), p["notes"], font=font(23), fill="#334155", anchor="lm")

# table outer border
d.rounded_rectangle((x0-2, top-2, x0+table_w+2, top+head_h+row_h*48+2), radius=14, outline="#CBD5E1", width=2)

# ---------------- legend ----------------
legend_top = top + head_h + row_h*48 + 34
d.text((x0+4, legend_top), "颜色图例", font=font(26, "semibold"), fill=NAVY)
legend_items = [
    ("adc", "电流采样 ADC"), ("voltage", "端口电压 ADC"), ("key", "按键"),
    ("uart", "串口 USART1"), ("swd", "SWD 调试"), ("mux", "模拟开关控制"),
    ("i2c", "I2C1"), ("tft", "TFT / SPI2"), ("clock", "时钟 HSE"),
    ("system", "复位/启动"), ("power", "电源/地"), ("vbat", "VBAT 待接"), ("free", "空闲/未引出"),
]
lf = font(22, "regular")
col_w = 640
rows = 2
per_row = 7
for idx, (cat, label) in enumerate(legend_items):
    r = idx // per_row
    c = idx % per_row
    lx = x0 + 4 + c * col_w
    ly = legend_top + 50 + r * 48
    d.rounded_rectangle((lx, ly, lx+28, ly+28), radius=7, fill=CATEGORIES[cat]["bg"], outline=CATEGORIES[cat]["color"], width=2)
    d.text((lx+38, ly+13), label, font=lf, fill="#334155", anchor="lm")

# footer
d.line((x0, 3410, x0+table_w, 3410), fill="#CBD5E1", width=2)
d.text((x0, 3425), "可直接使用：J17 TFT（SCK/MOSI/CS/DC/RST/BL）· TP1/TP2 SWD（DNP）· K1–K3 按键 · USART1→CH340E · I2C1→TCA9535", font=font(21), fill="#64748B")
d.text((x0+table_w-190, 3425), "第 2 / 4 页", font=font(21), fill="#64748B")

canvas.save(OUT_PNG, optimize=True)
print("saved", OUT_PNG)
