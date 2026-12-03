"""Render the atlas's still images with the live field's own shader (assets/js/atlas.js), so a still and the live
chart can never drift apart in look.

    python tools/insets.py                    # writes assets/atlas/*.webp
    python tools/insets.py games              # one of them
    python tools/insets.py --out=DIR games    # somewhere else, to compare with the committed ones

Each inner page's head carries an inset: its place on the chart, at that place's scale. The two chart-* images are
the home page's fallback when there is no JavaScript or no WebGL. Serves this repository on 127.0.0.1:8172, plus one
page that exists only inside this server, /__inset, which holds the field and nothing else. (It used to be a file,
tools/inset.html, which the live site would have served too.)
"""
import io
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'assets' / 'atlas'
PORT = 8172

# name: (re, im, width in complex units, rotation in degrees, [(pixel width, pixel height), ...])
BAND = [(2000, 520), (900, 420)]
VIEWS = {
    'games': (-0.7585, 0.1120, 0.06, 0, BAND),            # Seahorse Valley
    'publications': (-1.335, 0.0, 0.36, 0, BAND),          # the period-doubling cascade, down to the Feigenbaum point
    'music': (0.3800, -0.1870, 0.018, 0, BAND),            # the 11/13 bulb, thirteen arms
    'writing': (-0.1080, 0.8650, 0.42, 0, BAND),            # the 1/3 bulb and its three arms
    'about': (-1.0, 0.3, 0.62, 0, BAND),                    # the period-2 disc's upper coast, its own bulbs and arms
    'work': (-1.7600, 0.0, 0.065, 0, BAND),                # the copy of the set on the antenna, at -1.7549
    'book': (-0.36, 0.0, 2.9, 0, BAND),                     # the main cardioid
    'chart-land': (-0.42, 0.0, 4.6, 0, [(1600, 900)]),      # the home fallback, landscape
    'chart-port': (-0.62, 0.0, 2.9, 90, [(900, 1500)]),     # the home fallback, upright: the antenna points up
}

# The renderer page: the field alone, full-window, drawn once (data-still) at ?view=re,im,width[,degrees].
INSET_PAGE = b'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="robots" content="noindex" />
<title>atlas inset renderer (tools/insets.py)</title>
<style>html, body { margin: 0; background: #07080c; } [data-atlas] { position: fixed; inset: 0; } canvas { position: absolute; inset: 0; width: 100%; height: 100%; }</style>
</head>
<body>
<div data-atlas data-still></div>
<script>
  var v = new URLSearchParams(location.search).get('view');
  if (v) document.querySelector('[data-atlas]').setAttribute('data-view', v);
</script>
<script src="/assets/js/atlas.js"></script>
</body>
</html>
'''


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path.split('?', 1)[0] == '/__inset':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(INSET_PAGE)))
            self.end_headers()
            self.wfile.write(INSET_PAGE)
            return
        super().do_GET()


def main():
    args = sys.argv[1:]
    out_dir = OUT
    for a in [a for a in args if a.startswith('--out=')]:
        out_dir = Path(a.split('=', 1)[1]).resolve()
        args.remove(a)
    names = args or list(VIEWS)
    out_dir.mkdir(parents=True, exist_ok=True)
    Quiet.extensions_map['.js'] = 'text/javascript'
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--ignore-gpu-blocklist'])
        for name in names:
            re_, im, width, deg, sizes = VIEWS[name]
            for (w, h) in sizes:
                ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=1)
                pg = ctx.new_page()
                pg.goto(f'http://127.0.0.1:{PORT}/__inset?view={re_},{im},{width},{deg}')
                pg.wait_for_function('window.__atlas !== undefined', timeout=10000)
                pg.wait_for_timeout(300)
                png = pg.screenshot()
                im_ = Image.open(io.BytesIO(png)).convert('RGB')
                out = out_dir / f'{name}-{w}.webp'
                im_.save(out, 'WEBP', quality=82, method=6)
                print(out, w, h, out.stat().st_size)
                ctx.close()
        b.close()
    srv.shutdown()


if __name__ == '__main__':
    main()
