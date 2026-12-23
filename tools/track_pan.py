"""Follow-pan (no zoom): slides the picture up/down per frame so the dancers sit in the
visible window between the top title band and the bottom caption area.
The uncovered strip is black and falls under the band / bottom gradient, so it is never seen.

usage: track_pan.py src.mp4 dets.json dur out.mp4 [band=285] [feet_ranges] [down_ranges]  [8th: strip colour R,G,B e.g. "25,95,225"]
  feet_ranges: "12.5-15,30-33" -> in these source seconds keep the FEET visible
               (head may go under the band). Elsewhere the HEAD is kept visible.
  down_ranges: "9.6-12.3" -> close-up where the detector fails and heads touch the frame top:
               push the picture fully down (MAX_DOWN) in these source seconds.
If the couple fits in the window, they are simply centred in it (head and feet both visible).
"""
import sys, json, subprocess, cv2, numpy as np

src, dets_p, dur, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
BAND = int(sys.argv[5]) if len(sys.argv) > 5 else 285
FEET = []
if len(sys.argv) > 6 and sys.argv[6]:
    FEET = [tuple(map(float, r.split("-"))) for r in sys.argv[6].split(",")]
DOWN = []
if len(sys.argv) > 7 and sys.argv[7]:
    DOWN = [tuple(map(float, r.split("-"))) for r in sys.argv[7].split(",")]
W, H = 1080, 1920
TOP = BAND + 30        # head top must stay below this
BOTTOM = 1450          # feet must stay above this (captions start below)
MAX_DOWN, MAX_UP = BAND + 40, 420

d = json.load(open(dets_p))
ts, heads, feet = [], [], []
ph, pf = None, None
for r in d["dets"]:
    # inclusive on purpose: the highest plausible box wins, so errors push the picture DOWN (head stays visible)
    bs = [b for b in r["boxes"] if (b[3] - b[1]) >= 400 and b[4] >= 0.3]
    if bs:
        y0 = min(b[1] for b in bs); y1 = max(b[3] for b in bs)
        h = y1 - y0
        ph, pf = y0 + 0.04 * h, y1 - 0.03 * h   # HOG boxes carry a margin around the body
    if ph is not None:
        ts.append(r["t"]); heads.append(ph); feet.append(pf)
ts, heads, feet = map(np.array, (ts, heads, feet))

def want_dy(t, head, foot):
    if any(a <= t <= b for a, b in DOWN):
        return BAND + 5   # picture top edge just under the band (no black strip)
    if any(a <= t <= b for a, b in FEET):        # feet matter here: lift so the feet clear the captions
        return min(BOTTOM - foot, max(0.0, TOP - head))
    if foot - head <= BOTTOM - TOP:              # whole body fits: centre it, but never lift above head rule
        return max((TOP + BOTTOM) / 2 - (head + foot) / 2, TOP - head, 0.0)
    return max(0.0, TOP - head)                  # default: head first, only ever move DOWN

dy = np.array([want_dy(t, h, f) for t, h, f in zip(ts, heads, feet)])
dy = np.clip(dy, -MAX_UP, MAX_DOWN)
# smooth: median then ~1.4s moving average, so it moves like a slow camera tilt
m = np.array([np.median(dy[max(0, i - 2):i + 3]) for i in range(len(dy))])
k = 7
dy = np.convolve(np.pad(m, (k, k), mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), mode="valid")

cap = cv2.VideoCapture(src)
fps = cap.get(cv2.CAP_PROP_FPS)
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                       "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264",
                       "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", out],
                      stdin=subprocess.PIPE)
canvas = np.empty((H, W, 3), np.uint8)
BGC = tuple(int(x) for x in sys.argv[8].split(","))[::-1] if len(sys.argv) > 8 and sys.argv[8] else (0, 0, 0)  # 8th arg: strip colour R,G,B (frames are BGR)
i = 0
while True:
    ok, fr = cap.read()
    t = i / fps
    if not ok or t >= dur: break
    if fr.shape[1] != W or fr.shape[0] != H:
        fr = cv2.resize(fr, (W, H), interpolation=cv2.INTER_LANCZOS4)
    s = int(round(np.interp(t, ts, dy))) if len(ts) else 0
    canvas[:] = BGC
    if s >= 0: canvas[s:] = fr[:H - s]
    else: canvas[:H + s] = fr[-s:]
    ff.stdin.write(canvas.tobytes())
    i += 1
ff.stdin.close(); ff.wait()
print("frames", i, "shift range", int(dy.min()), int(dy.max()))
