"""Takt reel soundtrack: VO (audio/vo.wav), low music bed ducked under speech, code-made SFX timed to film.html,
silence when the timeline loses 15 %, two-pass loudnorm -14 LUFS + limiter.  usage: audio.py OUT.wav [SONG]"""
import json, subprocess, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1])
SONG = Path(sys.argv[2]) if len(sys.argv) > 2 else None
SR, T = 48000, 56.0
N = int(T * SR)
t = np.arange(N) / SR
rng = np.random.default_rng(5)


def load(p, ch=1):
    raw = subprocess.run(["ffmpeg", "-v", "quiet", "-i", str(p), "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(np.float64)
    return x.reshape(-1, ch) if ch > 1 else x


def env(n, a=.002, d=.1):
    x = np.arange(n) / SR
    return np.minimum(1, x / a) * np.exp(-x / d)


def put(buf, t0, s, g=1.0):
    i = int(round(t0 * SR)); j = min(len(buf), i + len(s))
    if 0 <= i < len(buf): buf[i:j] += g * s[:j - i]


def tone(f, d, dec=.1, h=.25):
    n = int(d * SR); x = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * x) + h * np.sin(4 * np.pi * f * x)) * env(n, .002, dec)


def kick(d=.35, f0=48, f1=110):
    n = int(d * SR); x = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(f0 + f1 * np.exp(-x * 30)) / SR) * env(n, .001, .12)


def noise(d, dec=.03, lp=1):
    n = int(d * SR); x = rng.standard_normal(n)
    if lp > 1: x = np.convolve(x, np.ones(lp) / lp, "same")
    return x * env(n, .0005, dec)


def mx(*parts):  # sum sounds of different lengths
    n = max(len(q) for q in parts); o = np.zeros(n)
    for q in parts: o[:len(q)] += q
    return o


def click():  # mouse click: two tiny transients
    a = mx(noise(.012, .002) * .8, tone(3200, .012, .003))
    b = np.zeros(int(.07 * SR)); put(b, 0, a); put(b, .055, a * .6); return b


def clack():  # mechanical tick for a car crossing the exit marker
    return mx(tone(1150, .08, .018, .6) * .8, noise(.04, .006) * .5, kick(.12, 70, 160) * .5)


def soft_tick(f=2400): return mx(tone(f, .03, .006) * .7, noise(.01, .002) * .3)


def whoosh(d=.45, peak=.7):
    n = int(d * SR); x = np.convolve(rng.standard_normal(n), np.ones(14) / 14, "same"); k = np.linspace(0, 1, n)
    return x * np.where(k < peak, k / peak, (1 - k) / (1 - peak)) ** 2


def printer(d=.36):  # ratchet of small steps + paper zip
    b = np.zeros(int((d + .1) * SR)); steps = 8
    for k in range(steps): put(b, k * d / steps, mx(tone(900 + 80 * (k % 2), .025, .006, .8) * .7, noise(.02, .004) * .6))
    put(b, 0, whoosh(d, .5) * .5); return b


def pop(f0=500, f1=1200, d=.06):
    n = int(d * SR); x = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(f0 + (f1 - f0) * x / d) / SR) * env(n, .001, .02)


def land(g=1.0):  # giant word lands
    return mx(kick(.3) * .9 * g, noise(.05, .008, 3) * .25 * g)


sfx = np.zeros(N)
# 00-06 puzzle
for tt in (1.23, 3.99, 6.0): put(sfx, tt, land())
for tt in (1.47, 1.61, 5.0, 6.6): put(sfx, tt, pop(), .35)
put(sfx, 3.5, whoosh(.35), .25); put(sfx, 3.74, printer(), .9)
put(sfx, 6.95, click(), .9); put(sfx, 6.97, whoosh(.3, .3), .18)
# 06-19 Takt Time
for tt in (7.55, 16.5, 20.4, 29.28, 44.9): put(sfx, tt, whoosh(.45), .35)
put(sfx, 7.76, land(.7))
for tt in (8.45,): put(sfx, tt, whoosh(1.0, .4), .12)
for tt in (11.81, 13.28): put(sfx, tt - .05, whoosh(.3, .4), .3); put(sfx, tt + .05, pop(300, 700, .08), .3)
for tt in (12.5, 13.85, 22.0, 54.18): put(sfx, tt, click(), .9)
for tt in (12.55, 13.9): put(sfx, tt, whoosh(.4, .5), .2)
for tt in (12.95, 14.15): put(sfx, tt, pop(700, 1400, .05), .4)
put(sfx, 14.3, land()); put(sfx, 14.32, tone(1318.5, .7, .25), .12)
for tt in (17.05, 18.05): put(sfx, tt, clack(), 1.0)
for tt in np.arange(16.95, 20.35, .5): put(sfx, tt, soft_tick(), .12)
put(sfx, 17.3, pop(), .3)
# 19-29 signature shot
put(sfx, 20.62, printer(), 1.0)
put(sfx, 21.0, whoosh(.6, .8), .2)
for k in range(15): put(sfx, 22.05 + k * .036, soft_tick(1800), .25)
put(sfx, 22.6, tone(1046.5, .4, .15), .15)
gl = rng.standard_normal(int(.3 * SR)) * (rng.random(int(.3 * SR)) > .6) * np.sin(np.linspace(0, np.pi, int(.3 * SR)))
put(sfx, 22.8, gl, .12); put(sfx, 23.0, pop(300, 200, .1), .3)
put(sfx, 26.62, kick(.6, 40, 140), 1.2); put(sfx, 26.62, noise(.35, .09, 2), .35); put(sfx, 26.63, tone(1760, .35, .08), .2)
put(sfx, 28.6, tone(880, .25, .08), .1)
# 29-43 Actual Takt Time: marks, zoom, faster ticking
put(sfx, 29.5, land(.7))
for k in range(40): put(sfx, 29.9 + k * .027, soft_tick(2600 + 15 * k), .1)
put(sfx, 31.1, whoosh(.95, .85), .4)
for tt in (35.08, 36.55, 36.95, 37.35): put(sfx, tt, pop(450, 1000, .06), .35)
put(sfx, 38.3, land()); put(sfx, 38.32, tone(1318.5, .8, .3), .12)
put(sfx, 40.85, noise(.06, .01), .4)  # match cut
for tt in (41.2, 42.05): put(sfx, tt, clack(), 1.0)
for tt in np.arange(40.98, 44.85, .425): put(sfx, tt, soft_tick(2600), .13)
put(sfx, 41.45, pop(), .3)
# 43-56 finish
for tt in (45.15, 45.92, 48.3): put(sfx, tt, land(.55))
put(sfx, 52.9, pop(300, 600, .08), .2)
put(sfx, 54.18, tone(1567.98, .5, .15), .15)
put(sfx, 54.8, kick(.7, 38, 120), 1.4); put(sfx, 54.8, noise(.18, .04, 2), .5)
for i, f in enumerate((523.25, 659.25, 783.99, 1046.5)): put(sfx, 54.85 + i * .06, tone(f, 1.1, .5), .07)

# ---------- voice chain (no change to words or timing)
def ff(x, af, ch=1):
    p_in, p_out = OUT.parent / "_in.wav", OUT.parent / "_out.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f64le", "-ar", str(SR), "-ac", str(ch), "-i", "-", str(p_in)], input=x.astype(np.float64).tobytes(), check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(p_in), "-af", af, "-ar", str(SR), "-ac", str(ch), str(p_out)], check=True)
    y = load(p_out, ch); o = np.zeros_like(x); m = min(len(x), len(y)); o[:m] = y[:m]; return o


def lufs(x, ch=1):
    p = OUT.parent / "_m.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f64le", "-ar", str(SR), "-ac", str(ch), "-i", "-", str(p)], input=x.astype(np.float64).tobytes(), check=True)
    e = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(p), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(e[e.rindex("I:"):].split()[1])


voice = np.zeros(N); v = load(HERE / "audio/vo.wav"); voice[:min(N, len(v))] = v[:N]
voice = ff(voice, "highpass=f=85,equalizer=f=220:t=q:w=1:g=-2,equalizer=f=3400:t=q:w=1.4:g=2.5,equalizer=f=9000:t=h:w=0.7:g=1.5,"
                  "deesser=i=0.35:m=0.5:f=0.5,acompressor=threshold=-21dB:ratio=2.8:attack=6:release=140:makeup=2:knee=4")
voice *= 10 ** ((-16 - lufs(voice)) / 20)

# ---------- music bed
music = np.zeros((N, 2))
if SONG and SONG.exists():
    song = load(SONG, 2)
    r = np.sqrt(np.convolve(song.mean(1) ** 2, np.ones(SR) / SR, "valid")[::SR // 4])  # 0.25 s hop
    w = int(T * 4); best, off = -1, 0
    for k in range(0, len(r) - w, 4):
        seg_ = r[k:k + w]; sc = seg_.mean() - 1.5 * seg_.std()
        if sc > best: best, off = sc, k / 4
    print(f"music window: song {off:.1f}s .. {off + T:.1f}s")
    a = int(off * SR); m = song[a:a + N]; music[:len(m)] = m
    music = ff(music, "equalizer=f=2800:t=q:w=1.1:g=-4,equalizer=f=250:t=q:w=1:g=-1.5", 2)
    music *= 10 ** ((-19.0 - lufs(music, 2)) / 20)
fade = np.clip(t / .5, 0, 1) * np.clip((T - t) / 1.2, 0, 1)
# duck under speech (-12 dB, attack 60 ms, release 450 ms)
act = np.convolve(np.abs(voice), np.ones(int(.03 * SR)) / int(.03 * SR), "same") > 10 ** (-38 / 20)
g = np.where(act, 10 ** (-12 / 20), 1.0)
# the 15 % loss: a moment of silence, then the flash punches back in
g[(t >= 25.98) & (t < 26.62)] = 0.0
sm = np.empty_like(g); prev = 1.0; aA, aR = np.exp(-1 / (.06 * SR)), np.exp(-1 / (.45 * SR))
for i in range(N):
    c = aA if g[i] < prev else (np.exp(-1 / (.02 * SR)) if 26.62 <= t[i] < 26.7 else aR); prev = c * prev + (1 - c) * g[i]; sm[i] = prev
music *= (sm * fade)[:, None]
quiet = (t >= 25.98) & (t < 26.62); sfx[quiet] *= 0.0

mix = music + (voice + sfx * .5)[:, None]
mix /= np.abs(mix).max() * 1.02
raw = OUT.parent / "_raw.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", str(raw)], input=mix.astype(np.float32).tobytes(), check=True)
m = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(raw), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
      f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,alimiter=limit=0.708:level=false")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", af, "-ar", str(SR), str(OUT)], check=True)
print("audio ->", OUT)
