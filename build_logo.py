#!/usr/bin/env python3
"""Bygg logo + alle ikoner fra sommerfugl-kilden (logo-src.jpg).

Alle tre sommerfuglene, original rødfarge, hvit bakgrunn fjernet, tynn svart
kontur. Ingen glød – den myke, nøytrale skyggen legges på hero-logoen som en
CSS drop-shadow (se style.css). Skriver: logo.png (transparent) +
favicon/apple-touch/icon-192/512/maskable. Kjør: python3 build_logo.py
"""
import os
import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "logo-src.jpg")

BG = (245, 245, 247)              # appens lyse bakgrunn #f5f5f7

im = Image.open(SRC).convert("RGB")


def flock(scale_h=1300):
    """Alle tre sommerfuglene, bakgrunn fjernet, trimmet. -> (RGBA, maske L)."""
    a = np.asarray(im).astype(np.int16)
    dist = (255 - a[..., 0]) + (255 - a[..., 1]) + (255 - a[..., 2])
    m = (dist > 110).astype(np.uint8) * 255
    mimg = Image.fromarray(m, "L").filter(ImageFilter.MedianFilter(3))
    arr = np.asarray(mimg)
    ys, xs = np.where(arr > 128)
    pad = 8
    x0, x1 = max(xs.min() - pad, 0), min(xs.max() + pad, im.width)
    y0, y1 = max(ys.min() - pad, 0), min(ys.max() + pad, im.height)
    cc = im.crop((x0, y0, x1, y1))
    mm = mimg.crop((x0, y0, x1, y1))
    s = scale_h / cc.height
    cc = cc.resize((int(cc.width * s), scale_h), Image.LANCZOS)
    mm = mm.resize(cc.size, Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
    out = Image.new("RGBA", cc.size, (0, 0, 0, 0))
    out.paste(cc, (0, 0), mm)
    return out, mm


def artwork():
    """Flokk med tynn svart kontur, transparent, trimmet tett. Ingen glød –
    den myke, nøytrale skyggen legges på hero-logoen i CSS (style.css)."""
    art, mask = flock()
    h = art.size[1]
    gp = max(2, int(h * 0.006))
    # tynn svart ramme rundt sommerfuglene (ligger under den røde fyllingen,
    # så den vises som en ren kontur rundt hver form)
    ow = max(2, int(h * 0.010))
    dil = mask.filter(ImageFilter.GaussianBlur(ow * 0.8)).point(lambda v: 255 if v > 42 else 0)
    outline = Image.new("RGBA", mask.size, (15, 15, 17, 255))
    outline.putalpha(dil)
    unit = Image.new("RGBA", (art.size[0] + 2 * gp, h + 2 * gp), (0, 0, 0, 0))
    unit.alpha_composite(outline, (gp, gp))
    unit.alpha_composite(art, (gp, gp))
    return unit.crop(unit.getbbox())


def square(img, size, content_frac, bg=None):
    """Skaler art så lengste side = size*content_frac, sentrer i size x size."""
    w, h = img.size
    target = size * content_frac
    s = target / max(w, h)
    r = img.resize((max(1, int(w * s)), max(1, int(h * s))), Image.LANCZOS)
    if bg is None:
        canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    else:
        canvas = Image.new("RGBA", (size, size), bg + (255,))
    canvas.alpha_composite(r, ((size - r.width) // 2, (size - r.height) // 2))
    return canvas


art = artwork()

# logo.png – transparent, til hero. Høy oppløsning (512) så retina-skjermer
# nedskalerer i stedet for å skalere opp -> skarpt, ikke uskarpt.
square(art, 512, 0.98).save(os.path.join(ROOT, "logo.png"))

# ikoner på lys bakgrunn
specs = [
    ("favicon.png", 64, 0.88),
    ("apple-touch-icon.png", 180, 0.78),
    ("icon-192.png", 192, 0.78),
    ("icon-512.png", 512, 0.78),
    ("icon-maskable-512.png", 512, 0.58),   # mer luft for maske-sikker sone
]
for name, size, frac in specs:
    img = square(art, size, frac, bg=BG)
    img.convert("RGB").save(os.path.join(ROOT, name))

print("Bygde logo.png +", ", ".join(n for n, _, _ in specs))
