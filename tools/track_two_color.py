"""Landscape source -> vertical 1080x1920 that keeps TWO dancers (found by clothing colour)
in the picture, e.g. "두 남자 다 나오게" (blue-shirt man + red-top partner of the other man).

usage: track_two_color.py src.mp4 dur out.mp4 colorA colorB [top_y=290] [min_w=1000] [max_w=1500] [margin=460] [bg=R,G,B]
  colorX = "hlo-hhi:smin:vmin" (OpenCV HSV), or "dark" (black clothes). Red wraps: "170-8:120:80". Blue shirt: "100-125:150:60".
  The window width follows the distance between the two colours (+margin), between min_w and max_w,
  full source height, scaled to 1080 wide and placed at top_y (just under the title band).
  Width and centre are smoothed so it moves like a camera pan/zoom.
"""
import sys, subprocess, cv2, numpy as np

src, dur, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
cols = [sys.argv[4], sys.argv[5]]
TOP = int(sys.argv[6]) if len(sys.argv) > 6 else 290
MINW = int(sys.argv[7]) if len(sys.argv) > 7 else 1000
MAXW = int(sys.argv[8]) if len(sys.argv) > 8 else 1500
MARGIN = int(sys.argv[9]) if len(sys.argv) > 9 else 460
# 10th arg: background colour R,G,B for the area below the picture (default black), e.g. "25,95,225"
BGC = tuple(int(x) for x in sys.argv[10].split(",")) if len(sys.argv) > 10 else (0, 0, 0)
W, H = 1080, 1920

def parse(c):
    if c == "dark": return ("dark",)
    h, s, v = c.split(":"); lo, hi = map(int, h.split("-")); return lo, hi, int(s), int(v)
cols = [parse(c) for c in cols]

def mask(hsv, c):
    if c[0] == "dark": return cv2.inRange(hsv, (0, 0, 0), (180, 255, 50))
    lo, hi, s, v = c
    if lo <= hi: return cv2.inRange(hsv, (lo, s, v), (hi, 255, 255))
    return cv2.inRange(hsv, (lo, s, v), (180, 255, 255)) | cv2.inRange(hsv, (0, s, v), (hi, 255, 255))

cap = cv2.VideoCapture(src)
fps = cap.get(cv2.CAP_PROP_FPS)
FW, FH = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
step = max(1, int(round(fps / 10)))
prev = [FW * 0.35, FW * 0.65]
ts, xa, xb = [], [], []
i = 0
while True:
    ok, fr = cap.read()
    if not ok or i / fps > dur: break
    if i % step == 0:
        hsv = cv2.cvtColor(cv2.resize(fr, (FW // 4, FH // 4)), cv2.COLOR_BGR2HSV)
        for j, c in enumerate(cols):
            m = mask(hsv, c); m[: m.shape[0] // 4] = 0
            m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
            n, lab, st, cen = cv2.connectedComponentsWithStats(m)
            cand = [k for k in range(1, n) if st[k, cv2.CC_STAT_AREA] >= 40]
            if cand:
                k = max(cand, key=lambda k: st[k, cv2.CC_STAT_AREA] - 0.02 * abs(cen[k][0] * 4 - prev[j]))
                prev[j] = cen[k][0] * 4
        ts.append(i / fps); xa.append(prev[0]); xb.append(prev[1])
    i += 1
ts, xa, xb = map(np.array, (ts, xa, xb))

def smooth(a, k):
    m = np.array([np.median(a[max(0, j - 4):j + 5]) for j in range(len(a))])
    return np.convolve(np.pad(m, (k, k), mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), mode="valid")
lo_x, hi_x = np.minimum(xa, xb), np.maximum(xa, xb)
# width: running max over ~1.5 s so it opens early and closes slowly, then smoothed
wneed = np.clip(hi_x - lo_x + MARGIN, MINW, min(MAXW, FW))
wneed = np.array([wneed[max(0, j - 15):j + 16].max() for j in range(len(wneed))])
ws = smooth(wneed, 12)
cs = smooth((lo_x + hi_x) / 2, 10)
print("width", int(ws.min()), int(ws.max()), "centre", int(cs.min()), int(cs.max()))

cap = cv2.VideoCapture(src)
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                       "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264",
                       "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
i = 0
while True:
    ok, fr = cap.read()
    t = i / fps
    if not ok or t >= dur: break
    cw = int(np.interp(t, ts, ws)) // 2 * 2
    x0 = int(np.clip(np.interp(t, ts, cs) - cw / 2, 0, FW - cw))
    ph = int(round(FH * W / cw))
    pic = cv2.resize(fr[:, x0:x0 + cw], (W, ph), interpolation=cv2.INTER_LANCZOS4 if cw < W else cv2.INTER_AREA)
    canvas = np.empty((H, W, 3), np.uint8); canvas[:] = BGC[::-1]  # frames are BGR
    oh = min(H - TOP, ph)
    canvas[TOP:TOP + oh] = pic[:oh]
    ff.stdin.write(canvas.tobytes())
    i += 1
ff.stdin.close(); ff.wait()
print("frames", i)
