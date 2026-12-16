#!/usr/bin/env python3
"""Fjern det magenta/rosa anstrøket på kort-miniatyrene og gi dem en varm,
lett rød tone som matcher resten (sommerfuglene / aksentfargen).

Idempotent: hopper over bilder som alt er omfarget (blå <= grønn i snitt).
Kjør: python3 recolor_thumbs.py
"""
import glob
import os
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))

for path in sorted(glob.glob(os.path.join(ROOT, "kategorier/thumbs/*.png"))):
    im = Image.open(path).convert("RGBA")
    a = np.asarray(im).astype(np.float32)
    rgb = a[..., :3]
    al = a[..., 3:4]
    vis = rgb[a[..., 3] > 40]
    if len(vis) and np.median(vis[:, 2]) <= np.median(vis[:, 1]):
        print("hopper over (alt omfarget):", os.path.basename(path))
        continue
    L = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    out = np.stack([L, L * 0.90, L * 0.87], axis=-1)       # subtil varm/rød tone
    out = np.concatenate([np.clip(out, 0, 255), al], axis=-1).astype(np.uint8)
    Image.fromarray(out, "RGBA").save(path)
    print("omfarget:", os.path.basename(path))
