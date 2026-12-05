"""Detect dancers per frame (HOG at 5fps on downscaled frames), output smoothed crop centers."""
import sys, json, cv2, numpy as np
src, dur, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
cap = cv2.VideoCapture(src)
fps = cap.get(cv2.CAP_PROP_FPS)
hog = cv2.HOGDescriptor(); hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
step = int(round(fps / 5))
res = []
i = 0
while True:
    ok, fr = cap.read()
    if not ok or i / fps > dur: break
    if i % step == 0:
        sm = cv2.resize(fr, (540, 960))
        rects, w = hog.detectMultiScale(sm, winStride=(8, 8), padding=(16, 16), scale=1.05)
        boxes = [(int(x)*2, int(y)*2, int(x+bw)*2, int(y+bh)*2, float(s)) for (x, y, bw, bh), s in zip(rects, np.ravel(w)) if s > 0.3]
        res.append(dict(t=i / fps, boxes=boxes))
    i += 1
json.dump(dict(fps=fps, dets=res), open(out, "w"))
print(len(res), sum(1 for r in res if r["boxes"]))
