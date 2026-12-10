"""Full soundtrack for the Takt Time film with its intro (8.4 s + 129 s = 137.4 s) on the user's song.
voice and SFX of the film exactly as build/audio.py makes them (audio/vo.wav through its voice chain, -16 LUFS);
intro VO (intro/audio/intro_1.mp3 at 0.5 s) through the same chain and level; intro SFX (intro/intro_sfx.wav).
Music: SONG from SONG_AT s, EQ dip where the voice lives, MUSIC_LUFS, ducked DUCK_DB under speech
(attack 60 ms, release 450 ms), silent for a moment when the line stops (film 50.59-51.3 s), 1 s fade-in, 3 s fade-out.
Two-pass loudnorm -14 LUFS + limiter.   usage: mix_song.py OUT.wav"""
import json, os, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent.parent; SR = 48000; OUT = Path(sys.argv[1])
SONG = H / os.environ.get('SONG', 'music/AShamaluevMusic_Epic_Motivational_Music_2.m4a')
SONG_AT, MUSIC_LUFS, DUCK_DB = float(os.environ.get('SONG_AT', 0)), float(os.environ.get('MUSIC_LUFS', -19)), float(os.environ.get('DUCK_DB', -11))
INTRO, IO = 8.4, 0.5
tmp = Path(tempfile.mkdtemp())
# film voice + SFX from audio.py (run without a song: everything up to the final mix)
src = (H / 'build/audio.py').read_text(); src = src[:src.index('mix = music + ')]
g = {'__name__': 'audio', '__file__': str(H / 'build/audio.py')}; argv = sys.argv; sys.argv = ['audio.py', str(tmp / 'x.wav')]
exec(compile(src, 'audio.py', 'exec'), g); sys.argv = argv
load, ff, lufs = g['load'], g['ff'], g['lufs']
NI = int(INTRO * SR)
vi = np.zeros(NI); x = load(H / 'intro/audio/intro_1.mp3'); i0 = int(IO * SR); vi[i0:i0 + len(x)] = x[:NI - i0]
vi = ff(vi, "highpass=f=85,equalizer=f=220:t=q:w=1:g=-2,equalizer=f=3400:t=q:w=1.4:g=2.5,equalizer=f=9000:t=h:w=0.7:g=1.5,"
            "deesser=i=0.35:m=0.5:f=0.5,acompressor=threshold=-21dB:ratio=2.8:attack=6:release=140:makeup=2:knee=4")
vi *= 10 ** ((-16 - lufs(vi)) / 20)
si = load(H / 'intro/intro_sfx.wav'); si = np.pad(si, (0, max(0, NI - len(si))))[:NI]
voice = np.concatenate([vi, g['voice']]); sfx = np.concatenate([si, g['sfx']]) * .5
N = len(voice); t = np.arange(N) / SR; T = N / SR
# music
song = load(SONG, 2); a = int(SONG_AT * SR); m = song[a:a + N]; music = np.zeros((N, 2)); music[:len(m)] = m
music = ff(music, "highpass=f=35,equalizer=f=2800:t=q:w=1.2:g=-5,equalizer=f=1200:t=q:w=1:g=-2,equalizer=f=250:t=q:w=1:g=-1.5", 2)
music *= 10 ** ((MUSIC_LUFS - lufs(music, 2)) / 20)
act = np.convolve(np.abs(voice), np.ones(int(.03 * SR)) / int(.03 * SR), 'same') > 10 ** (-38 / 20)
gg = np.where(act, 10 ** (DUCK_DB / 20), 1.0)
gg[(t >= INTRO + 50.59) & (t < INTRO + 51.3)] = 0.0
sm = np.empty_like(gg); prev = 1.0; aA, aR = np.exp(-1 / (.06 * SR)), np.exp(-1 / (.45 * SR))
for i in range(N): c = aA if gg[i] < prev else aR; prev = c * prev + (1 - c) * gg[i]; sm[i] = prev
music *= (sm * np.clip(t / 1.0, 0, 1) * np.clip((T - t) / 3.0, 0, 1))[:, None]
mix = music + (voice + sfx)[:, None]; mix /= np.abs(mix).max() * 1.02
raw = tmp / 'raw.wav'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', '2', '-i', '-', str(raw)], input=np.ascontiguousarray(mix).tobytes(), check=True)
e = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(raw), '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
j = json.loads(e[e.rindex('{'):e.rindex('}') + 1])
af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
      f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,alimiter=limit=0.708:level=false")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(raw), '-af', af, '-ar', str(SR), str(OUT)], check=True)
print('audio ->', OUT, f'({T:.1f} s)')
