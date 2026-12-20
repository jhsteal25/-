"""Reference-style layout (magenta frame) layers.

usage: make_frame_layers.py <out_dir> <config.json>
config keys:
  title1, title2   two title lines; [ ] = yellow highlight
  badge            top-right badge text, e.g. "[김밥댄스]와 함께 합니다!"
  bg               frame colour, default [234, 0, 223] (magenta)
  phone            ["아리에스인천", "010-3304-3843"] or omit
  caps, reacts     same as make_layers.py (captions get a black outline, sit over the video)
Outputs: static.png (frame + title + badge + subscribe + phone), capN_s/b.png, reactN.png.
The video window is y=TOP..H-BOT; the source video (people under y=285) shows through.
"""
import sys, os, json
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1]
CFG = json.load(open(sys.argv[2], encoding="utf-8"))
os.makedirs(OUT, exist_ok=True)
W, H = 1080, 1920
TOP, BOT = 270, 40
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
FONT_B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
YEL = (255, 236, 0, 255)
WHITE = (255, 255, 255, 255)
BLACK = (20, 10, 20, 255)
RED = (230, 20, 30, 255)
GREEN = (60, 230, 40, 255)
NAVY = (25, 40, 150, 255)
BG = tuple(CFG.get("bg", [234, 0, 223]))


def font(size, path=FONT):
    for idx in range(10):
        f = ImageFont.truetype(path, size, index=idx)
        if "KR" in f.getname()[0]:
            return f
    return ImageFont.truetype(path, size)


def parts(spec):
    out = []
    for i, chunk in enumerate(spec.replace("]", "[").split("[")):
        if chunk:
            out.append((chunk, YEL if i % 2 else WHITE))
    return out


def two_tone(draw, ps, size, cx, cy, stroke=7, path=FONT):
    f = font(size, path)
    total = sum(draw.textlength(t, font=f) for t, _ in ps)
    x = cx - total / 2
    for t, c in ps:
        draw.text((x, cy), t, font=f, fill=c, anchor="lm", stroke_width=stroke, stroke_fill=BLACK)
        x += draw.textlength(t, font=f)
    return total


img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
# top band: gradient from BG to a slightly darker shade
dark = tuple(int(c * 0.82) for c in BG)
for y in range(TOP):
    t = y / TOP
    d.line([(0, y), (W, y)], fill=tuple(int(BG[i] * (1 - t) + dark[i] * t) for i in range(3)) + (255,))
d.rectangle([0, H - BOT, W, H], fill=BG + (255,))
# top-right badge: red slanted bar behind a navy box
bt = parts(CFG.get("badge", "[김밥댄스]와 함께 합니다!"))
bf = font(34, FONT_B)
bw = sum(d.textlength(t, font=bf) for t, _ in bt) + 36
bx1 = W - 40
bx0 = bx1 - bw
d.polygon([(bx0 - 50, 22), (bx1 + 10, 22), (bx1 + 10, 96), (bx0 - 70, 96)], fill=RED)
d.rounded_rectangle([bx0, 30, bx1, 88], radius=8, fill=NAVY)
x = bx0 + 18
for t, c in bt:
    d.text((x, 59), t, font=bf, fill=c, anchor="lm")
    x += d.textlength(t, font=bf)
# two title lines
two_tone(d, parts(CFG.get("title1", "")), 76, W / 2, 148, stroke=8)
two_tone(d, parts(CFG.get("title2", "")), 76, W / 2, 228, stroke=8)
# subscribe / like box
sf = font(46, FONT_B)
st = "구독  /  좋아요"
sw = d.textlength(st, font=sf)
sx1 = W - 170
sx0 = sx1 - sw - 44
d.rounded_rectangle([sx0, 1612, sx1, 1690], radius=8, fill=RED, outline=WHITE, width=4)
d.text(((sx0 + sx1) / 2, 1651), st, font=sf, fill=WHITE, anchor="mm")
# phone box: red bracket, yellow name, green number
ph = CFG.get("phone")
if ph:
    pf = font(46, FONT_B)
    px = sx0 + 10
    d.rectangle([px - 22, 1712, px - 10, 1870], fill=RED)
    d.rectangle([px - 22, 1712, px + 60, 1722], fill=RED)
    d.rectangle([px - 22, 1860, W - 150, 1870], fill=RED)
    d.text((px, 1765), ph[0], font=pf, fill=YEL, anchor="lm", stroke_width=5, stroke_fill=BLACK)
    d.text((px, 1828), ph[1], font=font(52, FONT_B), fill=GREEN, anchor="lm", stroke_width=6, stroke_fill=BLACK)
img.save(f"{OUT}/static.png")

# captions over the video (outlined), left of / above the subscribe box
for i, (small, big) in enumerate(CFG.get("caps", [])):
    a = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ad = ImageDraw.Draw(a)
    f = font(44, FONT_B)
    tw = ad.textlength(small, font=f)
    ad.rounded_rectangle([W / 2 - tw / 2 - 26, 1395 - 32, W / 2 + tw / 2 + 26, 1395 + 32], radius=14, fill=YEL)
    ad.text((W / 2, 1395), small, font=f, fill=BLACK, anchor="mm")
    a.save(f"{OUT}/cap{i}_s.png")
    b = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    two_tone(ImageDraw.Draw(b), parts(big), 112, W / 2, 1510, stroke=9)
    b.save(f"{OUT}/cap{i}_b.png")

PINK = (236, 72, 140, 255)
for i, t in enumerate(CFG.get("reacts", [])):
    r = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(r).text((W / 2, TOP + 80), t, font=font(58, FONT_B), fill=PINK, anchor="mm",
                           stroke_width=7, stroke_fill=WHITE)
    r.save(f"{OUT}/react{i}.png")
print("ok")
