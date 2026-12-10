"""Horizontal film renderer.  still OUT t1 t2 ... | render OUT.mp4 T0 T1 CHUNKS"""
import asyncio, functools, http.server, io, socketserver, subprocess, sys, threading
from pathlib import Path
import numpy as np
from PIL import Image
from playwright.async_api import async_playwright
ROOT = Path(__file__).resolve().parent.parent
URL = '/' + __import__('os').environ.get('PAGE', 'film.html'); FPS, SUB, SHUT = 30, 2, .5  # PAGE=intro.html renders the intro
def serve(port):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', port), functools.partial(Q, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start(); return srv
async def page(p, port):
    b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium', args=['--disable-gpu', '--force-color-profile=srgb'])
    pg = await b.new_page(viewport={'width': 1920, 'height': 1080})
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(f'http://127.0.0.1:{port}{URL}')
    await pg.wait_for_function('window.ready === true', timeout=180000)
    await pg.add_style_tag(content='*,*::before,*::after{transition:none!important}')
    return b, pg, errs
async def grab(pg, t):
    await pg.evaluate(f'window.seek({t:.5f})')
    await pg.evaluate('new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))')
    return await pg.screenshot(type='jpeg', quality=95, clip={'x': 0, 'y': 0, 'width': 1920, 'height': 1080})
async def still(out, ts):
    srv = serve(8870); out = Path(out); out.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        b, pg, errs = await page(p, 8870)
        for t in ts: (out / f's_{t:06.2f}.jpg').write_bytes(await grab(pg, t))
        await b.close()
    srv.shutdown(); print('errors:', errs[:5])
async def worker(out, f0, f1, port):
    srv = serve(port)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1920x1080', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-crf', '14', '-preset', 'fast', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    async with async_playwright() as p:
        b, pg, errs = await page(p, port)
        for i in range(f0, f1):
            acc = None
            for j in range(SUB):
                t = i / FPS + ((j + .5) / SUB - .5) * SHUT / FPS
                f = np.asarray(Image.open(io.BytesIO(await grab(pg, t))).convert('RGB'), np.float32)
                acc = f if acc is None else acc + f
            enc.stdin.write((acc / SUB + .5).clip(0, 255).astype(np.uint8).tobytes())
            if i % 150 == 0: print(out, i, flush=True)
        await b.close()
    enc.stdin.close(); enc.wait(); srv.shutdown(); print('done', out, errs[:3], flush=True)
if __name__ == '__main__':
    if sys.argv[1] == 'still': asyncio.run(still(sys.argv[2], [float(x) for x in sys.argv[3:]]))
    elif sys.argv[1] == 'part': asyncio.run(worker(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])))
    else:
        out, t0, t1, ch = sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5])
        F0, F1 = round(t0 * FPS), round(t1 * FPS); per = -(-(F1 - F0) // ch)
        parts = [f'{out[:-4]}_{k}.mp4' for k in range(ch)]
        ps = [subprocess.Popen([sys.executable, __file__, 'part', parts[k], str(F0 + k * per), str(min(F1, F0 + (k + 1) * per)), str(8880 + k)]) for k in range(ch)]
        for p_ in ps: p_.wait()
        lst = Path(out[:-4] + '_list.txt'); lst.write_text(''.join(f"file '{Path(x).name}'\n" for x in parts))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', out], check=True); print('video ->', out)
