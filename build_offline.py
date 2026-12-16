#!/usr/bin/env python3
"""Bygg én selvstendig offline-HTML av Røntgenprosedyrer.

Alt (CSS, JS, data, bilder, font) bakes inn i én fil. Ingen nett kreves for
å laste appen. Innholdet pakkes til slutt som én base64-streng som dekodes i
nettleseren, slik at koden ikke uten videre kan redigeres av andre.
"""
import base64
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "Rontgenprosedyrer-offline.html")


def rd(path, binary=False):
    mode = "rb" if binary else "r"
    kw = {} if binary else {"encoding": "utf-8"}
    with open(os.path.join(ROOT, path), mode, **kw) as f:
        return f.read()


def datauri(path, mime):
    b64 = base64.b64encode(rd(path, binary=True)).decode("ascii")
    return "data:%s;base64,%s" % (mime, b64)


def replace_once(text, old, new, label):
    n = text.count(old)
    if n != 1:
        sys.exit("FEIL: '%s' funnet %d ganger (forventet 1)" % (label, n))
    return text.replace(old, new)


# ---- Les kildene -----------------------------------------------------------
html = rd("index.html")
css = rd("style.css")
js = rd("app.js")
data_json = rd("prosedyrer_rontgen.json").strip()

# ---- 1) Font inn i CSS -----------------------------------------------------
font_uri = datauri("fonts/inter-latin-wght-normal.woff2", "font/woff2")
css = replace_once(
    css,
    'url("fonts/inter-latin-wght-normal.woff2") format("woff2-variations")',
    'url("%s") format("woff2-variations")' % font_uri,
    "font-url",
)

# ---- 2) Miniatyrbilder inn i JS -------------------------------------------
thumbs = {
    "kategorier/thumbs/Caput.png": "Caput.png",
    "kategorier/thumbs/Thorax Abdomen.png": "Thorax Abdomen.png",
    "kategorier/thumbs/Columna.png": "Columna.png",
    "kategorier/thumbs/Bekken.png": "Bekken.png",
    "kategorier/thumbs/Overekstremitet.png": "Overekstremitet.png",
    "kategorier/thumbs/Underekstremitet.png": "Underekstremitet.png",
}
for ref, fname in thumbs.items():
    uri = datauri("kategorier/thumbs/" + fname, "image/png")
    js = replace_once(js, '"%s"' % ref, '"%s"' % uri, "thumb " + ref)

# ---- 3) JSON hentes fra innbakt variabel i stedet for fetch ----------------
fetch_block = (
    '  fetch("prosedyrer_rontgen.json")\n'
    "    .then((res) => {\n"
    '      if (!res.ok) throw new Error("HTTP " + res.status);\n'
    "      return res.json();\n"
    "    })"
)
js = replace_once(js, fetch_block, "  Promise.resolve(__PROSEDYRE_DATA__)", "json-fetch")
js = "var __PROSEDYRE_DATA__ = " + data_json + ";\n" + js

# ---- 4) Slå av service worker (ikke relevant for en lokal fil) -------------
js = replace_once(js, 'if ("serviceWorker" in navigator) {', "if (false) {", "sw-guard")

# ---- 5) Bygg index.html om til selvstendig dokument ------------------------
logo_uri = datauri("logo.png", "image/png")
favicon_uri = datauri("favicon.png", "image/png")
apple_uri = datauri("apple-touch-icon.png", "image/png")

html = replace_once(
    html,
    '<link rel="icon" type="image/png" href="favicon.png">',
    '<link rel="icon" type="image/png" href="%s">' % favicon_uri,
    "favicon",
)
html = replace_once(
    html,
    '<link rel="apple-touch-icon" href="apple-touch-icon.png">',
    '<link rel="apple-touch-icon" href="%s">' % apple_uri,
    "apple-icon",
)
html = replace_once(html, '<link rel="manifest" href="manifest.json">\n  ', "", "manifest")
html = replace_once(
    html,
    '<link rel="preload" href="fonts/inter-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>\n  ',
    "",
    "font-preload",
)
html = replace_once(
    html,
    '<link rel="stylesheet" href="style.css?v=DEPLOY_ID">',
    "<style>\n%s\n</style>" % css,
    "stylesheet",
)
html = replace_once(
    html,
    '<img class="logo" src="logo.png" alt="Røntgenprosedyrer">',
    '<img class="logo" src="%s" alt="Røntgenprosedyrer">' % logo_uri,
    "logo",
)
html = replace_once(
    html,
    '<script src="app.js?v=DEPLOY_ID"></script>',
    "<script>\n%s\n</script>" % js,
    "appjs",
)

inner = html

# ---- 6) Pakk hele dokumentet som én base64-streng (ikke redigerbart) -------
payload = base64.b64encode(inner.encode("utf-8")).decode("ascii")

outer = (
    "<!DOCTYPE html>\n"
    '<html lang="no">\n<head>\n<meta charset="utf-8">\n'
    '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
    '<meta name="theme-color" content="#f5f5f7">\n'
    "<title>Røntgenprosedyrer</title>\n"
    "<style>html,body{margin:0;background:#f5f5f7}"
    "@media(prefers-color-scheme:dark){html,body{background:#000}}</style>\n"
    "</head>\n<body>\n"
    "<script>\n"
    "/* Røntgenprosedyrer – selvstendig offline-utgave. Innholdet er pakket og\n"
    "   dekodes her i nettleseren. */\n"
    'var P="' + payload + '";\n'
    "var b=atob(P),n=b.length,a=new Uint8Array(n);\n"
    "for(var i=0;i<n;i++)a[i]=b.charCodeAt(i);\n"
    'var doc=new TextDecoder("utf-8").decode(a);\n'
    "document.open();document.write(doc);document.close();\n"
    "</script>\n"
    "</body>\n</html>\n"
)

with open(OUT, "w", encoding="utf-8") as f:
    f.write(outer)

print("OK ->", OUT)
print("Inner (ukomprimert):  %6.1f KB" % (len(inner.encode("utf-8")) / 1024))
print("Ferdig fil (base64):  %6.1f KB" % (len(outer.encode("utf-8")) / 1024))
