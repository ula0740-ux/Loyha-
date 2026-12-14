"""Place each line inside its own 6 s scene: trim edges, cap pauses, gentle per-line atempo (max 1.12) only if needed."""
import json, subprocess, numpy as np
from pathlib import Path
H = Path(__file__).resolve().parents[1]; SR = 48000; SCENE, LEAD, FIT, MAXP = 6.0, 0.3, 5.45, 0.32
tim = json.loads((H / 'audio/timing.json').read_text())
def load(p):
    r = subprocess.run(['ffmpeg', '-v', 'quiet', '-i', str(p), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(r, np.float32).astype(np.float64)
out = np.zeros(int(60 * SR)); tl = {}
for k, sid in enumerate(sorted(tim)):
    x = load(H / f'audio/{sid}.mp3'); e = np.convolve(np.abs(x), np.ones(480) / 480, 'same'); on = e > 10 ** (-45 / 20)
    idx = np.flatnonzero(on); a, b = max(0, idx[0] - 240), min(len(x), idx[-1] + 1900)
    segs, last, j = [], a, a
    while j < b:
        if not on[j]:
            s0 = j
            while j < b and not on[j]: j += 1
            if (j - s0) / SR > MAXP and s0 > a and j < b: m = (s0 + j) // 2; h = int(MAXP * SR / 2); segs.append((last, m - h)); last = m + h
        j += 1
    segs.append((last, b)); y = np.concatenate([x[p:q] for p, q in segs])
    f = max(1.0, min(1.12, len(y) / SR / FIT))
    if f > 1.0:
        p_in, p_out = H / 'build/_i.wav', H / 'build/_o.wav'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', '1', '-i', '-', str(p_in)], input=y.tobytes(), check=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(p_in), '-af', f'atempo={f:.4f}', str(p_out)], check=True); y = load(p_out)
        p_in.unlink(); p_out.unlink()
    t0 = k * SCENE + LEAD; n = int(t0 * SR); m = min(len(out) - n, len(y)); out[n:n + m] = y[:m]
    tl[sid] = {'start': round(t0, 3), 'end': round(t0 + len(y) / SR, 3), 'tempo': round(f, 3)}
    print(sid, tl[sid])
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', '1', '-i', '-', str(H / 'audio/vo.wav')], input=out.tobytes(), check=True)
(H / 'audio/timeline.json').write_text(json.dumps(tl, indent=1))
