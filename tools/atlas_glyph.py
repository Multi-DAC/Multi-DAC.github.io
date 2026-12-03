"""The site's glyph: the Mandelbrot set's main cardioid and its period-2 disc, touching at c = -3/4.

    python tools/atlas_glyph.py        # writes assets/atlas/glyph.svg (the favicon)

The cardioid is c(t) = e^{it}/2 - e^{2it}/4; the disc is |c + 1| = 1/4. The masthead draws the same shape inline
(tools/chrome.py, GLYPH). viewBox units are complex units x 100, y flipped (SVG y runs down).
"""
import cmath
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def cardioid(n=48):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        c = cmath.exp(1j * t) / 2 - cmath.exp(2j * t) / 4
        pts.append(f'{c.real * 100:.0f} {-c.imag * 100:.0f}')
    return 'M' + 'L'.join(pts) + 'Z'


def main():
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-135 -80 170 160">'
           '<rect x="-135" y="-80" width="170" height="160" rx="28" fill="#07080c"/>'
           f'<path d="{cardioid()}" fill="none" stroke="#ece7dc" stroke-width="11"/>'
           '<circle cx="-100" cy="0" r="25" fill="none" stroke="#ece7dc" stroke-width="11"/>'
           '<circle cx="-75" cy="0" r="12" fill="#e7a467"/></svg>\n')
    out = ROOT / 'assets' / 'atlas' / 'glyph.svg'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(svg, encoding='utf-8')
    print(out, len(svg))


if __name__ == '__main__':
    main()
