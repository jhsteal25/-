"""Zoom in on ONE dancer found by clothing colour (e.g. "the woman in yellow") and follow her.

usage: track_color.py src.mp4 dur zoom out.mp4 [target_y=700] [h_lo-h_hi] [s_min] [v_min] [skip="a-b,c-d"]
  The centre of the coloured clothing (torso) is kept at x = middle, y = target_y of the
  1080x1920 output. Default colour = neon yellow / yellow-green (OpenCV hue 25-45).
  Red wraps around: give e.g. 170-8.
  Pixels in the top 25% of the frame (ceiling lights) are ignored.
  Landscape source: crop is 9:16 of height FH/zoom (zoom 0.85 = person ~half the frame).
  Zoom: pick it so the whole person (head to feet) fits between the title band (~315)
  and the captions (~1450); check previews.
"""
import sys, subprocess, cv2, numpy as np

src, dur, Z, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
TY = float(sys.argv[5]) if len(sys.argv) > 5 else 700
HLO, HHI = map(int, (sys.argv[6] if len(sys.argv) > 6 else "25-45").split("-"))
SMIN = int(sys.argv[7]) if len(sys.argv) > 7 else 110
VMIN = int(sys.argv[8]) if len(sys.argv) > 8 else 120
# 9th arg: source seconds to ignore (someone else in the same colour passes the camera), e.g. "3.8-8.6"
SKIP = [tuple(map(float, r.split("-"))) for r in sys.argv[9].split(",")] if len(sys.argv) > 9 and sys.argv[9] else []
W, H = 1080, 1920

cap = cv2.VideoCapture(src)
fps = cap.get(cv2.CAP_PROP_FPS)
FW, FH = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
# crop keeps the 9:16 output shape (works for portrait and landscape sources).
# zoom < 1 means the crop is taller than the source: the outside is black (top hides under the band).
CH = int(FH / Z) // 2 * 2
CW = int(CH * W / H) // 2 * 2
PADY = (CH - FH) // 2 + CH // 4 if Z < 1 else 0  # black margin so the picture can move down

# ---- pass 1: colour centroid at 10 fps on a small copy ----
step = max(1, int(round(fps / 10)))
ts, xs, ys = [], [], []
px, py = FW / 2, FH / 2
i = 0
while True:
    ok, fr = cap.read()
    if not ok or i / fps > dur: break
    if i % step == 0 and not any(a <= i / fps <= b for a, b in SKIP):
        sm = cv2.resize(fr, (FW // 4, FH // 4))
        hsv = cv2.cvtColor(sm, cv2.COLOR_BGR2HSV)
        if HLO <= HHI:
            m = cv2.inRange(hsv, (HLO, SMIN, VMIN), (HHI, 255, 255))
        else:  # wraps around (red): e.g. 170-8
            m = cv2.inRange(hsv, (HLO, SMIN, VMIN), (180, 255, 255)) | cv2.inRange(hsv, (0, SMIN, VMIN), (HHI, 255, 255))
        m[: m.shape[0] // 4] = 0
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        n, lab, st, cen = cv2.connectedComponentsWithStats(m)
        if n > 1:
            # biggest blob, but prefer the one closest to where she was
            cand = [(st[k, cv2.CC_STAT_AREA], k) for k in range(1, n) if st[k, cv2.CC_STAT_AREA] >= 40]
            if cand:
                k = max(cand, key=lambda a: a[0] - 0.02 * np.hypot(cen[a[1]][0] * 4 - px, cen[a[1]][1] * 4 - py))[1]
                px, py = cen[k][0] * 4, cen[k][1] * 4
        ts.append(i / fps); xs.append(px); ys.append(py)
    i += 1
ts, xs, ys = map(np.array, (ts, xs, ys))

def smooth(a, k):
    m = np.array([np.median(a[max(0, j - 3):j + 4]) for j in range(len(a))])
    return np.convolve(np.pad(m, (k, k), mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), mode="valid")
xs, ys = smooth(xs, 8), smooth(ys, 8)
print("tracked", len(ts), "x", int(xs.min()), int(xs.max()), "y", int(ys.min()), int(ys.max()))

# ---- pass 2: render ----
cap = cv2.VideoCapture(src)
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                       "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264",
                       "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
i = 0
while True:
    ok, fr = cap.read()
    t = i / fps
    if not ok or t >= dur: break
    x = np.interp(t, ts, xs); y = np.interp(t, ts, ys)
    x0 = int(np.clip(x - CW / 2, 0, FW - CW))
    y0 = int(np.clip(y - TY * CH / H, -PADY, FH + PADY - CH))
    if PADY: fr = cv2.copyMakeBorder(fr, PADY, PADY, 0, 0, cv2.BORDER_CONSTANT, value=0)
    y0 += PADY
    ff.stdin.write(cv2.resize(fr[y0:y0 + CH, x0:x0 + CW], (W, H), interpolation=cv2.INTER_LANCZOS4).tobytes())
    i += 1
ff.stdin.close(); ff.wait()
print("frames", i)
