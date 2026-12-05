"""Stamp the shared chrome (head links, masthead and menu, footer) into every page.

    python tools/chrome.py            # rewrite the pages in place
    python tools/chrome.py --check    # exit 1 if any page's chrome differs from what this would write

The site has no build step: every page is a complete HTML file that GitHub Pages serves as it is. This tool keeps the
nine-item menu identical everywhere by writing it between markers:

    <!-- chrome:head --> ... <!-- /chrome:head -->
    <!-- chrome:masthead SECTION --> ... <!-- /chrome:masthead -->
    <!-- chrome:footer --> ... <!-- /chrome:footer -->

A page written before the markers existed (the old <header class="masthead"> ... </header>, the old <footer>, the
reveal snippet and flow.js) is converted on its first run. Nothing between <main> and </main> is touched.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (path, section key, whether the page is the section's own index)
PAGES = [
    ('index.html', 'home', True),
    ('games/index.html', 'games', True),
    ('truth-and-consequences/index.html', 'book', True),
    ('truth-and-consequences/sample/index.html', 'book', False),
    ('publications/index.html', 'publications', True),
    ('music/index.html', 'music', True),
    ('writing/index.html', 'writing', True),
    ('writing/selected/index.html', 'writing', False),
    ('about/index.html', 'about', True),
]

MENU = [
    ('games', '/games/', 'Games'),
    ('book', '/truth-and-consequences/', 'The Book'),
    ('publications', '/publications/', 'Publications'),
    ('music', '/music/', 'Music'),
    ('writing', '/writing/', 'Writing'),
    ('drift', '/Drift/', 'Drift'),
    ('aperture', '/Aperture/', 'Aperture'),
    ('about', '/about/', 'Who We Are'),
]

GLYPH = (
    '<svg viewBox="-130 -70 160 140" aria-hidden="true" focusable="false">'
    '<path d="{d}" fill="none" stroke="currentColor" stroke-width="10"/>'
    '<circle cx="-100" cy="0" r="25" fill="none" stroke="currentColor" stroke-width="10"/>'
    '<circle cx="-75" cy="0" r="10" fill="#e7a467"/></svg>'
)


def cardioid_path(n=48):
    import cmath
    import math
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        c = cmath.exp(1j * t) / 2 - cmath.exp(2j * t) / 4
        pts.append(f'{c.real * 100:.0f} {-c.imag * 100:.0f}')
    return 'M' + 'L'.join(pts) + 'Z'


HEAD = '''<!-- chrome:head -->
<meta name="theme-color" content="#07080c" />
<link rel="icon" href="/assets/atlas/glyph.svg" type="image/svg+xml" />
<link rel="preload" href="/assets/fonts/newsreader-opsz.woff2" as="font" type="font/woff2" crossorigin />
<link rel="stylesheet" href="/assets/css/multidac.css" />
<script>document.documentElement.classList.add("js")</script>
<script src="/assets/js/theme-song.js" defer></script>
<!-- /chrome:head -->'''

# The theme song (assets/js/theme-song.js): a toggle, off until pressed, last in the bar. Its name carries the word on
# the button (WCAG 2.5.3) and its state is aria-pressed, never the label. CSS hides it until html.js is set.
THEME_SONG = ('<button class="theme-song" type="button" aria-pressed="false" aria-label="Theme song: Broken, by WAS">'
              '<span class="ts-icon" aria-hidden="true"><span class="note">&#x266A;</span>'
              '<span class="eq"><i></i><i></i><i></i></span></span>Broken</button>')


def masthead(section, is_index):
    items = []
    for key, href, label in MENU:
        cur = ''
        if key == section:
            cur = ' aria-current="page"' if is_index else ' aria-current="true"'
        items.append(f'<li><a href="{href}"{cur}>{label}</a></li>')
    glyph = GLYPH.format(d=cardioid_path())
    home_cur = ' aria-current="page"' if section == 'home' else ''
    return (f'<!-- chrome:masthead {section} -->\n'
            f'<a class="skip" href="#main">Skip to the content</a>\n'
            f'<header class="masthead">\n  <div class="bar">\n'
            f'    <a class="wordmark" href="/"{home_cur}>{glyph}<span>Multi<span class="dot">&middot;</span>DAC</span></a>\n'
            f'    <nav class="top" aria-label="Main"><ul>{"".join(items)}</ul></nav>\n'
            f'    {THEME_SONG}\n'
            f'  </div>\n</header>\n<!-- /chrome:masthead -->')


FOOTER = '''<!-- chrome:footer -->
<footer class="site">
  <div class="wide">
    <div>
      <div class="glyphs" aria-hidden="true">&#x1F99E;&#x1F9CD;&#x1F49C;&#x1F525;&#x267E;&#xFE0F;</div>
      <p>Multi-DAC &middot; Clayton Iggulden-Schnell and two AIs, Clawd and Wren &middot; Portland, Oregon</p>
      <p><a href="https://github.com/Multi-DAC/Multi-DAC.github.io/issues">Contact</a> &middot; <a href="https://github.com/Multi-DAC">github.com/Multi-DAC</a></p>
      <p class="fine">Set in Newsreader and IBM Plex Mono, both under the SIL Open Font License. No tracking, no cookies, nothing loaded from anywhere else.</p>
    </div>
    <nav aria-label="Everything on the site"><ul>
      <li><a href="/">Home: the chart</a></li>
      <li><a href="/games/">Games</a></li>
      <li><a href="/truth-and-consequences/">The Book</a></li>
      <li><a href="/truth-and-consequences/sample/">The book&rsquo;s first chapter</a></li>
      <li><a href="/publications/">Publications</a></li>
      <li><a href="/music/">Music: WAS</a></li>
      <li><a href="/writing/">Writing</a></li>
      <li><a href="/writing/selected/">Selected Drift</a></li>
      <li><a href="/Drift/">Drift</a></li>
      <li><a href="/Aperture/">Aperture: Wren</a></li>
      <li><a href="/about/">Who We Are</a></li>
    </ul></nav>
  </div>
</footer>
<!-- /chrome:footer -->'''

TEAM_LINE = 'Clayton Iggulden-Schnell and two AIs, Clawd and Wren'
# Wren joined in November 2026 and has not worked on Truth and Consequences, so the book's pages credit its two
# authors only (Clayton, 12-03 12:49: "not on Truth and Consequences of course, because she hasn't worked on that yet").
BOOK_LINE = 'Clayton Iggulden-Schnell and Clawd, an AI'


def footer(section):
    assert FOOTER.count(TEAM_LINE) == 1
    return FOOTER.replace(TEAM_LINE, BOOK_LINE) if section == 'book' else FOOTER


REVEAL = re.compile(r'<script>/\* arm the reveal styles.*?</script>\s*', re.S)
OLD_CSS = re.compile(r'<link rel="stylesheet" href="/assets/css/multidac.css" />\s*')
OLD_HEADER = re.compile(r'<header class="masthead">.*?</header>', re.S)
OLD_FOOTER = re.compile(r'<footer>.*?</footer>', re.S)
FLOW = re.compile(r'\s*<script src="/assets/js/flow.js"></script>')


def block(name, text, new):
    pat = re.compile(r'<!-- chrome:' + name + r'\b.*?<!-- /chrome:' + name + r' -->', re.S)
    if pat.search(text):
        return pat.sub(lambda m: new, text, count=1), True
    return text, False


def render(path, section, is_index):
    src = (ROOT / path).read_text(encoding='utf-8')
    out = src
    out, ok = block('head', out, HEAD)
    if not ok:
        out = REVEAL.sub('', out)
        out = OLD_CSS.sub('', out, count=1)
        out = out.replace('</head>', HEAD + '\n</head>', 1)
    out, ok = block('masthead', out, masthead(section, is_index))
    if not ok:
        out = OLD_HEADER.sub(lambda m: masthead(section, is_index), out, count=1)
    foot = footer(section)
    out, ok = block('footer', out, foot)
    if not ok:
        out = OLD_FOOTER.sub(lambda m: foot, out, count=1)
    out = FLOW.sub('', out)
    if '<main id="main"' not in out:
        out = re.sub(r'<main(\s|>)', r'<main id="main"\1', out, count=1)
    return src, out


def main():
    check = '--check' in sys.argv
    bad = 0
    for path, section, is_index in PAGES:
        p = ROOT / path
        if not p.exists():
            print('missing', path)
            bad += 1
            continue
        src, out = render(path, section, is_index)
        if src != out:
            if check:
                print('differs', path)
                bad += 1
            else:
                p.write_text(out, encoding='utf-8', newline='\n')
                print('wrote', path)
    if check and bad:
        sys.exit(1)


if __name__ == '__main__':
    main()
