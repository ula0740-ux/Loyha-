"""Mittivoy cartoon soundtrack (60 s): VO, the user song (arg 2) or a soft synthesized music box + pads (C major, 84 BPM), gentle nature SFX, ducking,
two-pass loudnorm -14 LUFS + limiter.  usage: audio.py OUT.wav"""
import json, subprocess, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1])
SONG = Path(sys.argv[2]) if len(sys.argv) > 2 else None
SR, T = 48000, 60.0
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


def lp(x, k): return np.convolve(x, np.ones(k) / k, "same")


def chirp(f0=3200, f1=4600, d=.07):  # one bird syllable
    n = int(d * SR); x = np.arange(n) / SR; f = f0 + (f1 - f0) * np.sin(np.pi * x / d)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * x / d) ** 2


def bird(k=3):
    b = np.zeros(int(.5 * SR)); f = 2800 + rng.random() * 1500
    for i in range(k): put(b, i * (.09 + rng.random() * .04), chirp(f, f * (1.2 + rng.random() * .3), .05 + rng.random() * .04), .8 - i * .12)
    return b


def meow(d=.75):  # soft kitten meow: rising-falling voiced tone with formants
    n = int(d * SR); x = np.arange(n) / SR; k = x / d
    f = 520 + 380 * np.sin(np.pi * np.clip(k * 1.15, 0, 1)) ** 1.5
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = sum(np.sin(h * ph) * a for h, a in ((1, 1), (2, .55), (3, .35), (4, .2), (5, .1)))
    return lp(y, 3) * np.sin(np.pi * k) ** .8 * (1 - .4 * k)


def wind(d, g=1.0):
    n = int(d * SR); x = np.arange(n) / SR; y = lp(lp(rng.standard_normal(n), 30), 30) * 6
    sw = .6 + .4 * np.sin(2 * np.pi * x / 2.3) * np.sin(2 * np.pi * x / 3.7)
    return y * sw * np.minimum(1, x / .8) * np.minimum(1, (d - x) / .8) * g


def flutter(d=1.0, hz=11):
    n = int(d * SR); x = np.arange(n) / SR; y = lp(rng.standard_normal(n), 6)
    return y * (.5 + .5 * np.sin(2 * np.pi * hz * x)) ** 4 * np.sin(np.pi * x / d)


def crackle():  # dry twig snaps
    b = np.zeros(int(.4 * SR))
    for i in range(5): put(b, i * .035 + rng.random() * .02, mx(noise(.02, .004) * (1 - i * .15), tone(1800 + rng.random() * 900, .02, .005, .5) * .4))
    return b


def babble(d):  # brook: many bubbly blips over filtered noise
    n = int(d * SR); x = np.arange(n) / SR; y = lp(rng.standard_normal(n), 12) * .35
    for tt in rng.uniform(0, d - .1, int(d * 22)):
        f = 500 + rng.random() * 900; m = int(.05 * SR); xx = np.arange(m) / SR
        put(y, tt, np.sin(2 * np.pi * np.cumsum(f * (1 + 3 * xx)) / SR) * env(m, .003, .015), .25)
    return y * np.minimum(1, x / 1.0) * np.minimum(1, (d - x) / 1.0)


def chime(base=1046.5):
    b = np.zeros(int(2.5 * SR))
    for i, f in enumerate((base, base * 1.25, base * 1.5, base * 2)): put(b, i * .08, tone(f, 2.0, .7, .1), .5)
    return b


# birds sprinkled through the daytime scenes
for tt in np.sort(rng.uniform(1, 52, 26)): put(sfx, tt, bird(2 + int(rng.random() * 3)), .1)
put(sfx, 4.75, meow(), .55)
put(sfx, 6.2, wind(6.0), .22)
put(sfx, 15.6, flutter(1.6, 12), .25)
put(sfx, 13.2, tone(1567.98, .9, .35), .06)  # ears perk sparkle
put(sfx, 21.0, flutter(1.2, 10), .16)
put(sfx, 27.5, crackle(), .55)
put(sfx, 33.0, flutter(1.4, 5), .2)
put(sfx, 35.7, mx(tone(700, .25, .08), tone(900, .25, .08)), .08)  # head tilt "hm"
put(sfx, 36.0, babble(6.6), .35)
put(sfx, 42.4, chime(), .14); put(sfx, 48.4, chime(1318.5), .1)
put(sfx, 50.6, flutter(1.2, 9), .2)
put(sfx, 54.4, chime(784), .08); put(sfx, 56.5, flutter(2.0, 8), .14)
put(sfx, 56.0, wind(4.0), .1)

# ---------- soft music bed: music box melody + warm pads, C major, 84 BPM
B = 60 / 84
PROG = [(261.63, 329.63, 392.0), (220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (196.0, 246.94, 293.66)]  # C Am F G
SCALE = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5]
music = np.zeros((N, 2))


def mbox(f, d=1.4):
    n = int(d * SR); x = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * x) + .3 * np.sin(2 * np.pi * f * 3.01 * x) * np.exp(-x * 9) + .15 * np.sin(2 * np.pi * f * 5.4 * x) * np.exp(-x * 14)) * env(n, .002, .45)


def pad(fs, d):
    n = int(d * SR); x = np.arange(n) / SR; y = np.zeros(n)
    for f in fs:
        for det in (-.8, .8): y += np.sin(2 * np.pi * (f + det) * x) + .2 * np.sin(4 * np.pi * (f + det) * x)
    return y * np.minimum(1, x / .9) * np.minimum(1, (d - x) / .9) / len(fs)


mel = rng.integers(0, 6, 400)
bar = 4 * B; nb = int(T / bar) + 1
for b in range(nb):
    t0 = b * bar; ch = PROG[b % 4]
    p = pad(ch, bar + 1.0)
    put(music[:, 0], t0, p, .10); put(music[:, 1], t0, p, .10)
    put(music[:, 0], t0, tone(ch[0] / 2, bar, 1.2, .1), .12); put(music[:, 1], t0, tone(ch[0] / 2, bar, 1.2, .1), .12)
    pat = [0, 2, 3, 2, 1, 2, 3, 4] if b % 2 == 0 else [4, 3, 2, 3, 0, 2, 1, 2]
    for i in range(8):
        if (b * 8 + i) % 7 == 6: continue
        tt = t0 + i * B / 2
        if b % 4 == 3 and i > 5: continue
        f = [c * 2 for c in ch][pat[i] % 3] * (2 if pat[i] > 2 else 1)
        s = mbox(f); pan = .5 + .25 * np.sin(i)
        put(music[:, 0], tt, s, .09 * (1 - pan) * 2); put(music[:, 1], tt, s, .09 * pan * 2)
music = lp(music.T[0], 2)[:, None] * np.array([[1, 0]]) + lp(music.T[1], 2)[:, None] * np.array([[0, 1]])
SONG = Path(sys.argv[2]) if len(sys.argv) > 2 else None  # user song replaces the synth bed
if SONG: music = np.zeros((N, 2))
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
if not SONG:
    music = ff(music, "aecho=0.8:0.7:180|320:0.25|0.15,equalizer=f=3000:t=q:w=1:g=-3", 2)
    music *= 10 ** ((-19.0 - lufs(music, 2)) / 20)
fade = np.clip(t / 1.5, 0, 1) * np.clip((T - t) / 2.5, 0, 1)
# duck under speech (-12 dB, attack 60 ms, release 450 ms)
act = np.convolve(np.abs(voice), np.ones(int(.03 * SR)) / int(.03 * SR), "same") > 10 ** (-38 / 20)
g = np.where(act, 10 ** (-9 / 20), 1.0)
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
