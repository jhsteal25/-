import sys, os, random, math
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
W, H = 1080, 1920
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
FONT_B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
KR = 1  # index of KR face in ttc
YEL = (251, 231, 35, 255)
WHITE = (255, 255, 255, 255)
BLACK = (10, 11, 10, 255)
BAND = 285

def font(size, path=FONT):
    for idx in range(10):
        f = ImageFont.truetype(path, size, index=idx)
        if "KR" in f.getname()[0]:
            return f
    return ImageFont.truetype(path, size)

def two_tone(draw, parts, size, cy, path=FONT, stroke=0):
    f = font(size, path)
    total = sum(draw.textlength(t, font=f) for t, _ in parts)
    x = (W - total) / 2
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
TITLE = [("신나는", YEL), (" 지루박 김밥댄스", WHITE)]
CREDIT = "♪ ○아리에스○   |   김밥댄스"
img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rectangle([0, 0, W, BAND], fill=BLACK)
lf = font(40, FONT_B)
lw = d.textlength("사교댄스", font=lf)
d.rounded_rectangle([60, 48, 60 + lw + 40, 112], radius=12, fill=YEL)
d.text((80, 80), "사교댄스", font=lf, fill=BLACK, anchor="lm")
two_tone(d, TITLE, 96, 198)
d.rectangle([0, BAND - 6, W, BAND], fill=YEL)
g0, g1 = int(H * 0.66), int(H * 0.84)
for y in range(g0, H):
    a = 255 if y >= g1 else int(255 * ((y - g0) / (g1 - g0)) ** 1.3)
    d.line([(0, y), (W, y)], fill=(10, 11, 10, a))
cf = font(36, FONT_B)
d.text((W / 2, int(H * 0.885)), CREDIT, font=cf, fill=WHITE, anchor="mm")
img.save(f"{OUT}/static.png")

# captions: (small, big parts)
CAPS = [
    ("오늘도 한 곡", [("신나는 ", WHITE), ("시작", YEL)]),
    ("꼭 안고 돌며", [("마음까지 ", WHITE), ("빙글", YEL)]),
    ("손끝이 닿는 순간", [("호흡이 ", WHITE), ("척척", YEL)]),
    ("다시 안고 돌면", [("보는 맛이 ", WHITE), ("최고", YEL)]),
    ("치마가 활짝", [("이게 바로 ", WHITE), ("지루박!", YEL)]),
    ("마지막 한 바퀴", [("오늘의 ", WHITE), ("명장면", YEL)]),
]
for i, (small, big) in enumerate(CAPS):
    a = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pill(ImageDraw.Draw(a), small, 44, int(H * 0.755))
    a.save(f"{OUT}/cap{i}_s.png")
    b = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    two_tone(ImageDraw.Draw(b), big, 128, int(H * 0.82))
    b.save(f"{OUT}/cap{i}_b.png")

# reaction bubbles (pink with white outline)
PINK = (236, 72, 140, 255)
for i, t in enumerate(["(와... 호흡 좋다!)", "(보는 나도 신나네 ㅎㅎ)"]):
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
