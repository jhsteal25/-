import sys, os, random, math, re
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1]
import json
CFG = json.load(open(sys.argv[2], encoding="utf-8")) if len(sys.argv) > 2 else {}
os.makedirs(OUT, exist_ok=True)
W, H = 1080, 1920
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
FONT_B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
KR = 1  # index of KR face in ttc
YEL = (251, 231, 35, 255)
WHITE = (255, 255, 255, 255)
BLACK = (10, 11, 10, 255)
BAND = 285  # overridden by cfg "band" below

def font(size, path=FONT):
    for idx in range(10):
        f = ImageFont.truetype(path, size, index=idx)
        if "KR" in f.getname()[0]:
            return f
    return ImageFont.truetype(path, size)

TEXT_BG = False  # set from config "text_bg": black rounded box behind title and captions

def two_tone(draw, parts, size, cy, path=FONT, stroke=0):
    f = font(size, path)
    total = sum(draw.textlength(t, font=f) for t, _ in parts)
    x = (W - total) / 2
    if TEXT_BG:
        draw.rounded_rectangle([x - 28, cy - size * 0.68, x + total + 28, cy + size * 0.68], radius=int(size * 0.3), fill=(0, 0, 0, 225))
    for t, c in parts:
        draw.text((x, cy), t, font=f, fill=c, anchor="lm", stroke_width=stroke, stroke_fill=BLACK)
        x += draw.textlength(t, font=f)

def pill(draw, text, size, cy):
    f = font(size, FONT_B)
    tw = draw.textlength(text, font=f)
    px, ph = 26, size * 0.72
    x0 = (W - tw) / 2 - px
    draw.rounded_rectangle([x0, cy - ph, x0 + tw + 2 * px, cy + ph], radius=14, fill=YEL)
    draw.text((W / 2, cy), text, font=f, fill=BLACK, anchor="mm")

# static frame: top band, label, title, line, bottom gradient, credit
def parts(spec):
    """"흰글씨 [노랑] 흰글씨" -> [(text, color)]"""
    out = []
    for i, chunk in enumerate(re.split(r"\[|\]", spec)):
        if chunk: out.append((chunk, YEL if i % 2 else WHITE))
    return out

TITLE = parts(CFG.get("title", "[신나는] 지루박 김밥댄스"))
TITLE_SIZE = CFG.get("title_size", 96)
BAND = CFG.get("band", 285)  # top band height; smaller to cover a source title without hiding heads
K = BAND / 285
CREDIT = CFG.get("credit", "♪ 김밥댄스")
BG = tuple(CFG.get("bg", [10, 11, 10]))
TEXT_BG = CFG.get("text_bg", False)  # band/bottom background colour, e.g. pink [214, 51, 132]
img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rectangle([0, 0, W, BAND], fill=BG + (255,))
lf = font(int(40 * K), FONT_B)
LABEL = CFG.get("label", "사교댄스")  # small yellow tag at top-left
lw = d.textlength(LABEL, font=lf)
d.rounded_rectangle([60, 48 * K, 60 + lw + 40 * K, 112 * K], radius=12, fill=YEL)
d.text((60 + 20 * K, 80 * K), LABEL, font=lf, fill=BLACK, anchor="lm")
if CFG.get("title2"):  # two-line title: first line a bit higher, second line below it
    two_tone(d, TITLE, TITLE_SIZE, int(160 * K))
    two_tone(d, parts(CFG["title2"]), CFG.get("title2_size", 62), int(238 * K))
else:
    two_tone(d, TITLE, TITLE_SIZE, int(198 * K))
d.rectangle([0, BAND - 6, W, BAND], fill=YEL)
# "bottom": start of the bottom background as a fraction of H (default 0.66 = wide; 0.80 = narrow)
BOTTOM = CFG.get("bottom", 0.66)
NARROW = BOTTOM > 0.7
g0, g1 = int(H * BOTTOM), int(H * (BOTTOM + 0.07 if NARROW else 0.84))
for y in range(g0, H):
    a = 255 if y >= g1 else int(255 * ((y - g0) / (g1 - g0)) ** 1.3)
    d.line([(0, y), (W, y)], fill=BG + (a,))
cf = font(36, FONT_B)
d.text((W / 2, int(H * (0.945 if NARROW else 0.885))), CREDIT, font=cf, fill=WHITE, anchor="mm")
img.save(f"{OUT}/static.png")

# captions: (small, big parts)
CAPS = [(c[0], parts(c[1])) for c in CFG.get("caps", [
    ["오늘도 한 곡", "신나는 [시작]"],
])]
for i, (small, big) in enumerate(CAPS):
    a = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pill(ImageDraw.Draw(a), small, 44, int(H * (BOTTOM + 0.005 if NARROW else 0.755)))
    a.save(f"{OUT}/cap{i}_s.png")
    b = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    two_tone(ImageDraw.Draw(b), big, 118 if NARROW else 128, int(H * (BOTTOM + 0.07 if NARROW else 0.82)), stroke=8 if NARROW else 0)
    b.save(f"{OUT}/cap{i}_b.png")

# reaction bubbles (pink with white outline)
PINK = (236, 72, 140, 255)
for i, t in enumerate(CFG.get("reacts", ["(와... 호흡 좋다!)"])):
    r = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(r)
    rd.text((W / 2, BAND + 80), t, font=font(58, FONT_B), fill=PINK, anchor="mm",
            stroke_width=7, stroke_fill=WHITE)
    r.save(f"{OUT}/react{i}.png")

# falling petals: 5s @30fps
random.seed(7)
os.makedirs(f"{OUT}/petals", exist_ok=True)
petals = [dict(x=random.uniform(0, W), y=random.uniform(-H * 0.6, H * 0.5),
               vy=random.uniform(4, 9), sway=random.uniform(1, 3), ph=random.uniform(0, 6.28),
               s=random.uniform(14, 26), rot=random.uniform(0, 180), vr=random.uniform(-4, 4))
          for _ in range(42)]
for fi in range(150):
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for p in petals:
        y = p["y"] + p["vy"] * fi
        x = p["x"] + math.sin(p["ph"] + fi * 0.06) * 30 * p["sway"]
        if y < BAND - 20 or y > H * 0.86:
            continue
        s = p["s"]
        pe = Image.new("RGBA", (int(s * 2), int(s * 2)), (0, 0, 0, 0))
        ImageDraw.Draw(pe).ellipse([0, s * 0.55, s * 2, s * 1.45], fill=(255, 183, 206, 220))
        pe = pe.rotate(p["rot"] + p["vr"] * fi, expand=True)
        fr.alpha_composite(pe, (int(x), int(y)))
    fr.save(f"{OUT}/petals/p{fi:03d}.png")
print("ok")
