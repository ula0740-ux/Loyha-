"""Place the approved takes at natural speed: trim edges, cap internal pauses at MAXP, gaps for the visuals; remap word times.
-> audio/vo.wav (48 kHz mono) + audio/timeline.json {total, lines:{id:{start,end,words:[{text,t,e}]}}}"""
import json, re, subprocess, numpy as np
from pathlib import Path
H = Path(__file__).resolve().parents[1]; SR = 48000
LEAD, GAP, TAIL, MAXP = 0.6, [0.9, 0.5, 1.3, 0.6, 2.8, 2.2, 0.5, 1.6], 4.0, 0.45
IDS = ['s1', 's2', 's3', 's4', 's5', 's6', 's7', 's8', 's9']
tim = json.loads((H / 'audio/timing.json').read_text())
def load(p):
    r = subprocess.run(['ffmpeg', '-v', 'quiet', '-i', str(p), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(r, np.float32).astype(np.float64)
clips = {}
for k in IDS:
    x = load(H / f'audio/{k}.mp3')
    e = np.convolve(np.abs(x), np.ones(480) / 480, 'same'); on = e > 10 ** (-45 / 20)
    idx = np.flatnonzero(on); a, b = max(0, idx[0] - 240), min(len(x), idx[-1] + 2400)
    keep = []; i = a; cut = []   # remove the middle of long internal silences
    runs = []; j = a
    while j < b:
        if not on[j]:
            s = j
            while j < b and not on[j]: j += 1
            if (j - s) / SR > MAXP and s > a and j < b: runs.append((s, j))
        j += 1
    segs, last = [], a
    for s, t in runs:
        m = (s + t) // 2; h = int(MAXP * SR / 2)
        segs.append((last, m - h)); last = m + h
    segs.append((last, b))
    y = np.concatenate([x[p:q] for p, q in segs])
    def remap(tt):
        n = int(tt * SR); out = 0
        for p, q in segs:
            if n <= p: break
            out += min(n, q) - p
        return out / SR
    words = [{'text': w['text'], 't': remap(w['start']), 'e': remap(w['end'])} for w in tim[k]['words']]
    clips[k] = (y, words)
speech = sum(len(y) for y, _ in clips.values()) / SR
f = 1.0  # natural speed (no atempo)
TOTAL = round(LEAD + speech + sum(GAP) + TAIL + 0.5)
print(f'speech {speech:.2f}s -> atempo {f:.3f}')
out = np.zeros(int(TOTAL * SR)); t = LEAD; tl = {'total': TOTAL, 'tempo': f, 'lines': {}}
for i, (k, (y, words)) in enumerate(clips.items()):
    p_in, p_out = H / 'build/_i.wav', H / 'build/_o.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', '1', '-i', '-', str(p_in)], input=y.tobytes(), check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(p_in), str(p_out)], check=True)
    z = load(p_out); n = int(round(t * SR)); out[n:n + len(z)] = z
    tl['lines'][k] = {'start': t, 'end': t + len(z) / SR, 'words': [{'text': w['text'], 't': round(t + w['t'] / f, 3), 'e': round(t + w['e'] / f, 3)} for w in words]}
    print(k, f"{t:.2f}-{t + len(z) / SR:.2f}")
    t += len(z) / SR + (GAP[i] if i < len(GAP) else 0)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', '1', '-i', '-', str(H / 'audio/vo.wav')], input=out.tobytes(), check=True)
(H / 'audio/timeline.json').write_text(json.dumps(tl, ensure_ascii=False, indent=1))
print('end of speech', round(t, 2))
