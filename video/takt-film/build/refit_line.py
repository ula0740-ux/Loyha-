"""Re-recorded one line without moving the film: put the new take of LINE into audio/vo.wav at the old line's place,
stretching it piecewise (rubberband, pitch kept) so that chosen anchor words start exactly where the old take's did;
the last piece keeps its natural speed.  Updates audio/timeline.json for that line.
usage: refit_line.py s5 0,8,13        (anchor word indices, same in the old and new take)
       refit_line.py s1 0:0,13:13,18:17  (old:new word index pairs when the word count changed)"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parents[1]; SR = 48000
LINE = sys.argv[1]
PAIRS = [tuple(int(y) for y in (x.split(':') * 2)[:2]) for x in sys.argv[2].split(',')]  # (old, new)
tl = json.loads((H / 'audio/timeline.json').read_text()); old = tl['lines'][LINE]
new = json.loads((H / 'audio/timing.json').read_text())[LINE]['words']
def load(p, af=None):
    cmd = ['ffmpeg', '-v', 'quiet', '-i', str(p)] + (['-af', af] if af else []) + ['-ac', '1', '-ar', str(SR), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).astype(np.float64)
vo = load(H / 'audio/vo.wav'); mp3 = H / f'audio/{LINE}.mp3'
x = load(mp3); dur = len(x) / SR
e = np.convolve(np.abs(x), np.ones(480) / 480, 'same'); end = min(dur, np.flatnonzero(e > 10 ** (-45 / 20))[-1] / SR + .05)
pts_new = [new[j]['start'] for _, j in PAIRS] + [end]
pts_old = [old['words'][i]['t'] for i, _ in PAIRS]
MIN_TEMPO = 0.95
def widen_pause(y, extra):  # insert silence in the longest quiet run (the natural pause) of the piece
    e = np.convolve(np.abs(y), np.ones(480) / 480, 'same') < 10 ** (-40 / 20)
    best, cur, at = 0, 0, len(y)
    for i, q in enumerate(e):
        cur = cur + 1 if q else 0
        if cur > best: best, at = cur, i - cur // 2
    return np.concatenate([y[:at], np.zeros(extra), y[at:]])
pieces, mapping = [], []
t_out = pts_old[0]
for k in range(len(PAIRS)):
    a, b = pts_new[k], pts_new[k + 1]
    tgt = (pts_old[k + 1] - pts_old[k]) if k + 1 < len(PAIRS) else (b - a)
    tempo = max((b - a) / tgt, MIN_TEMPO)  # never slow speech audibly: extra time becomes a longer natural pause
    y = load(mp3, f'atrim={a}:{b},asetpts=PTS-STARTPTS,aresample={SR},rubberband=tempo={tempo:.5f}:pitchq=quality')
    n = int(round(tgt * SR))
    if len(y) < n: y = widen_pause(y, n - len(y))
    y = np.pad(y, (0, max(0, n - len(y))))[:n]
    pieces.append(y); mapping.append((a, b, t_out, tempo)); t_out += tgt
    print(f'piece {k}: {a:.2f}-{b:.2f}s -> {tgt:.2f}s (tempo {tempo:.3f})')
y = np.concatenate(pieces); fade = int(.004 * SR); y[:fade] *= np.linspace(0, 1, fade); y[-fade:] *= np.linspace(1, 0, fade)
i0 = int(round((old['start'] - .02) * SR)); i1 = int(round((old['end'] + .25) * SR))
vo[i0:i1] = 0; j = int(round(pts_old[0] * SR)); vo[j:j + len(y)] = y
def remap(tt):
    for a, b, o, tp in mapping:
        if tt <= b + 1e-6: return o + max(0, tt - a) / tp
    return mapping[-1][2] + (tt - mapping[-1][0]) / mapping[-1][3]
old['words'] = [{'text': new[i]['text'], 't': round(remap(w['start']), 3), 'e': round(remap(w['end']), 3)} for i, w in enumerate(new)]
old['start'], old['end'] = pts_old[0], pts_old[0] + len(y) / SR
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', '1', '-i', '-', str(H / 'audio/vo.wav')], input=vo.tobytes(), check=True)
(H / 'audio/timeline.json').write_text(json.dumps(tl, ensure_ascii=False, indent=1))
nxt = [l['start'] for l in tl['lines'].values() if l['start'] > pts_old[0]]
print(LINE, f"{old['start']:.2f}-{old['end']:.2f}", f"(next line at {min(nxt):.2f})" if nxt else '')
