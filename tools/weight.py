"""Page weight as a browser actually loads it: every response body, before any scrolling or any video playing.

    python tools/weight.py OUT_JSON [page ...]      # pages: paths like / /games/ (default: the main ones)

Serves this repository on 127.0.0.1:8174 and loads each page at 390x844 (a phone, 2.625x) and 1920x1080, waits for
the network to settle, and sums the bytes of every response. Lazy images below the fold are not fetched until a
reader scrolls, which is the point; video is preload="none" and is counted only if something fetched it.
"""
import json
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PORT = 8174


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    out = Path(sys.argv[1])
    pages = sys.argv[2:] or ['/', '/games/', '/publications/', '/music/', '/truth-and-consequences/', '/about/', '/writing/', '/work/']
    Quiet.extensions_map['.js'] = 'text/javascript'
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    res = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--ignore-gpu-blocklist'])
        for path in pages:
            for (w, h, dsf, mob) in [(390, 844, 2.625, True), (1920, 1080, 1, False)]:
                ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dsf, is_mobile=mob)
                pg = ctx.new_page()
                got = []

                def on_resp(r):
                    try:
                        body = r.body()
                    except Exception:
                        body = b''
                    got.append((r.url.replace(f'http://127.0.0.1:{PORT}', ''), len(body)))
                pg.on('response', on_resp)
                pg.goto(f'http://127.0.0.1:{PORT}{path}', wait_until='networkidle')
                pg.wait_for_timeout(1500)
                total = sum(n for _, n in got)
                video = sum(n for u, n in got if u.endswith(('.webm', '.mp4')))
                res.append({'page': path, 'viewport': f'{w}x{h}@{dsf}', 'requests': len(got), 'bytes': total,
                            'kb': round(total / 1024, 1), 'video_bytes': video,
                            'largest': sorted(got, key=lambda x: -x[1])[:5]})
                print(f'{path:28s} {w}x{h}  {len(got):3d} requests  {total / 1024:8.1f} KB  (video {video})')
                ctx.close()
        b.close()
    srv.shutdown()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
