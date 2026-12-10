"""Lengthen the source music to a target duration WITHOUT breaking the beat.

Slow motion makes the video longer than the music. The old trick (crossfading a
second copy that starts 2 s in) put a random, off-beat seam near the end, so the
song "repeated and lost the beat". This tool instead finds a jump point J near the
end and a loop length L (>= the missing time) at which the music before J and
before J-L sound the same (same beat/bar position, same notes), then plays
0..J and continues from J-L with a very short crossfade. The listener hears one
continuous song: the last bars are simply played once more, in time.

usage: extend_music.py src.(mp4|wav) target_seconds out.wav
needs only numpy + ffmpeg.
"""
import sys, subprocess, numpy as np

src, target, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
SR = 48000


def load(path, sr, ch):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", str(ch), "-ar", str(sr),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, ch).copy()


audio = load(src, SR, 2)                 # what we output
dur = len(audio) / SR
need = target - dur
if need <= 0:
    a = audio[:int(round(target * SR))]
else:
    # ---- analysis features (mono 22050, hop 512 ~ 23 ms) ----
    ASR, HOP, NFFT = 22050, 512, 2048
    m = load(src, ASR, 1)[:, 0]
    nfr = 1 + (len(m) - NFFT) // HOP
    idx = np.arange(NFFT)[None, :] + HOP * np.arange(nfr)[:, None]
    spec = np.abs(np.fft.rfft(m[idx] * np.hanning(NFFT), axis=1))
    freqs = np.fft.rfftfreq(NFFT, 1 / ASR)
    edges = np.geomspace(60, 8000, 49)
    bands = np.stack([spec[:, (freqs >= lo) & (freqs < hi)].sum(1) for lo, hi in zip(edges[:-1], edges[1:])], 1)
    feat = np.log1p(bands * 10)
    flux = np.maximum(np.diff(feat, axis=0, prepend=feat[:1]), 0).sum(1)
    flux = (flux - flux.mean()) / (flux.std() + 1e-9)
    featn = feat / (np.linalg.norm(feat, axis=1, keepdims=True) + 1e-9)
    fps = ASR / HOP

    W = int(4.0 * fps)                       # compare 4 s of music before each point
    Lmin, Lmax = int(np.ceil(need * fps)), int(np.ceil((need + 20.0) * fps))
    best = (-1e9, None, None)
    for j in range(nfr - int(1.0 * fps), nfr - int(30.0 * fps), -int(0.25 * fps)):   # jump points near the end
        for L in range(Lmin, Lmax):
            if j - L - W < 0: break
            A, B = slice(j - W, j), slice(j - L - W, j - L)
            timbre = (featn[A] * featn[B]).sum(1).mean()
            beat = np.dot(flux[A], flux[B]) / W
            s = timbre + 0.5 * beat
            if s > best[0]: best = (s, j, L)
    _, j, L = best
    J, Ls = int(j * HOP * SR / ASR), int(L * HOP * SR / ASR)
    # fine-align the seam at sample level (+-15 ms) on the waveform just before the jump
    mono = audio.mean(1)
    win, sh = int(0.25 * SR), int(0.015 * SR)
    ref = mono[J - win:J]
    cands = [np.dot(ref, mono[J - Ls + d - win:J - Ls + d]) for d in range(-sh, sh + 1)]
    Ls -= (int(np.argmax(cands)) - sh)
    xf = int(0.04 * SR)                       # 40 ms equal-power crossfade at the seam
    t = np.linspace(0, np.pi / 2, xf)[:, None]
    head, tail = audio[:J], audio[J - Ls:]
    seam = head[-xf:] * np.cos(t) + tail[:xf] * np.sin(t)
    a = np.concatenate([head[:-xf], seam, tail[xf:]])
    print(f"seam at {J/SR:.2f}s jumps back {Ls/SR:.2f}s (score {best[0]:.3f})")
    while len(a) < target * SR:               # very long slow-motion: repeat the same trick
        a = np.concatenate([a[:-xf], a[-xf:] * np.cos(t) + audio[J - Ls:J - Ls + xf] * np.sin(t), audio[J - Ls + xf:]])
    a = a[:int(round(target * SR))]

subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                "-c:a", "pcm_s16le", out], input=a.astype(np.float32).tobytes(), check=True)
print("music", round(len(a) / SR, 3), "s (source", round(dur, 3), "s)")
