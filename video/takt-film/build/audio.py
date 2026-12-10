"""Takt Time film soundtrack (horizontal, 129 s): VO (audio/vo.wav), low music bed ducked under speech, code-made SFX timed to film.html,
a music gap when the line stops, two-pass loudnorm -14 LUFS + limiter.  usage: audio.py OUT.wav [SONG]"""
import json, subprocess, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1])
SONG = Path(sys.argv[2]) if len(sys.argv) > 2 else None
SR, T = 48000, 129.0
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


def clang():  # dropped metal tool
    return mx(*[tone(f, .6, .12, 0) * g for f, g in ((1830, .5), (2710, .35), (3960, .25), (820, .4))], noise(.05, .01) * .6)


def whirr(d, rise=0):  # conveyor motor hum
    n = int(d * SR); x = np.arange(n) / SR
    f = 95 + 0 * x + (40 * np.minimum(1, x / .6) if rise > 0 else 0) - (60 * np.minimum(1, x / .7) if rise < 0 else 0)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) + .3 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    y += np.convolve(rng.standard_normal(n), np.ones(40) / 40, 'same') * 2
    e = np.minimum(1, x / .3) * np.minimum(1, (d - x) / .3)
    if rise < 0: e *= np.exp(-x / .5)
    return y * e


# 01 puzzle
for tt in (1.54, 5.22, 7.38): put(sfx, tt, land())
for tt in (1.78, 2.02, 6.34, 8.51): put(sfx, tt, pop(), .35)
put(sfx, 3.0, whoosh(.4), .25); put(sfx, 3.35, printer(), .9)
put(sfx, 8.95, click(), .9); put(sfx, 8.97, whoosh(.3, .3), .18)
for tt in (9.55, 34.55, 55.15, 76.95, 108.35): put(sfx, tt, whoosh(.55, .5), .45)
for tt in (9.94, 35.71, 55.67, 77.47, 108.96): put(sfx, tt, land(.7))
# 02 Takt Time
for k in range(9): put(sfx, 12.0 + k * .25, soft_tick(2000), .1)
for tt in (14.76, 15.76, 17.04, 18.96): put(sfx, tt, pop(450, 1000, .06), .3)
for tt in (21.05, 21.35): put(sfx, tt - .05, whoosh(.3, .4), .3); put(sfx, tt + .05, pop(300, 700, .08), .3)
for tt in (22.03, 24.0): put(sfx, tt, click(), .9)
for tt in (22.1, 24.05): put(sfx, tt, whoosh(.4, .5), .2)
for tt in (22.5, 24.4, 22.71): put(sfx, tt, pop(700, 1400, .05), .35)
put(sfx, 25.27, land()); put(sfx, 25.29, tone(1318.5, .7, .25), .12)
put(sfx, 27.8, whirr(4.0), .05); put(sfx, 27.8, whoosh(.5), .25)
for tt in (29.35, 31.35): put(sfx, tt, clack(), 1.0)
for tt in np.arange(28.0, 33.8, .5): put(sfx, tt, soft_tick(), .1)
# 03 Uptime + the operator error
put(sfx, 39.0, whoosh(2.6, .9), .12); put(sfx, 41.6, pop(300, 200, .1), .3); put(sfx, 41.7, land(.5))
put(sfx, 45.63, land(.7))
put(sfx, 47.55, whirr(3.1), .06)
for tt in np.arange(47.8, 49.3, .3): put(sfx, tt + rng.random() * .05, mx(tone(1400, .02, .005, .8), noise(.015, .003)), .12)  # ratchets
put(sfx, 48.75, pop(), .3); put(sfx, 49.4, tone(880, .12, .04), .2); put(sfx, 49.52, tone(660, .14, .05), .2)
put(sfx, 49.75, clang(), .55)
put(sfx, 50.59, whirr(1.2, -1), .09); put(sfx, 50.59, kick(.5, 40, 80), .6)
for tt in np.arange(50.75, 53.9, .5): put(sfx, tt, tone(988, .16, .05, .1), .07); put(sfx, tt + .17, tone(784, .16, .05, .1), .07)
for k in range(24): put(sfx, 51.15 + 2.25 * (1 - (1 - k / 24) ** 2), soft_tick(2400), .12)
put(sfx, 54.1, whirr(1.3, 1), .07); put(sfx, 54.15, tone(1046.5, .4, .15), .1); put(sfx, 54.25, tone(1318.5, .4, .15), .1)
# 04 Uptime formula
for tt in (55.9, 57.15, 57.91, 59.95, 61.59, 63.43, 64.55, 64.71, 69.15, 70.59): put(sfx, tt, pop(450, 1000, .06), .32)
put(sfx, 66.31, land(.6))
put(sfx, 72.03, land(1.1)); put(sfx, 72.03, noise(.3, .08, 2), .3); put(sfx, 72.05, tone(1318.5, .9, .35), .14)
# 05 Actual Takt Time
put(sfx, 79.23, pop(), .25)
for tt in np.arange(80.0, 85.7, 1.0): put(sfx, tt, soft_tick(1600), .1)
for tt in np.arange(80.0, 85.7, .974): put(sfx, tt + .02, soft_tick(2600), .1)
for tt in (86.14, 87.14, 88.03, 90.34, 91.83, 93.25, 96.49, 97.61): put(sfx, tt, pop(450, 1000, .06), .32)
put(sfx, 98.37, land()); put(sfx, 98.39, tone(1318.5, .8, .3), .12)
put(sfx, 100.6, whoosh(.5), .3); put(sfx, 100.6, whirr(5.0), .05)
for tt in (102.77, 104.717): put(sfx, tt, clack(), 1.0)
for tt in np.arange(101.0, 106.6, .487): put(sfx, tt, soft_tick(2600), .11)
put(sfx, 105.2, pop(), .3)
# 06 summary + finish
for tt in (109.78, 112.94): put(sfx, tt, land(.55))
for tt in (114.46, 120.3, 122.38, 124.4): put(sfx, tt, pop(400, 900, .07), .3)
put(sfx, 125.4, click(), .8); put(sfx, 125.4, tone(1567.98, .5, .15), .15)
put(sfx, 126.2, kick(.7, 38, 120), 1.4); put(sfx, 126.2, noise(.18, .04, 2), .5)
for i, f in enumerate((523.25, 659.25, 783.99, 1046.5)): put(sfx, 126.25 + i * .06, tone(f, 1.6, .7), .07)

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
    music *= 10 ** ((-17.0 - lufs(music, 2)) / 20)
fade = np.clip(t / .5, 0, 1) * np.clip((T - t) / 2.0, 0, 1)
# duck under speech (-12 dB, attack 60 ms, release 450 ms)
act = np.convolve(np.abs(voice), np.ones(int(.03 * SR)) / int(.03 * SR), "same") > 10 ** (-38 / 20)
g = np.where(act, 10 ** (-13.5 / 20), 1.0)
g[(t >= 50.59) & (t < 51.3)] = 0.0  # the line stops: a moment of silence in the music
sm = np.empty_like(g); prev = 1.0; aA, aR = np.exp(-1 / (.06 * SR)), np.exp(-1 / (.45 * SR))
for i in range(N):
    c = aA if g[i] < prev else aR; prev = c * prev + (1 - c) * g[i]; sm[i] = prev
music *= (sm * fade)[:, None]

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
