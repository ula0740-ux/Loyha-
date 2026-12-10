"""Intro soundtrack (8.4 s): VO intro_1.mp3 at 0.5 s, soft ticks on the word/card landings, a whoosh when the greeting
moves up, a quiet low pad; loudness matched to the film (-14 LUFS).  usage: audio_intro.py OUT.wav"""
import subprocess, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; SR, T, O = 48000, 8.4, 0.5
N = int(T * SR); t = np.arange(N) / SR; rng = np.random.default_rng(7)
def load(p):
    r = subprocess.run(['ffmpeg', '-v', 'quiet', '-i', str(p), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(r, np.float32).astype(np.float64)
def env(n, a=.002, d=.1): x = np.arange(n) / SR; return np.minimum(1, x / a) * np.exp(-x / d)
def put(b, t0, x, g=1.):
    i = int(round(t0 * SR)); j = min(len(b), i + len(x)); b[i:j] += g * x[:j - i]
def tone(f, d, dec=.1): n = int(d * SR); x = np.arange(n) / SR; return (np.sin(2 * np.pi * f * x) + .25 * np.sin(4 * np.pi * f * x)) * env(n, .002, dec)
def whoosh(d=.5, pk=.7):
    n = int(d * SR); x = np.convolve(rng.standard_normal(n), np.ones(14) / 14, 'same'); k = np.linspace(0, 1, n)
    return x * np.where(k < pk, k / pk, (1 - k) / (1 - pk)) ** 2
vo = np.zeros(N); put(vo, O, load(H / 'audio/intro_1.mp3'))
sfx = np.zeros(N)
for tt in (O, O + .59, O + .96): put(sfx, tt, tone(2400, .05, .01), .10)
put(sfx, O + 1.5, whoosh(.55), .05)
for tt, f in ((O + 3.44, 660), (O + 4.40, 740), (O + 5.60, 880)): put(sfx, tt, tone(f, .5, .14), .16); put(sfx, tt, tone(f * 2, .2, .05), .05)
pad = sum(np.sin(2 * np.pi * f * t + p) for f, p in ((55, 0), (82.4, 1), (110, 2))) / 3
pad *= .05 * np.minimum(1, t / 1.2) * np.minimum(1, (T - t) / .8).clip(0)
mix = vo + sfx + pad
tmp = H / '_intro_raw.wav'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', '1', '-i', '-', str(tmp)], input=mix.tobytes(), check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(tmp), '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.89', '-ar', str(SR), '-ac', '2', sys.argv[1]], check=True)
tmp.unlink(); print('->', sys.argv[1])
# SFX alone, for build/remix_music.py (which mixes the intro together with the film)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', '1', '-i', '-', str(H / 'intro_sfx.wav')], input=(sfx * 2).tobytes(), check=True)
