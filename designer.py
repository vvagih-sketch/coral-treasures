"""
designer.py - creates coral/ocean themed visual overlays and quote cards for Instagram Reels (1080x1920).
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")

# Coral & Ocean color palette
OCEAN_DEEP = (10, 34, 64)
OCEAN_LIGHT = (20, 70, 110)
CORAL_ACCENT = (255, 111, 97)
GOLD = (244, 208, 63)
BODY = (240, 244, 248)
MUTED = (160, 185, 210)


def font(name, size):
    path = os.path.join(FONTS, name)
    if os.path.exists(path):
        return ImageFont.truetype(path, size)
    for p in [r"C:\Windows\Fonts\georgia.ttf", r"C:\Windows\Fonts\arial.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def head(size=72):
    return font("Georgia.ttf", size)


def body(size=36, weight=400):
    return font("Arial.ttf", size)


def glass_card(img, box, tint=CORAL_ACCENT):
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    d.rounded_rectangle(box, radius=32, fill=(15, 45, 75, 180), outline=tint + (120,), width=3)
    img.paste(Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB"))


def wrap(text, font_obj, max_w):
    words = text.split()
    lines, current = [], []
    for w in words:
        test = " ".join(current + [w])
        if font_obj.getlength(test) <= max_w:
            current.append(w)
        else:
            if current:
                lines.append(" ".join(current))
            current = [w]
    if current:
        lines.append(" ".join(current))
    return lines
