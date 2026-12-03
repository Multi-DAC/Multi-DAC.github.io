"""Render the atlas's still images with the live field's own shader (assets/js/atlas.js), so a still and the live
chart can never drift apart in look.

    python tools/insets.py            # writes assets/atlas/*.webp
    python tools/insets.py games      # one of them

Each inner page's head carries an inset: its place on the chart, at that place's scale. The two chart-* images are
the home page's fallback when there is no JavaScript or no WebGL. Serves this repository on 127.0.0.1:8172.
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


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    names = sys.argv[1:] or list(VIEWS)
    OUT.mkdir(parents=True, exist_ok=True)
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
                pg.goto(f'http://127.0.0.1:{PORT}/tools/inset.html?view={re_},{im},{width},{deg}')
                pg.wait_for_function('window.__atlas !== undefined', timeout=10000)
                pg.wait_for_timeout(300)
                png = pg.screenshot()
                im_ = Image.open(io.BytesIO(png)).convert('RGB')
                out = OUT / f'{name}-{w}.webp'
                im_.save(out, 'WEBP', quality=82, method=6)
                print(out.relative_to(ROOT), w, h, out.stat().st_size)
                ctx.close()
        b.close()
    srv.shutdown()


if __name__ == '__main__':
    main()
