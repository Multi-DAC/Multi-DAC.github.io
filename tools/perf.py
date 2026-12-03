"""Measure the home page's live field, and check every condition under which it must stop.

    python tools/perf.py OUT_JSON [--headed]

Serves this repository on 127.0.0.1:8173. For each case: CPU throttling through the DevTools protocol
(Emulation.setCPUThrottlingRate), 8 s of frame intervals counted by requestAnimationFrame in the page, and the field's
own quality state (window.__atlas). Note what throttling does not do: it slows the CPU, not the GPU. The field's GPU
cost is guarded separately, by the measured step-down in atlas.js (resolution first, then every other frame), and
the --headed run uses this machine's real GPU while the headless run uses Chromium's software renderer (SwiftShader),
which is far slower than any phone GPU: a worst case for the step-down.

Then the stop conditions: a hidden tab, prefers-reduced-motion, the chart scrolled out of view, and the page's own
"Hold still" switch. Each must leave window.__atlas.running false and the frame count still.
"""
import json
import statistics
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PORT = 8173
COUNTER = """window.__ft = []; (function f(t){ if (window.__lt) window.__ft.push(t - window.__lt); window.__lt = t; requestAnimationFrame(f); })(performance.now());"""


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def stats(ft):
    ft = [x for x in ft if x > 0]
    if not ft:
        return None
    s = sorted(ft)
    med = statistics.median(s)
    return {'frames': len(s), 'median_ms': round(med, 2), 'fps_median': round(1000 / med, 1),
            'p95_ms': round(s[int(0.95 * (len(s) - 1))], 2), 'over_20ms': sum(1 for x in s if x > 20.0)}


def case(b, name, w, h, dsf, throttle, mobile):
    ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dsf, is_mobile=mobile, has_touch=mobile)
    pg = ctx.new_page()
    cdp = ctx.new_cdp_session(pg)
    if throttle > 1:
        cdp.send('Emulation.setCPUThrottlingRate', {'rate': throttle})
    pg.goto(f'http://127.0.0.1:{PORT}/')
    pg.wait_for_function('window.__atlas && window.__atlas.frames > 5', timeout=30000)
    gpu = pg.evaluate("""(() => { const c = document.querySelector('.atlas-canvas'); const g = c && c.getContext('webgl');
        const e = g && g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'unknown'; })()""")
    pg.wait_for_timeout(4000)        # let the step-down settle
    pg.evaluate(COUNTER)
    pg.wait_for_timeout(8000)
    ft = pg.evaluate('window.__ft')
    q = pg.evaluate('window.__atlas.quality()')
    res = {'case': name, 'viewport': [w, h], 'dpr': dsf, 'cpu_throttle': throttle, 'renderer': gpu, 'raf': stats(ft), 'field_state': q}
    ctx.close()
    return res


def stops(b):
    out = {}
    ctx = b.new_context(viewport={'width': 1366, 'height': 768})
    pg = ctx.new_page()
    pg.goto(f'http://127.0.0.1:{PORT}/')
    pg.wait_for_function('window.__atlas && window.__atlas.frames > 20', timeout=30000)

    def frozen(label):
        a = pg.evaluate('window.__atlas.frames')
        pg.wait_for_timeout(1200)
        b2 = pg.evaluate('window.__atlas.frames')
        out[label] = {'running': pg.evaluate('window.__atlas.running'), 'frames_in_1.2s': b2 - a}

    frozen('baseline_moving')
    pg.evaluate("""Object.defineProperty(document, 'hidden', {configurable: true, get: () => true});
                   document.dispatchEvent(new Event('visibilitychange'));""")
    frozen('tab_hidden')
    pg.evaluate("""Object.defineProperty(document, 'hidden', {configurable: true, get: () => false});
                   document.dispatchEvent(new Event('visibilitychange'));""")
    frozen('tab_visible_again')
    pg.evaluate('window.scrollTo(0, document.querySelector(".legend").offsetTop + 400)')
    pg.wait_for_timeout(500)
    frozen('scrolled_away')
    pg.evaluate('window.scrollTo(0, 0)')
    pg.wait_for_timeout(500)
    frozen('scrolled_back')
    pg.click('.atlas-hold')
    frozen('hold_still_pressed')
    out['hold_still_pressed']['aria_pressed'] = pg.get_attribute('.atlas-hold', 'aria-pressed')
    pg.click('.atlas-hold')
    frozen('hold_still_released')
    ctx.close()
    ctx = b.new_context(viewport={'width': 1366, 'height': 768}, reduced_motion='reduce')
    pg = ctx.new_page()
    pg.goto(f'http://127.0.0.1:{PORT}/')
    pg.wait_for_function('window.__atlas !== undefined', timeout=30000)
    pg.wait_for_timeout(300)
    frozen('prefers_reduced_motion')
    out['prefers_reduced_motion']['hold_button_hidden'] = pg.evaluate('document.querySelector(".atlas-hold").hidden')
    ctx.close()
    return out


def main():
    outp = Path(sys.argv[1])
    headed = '--headed' in sys.argv
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    results = {'mode': 'headed, this machine\'s GPU' if headed else 'headless (software WebGL)', 'cases': []}
    args = ['--ignore-gpu-blocklist', '--window-position=-3000,0', '--disable-renderer-backgrounding',
            '--disable-background-timer-throttling', '--disable-backgrounding-occluded-windows']
    with sync_playwright() as p:
        b = p.chromium.launch(headless=not headed, args=args)
        for spec in [('phone upright, 4x CPU', 390, 844, 2.625, 4, True),
                     ('phone sideways, 4x CPU', 844, 390, 2.625, 4, True),
                     ('laptop 1366, 4x CPU', 1366, 768, 1, 4, False),
                     ('desktop 1920, no throttle', 1920, 1080, 1, 1, False)]:
            r = case(b, *spec)
            print(json.dumps(r))
            results['cases'].append(r)
        results['stops'] = stops(b)
        print(json.dumps(results['stops'], indent=1))
        b.close()
    srv.shutdown()
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(json.dumps(results, indent=1))


if __name__ == '__main__':
    main()
