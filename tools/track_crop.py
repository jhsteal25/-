"""Follow-zoom crop: keeps the dancing couple centred and larger.
usage: track_crop.py src.mp4 dets.json dur zoom out.mp4"""
import sys, json, subprocess, cv2, numpy as np
src, dets_p, dur, Z, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
W, H = 1080, 1920
CW, CH = int(W / Z) // 2 * 2, int(H / Z) // 2 * 2
TARGET_Y = float(sys.argv[6]) if len(sys.argv) > 6 else 860  # where the couple's centre lands in the output frame

d = json.load(open(dets_p))
ts, cx, cy = [], [], []
px, py = W / 2, H / 2
for r in d["dets"]:
    bs = [b for b in r["boxes"] if (b[3] - b[1]) >= 600 and b[4] >= 0.5]
    if bs:
        x0 = min(b[0] for b in bs); x1 = max(b[2] for b in bs)
        y0 = min(b[1] for b in bs); y1 = max(b[3] for b in bs)
        px, py = (x0 + x1) / 2, (y0 + y1) / 2
    ts.append(r["t"]); cx.append(px); cy.append(py)
ts, cx, cy = map(np.array, (ts, cx, cy))

def smooth(a, k):
    # median (outliers) then moving average
    m = np.array([np.median(a[max(0, i - 2):i + 3]) for i in range(len(a))])
    pad = np.pad(m, (k, k), mode="edge")
    return np.convolve(pad, np.ones(2 * k + 1) / (2 * k + 1), mode="valid")
cx, cy = smooth(cx, 5), smooth(cy, 5)

cap = cv2.VideoCapture(src)
fps = cap.get(cv2.CAP_PROP_FPS)
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                       "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264",
                       "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", out],
                      stdin=subprocess.PIPE)
i = 0
while True:
    ok, fr = cap.read()
    t = i / fps
    if not ok or t >= dur: break
    x = np.interp(t, ts, cx); y = np.interp(t, ts, cy)
    fh, fw = fr.shape[:2]
    x0 = int(np.clip(x - CW / 2, 0, fw - CW))
    y0 = int(np.clip(y - TARGET_Y / Z, 0, fh - CH))
    crop = fr[y0:y0 + CH, x0:x0 + CW]
    ff.stdin.write(cv2.resize(crop, (W, H), interpolation=cv2.INTER_LANCZOS4).tobytes())
    i += 1
ff.stdin.close(); ff.wait()
print("frames", i)
