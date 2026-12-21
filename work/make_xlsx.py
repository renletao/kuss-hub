# -*- coding: utf-8 -*-
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.page import PageMargins
from pin_data import PINS, CATEGORIES, STATUS_COLORS

OUT = "/Users/renletao/M5Stack/kuss-hub/STM32引脚分析/STM32F103C8T6_引脚分配表.xlsx"

# ---------- styles ----------
NAVY = "0B1F3A"
WHITE = "FFFFFF"
INK = "0F172A"
BODY = "334155"
MUTED = "64748B"
GRID = "CBD5E1"
LIGHT = "F8FAFC"
HEAD_BG = "1E293B"
FONT_NAME = "PingFang SC"

thin_side = Side(style="thin", color="E2E8F0")
border_all = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

def fill(hexcolor):
    hexcolor = hexcolor.lstrip("#")
    if len(hexcolor) == 6:
        hexcolor = "FF" + hexcolor
    return PatternFill("solid", fgColor=hexcolor)

def font(size=10.5, bold=False, color=INK, name=FONT_NAME, italic=False):
    color = color.lstrip("#")
    if len(color) == 6:
        color = "FF" + color
    return Font(name=name, size=size, bold=bold, color=color, italic=italic)

def align(wrap=True, horizontal="left", vertical="center"):
    return Alignment(wrap_text=wrap, horizontal=horizontal, vertical=vertical)

def set_widths(ws, widths):
    for col, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(col)].width = w

def merge_title(ws, ncols, title, subtitle):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncols)
    c = ws.cell(row=1, column=1, value=title)
    c.font = font(18, True, WHITE)
    c.fill = fill(NAVY)
    c.alignment = align(False, "left", "center")
    ws.row_dimensions[1].height = 42
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncols)
    c = ws.cell(row=2, column=1, value=subtitle)
    c.font = font(10, False, "C7D2E2")
    c.fill = fill(NAVY)
    c.alignment = align(True, "left", "center")
    ws.row_dimensions[2].height = 30
    for col in range(1, ncols+1):
        ws.cell(row=1, column=col).fill = fill(NAVY)
        ws.cell(row=2, column=col).fill = fill(NAVY)

def section_row(ws, row, ncols, text, color="1D4ED8", height=26):
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
    c = ws.cell(row=row, column=1, value=text)
    c.font = font(12, True, WHITE)
    c.fill = fill(color)
    c.alignment = align(False, "left", "center")
    for col in range(1, ncols+1):
        ws.cell(row=row, column=col).fill = fill(color)
    ws.row_dimensions[row].height = height

def table_header(ws, row, headers, height=28, color="E2E8F0", text_color="334155"):
    for i, h in enumerate(headers, start=1):
        c = ws.cell(row=row, column=i, value=h)
        c.font = font(10.5, True, text_color)
        c.fill = fill(color)
        c.alignment = align(True, "center", "center")
        c.border = border_all
    ws.row_dimensions[row].height = height

def data_row(ws, row, values, height=32, fills=None, bold_first=False):
    for i, v in enumerate(values, start=1):
        c = ws.cell(row=row, column=i, value=v)
        c.font = font(10.5, bold_first and i == 1, BODY)
        c.alignment = align(True, "left", "center")
        c.border = border_all
        if fills and fills.get(i):
            c.fill = fill(fills[i])
    ws.row_dimensions[row].height = height

wb = Workbook()

# ================= Sheet 1: pin allocation =================
ws = wb.active
ws.title = "01 引脚分配"
ws.sheet_properties.tabColor = "1D4ED8"
widths = [8, 13, 18, 34, 10, 35, 9, 78, 17]
set_widths(ws, widths)
merge_title(ws, 9, "STM32F103C8T6 引脚分配表（U11 · LQFP48）",
            "来源：USB3.0_HUB_Power Meter_SCH_PDF.pdf 第 4 页 MCU｜已用 28 / SWD 2 / 电源 8 / 空闲 9 / VBAT 待接 1｜可按状态、功能分组筛选")
headers = ["引脚", "引脚名", "原理图网络", "功能 / 连接对象", "方向", "推荐配置", "状态", "使用要点 / 注意事项", "功能分组"]
table_header(ws, 3, headers, height=32, color=HEAD_BG, text_color="F8FAFC")
start = 4
for idx, p in enumerate(PINS):
    r = start + idx
    cat_label = CATEGORIES[p["cat"]]["label"]
    pin_fill = CATEGORIES[p["cat"]]["bg"]
    st_bg, st_fg = STATUS_COLORS[p["status"]]
    vals = [p["pin"], p["name"], p["net"], p["func"], p["direction"], p["config"], p["status"], p["notes"], cat_label]
    data_row(ws, r, vals, height=46, fills={1: pin_fill, 2: pin_fill, 7: st_bg})
    # status text color and category text color
    ws.cell(row=r, column=7).font = font(10, True, st_fg)
    ws.cell(row=r, column=2).font = font(10.5, True, INK)
    ws.cell(row=r, column=1).alignment = align(False, "center", "center")
    ws.cell(row=r, column=7).alignment = align(False, "center", "center")
    # force status fill (data_row applied)
    ws.cell(row=r, column=7).fill = fill(st_bg)
    ws.cell(row=r, column=9).font = font(9.5, False, MUTED)

# note under table
nr = start + len(PINS) + 1
ws.merge_cells(start_row=nr, start_column=1, end_row=nr, end_column=9)
c = ws.cell(row=nr, column=1, value="备注：VBAT 原理图悬空，建议接 3.3V；PB0/PB1 被 R143/R144 上拉到 5V 且非 5V 容忍；I2C1 为 PB6/PB7（不是 I2C2/PB10/PB11）。详细核对见“03 设计核对”“04 CubeMX核对”。")
c.font = font(9.5, False, MUTED)
c.alignment = align(True, "left", "center")
ws.row_dimensions[nr].height = 34

ws.auto_filter.ref = f"A3:I{start + len(PINS) - 1}"
ws.freeze_panes = "A4"
ws.auto_filter.ref = f"A3:I{start + len(PINS) - 1}"
ws.print_title_rows = "1:3"
ws.page_setup.orientation = "landscape"
ws.page_setup.fitToWidth = 1
ws.page_setup.fitToHeight = 0
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.page_margins = PageMargins(left=0.3, right=0.3, top=0.4, bottom=0.4)

# ================= Sheet 2: interfaces and formulas =================
ws = wb.create_sheet("02 接口与公式")
ws.sheet_properties.tabColor = "0E7490"
set_widths(ws, [23, 34, 78, 34])
merge_title(ws, 4, "接口与公式（按本板元件值）", "J17 TFT、SWD、按键、USART1/CH340E、I2C1/TCA9535、ADC 电流/电压、时钟与电源")

r = 4
section_row(ws, r, 4, "一、可直接使用的板载接口", "15803D"); r += 1
table_header(ws, r, ["接口", "MCU 引脚", "说明", "备注"]); r += 1
for vals in [
    ["J17 TFT", "PB13/PB15/PB12/PB10/PB11/PB9", "8P 2.54mm，只写；SPI2 + GPIO", "无 MISO，BL 直连"],
    ["SWD", "PA13/PA14", "TP1/TP2/TP3，原理图标 DNP", "无排针"],
    ["按键", "PA8/PA11/PA12", "K1/K2/K3，低有效", "10k 上拉 + 100nF"],
    ["串口", "PA9/PA10", "USART1 ↔ CH340E，3.3V", "无流控"],
    ["I2C", "PB6/PB7", "I2C1 ↔ TCA9535，地址 0x20", "INT 未接，需轮询"],
    ["ADC", "PA0–PA7", "7 路电流 + 1 路端口电压", "ADC1_IN0–IN7"],
    ["模拟开关", "PB0–PB2", "74HC4051 S0–S2", "5V 上拉，注意电平"],
]:
    data_row(ws, r, vals, height=28); r += 1
r += 1

section_row(ws, r, 4, "二、J17 TFT 8P（2.54mm）", "B91C1C"); r += 1
table_header(ws, r, ["脚", "网络", "MCU", "说明"]); r += 1
for vals in [
    ["1", "GND", "—", "地"], ["2", "VBUS_3V3", "—", "3.3V 输出（C47 10uF 去耦）"],
    ["3", "SPI2_SCK", "PB13", "SPI2 默认映射，无需重映射"], ["4", "SPI2_SDA", "PB15", "实际是 SPI2_MOSI"],
    ["5", "RST", "PB11", "屏复位，不是 MCU NRST"], ["6", "DC", "PB10", "命令 / 数据选择"],
    ["7", "SPI2_CS", "PB12", "建议 GPIO 软件片选"], ["8", "BL", "PB9", "背光直连，板内无三极管"],
]:
    data_row(ws, r, vals, height=26); r += 1
r += 1

section_row(ws, r, 4, "三、I2C1 + TCA9535（端口电源 / 指示灯）", "0E7490"); r += 1
table_header(ws, r, ["TCA 端口", "网络", "作用", "有效电平"]); r += 1
for vals in [
    ["P00–P06", "VUSB1–7_5V_CTL", "SY6280 EN（端口 1–7）", "高 = 开"],
    ["P10–P16", "D13–D19", "绿色状态 LED", "低 = 亮"],
    ["P07 / P17", "—", "未使用", "—"],
]:
    data_row(ws, r, vals, height=26); r += 1
r += 1
table_header(ws, r, ["寄存器", "用途", "说明", ""])
ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=4)
r += 1
for vals in [
    ["0x00 / 0x01", "输入端口 0 / 1", "—"],
    ["0x02 / 0x03", "输出端口 0 / 1", "—"],
    ["0x06 / 0x07", "配置 0 / 1", "0=输出，1=输入"],
]:
    data_row(ws, r, vals, height=26)
    ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=4)
    r += 1
for text in [
    "地址：A2=A1=A0=0 → 7-bit 0x20；I2C1 上拉 R47/R48 4.7k 到 3.3V；INT 未接。",
    "初始化顺序：先写输出锁存 P0=0x00、P1=0xFF；再写 config0/config1=0x00；最后开端口/点灯。",
    "开端口 n：P0 的 bit(n-1)=1；点亮 LED：P1 的 bit(n-1)=0。SY6280 的 EN 有 10k 下拉，复位默认关。",
]:
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=4)
    c = ws.cell(row=r, column=1, value=text)
    c.font = font(10.5, False, BODY); c.alignment = align(True, "left", "center"); c.fill = fill(LIGHT)
    c.border = border_all
    ws.row_dimensions[r].height = 28
    r += 1
r += 1

section_row(ws, r, 4, "四、USB 电流采样（PA0–PA6）", "1D4ED8"); r += 1
for text in [
    "元件：10mΩ 分流器 R69 等 + INA180A3（100 V/V）；输出经 1k/100nF 到 ADC。",
    "V_ADC = I × 0.01Ω × 100 = I × 1 V/A；I[A] = V_ADC[V] = ADC_raw × 3.3 / 4095。",
    "12-bit、VDDA=3.3V：1 LSB ≈ 0.806mA；1.45A 限流 ≈ 1.45V（raw ≈ 1799）。",
    "注意：原图「I = V_sample × 100」中的 V_sample 是分流器两端电压，不是 ADC 引脚电压；ADC 读数不要再乘 100。",
]:
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=4)
    c = ws.cell(row=r, column=1, value=text)
    c.font = font(10.5, False, BODY); c.alignment = align(True, "left", "center")
    c.border = border_all
    ws.row_dimensions[r].height = 26
    r += 1
table_header(ws, r, ["ADC 引脚", "ADC 通道", "USB 端口", "备注"]); r += 1
for vals in [
    ["PA6", "ADC1_IN6", "USB1", ""], ["PA5", "ADC1_IN5", "USB2", ""],
    ["PA4", "ADC1_IN4", "USB3", ""], ["PA3", "ADC1_IN3", "USB4", ""],
    ["PA2", "ADC1_IN2", "USB5", ""], ["PA1", "ADC1_IN1", "USB6", ""],
    ["PA0", "ADC1_IN0", "USB7", "顺序反"],
]:
    data_row(ws, r, vals, height=24); r += 1
r += 1

section_row(ws, r, 4, "五、端口电压采样（PA7）", "0369A1"); r += 1
for text in [
    "路径：USB1_5V..USB7_5V → 74HC4051（Y0–Y6）→ ADC_V → R52/R53 100k 二分压 → U36 TLV9061 缓冲 → PA7（ADC1_IN7）。",
    "V端口 = 2 × V_ADC；1 LSB ≈ 1.61mV；5V 端口 → PA7 约 2.5V。",
    "选择：PB2:PB0 = S2:S0 = n−1；111 选 Y7（未连接）。上电默认被 5V 上拉为 111，固件必须主动设置。",
]:
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=4)
    c = ws.cell(row=r, column=1, value=text)
    c.font = font(10.5, False, BODY); c.alignment = align(True, "left", "center"); c.border = border_all
    ws.row_dimensions[r].height = 26
    r += 1
table_header(ws, r, ["S2:S0", "通道", "端口", "说明"]); r += 1
for vals in [
    ["000", "Y0", "USB1", ""], ["001", "Y1", "USB2", ""], ["010", "Y2", "USB3", ""], ["011", "Y3", "USB4", ""],
    ["100", "Y4", "USB5", ""], ["101", "Y5", "USB6", ""], ["110", "Y6", "USB7", ""], ["111", "Y7", "未连接", "上电默认"],
]:
    data_row(ws, r, vals, height=24); r += 1
r += 1

section_row(ws, r, 4, "六、时钟 / 复位 / 启动 / 电源 / ADC 配置", "6D28D9"); r += 1
for text in [
    "HSE：U12 16MHz（9pF）+ C5/C6 8pF 接 PD0/PD1；HSE_VALUE 必须设 16000000。",
    "PLL：HSE/2 × 9 = 72MHz；APB1 36MHz、APB2 72MHz；ADC 时钟用 PCLK2/6 = 12MHz（≤14MHz）。",
    "NRST：R51 10k 上拉、C46 100nF、K4 按键；BOOT0：R49 10k 下拉 → 主 Flash 启动；无 ISP 跳线，烧录走 SWD。",
    "VDD=VBUS_3V3（U4 TPS54302，5V_USB4-7→3.3V）；VDDA=32_VDDA（U35 XC6206P332，5V_USB1-3→3.3V）；两路不同源，都要正常。",
    "VBAT（1 脚）原理图悬空；建议接 3.3V；悬空不推荐，VDD 掉电后 RTC/备份数据无法保持。",
    "ADC1 12-bit，IN0–IN7；采样时间建议 ≥55.5 cycles；上电先校准；可用 DMA 或轮询。",
]:
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=4)
    c = ws.cell(row=r, column=1, value=text)
    c.font = font(10.5, False, BODY); c.alignment = align(True, "left", "center"); c.border = border_all
    ws.row_dimensions[r].height = 30
    r += 1

ws.freeze_panes = "A4"
ws.page_setup.orientation = "landscape"
ws.page_setup.fitToWidth = 1
ws.page_setup.fitToHeight = 0
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.page_margins = PageMargins(left=0.3, right=0.3, top=0.4, bottom=0.4)

# ================= Sheet 3: design review =================
ws = wb.create_sheet("03 设计核对")
ws.sheet_properties.tabColor = "DC2626"
set_widths(ws, [10, 28, 62, 46, 52])
merge_title(ws, 5, "设计核对清单（与 STM32 使用相关）", "按风险级别排列；详细说明见 PDF 第 4 页")
table_header(ws, 3, ["级别", "位置 / 网络", "问题", "影响", "建议"], height=30, color=HEAD_BG, text_color="F8FAFC")
rows = [
    ["高", "PB0–PB2 / 74HC4051", "U13 由 5V_USB4-7 供电；5V 时 74HC 的 VIH 约 3.5V，3.3V GPIO 高电平没有保证。R143–R145 是 10k 上拉到 5V，不是下拉；PB0/PB1 非 5V 容忍。", "高电平可能识别不可靠；高阻/开漏时 PB0/PB1 被拉到 5V，超规格。", "U13 换 74HCT4051PW；R143–R145 改到 3.3V；不要用开漏把 5V 拉到 PB0/PB1；必要时加电平转换。"],
    ["中高", "SWD / TP1–TP3", "TP1/TP2/TP3 标 DNP，没有标准排针。", "首次烧录/调试接入不便；无法在线调试时排查困难。", "确认焊盘可接触；必要时焊线到 2.54mm 排针；接上 NRST 更稳。"],
    ["中", "VBAT（1 脚）", "原理图悬空。", "VDD 掉电后 RTC/备份数据无法保持；悬空不推荐。", "接 3.3V（VBUS_3V3）。"],
    ["中", "CH340E / V3（10 脚）", "CH340E 由 3.3V 供电（VCC=VBUS_3V3），V3 标 NC。按 CH340 系列常见接法，3.3V 供电时 V3 应接 VCC。", "USB 串口可能无法枚举/工作。", "核对 CH340E 规格书；通常把 10 脚 V3 接到 7 脚 VCC；如串口异常优先检查。"],
    ["中", "PB9 / J17-8 BL", "背光直连，板内无三极管。", "若屏模块背光电流大，可能超 GPIO 能力。", "确认屏模块规格/是否自带驱动；必要时加三极管/MOS 管。"],
    ["低", "VDD / VDDA", "VDD 来自 U4（5V_USB4-7），VDDA 来自 U35（5V_USB1-3），不同源。", "只给一路或上电不同步时 MCU/ADC 可能异常。", "上电同时测 VBUS_3V3 与 32_VDDA；不要只给一路。"],
    ["信息", "PA11/PA12", "已用于 KEY2/KEY3；PA11/PA12 是 USB_DM/DP。", "STM32 原生 USB 不可用；没有 LSE，RTC 只能用 LSI 或 HSE/128。", "不要配置 USB 外设；需要 USB 时换方案；RTC 用 LSI/HSE/128 需评估精度。"],
]
r = 4
level_colors = {"高": ("FEE2E2", "991B1B"), "中高": ("FFEDD5", "9A3412"), "中": ("FEF3C7", "92400E"), "低": ("F1F5F9", "334155"), "信息": ("F1F5F9", "475569")}
for row in rows:
    for i, v in enumerate(row, start=1):
        c = ws.cell(row=r, column=i, value=v)
        c.font = font(10.5, i == 1, BODY)
        c.alignment = align(True, "left", "center")
        c.border = border_all
        if i == 1:
            bg, fg = level_colors[v]
            c.fill = fill(bg); c.font = font(10.5, True, fg); c.alignment = align(False, "center", "center")
    ws.row_dimensions[r].height = 58
    r += 1

# ================= Sheet 4: CubeMX audit =================
ws = wb.create_sheet("04 CubeMX核对")
ws.sheet_properties.tabColor = "EA580C"
set_widths(ws, [10, 24, 62, 44, 58])
merge_title(ws, 5, "当前 CubeMX 工程核对（code/kuss-hub-stm32）", "CubeMX 6.17.0 · LL 库 · 已生成 build；以下 3 项为必须先改")
table_header(ws, 3, ["优先级", "项目", "现状", "影响", "修正"], height=30, color=HEAD_BG, text_color="F8FAFC")
rows = [
    ["高", "HSE / PLL 时钟", "板上 U12 是 16MHz，但 .ioc 没有 RCC.HSE_VALUE，CubeMX 按默认 8MHz 生成；CMakeLists/编译命令里也是 -DHSE_VALUE=8000000。main.c 目前为 LL_RCC_PLL_ConfigDomain_SYS(LL_RCC_PLLSOURCE_HSE_DIV_1, LL_RCC_PLL_MUL_9)。", "16MHz × 9 = 144MHz，超出 STM32F103 的 72MHz 上限；UART 波特率、ADC 时钟、延时都会错。", "RCC 里 HSE=16MHz；PLL 选 HSE/2，×9 → 72MHz；确认 HSE_VALUE=16000000；ADC 预分频 /6 → 12MHz。"],
    ["高", "I2C 外设选择", ".ioc：PB10=I2C2_SCL、PB11=I2C2_SDA；PB6/PB7 未配置。", "PB10/PB11 实际是 TFT 的 DC/RST；TCA9535 挂在 I2C1（PB6/PB7），不会响应，屏幕也失控。", "关闭 I2C2；启用 I2C1；PB6=SCL、PB7=SDA、AF 开漏；地址 0x20；400kHz（或 100kHz）。"],
    ["高", "SYS Debug", "SYS 选了 No Debug，main.c 有 LL_GPIO_AF_DisableRemap_SWJ();。", "SWD/JTAG 都被关闭，烧一次之后调试口就没了。", "SYS → Serial Wire；重新生成后确认没有 DisableRemap_SWJ 调用；PA13/PA14 保持 SWD。"],
    ["中", "GPIO 配置", "目前只配置了 PD0/PD1/PB10/PB11 等少量引脚；MX_GPIO_Init 还是空的。", "TFT/按键/I2C/ADC 等都不工作。", "按“01 引脚分配”补齐所有使用引脚；先配安全输出，再配外设。"],
    ["中", "USB 时钟", ".ioc 里 RCC.USBFreq_Value=72000000。", "本板没有 STM32 原生 USB（PA11/PA12 做按键），该值无效。", "不要启用 USB 外设；如保留配置，确认不影响其他时钟。"],
    ["中", "ADC 时钟", ".ioc 里 RCC.ADCFreqValue=36000000。", "ADC 时钟 >14MHz，超规格。", "ADC 预分频 /6 → 12MHz（72MHz 下）；配置 ADC 时确认。"],
]
r = 4
for row in rows:
    for i, v in enumerate(row, start=1):
        c = ws.cell(row=r, column=i, value=v)
        c.font = font(10.5, i == 1, BODY)
        c.alignment = align(True, "left", "center")
        c.border = border_all
        if i == 1:
            bg, fg = level_colors[v]
            c.fill = fill(bg); c.font = font(10.5, True, fg); c.alignment = align(False, "center", "center")
    ws.row_dimensions[r].height = 68
    r += 1
# extra note
r += 1
ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=5)
c = ws.cell(row=r, column=1, value="建议：在 CubeMX 里改完上述配置并重新生成后，先确认 SystemClock_Config 的 PLL 源为 HSE_DIV_2、I2C 为 I2C1、SWD 未被关闭，再编译烧录。不要直接在生成代码上改 pins，否则下次生成会被覆盖。")
c.font = font(10.5, False, "7C2D12"); c.fill = fill("FFF7ED"); c.alignment = align(True, "left", "center"); c.border = border_all
ws.row_dimensions[r].height = 44

# ================= Sheet 5: availability =================
ws = wb.create_sheet("05 可用性与空闲")
ws.sheet_properties.tabColor = "6B7280"
set_widths(ws, [26, 30, 60, 38])
merge_title(ws, 4, "可用性与空闲引脚", "先看哪些能用、哪些要飞线；统计与“01 引脚分配”一致")
r = 4
section_row(ws, r, 4, "一、可直接使用的板载接口", "15803D"); r += 1
table_header(ws, r, ["接口", "MCU 引脚", "说明", "备注"]); r += 1
for vals in [
    ["J17 TFT", "PB13/PB15/PB12/PB10/PB11/PB9", "SPI2 只写 + GPIO", "8P 2.54mm"],
    ["SWD", "PA13/PA14", "TP1/TP2/TP3", "DNP，无排针"],
    ["按键", "PA8/PA11/PA12", "K1/K2/K3，低有效", "10k+100nF"],
    ["串口", "PA9/PA10", "USART1 ↔ CH340E", "3.3V，无流控"],
    ["I2C", "PB6/PB7", "I2C1 ↔ TCA9535 0x20", "4.7k 上拉"],
]:
    data_row(ws, r, vals, height=26); r += 1
r += 1
section_row(ws, r, 4, "二、空闲引脚（均未连接、未引出）", "6B7280"); r += 1
table_header(ws, r, ["引脚", "特殊功能", "可用性说明", "5V 容忍"]); r += 1
for vals in [
    ["PC13", "RTC/GPIO", "未引出；无 LSE 晶振", "否"],
    ["PC14", "OSC32_IN/GPIO", "未引出；无 LSE 晶振", "否"],
    ["PC15", "OSC32_OUT/GPIO", "未引出；无 LSE 晶振", "否"],
    ["PB3", "JTAG JTDO / SWO", "未引出；作 GPIO 需关闭 JTAG（保留 SWD）", "是"],
    ["PB4", "JTAG NJTRST / GPIO", "未引出；作 GPIO 需关闭 JTAG（保留 SWD）", "是"],
    ["PB5", "GPIO / SPI1_MOSI", "未引出", "否"],
    ["PB8", "GPIO", "未引出", "是"],
    ["PB14", "SPI2_MISO", "未引出；屏幕只写不读，MISO 未用", "是"],
    ["PA15", "JTAG JTDI / GPIO", "未引出；作 GPIO 需关闭 JTAG（保留 SWD）", "是"],
]:
    data_row(ws, r, vals, height=26); r += 1
r += 1
section_row(ws, r, 4, "三、统计与扩展限制", "334155"); r += 1
for text in [
    "48 脚统计：已用 28、SWD 2、电源 8、空闲 9、VBAT 待接 1。",
    "没有通用 GPIO 排针；空闲 9 脚全部未引出，需要飞线；没有 SWD 排针/JTAG 排针。",
    "TCA9535 还有 P07/P17 未用，但同样未引出；INT 未接。",
    "PA11/PA12 已用作 KEY2/KEY3 → STM32 原生 USB 不可用；没有 LSE，RTC 只能用 LSI 或 HSE/128。",
    "扩展建议：需要额外 I/O 时优先考虑 TCA9535 的 P07/P17 或重新设计扩展排针；不要占用 PA13/PA14（SWD）。",
]:
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=4)
    c = ws.cell(row=r, column=1, value=text)
    c.font = font(10.5, False, BODY); c.alignment = align(True, "left", "center"); c.border = border_all
    ws.row_dimensions[r].height = 28
    r += 1

# print settings for other sheets
for ws in wb.worksheets[1:]:
    ws.freeze_panes = "A4"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_margins = PageMargins(left=0.3, right=0.3, top=0.4, bottom=0.4)

wb.properties.title = "STM32F103C8T6 引脚分配表"
wb.properties.subject = "USB3.0 HUB Power Meter / kuss-hub"
wb.properties.creator = "DSH analysis"
wb.save(OUT)
print("saved", OUT)
