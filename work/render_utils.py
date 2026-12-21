# -*- coding: utf-8 -*-
from PIL import Image, ImageDraw, ImageFont
import math

PINGFANG = "/System/Library/AssetsV2/com_apple_MobileAsset_Font7/3419f2a427639ad8c8e139149a287865a90fa17e.asset/AssetData/PingFang.ttc"
MENLO = "/System/Library/Fonts/Menlo.ttc"

# Cached fonts
_fonts = {}
def font(size, weight="regular", mono=False):
    key = (size, weight, mono)
    if key in _fonts:
        return _fonts[key]
    if mono:
        # Menlo Regular/Bold. Menlo.ttc has 4 faces; index 0 regular, 1 bold.
        idx = 1 if weight in ("semibold", "bold", "medium") else 0
        f = ImageFont.truetype(MENLO, size, index=idx)
    else:
        idx = {"regular": 3, "medium": 7, "semibold": 11, "bold": 11, "light": 15}[weight]
        f = ImageFont.truetype(PINGFANG, size, index=idx)
    _fonts[key] = f
    return f

def textlength(draw, s, f):
    return draw.textlength(s, font=f)

def wrap_text(draw, text, f, max_width):
    """Greedy wrapping for mixed CJK/Latin text, keeping words where possible."""
    if not text:
        return [""]
    # Tokenise: runs of ASCII word chars stay together, CJK chars break individually.
    tokens = []
    buf = ""
    for ch in text:
        if ch == "\n":
            if buf:
                tokens.append(buf); buf = ""
            tokens.append("\n")
            continue
        if ord(ch) < 128 and (ch.isalnum() or ch in "_.:+-/%()[]{}#=<>@!?,'\"*&|~`$^"):
            buf += ch
        else:
            if buf:
                tokens.append(buf); buf = ""
            tokens.append(ch)
    if buf:
        tokens.append(buf)
    lines = []
    line = ""
    for tok in tokens:
        if tok == "\n":
            lines.append(line); line = ""
            continue
        cand = line + tok
        if draw.textlength(cand, font=f) <= max_width or not line:
            line = cand
        else:
            lines.append(line.rstrip())
            line = tok.lstrip() if tok.strip() else ""
    if line or not lines:
        lines.append(line.rstrip())
    return lines

def draw_text_block(draw, xy, text, f, fill, max_width=None, line_gap=1.25, align="left"):
    x, y = xy
    if max_width is None:
        draw.text((x, y), text, font=f, fill=fill)
        return y + f.size * line_gap
    lines = wrap_text(draw, text, f, max_width)
    line_h = int(f.size * line_gap)
    for ln in lines:
        w = draw.textlength(ln, font=f)
        if align == "center":
            draw.text((x + (max_width - w) / 2, y), ln, font=f, fill=fill)
        elif align == "right":
            draw.text((x + max_width - w, y), ln, font=f, fill=fill)
        else:
            draw.text((x, y), ln, font=f, fill=fill)
        y += line_h
    return y

def rounded_rect(draw, box, radius, fill=None, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)

def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def rgba(hexcolor, alpha=255):
    r, g, b = hex_rgb(hexcolor)
    return (r, g, b, alpha)

def badge(draw, center, label, fill, text_color="white", r=16, f=None):
    x, y = center
    draw.ellipse((x-r, y-r, x+r, y+r), fill=fill)
    if f is None:
        f = font(int(r*1.25), "semibold")
    bbox = draw.textbbox((0, 0), label, font=f)
    tw, th = bbox[2]-bbox[0], bbox[3]-bbox[1]
    draw.text((x - tw/2 - bbox[0], y - th/2 - bbox[1]), label, font=f, fill=text_color)

def dashed_rect(draw, box, color, width=4, dash=12, gap=8):
    x0, y0, x1, y1 = box
    # top/bottom
    for y in (y0, y1):
        x = x0
        while x < x1:
            draw.line((x, y, min(x+dash, x1), y), fill=color, width=width)
            x += dash + gap
    for x in (x0, x1):
        y = y0
        while y < y1:
            draw.line((x, y, x, min(y+dash, y1)), fill=color, width=width)
            y += dash + gap
