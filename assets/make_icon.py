"""Generate a mod icon (SVG + PNG) in the repo's house style.

The style is the one assets/icon.png already uses: dark navy field, thin gold rule inset from the
edge, and a two-line bold wordmark in off-white. This script exists because the second line's
width depends on the glyphs — "AWU" is 3 characters but "AWSU" is 4, and at the original 304px
that line renders ~929px wide, which overflows the 924px-wide rule. So rather than hardcoding a
size, measure the actual font and pick the largest size that still fits the target width.

    python assets/make_icon.py TFW AWSU icon-awsu

Emits <name>.svg and <name>.png (1024x1024, RGB) next to this script.
"""
import sys

from PIL import Image, ImageDraw, ImageFont

SIZE = 1024
INSET = 50            # rule offset from the canvas edge
RULE = 5              # rule stroke width
SIDE_MARGIN = 62      # clear space between the rule and the widest line
BG = (27, 37, 56)
GOLD = (200, 154, 71)
INK = (236, 230, 216)
FONT_PATH = r"C:\Windows\Fonts\arialbd.ttf"
FONT_SVG = "Arial, Helvetica, sans-serif"

line1, line2, name = sys.argv[1], sys.argv[2], sys.argv[3]
lines = [line1, line2]
max_width = SIZE - 2 * INSET - 2 * SIDE_MARGIN

# Largest size at which the widest line still fits inside the rule.
for pt in range(400, 40, -1):
    font = ImageFont.truetype(FONT_PATH, pt)
    widths = [font.getbbox(t)[2] - font.getbbox(t)[0] for t in lines]
    if max(widths) <= max_width:
        break

# Cap height off a real capital-letter bbox, so the block is centred on the glyphs rather than on
# the font's ascent/descent (which includes space for descenders neither line uses).
top, bottom = font.getbbox(line1)[1], font.getbbox(line1)[3]
cap = bottom - top
gap = round(cap * 0.45)                      # matches the original icon's line spacing ratio
block = cap * 2 + gap
base1 = round((SIZE - block) / 2) + cap
base2 = base1 + cap + gap

# Lines keep their natural spacing and are simply centred. Tracking the short line out to match
# the long one was tried and looks worse — at this point size equalising "TFW" with "AWSU" needs
# ~0.44em of tracking, which breaks it into three loose letters and reads badly as a thumbnail.
# Ragged line widths are normal for a stacked acronym; loss of the wordmark isn't.
img = Image.new("RGB", (SIZE, SIZE), BG)
d = ImageDraw.Draw(img)
d.rectangle([INSET, INSET, SIZE - INSET, SIZE - INSET], outline=GOLD, width=RULE)
for text, baseline in ((line1, base1), (line2, base2)):
    d.text((SIZE // 2, baseline), text, font=font, fill=INK, anchor="ms")
img.save(f"assets/{name}.png")

svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}" viewBox="0 0 {SIZE} {SIZE}">
  <rect width="{SIZE}" height="{SIZE}" fill="rgb{BG}"/>
  <rect x="{INSET}" y="{INSET}" width="{SIZE - 2 * INSET}" height="{SIZE - 2 * INSET}"
        fill="none" stroke="rgb{GOLD}" stroke-width="{RULE}"/>
  <text x="{SIZE // 2}" y="{base1}" font-family="{FONT_SVG}" font-weight="bold" font-size="{pt}" fill="rgb{INK}" text-anchor="middle">{line1}</text>
  <text x="{SIZE // 2}" y="{base2}" font-family="{FONT_SVG}" font-weight="bold" font-size="{pt}" fill="rgb{INK}" text-anchor="middle">{line2}</text>
</svg>
"""
with open(f"assets/{name}.svg", "w", encoding="utf-8", newline="\n") as f:
    f.write(svg)

print(f"{name}: font {pt}px, widths {widths}, baselines {base1}/{base2} -> assets/{name}.{{svg,png}}")
