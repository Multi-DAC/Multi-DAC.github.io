"""Render pages at the review sizes with headless Chromium (Playwright), for looking at.

    python tools/shots.py OUT_DIR [--pages home,games,...] [--sizes 1920x1080,...] [--full] [--reduced] [--nojs]

Serves this repository on 127.0.0.1:8170. Each shot waits for the fonts and, on the home page, for the live field to
have drawn (or for its still frame). Writes NAME_WxH[_rm|_nojs].png (the viewport) and, with --full, the whole page
as NAME_WxH_full.jpg. Prints console errors and failed requests, which a review should read.
"""
import argparse
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PORT = 8170
PAGES = {
    'home': '/',
    'games': '/games/',
    'book': '/truth-and-consequences/',
    'publications': '/publications/',
    'music': '/music/',
    'writing': '/writing/',
    'about': '/about/',
    'work': '/work/',
    'sample': '/truth-and-consequences/sample/',
    'selected': '/writing/selected/',
    'predictions': '/work/predictions/',
}
SIZES = [(1920, 1080), (1366, 768), (390, 844), (844, 390)]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--pages', default='home')
    ap.add_argument('--sizes', default=None)
    ap.add_argument('--full', action='store_true')
    ap.add_argument('--reduced', action='store_true')
    ap.add_argument('--nojs', action='store_true')
    ap.add_argument('--scroll', type=int, default=0, help='scroll this many px before the viewport shot')
    ap.add_argument('--hover', default=None, help='hover this selector (mouse) and wait for the zoom before the shot')
    ap.add_argument('--tabs', type=int, default=0, help='press Tab this many times before the shot (focus check)')
    ap.add_argument('--tag', default='', help='suffix for the file name')
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    sizes = SIZES if not a.sizes else [tuple(int(v) for v in s.split('x')) for s in a.sizes.split(',')]
    Quiet.extensions_map['.js'] = 'text/javascript'
    Quiet.extensions_map['.webm'] = 'video/webm'
    Quiet.extensions_map['.webp'] = 'image/webp'
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    problems = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--ignore-gpu-blocklist', '--enable-webgl', '--mute-audio'])
        for name in a.pages.split(','):
            url = f'http://127.0.0.1:{PORT}{PAGES.get(name, name)}'
            for (w, h) in sizes:
                phone = min(w, h) < 500
                ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2 if phone else 1,
                                    is_mobile=phone, has_touch=phone,
                                    reduced_motion='reduce' if a.reduced else 'no-preference',
                                    java_script_enabled=not a.nojs)
                pg = ctx.new_page()
                pg.on('console', lambda m, n=name, s=(w, h): m.type == 'error' and problems.append(f'{n} {s} console: {m.text}'))
                pg.on('pageerror', lambda e, n=name: problems.append(f'{n} pageerror: {e}'))
                pg.on('requestfailed', lambda r, n=name: problems.append(f'{n} failed: {r.url}'))
                pg.on('response', lambda r, n=name: r.status >= 400 and '/Drift/' not in r.url and problems.append(f'{n} {r.status}: {r.url}'))
                pg.goto(url, wait_until='load')
                if not a.nojs:
                    pg.evaluate('document.fonts.ready')
                    pg.wait_for_timeout(400)
                    if name == 'home':
                        pg.wait_for_function('!window.__atlas || window.__atlas.frames > 40 || !window.__atlas.running', timeout=15000)
                else:
                    pg.wait_for_timeout(500)
                if a.scroll:
                    pg.evaluate(f'window.scrollTo(0, {a.scroll})')
                    pg.wait_for_timeout(500)
                if a.hover:
                    pg.hover(a.hover)
                    pg.wait_for_timeout(2600)
                for _ in range(a.tabs):
                    pg.keyboard.press('Tab')
                    pg.wait_for_timeout(120)
                if a.tabs:
                    pg.wait_for_timeout(2400)
                tag = ('_rm' if a.reduced else ('_nojs' if a.nojs else '')) + a.tag
                pg.screenshot(path=str(out / f'{name}_{w}x{h}{tag}.png'))
                if a.full:
                    pg.screenshot(path=str(out / f'{name}_{w}x{h}{tag}_full.jpg'), full_page=True, type='jpeg', quality=72)
                ctx.close()
        b.close()
    srv.shutdown()
    for line in problems:
        print(line)
    print('problems:', len(problems))


if __name__ == '__main__':
    main()
