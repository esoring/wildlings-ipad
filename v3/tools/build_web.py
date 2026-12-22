"""Build the browser version of Wildlings 3.0 into build/site/.

    pip install pygbag
    python tools/build_web.py          (add --docs to also refresh ../docs/v3/ for GitHub Pages)

The page around the game lives in tools/web/: a loading screen, and on-screen
controls (D-pad, A, B, MENU, MAP and RUN) that step aside as soon as a key is
pressed. The game reads the controls through wildlings/touch.py. The pictures
there are painted by tools/cover.py.

The result is a plain folder of static files: open build/site/index.html
through any web server (for a quick local test:
`python -m http.server -d build/site 8000`, then visit http://127.0.0.1:8000/
-- use 127.0.0.1, not "localhost", which puts the runtime in developer mode).

Unlike a default pygbag build, everything the page needs ships inside the
folder (Python runtime, pygame, the package index), so it also works on hosts
that only allow a page to load its own files.
The runtime comes from the public pygame-web/archives repository on GitHub
and is downloaded once into build/runtime/.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
STAGE = BUILD / "stage" / "wildlings"
RUNTIME = BUILD / "runtime"
SITE = BUILD / "site"

RAW = "https://raw.githubusercontent.com/pygame-web/archives/main/"
PYVER = "312"
CDN_FILES = [
    "0.9/default.tmpl", "0.9/pythons.js", "0.9/cpythonrc.py", "0.9/browserfs.min.js",
    "0.9/empty.html", "0.9/empty.ogg", "0.9/favicon.png", "0.9/vt.js", "0.9/vtx.js",
    "0.9/vt/xterm.js", "0.9/vt/xterm.css", "0.9/vt/xterm-addon-image.js",
    f"0.9/cpython{PYVER}/main.js", f"0.9/cpython{PYVER}/main.data", f"0.9/cpython{PYVER}/main.wasm",
    f"repo/index-090-cp{PYVER}.json", "repo/repodata.json",
    f"repo/cp{PYVER}/pygame_static-1.0-cp{PYVER}-cp{PYVER}-wasm32_bi_emscripten.whl",
]

VIEWPORT = ('    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, '
            'user-scalable=no, viewport-fit=cover">\n')
WEB = Path(__file__).resolve().parent / "web"
PICTURES = ("cover.jpg", "logo.png", "runner.png", "icon.png")

PYGPI_PATCH = '''
# Wildlings: read the package index shipped next to the game instead of
# pygame-web.github.io, so the page works where other hosts are blocked.
try:
    import platform as _pf
    _here = str(_pf.window.location.href).split("#")[0].split("?")[0]
    os.environ["PYGPI"] = _here[: _here.rfind("/") + 1] + "cdn/repo/"
    del _here
except Exception as _e:
    print("PYGPI setup failed", _e)
'''


PACK_PATCH = '''    if (url === "wildlings.apk") {
        const pack = MM[trackid];
        pack.data = await window.wlGame;
        pack.pos = pack.len = pack.data.byteLength;
        pack.avail = true;
        return
    }
'''


def fetch_runtime():
    for rel in CDN_FILES:
        dest = RUNTIME / rel
        if dest.exists() and dest.stat().st_size > 0:
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        print("downloading", rel)
        with urllib.request.urlopen(RAW + rel) as r, open(dest, "wb") as f:
            shutil.copyfileobj(r, f)


def replace_once(text, old, new, what):
    if text.count(old) != 1:
        sys.exit(f"build_web: could not patch {what} (pattern found {text.count(old)} times)")
    return text.replace(old, new)


def main():
    fetch_runtime()

    # 1. stage only the game sources and let pygbag pack them into an .apk
    shutil.rmtree(STAGE.parent, ignore_errors=True)
    STAGE.mkdir(parents=True)
    shutil.copy(ROOT / "main.py", STAGE / "main.py")
    shutil.copytree(ROOT / "wildlings", STAGE / "wildlings",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    subprocess.run([sys.executable, "-m", "pygbag", "--build",
                    "--template", str(RUNTIME / "0.9/default.tmpl"),
                    "--cdn", "cdn/", "--title", "Wildlings", "--no_opt",
                    "--width", "960", "--height", "640", str(STAGE)], check=False)
    web = STAGE / "build" / "web"
    if not (web / "wildlings.apk").exists():
        sys.exit("build_web: pygbag did not produce wildlings.apk")

    # 2. assemble the site
    shutil.rmtree(SITE, ignore_errors=True)
    (SITE / "cdn").mkdir(parents=True)
    shutil.copy(web / "wildlings.apk", SITE / "wildlings.apk")
    for rel in CDN_FILES:
        if rel.endswith(".tmpl"):
            continue
        sub = rel.split("/", 1)[1] if rel.startswith("0.9/") else rel
        dest = SITE / "cdn" / sub
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(RUNTIME / rel, dest)

    # 3. patches: absolute runtime address, local package index
    html = (web / "index.html").read_text()
    html = replace_once(html, '    cdn : "cdn/",', '    cdn : new URL("cdn/", document.baseURI).href,', "index.html cdn")
    html = html.replace('    <link rel="prefetch" href="cdn/pythonrc.py">\n', "")
    if not html.lstrip().lower().startswith("<!doctype"):
        html = "<!DOCTYPE html>\n" + html
    pack = (SITE / "wildlings.apk").read_bytes()
    sizes = {f.name: f.stat().st_size for f in (SITE / "cdn" / f"cpython{PYVER}").iterdir()}
    head = (WEB / "head.html").read_text().replace("{{VERSION}}", hashlib.sha1(pack).hexdigest()[:10])
    page = (WEB / "page.html").read_text().replace("{{SIZES}}", json.dumps({**sizes, "wildlings.apk": len(pack)}))
    html = replace_once(html, "    <title>Wildlings</title>\n", head, "title")
    html = replace_once(html, "</body>", page + "</body>", "page")
    html = replace_once(html, 'href="favicon.png" sizes="16x16"', 'href="icon.png"', "icon")
    html = replace_once(html, '        prompt = fnt.render("Ready to start !", True, "blue")',
                        '        platform.window.wlWait = 1\n        prompt = fnt.render("", True, "blue")', "start prompt")
    # one viewport rule (no zoom, use the whole screen), a dark background, and the page places the canvas itself
    html = replace_once(html, '    <meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
                              '    <meta name="viewport" content="height=device-height, initial-scale=1.0">\n',
                        VIEWPORT, "viewport")
    html = replace_once(html, "    user_canvas_managed : 0,", "    user_canvas_managed : 1,", "canvas management")
    html = replace_once(html, 'platform.document.body.style.background = "#7f7f7f"',
                        'platform.document.body.style.background = "#1b2033"', "page background")
    html = replace_once(html, "background-color:powderblue;", "background-color:#1b2033;", "first background")
    (SITE / "index.html").write_text(html)

    for f in PICTURES:
        shutil.copy(WEB / f, SITE / f)
    for f in ("jersey15.ttf", "OFL.txt"):
        shutil.copy(ROOT / "wildlings" / "assets" / "fonts" / f, SITE / f)

    # the game pack is already on its way (tools/web/head.html)
    js = SITE / "cdn" / "pythons.js"
    anchor = "    var response = await fetch(url, flags || FETCH_FLAGS);\n\n    checkStatus(response)\n\n    const reader"
    js.write_text(replace_once(js.read_text(), anchor, PACK_PATCH + anchor, "pythons.js"))

    rc = SITE / "cdn" / "cpythonrc.py"
    anchor = '    os.environ["APPDATA"] = home\n    del home\n'
    rc.write_text(replace_once(rc.read_text(), anchor, anchor + PYGPI_PATCH, "cpythonrc.py"))

    idx = SITE / "cdn" / "repo" / f"index-090-cp{PYVER}.json"
    data = json.loads(idx.read_text())
    data["-CDN-"] = "cdn/repo/"
    idx.write_text(json.dumps(data))

    if "--docs" in sys.argv:
        # This project lives in the v3/ folder of the wildlings-ipad repository. GitHub Pages serves that
        # repository's docs/ folder: the beta at its root, 2.0 in docs/v2/, 2.0 Touch in docs/touch/, this in docs/v3/.
        docs = ROOT.parent / "docs" / "v3"
        if not docs.parent.is_dir():
            sys.exit(f"--docs: {docs.parent} not found; run this from the v3/ folder of the repository")
        shutil.rmtree(docs, ignore_errors=True)
        shutil.copytree(SITE, docs)
        print("copied to", docs)

    size = sum(f.stat().st_size for f in SITE.rglob("*") if f.is_file())
    print(f"\nsite ready: {SITE}  ({size / 1e6:.1f} MB, {sum(1 for f in SITE.rglob('*') if f.is_file())} files)")


if __name__ == "__main__":
    os.chdir(ROOT)
    main()
