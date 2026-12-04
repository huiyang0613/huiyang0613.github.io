#!/usr/bin/env python3
"""Lay out two unmodified Isaac RGB renders as a landscape publication preview."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

parser = argparse.ArgumentParser(__doc__)
parser.add_argument('--lift', type=Path, required=True)
parser.add_argument('--placed', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()

W, H = 1920, 1080
image = Image.new('RGB', (W, H), 'white')
draw = ImageDraw.Draw(image)
font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
regular_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def text(x, y, value, size, color, bold=True):
    font = ImageFont.truetype(font_path if bold else regular_path, size)
    draw.text((x, y), value, font=font, fill=color, anchor='mm')

blue, green, navy = '#1262ce', '#079c61', '#142c4b'
for path, x in [(args.lift, 20), (args.placed, 1120)]:
    frame = Image.open(path).convert('RGB')
    frame.thumbnail((780, 780), Image.LANCZOS)
    image.paste(frame, (x + (780-frame.width)//2, 115 + (780-frame.height)//2))
text(410, 66, 'Grasp & lift', 58, blue)
text(1510, 66, 'Place & release', 58, green)

# The diagram describes CADRE; the images are two actual recorded policy states,
# not a measured failed-checkpoint versus repaired-checkpoint comparison.
draw.line([(825, 445), (1092, 445)], fill=blue, width=14)
draw.polygon([(1092, 445), (1058, 422), (1058, 468)], fill=blue)
text(960, 505, 'Diagnose', 38, navy)
text(960, 554, '+ repair', 38, navy)

xs = [180, 492, 804, 1116, 1428, 1740]
draw.line([(xs[0], 955), (xs[3], 955)], fill=blue, width=9)
draw.line([(xs[3], 955), (xs[-1], 955)], fill=green, width=9)
for i, x in enumerate(xs):
    color = blue if i < 3 else green
    draw.ellipse((x-24, 931, x+24, 979), fill='white', outline=color, width=7)
text(960, 1030, 'Fixed physical milestones', 40, navy)
args.output.parent.mkdir(parents=True, exist_ok=True)
image.save(args.output, optimize=True)
print(args.output)
