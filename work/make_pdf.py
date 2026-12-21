# -*- coding: utf-8 -*-
from PIL import Image
import os

BASE = "/Users/renletao/M5Stack/kuss-hub/STM32引脚分析"
files = [
    "01_原理图标注_MCU页.png",
    "02_引脚分配速查表.png",
    "03_使用说明_接口与IO扩展.png",
    "04_使用说明_ADC与工程核对.png",
]
pages = [Image.open(os.path.join(BASE, f)).convert("RGB") for f in files]
out = os.path.join(BASE, "STM32F103C8T6_引脚功能标注与使用说明.pdf")
pages[0].save(out, "PDF", save_all=True, append_images=pages[1:], resolution=300.0,
              title="STM32F103C8T6 引脚功能标注与使用说明",
              author="DSH analysis",
              subject="USB3.0 HUB Power Meter / kuss-hub",
              keywords="STM32F103C8T6,引脚,原理图,USB HUB,ADC,TCA9535,74HC4051",
              quality=95)
print("saved", out, os.path.getsize(out))
