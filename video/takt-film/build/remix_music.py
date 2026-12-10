"""Louder music bed for the Takt Time film (+ intro), without the original song file.
The song used for the film is not in the repo, so the music is recovered from the film's own mix:
  film ≈ k(t)·(music·duck(t) + voice + sfx·.5)   (audio.py: linear loudnorm + a limiter that rarely acts)
voice, sfx and duck(t) are recomputed exactly by running build/audio.py without a song; k(t) is fitted locally
(0.25 s windows) and voice+sfx subtracted, leaving the ducked music. The music is then re-scaled:
+MUSIC_DB overall and a shallower duck under speech (DUCK_DB instead of -13.5 dB); the intended music
silence at the line stop (50.59-51.3 s) is kept. The intro (8.4 s) gets an 8.4 s piece of the same music,
ducked the same way under its VO. One two-pass loudnorm (-14 LUFS) over the whole 137.4 s.
usage: remix_music.py OUT.wav   (needs audio/vo.wav, intro/audio/intro_1.mp3, Takt_Time_ATT_gorizontal_1080p.mp4)"""
import json, os, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent.parent; SR = 48000; OUT = Path(sys.argv[1])
MUSIC_DB, DUCK_DB = float(os.environ.get('MUSIC_DB', 6)), float(os.environ.get('DUCK_DB', -14))
INTRO, IO, ICHUNK = 8.4, 0.5, float(os.environ.get('ICHUNK', 112.0))  # intro length, VO offset, source of the intro music
tmp = Path(tempfile.mkdtemp())
def load(p, ch=1):
    r = subprocess.run(['ffmpeg', '-v', 'quiet', '-i', str(p), '-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(r, np.float32).astype(np.float64); return x.reshape(-1, ch) if ch > 1 else x
def wav(x, p, ch):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', str(ch), '-i', '-', str(p)], input=np.ascontiguousarray(x).tobytes(), check=True)
# 1) voice, sfx, duck exactly as audio.py made them (no song -> music stays zero)
src = (H / 'build/audio.py').read_text(); src = src[:src.index('mix = music + ')]
g = {'__name__': 'audio', '__file__': str(H / 'build/audio.py')}; argv = sys.argv; sys.argv = ['audio.py', str(tmp / 'x.wav')]
exec(compile(src, 'audio.py', 'exec'), g); sys.argv = argv
voice, sfx, sm, fade, t = g['voice'], g['sfx'] * .5, g['sm'], g['fade'], g['t']; N = len(voice)
# 2) subtract them from the film mix
F = load(H / 'Takt_Time_ATT_gorizontal_1080p.mp4', 2)[:N]; F = np.pad(F, ((0, N - len(F)), (0, 0)))
ref = voice + sfx; m = F.mean(1)
lag = max(range(-2400, 2401, 8), key=lambda l: np.dot(np.roll(ref, l)[SR:-SR], m[SR:-SR]))
lag = max(range(lag - 8, lag + 9), key=lambda l: np.dot(np.roll(ref, l), m))
sh = lambda x: np.roll(x, lag); ref, voice, sm, fade = sh(ref), sh(voice), sh(sm), sh(fade)
k0 = np.dot(ref, m) / np.dot(ref, ref); W = np.ones(int(.25 * SR))
num, den = np.convolve(ref * m, W, 'same'), np.convolve(ref * ref, W, 'same')
k = np.convolve(np.clip(np.where(den > 1e-9, num / np.maximum(den, 1e-12), k0), .7, 1.0), np.ones(2400) / 2400, 'same')
music = F - (k * ref)[:, None]                          # ducked music, film scale
print(f'lag {lag} samples, k {k0:.3f}')
# 3) new duck curve: same speech detector and smoothing as audio.py, shallower duck, +MUSIC_DB
def duck(v, tt, depth, stop=True):
    act = np.convolve(np.abs(v), np.ones(int(.03 * SR)) / int(.03 * SR), 'same') > 10 ** (-38 / 20)
    gg = np.where(act, 10 ** (depth / 20), 1.0)
    if stop: gg[(tt >= 50.59) & (tt < 51.3)] = 0.0
    out = np.empty_like(gg); prev = 1.0; aA, aR = np.exp(-1 / (.06 * SR)), np.exp(-1 / (.45 * SR))
    for i in range(len(gg)): c = aA if gg[i] < prev else aR; prev = c * prev + (1 - c) * gg[i]; out[i] = prev
    return out
new = duck(voice / np.maximum(k, .5), t, DUCK_DB)
ratio = np.where(sm > 1e-3, new / np.maximum(sm, 1e-3), 1.0) * 10 ** (MUSIC_DB / 20)
film = F + ((ratio - 1) * music.T).T
# 4) intro: VO through the film's voice chain, same level as the film VO; a piece of the de-ducked music under it
NI = int(INTRO * SR); ti = np.arange(NI) / SR
vi = np.zeros(NI); x = load(H / 'intro/audio/intro_1.mp3'); i0 = int(IO * SR); vi[i0:i0 + len(x)] = x[:NI - i0]
g['OUT'] = tmp / 'x.wav'; vi = g['ff'](vi, "highpass=f=85,equalizer=f=220:t=q:w=1:g=-2,equalizer=f=3400:t=q:w=1.4:g=2.5,equalizer=f=9000:t=h:w=0.7:g=1.5,"
                     "deesser=i=0.35:m=0.5:f=0.5,acompressor=threshold=-21dB:ratio=2.8:attack=6:release=140:makeup=2:knee=4")
vi *= 10 ** ((-16 - g['lufs'](vi)) / 20)
a = int(ICHUNK * SR); clean = music[a:a + NI] / np.maximum(sm[a:a + NI] * fade[a:a + NI], 1e-3)[:, None]
mi = clean * (duck(vi, ti, DUCK_DB, False) * 10 ** (MUSIC_DB / 20) * np.clip(ti / 1.0, 0, 1) * np.clip((INTRO - ti) / .6, 0, 1))[:, None]
si = load(H / 'intro/intro_sfx.wav') if (H / 'intro/intro_sfx.wav').exists() else np.zeros(NI)
intro = k0 * (mi + (vi + .5 * si[:NI])[:, None])
mix = np.concatenate([intro, film]); mix /= np.abs(mix).max() * 1.02
raw = tmp / 'raw.wav'; wav(mix, raw, 2)
e = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(raw), '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
j = json.loads(e[e.rindex('{'):e.rindex('}') + 1])
af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
      f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,alimiter=limit=0.708:level=false")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(raw), '-af', af, '-ar', str(SR), str(OUT)], check=True)
print('audio ->', OUT)
