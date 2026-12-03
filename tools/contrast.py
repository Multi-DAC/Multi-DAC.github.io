"""WCAG 2 contrast ratios for the site's text colours on its grounds, including the worst case a label can sit on.

    python tools/contrast.py          # exit 1 if any pair is under AA (4.5:1 for body text)

The live field's brightest pixel is its coast line, mixed toward --coast at 0.62 (assets/js/atlas.js). A label on the
field sits on --veil, rgba(7, 8, 12, 0.84), so the worst ground under a label is that veil over the coast colour.
"""
import sys


def lin(c):
    c = c / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lum(rgb):
    r, g, b = (lin(x) for x in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def hexc(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def over(fg, alpha, bg):
    return tuple(round(alpha * f + (1 - alpha) * b) for f, b in zip(fg, bg))


SEA, SEA2 = hexc('07080c'), hexc('0c0f16')
BONE, MIST, EMBER, VIOLET, TIDE = hexc('ece7dc'), hexc('a9a59b'), hexc('e7a467'), hexc('bba6e6'), hexc('8ec5c2')
DIM = hexc('7f8a99')                                  # small mono captions (coordinates, numbers)
COAST = tuple(round(255 * v) for v in (0.86, 0.82, 0.74))
COAST_PX = over(COAST, 0.62, hexc('0e1520'))          # the coast line as drawn over the shallows
UNDER_LABEL = over(SEA, 0.84, COAST_PX)               # a label's veil over the brightest field pixel

PAIRS = [
    ('bone on sea', BONE, SEA), ('mist on sea', MIST, SEA), ('ember on sea', EMBER, SEA),
    ('violet on sea', VIOLET, SEA), ('tide on sea', TIDE, SEA), ('dim caption on sea', DIM, SEA),
    ('mist on card', MIST, SEA2), ('dim caption on card', DIM, SEA2),
    ('label name: bone on veil over the coast', BONE, UNDER_LABEL),
    ('label place: mist on veil over the coast', MIST, UNDER_LABEL),
    ('primary button: dark on ember', hexc('1a1209'), EMBER),
]


def main():
    bad = 0
    for name, fg, bg in PAIRS:
        r = ratio(fg, bg)
        ok = r >= 4.5
        bad += not ok
        print(f'{r:5.1f}:1  {"AA " if ok else "LOW"}  {name}')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
