"""Assemble the 3D Takt film: 9 Seedance clips fitted to the narration windows,
transparent formula overlay on top, approved audio mix from the original film.
usage: python3 assemble.py OUT.mp4   (clips in clips/s1.mp4 .. s9.mp4)"""
import subprocess, sys, json
from pathlib import Path
D = Path(__file__).resolve().parent
EDGES = [0, 9.55, 21.0, 34.55, 43.0, 55.15, 76.95, 91.5, 108.35, 129.0]
ORIG = '/home/user/Loyha-/video/takt-film/Takt_Time_ATT_gorizontal_1080p.mp4'
def dur(f):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)]))
out = sys.argv[1]
fit = D / 'fit'; fit.mkdir(exist_ok=True)
for i in range(9):
    src = D / 'clips' / f's{i+1}.mp4'; tgt = EDGES[i+1] - EDGES[i]
    if not src.exists():   # placeholder until the clip arrives
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color=c=0x202328:s=1920x1080:r=30:d={tgt:.3f}',
                        '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', str(fit / f's{i+1}.mp4')], check=True); continue
    k = tgt / dur(src)
    vf = (f'setpts={k:.5f}*PTS,fps=30,scale=1920:1080:flags=lanczos,'
          f'eq=contrast=1.04:saturation=1.05,unsharp=5:5:0.5,trim=duration={tgt:.3f},setsar=1')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(src), '-an', '-vf', vf, '-c:v', 'libx264', '-crf', '14',
                    '-preset', 'medium', '-pix_fmt', 'yuv420p', str(fit / f's{i+1}.mp4')], check=True)
    print(f's{i+1}: {dur(src):.2f}s -> {tgt:.2f}s (x{k:.3f})', flush=True)
lst = fit / 'list.txt'; lst.write_text(''.join(f"file 's{i+1}.mp4'\n" for i in range(9)))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', str(fit / 'base.mp4')], check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(fit / 'base.mp4'), '-i', str(D / 'overlay.mov'), '-i', ORIG,
                '-i', str(D / 'overlay_end.mov'),
                '-filter_complex', '[1:v]trim=end_frame=3780,setpts=PTS-STARTPTS[o1];[o1][3:v]concat=n=2:v=1:a=0[ov];[0:v][ov]overlay=format=auto,format=yuv420p[v]', '-map', '[v]', '-map', '2:a',
                '-c:v', 'libx264', '-crf', '17', '-preset', 'slow', '-profile:v', 'high', '-movflags', '+faststart',
                '-c:a', 'copy', '-t', '129', out], check=True)
print('->', out, dur(out))
