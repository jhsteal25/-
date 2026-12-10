"""Shorts thumbnail (1080x1920) from one video frame + big two-tone text.

usage: make_thumb.py frame.png out.png "작은 윗줄" "[큰 노란 줄]" "아랫줄" [label=사교댄스] [credit]
  Text in [ ] is yellow. Lines are drawn large in the top area (over a dark fade) so they
  read well on a phone; the dancers stay visible in the middle/bottom.
"""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

src, out, l1, l2, l3 = sys.argv[1:6]
label = sys.argv[6] if len(sys.argv) > 6 else "사교댄스"
credit = sys.argv[7] if len(sys.argv) > 7 else ""
W, H = 1080, 1920
BLACK = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
YEL, WHT = (251, 231, 35), (255, 255, 255)

def font(path, size):
    return ImageFont.truetype(path, size, index=1)   # KR face

im = Image.open(src).convert("RGB").resize((W, H))
# dark fade at the top (text area) and bottom
fade = Image.new("L", (W, H), 0)
d = ImageDraw.Draw(fade)
for y in range(H):
    a = 0
    if y < 820: a = int(230 * (1 - y / 820) ** 0.8)
    if y > 1500: a = max(a, int(200 * (y - 1500) / 420))
    d.line([(0, y), (W, y)], fill=a)
im = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), im, fade)
dr = ImageDraw.Draw(im)

def parts(s):
    out, yellow, buf = [], False, ""
    for ch in s:
        if ch in "[]":
            if buf: out.append((buf, yellow)); buf = ""
            yellow = ch == "["
        else: buf += ch
    if buf: out.append((buf, yellow))
    return out

def line(s, y, size, fnt=BLACK, base=WHT):
    size0 = size
    while True:
        f = font(fnt, size)
        ps = parts(s)
        w = sum(dr.textlength(t, font=f) for t, _ in ps)
        if w <= W - 70 or size < 40: break
        size -= 4
    x = (W - w) / 2
    for t, yel in ps:
        dr.text((x, y), t, font=f, fill=YEL if yel else base, stroke_width=max(4, size // 14), stroke_fill=(0, 0, 0))
        x += dr.textlength(t, font=f)
    return size

# label pill
lf = font(BLACK, 54)
lw = dr.textlength(label, font=lf)
dr.rounded_rectangle([(W - lw) / 2 - 30, 90, (W + lw) / 2 + 30, 175], 18, fill=YEL)
dr.text(((W - lw) / 2, 98), label, font=lf, fill=(20, 20, 20))
line(l1, 215, 110)
line(l2, 350, 210)
line(l3, 600, 120)
if credit:
    cf = font(BOLD, 52)
    cw = dr.textlength(credit, font=cf)
    dr.text(((W - cw) / 2, H - 150), credit, font=cf, fill=WHT, stroke_width=3, stroke_fill=(0, 0, 0))
im.save(out, quality=95)
print("ok", out)
