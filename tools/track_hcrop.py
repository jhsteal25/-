"""Landscape (or pillar-boxed) source -> vertical 1080x1920, following the couple left/right.
Crops a full-height 9:16 window (no zoom beyond what the 9:16 cut needs) and keeps the
couple's horizontal centre in the middle, moving smoothly like a camera pan.

usage: track_hcrop.py src.mp4 dur out.mp4 [content="x0:w"] [crop_w] [top_y]
  content: the picture area inside black side bars, from
           ffmpeg -vf cropdetect (e.g. "658:2436"). Default: whole width.
  crop_w:  width of the window cut from the source (default = 9:16 of the height).
           When dancers are filmed close and full height, a wider window (e.g. 1900 of 2436)
           keeps BOTH dancers head-to-foot; it is scaled to 1080 wide and placed at top_y.
  top_y:   where the picture starts in the 1920 frame (default 0; e.g. 300 = just under the band).
"""
import sys, subprocess, cv2, numpy as np

src, dur, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
cap = cv2.VideoCapture(src)
fps = cap.get(cv2.CAP_PROP_FPS)
FW, FH = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
if len(sys.argv) > 4:
    CX0, CWD = map(int, sys.argv[4].split(":"))
else:
    CX0, CWD = 0, FW
W, H = 1080, 1920
CW = int(round(FH * 9 / 16)) // 2 * 2           # crop width for a full-height 9:16 window
if len(sys.argv) > 5: CW = int(sys.argv[5]) // 2 * 2
TOP = int(sys.argv[6]) if len(sys.argv) > 6 else 0
OH = min(H - TOP, int(round(FH * W / CW)) // 2 * 2)   # scaled picture height

# ---- detection pass on a small proxy (5 fps) ----
PH = 540
PW = int(round(CWD * PH / FH))
s = FH / PH
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-t", str(dur), "-vf",
                      f"crop={CWD}:{FH}:{CX0}:0,fps=5,scale={PW}:{PH}", "-f", "rawvideo",
                      "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout
frames = np.frombuffer(raw, np.uint8).reshape(-1, PH, PW, 3)
hog = cv2.HOGDescriptor(); hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
ts, cx = [], []
prev = CX0 + CWD / 2
for k, fr in enumerate(frames):
    rects, w = hog.detectMultiScale(fr, winStride=(8, 8), padding=(16, 16), scale=1.05)
    bs = [(x, x + bw) for (x, y, bw, bh), sc in zip(rects, np.ravel(w)) if sc > 0.3 and bh >= PH * 0.35]
    if bs:
        prev = CX0 + s * (min(b[0] for b in bs) + max(b[1] for b in bs)) / 2
    ts.append(k / 5); cx.append(prev)
ts, cx = np.array(ts), np.array(cx)
m = np.array([np.median(cx[max(0, i - 3):i + 4]) for i in range(len(cx))])
k = 6
cx = np.convolve(np.pad(m, (k, k), mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), mode="valid")
print("detected", len(ts), "samples; x range", int(cx.min()), int(cx.max()))

# ---- render ----
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                       "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264",
                       "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
i = 0
lo, hi = CX0, CX0 + CWD - CW
while True:
    ok, fr = cap.read()
    t = i / fps
    if not ok or t >= dur: break
    x0 = int(np.clip(np.interp(t, ts, cx) - CW / 2, lo, hi))
    pic = cv2.resize(fr[:, x0:x0 + CW], (W, int(round(FH * W / CW))), interpolation=cv2.INTER_AREA)
    canvas = np.zeros((H, W, 3), np.uint8)
    canvas[TOP:TOP + OH] = pic[:OH]
    ff.stdin.write(canvas.tobytes())
    i += 1
ff.stdin.close(); ff.wait()
print("frames", i)
