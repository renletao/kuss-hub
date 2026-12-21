# -*- coding: utf-8 -*-
from render_utils import *

NAVY = "#0B1F3A"
INK = "#0F172A"
BODY = "#334155"
MUTED = "#64748B"

def section(d, x, y, w, title, color="#1D4ED8", size=36):
    d.rectangle((x, y+8, x+10, y+size+10), fill=color)
    d.text((x+28, y), title, font=font(size, "semibold"), fill=NAVY)
    d.line((x, y+size+26, x+w, y+size+26), fill="#E2E8F0", width=2)
    return y + size + 44

def card(d, x, y, w, h, fill="#F8FAFC", outline="#E2E8F0", accent=None):
    d.rounded_rectangle((x, y, x+w, y+h), radius=20, fill=fill, outline=outline, width=2)
    if accent:
        d.rounded_rectangle((x, y, x+11, y+h), radius=6, fill=accent)

def card_height_bullets(d, title, items, w, size=28, line_h=38, gap=8, pad_top=20, pad_bottom=22, title_h=44, extra=0):
    total = pad_top + title_h + extra + pad_bottom
    inner = w - 60
    f = font(size)
    for item in items:
        n = len(wrap_text(d, item, f, inner-28))
        total += n * line_h + gap
    return total

def draw_bullet_card(d, x, y, w, title, items, color="#1D4ED8", fill="#F8FAFC", outline="#E2E8F0",
                     size=28, line_h=38, gap=8, title_size=30, dot=None, extra=None, pad_bottom=22):
    f = font(size)
    lines = [len(wrap_text(d, s, f, w-60-28)) for s in items]
    h = 20 + 44 + pad_bottom + sum(n*line_h + gap for n in lines)
    if extra:
        h += extra[0]
    card(d, x, y, w, h, fill=fill, outline=outline, accent=color)
    d.text((x+30, y+16), title, font=font(title_size, "semibold"), fill=INK)
    yy = y + 20 + 44
    if extra:
        yy = draw_text_block(d, (x+30, yy), extra[1], font(size-1), BODY, max_width=w-60, line_gap=(line_h-2)/(size-1))
        yy += 8
    dot = dot or color
    for item in items:
        d.ellipse((x+32, yy+11, x+42, yy+21), fill=dot)
        yy = draw_text_block(d, (x+58, yy), item, f, BODY, max_width=w-60-28, line_gap=line_h/size)
        yy += gap
    return y + h

def draw_text_card(d, x, y, w, title, text, color="#1D4ED8", fill="#F8FAFC", outline="#E2E8F0",
                   size=28, line_h=38, title_size=30, pad_bottom=22, extra_text=None, extra_size=None):
    f = font(size)
    n = len(wrap_text(d, text, f, w-60))
    h = 20 + 44 + n*line_h + pad_bottom
    if extra_text:
        ef = font(extra_size or size-1)
        ne = len(wrap_text(d, extra_text, ef, w-60))
        h += 10 + ne * (extra_size or size-1) * 1.35
    card(d, x, y, w, h, fill=fill, outline=outline, accent=color)
    d.text((x+30, y+16), title, font=font(title_size, "semibold"), fill=INK)
    yy = draw_text_block(d, (x+30, y+20+44), text, f, BODY, max_width=w-60, line_gap=line_h/size)
    if extra_text:
        yy += 10
        draw_text_block(d, (x+30, yy), extra_text, ef, BODY, max_width=w-60, line_gap=(extra_size or size-1)*1.35/(extra_size or size-1))
    return y + h

def table(d, x, y, w, headers, rows, col_widths, header_bg="#E2E8F0", size=24, row_h=50, header_h=48, zebra=True):
    f = font(size)
    hf = font(size-1, "semibold")
    d.rectangle((x, y, x+w, y+header_h), fill=header_bg)
    xx = x
    for h, cw in zip(headers, col_widths):
        d.text((xx+14, y+header_h/2), h, font=hf, fill="#334155", anchor="lm")
        xx += cw
    yy = y + header_h
    for i, row in enumerate(rows):
        fill = "#FFFFFF" if (i % 2 == 0 or not zebra) else "#F8FAFC"
        d.rectangle((x, yy, x+w, yy+row_h), fill=fill)
        d.line((x, yy+row_h, x+w, yy+row_h), fill="#E2E8F0", width=1)
        xx = x
        for val, cw in zip(row, col_widths):
            d.text((xx+14, yy+row_h/2), str(val), font=f, fill=BODY, anchor="lm")
            xx += cw
        yy += row_h
    d.rounded_rectangle((x, y, x+w, yy), radius=8, outline="#CBD5E1", width=2)
    return yy

def issue_card(d, x, y, w, level, title, body, fix, level_color="#DC2626", fill="#FEF2F2", outline="#FECACA",
               size=26, line_h=35, title_size=29, fix_size=None):
    f = font(size)
    ff = font(fix_size or size)
    # calculate
    body_lines = len(wrap_text(d, body, f, w-60))
    fix_lines = len(wrap_text(d, "修：" + fix, ff, w-60))
    h = 20 + 44 + body_lines*line_h + 8 + fix_lines*((fix_size or size)*1.35) + 22
    card(d, x, y, w, h, fill=fill, outline=outline, accent=level_color)
    # level pill + title
    pf = font(21, "semibold")
    tw = d.textlength(level, font=pf)
    pw = tw + 30
    d.rounded_rectangle((x+30, y+18, x+30+pw, y+49), radius=16, fill=level_color)
    d.text((x+30+pw/2, y+33), level, font=pf, fill="white", anchor="mm")
    d.text((x+30+pw+16, y+18), title, font=font(title_size, "semibold"), fill=INK)
    yy = draw_text_block(d, (x+30, y+62), body, f, BODY, max_width=w-60, line_gap=line_h/size)
    yy += 8
    draw_text_block(d, (x+30, yy), "修：" + fix, ff, "#7C2D12", max_width=w-60, line_gap=((fix_size or size)*1.35)/(fix_size or size))
    return y + h

def numbered_card(d, x, y, w, title, steps, color="#15803D", fill="#F8FAFC", outline="#E2E8F0",
                  size=28, line_h=38, title_size=30):
    f = font(size)
    lines = [len(wrap_text(d, s, f, w-60-38)) for s in steps]
    h = 20 + 44 + sum(n*line_h + 10 for n in lines) + 12
    card(d, x, y, w, h, fill=fill, outline=outline, accent=color)
    d.text((x+30, y+16), title, font=font(title_size, "semibold"), fill=INK)
    yy = y + 20 + 44
    for i, s in enumerate(steps, 1):
        d.ellipse((x+30, yy+3, x+64, yy+37), fill=color)
        d.text((x+47, yy+20), str(i), font=font(21, "semibold"), fill="white", anchor="mm")
        yy = draw_text_block(d, (x+78, yy), s, f, BODY, max_width=w-60-38, line_gap=line_h/size)
        yy += 10
    return y + h
