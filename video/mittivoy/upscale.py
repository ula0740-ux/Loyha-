"""Cut the 10 storyboard panels (left->right, top row 1-5, bottom row 6-10) and upscale x4 with EDSR."""
import sys, cv2
from pathlib import Path
SRC, MODEL = sys.argv[1], sys.argv[2]
XS = [(8, 393), (404, 789), (800, 1184), (1194, 1580), (1590, 1975)]; YS = [(6, 392), (400, 787)]
im = cv2.imread(SRC)
sr = cv2.dnn_superres.DnnSuperResImpl_create(); sr.readModel(MODEL); sr.setModel('edsr', 4)
out = Path(__file__).parent / 'panels'; out.mkdir(exist_ok=True)
k = 0
for (y0, y1) in YS:
    for (x0, x1) in XS:
        k += 1; p = im[y0 + 2:y1 - 2, x0 + 2:x1 - 2]
        up = sr.upsample(p)
        cv2.imwrite(str(out / f'p{k:02d}.png'), up); print(k, p.shape, '->', up.shape, flush=True)
