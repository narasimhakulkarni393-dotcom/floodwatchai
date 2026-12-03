"""Render frontend/static/og-image.png (1200x630) with Pillow. Run: python scripts/make_og_image.py"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
W, H = 1200, 630
img = Image.new("RGB", (W, H), "#F7F5F0")
d = ImageDraw.Draw(img)


def font(size, bold=False):
    for name in (["seguisb.ttf", "georgiab.ttf"] if bold else ["segoeui.ttf", "georgia.ttf"]) + ["DejaVuSans.ttf"]:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


# Water bands (solid colours, no gradient)
for i, (y, c) in enumerate([(470, "#174E4B"), (505, "#1F6662"), (545, "#2A7F7A")]):
    pts = [(x, y + (14 - i * 3) * ((x // 75) % 2 * 2 - 1)) for x in range(0, W + 75, 75)]
    d.polygon(pts + [(W, H), (0, H)], fill=c)
# Rain
for i in range(40):
    x, y = 990 + (i * 97) % 190, 40 + (i * 53) % 380
    d.line([(x, y), (x - 6, y + 22)], fill="#5B8F8B", width=3)
# Logo drop
d.rounded_rectangle([80, 80, 160, 160], 18, fill="#1F4D3A")
d.polygon([(120, 94), (96, 132), (144, 132)], fill="#FFFFFF")
d.ellipse([96, 112, 144, 150], fill="#FFFFFF")
d.text((185, 92), "FloodWatch Karnataka", font=font(52, True), fill="#1F2328")
d.text((80, 205), "Know before the water rises.", font=font(68, True), fill="#1F4D3A")
d.text((80, 300), "Live flood risk for all 31 districts · free email alerts", font=font(34), fill="#5B6168")
d.text((80, 350), "In English and Kannada", font=font(30), fill="#5B6168")
out = ROOT / "frontend" / "static" / "og-image.png"
img.save(out, optimize=True)
print(out, out.stat().st_size)
