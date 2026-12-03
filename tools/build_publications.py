"""Build /publications/ from the public releases repository (Multi-DAC/releases), in the releases' own words.

    python tools/build_publications.py [RELEASES_DIR]     # default C:/Users/ciggu/releases
    python tools/chrome.py                                # then stamp the menu into the new page

A release is a folder, at any depth, holding README.md, documentation/ and verification/; its first path part is its
arXiv archive (<archive>/<slug>/ or <archive>/<subject>/<slug>/). The repository's template folder is not a release.
Besides /publications/, this rewrites the home page's Publications card between <!-- pubs:home --> markers, so the
count, the date range and the three latest there always match this page.

Each release folder gives:
  - the title: README.md's first heading, verbatim;
  - the byline: the line after it, verbatim (authors, date, and the README's own note on who is an AI);
  - the paper: the PDF under documentation/ (main.pdf or paper.pdf), linked on GitHub.
The excerpt under each title is chosen by hand below (EXCERPTS) as one or more fragments, and every fragment must
appear in that README once Markdown emphasis, code ticks and inline-math markers are removed. If one does not, this
script stops: a quote that is not a quote is the one thing this page must never print. No excerpt here paraphrases a
result; where a README states its own limits next to its result, the limits are quoted too.
"""
import html
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path, PurePosixPath
from urllib.parse import quote as urlquote

ROOT = Path(__file__).resolve().parent.parent
GITHUB = 'https://github.com/Multi-DAC/releases'
WORDS = {n: w for n, w in enumerate(('Zero One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve Thirteen '
                                     'Fourteen Fifteen Sixteen Seventeen Eighteen Nineteen Twenty').split())}
# archive: (group heading, kicker). Groups appear in this order; a release in an archive missing here stops the script.
CATS = {
    'astro-ph': ('Cosmology', 'astro-ph · Cosmology and Nongalactic Astrophysics'),
    'hep-lat': ('Lattice gauge theory', 'hep-lat · High Energy Physics, Lattice'),
    'math-ph': ('Mathematical physics', 'math-ph · Mathematical Physics'),
    'physics': ('Medical physics', 'physics · Medical Physics'),
    'quant-ph': ('Quantum physics', 'quant-ph · Quantum Physics'),
}
NOT_RELEASES = {'standard-release-format'}   # the repository's template for a release folder

EXCERPTS = {
    'chiral-3450-link-rp-2d-asymptotic': [
        "The 3-4-5-0 model is an anomaly-free chiral U(1) theory in two dimensions.",
        "Whether such a measure is reflection positive is not settled by the standard arguments, which cover Wilson fermions.",
        "One of the proof's margins needs ln L_0 >~ 2.56 x 10^10 C_Lambda^4, with C_Lambda a constant the proof does not compute, so the theorem gives no bound at any stated L.",
    ],
    'overlap-link-rp-2d-asymptotic': [
        "This release treats the full measure, not an expansion, but only for the gauge fields' marginal and only as L grows.",
        "the result is asymptotic in L, no explicit threshold is given, and the bound becomes non-trivial only at astronomically large L (by Wren's estimate L ~ 10^138 to 10^141, the upper end at the headline box).",
    ],
    'dwf-overlap-link-rp-second-order': [
        "So at second order any failure of link reflection positivity by the overlap decays exponentially in the distance from the plane, at the rate set by the overlap's own two-particle threshold: it is confined to the cutoff scale.",
        "What the theorems cover (the paper's Section 6): the second-order form only, at the free field; two dimensions; vector-like (Dirac) fermions; 0 < m < 1; gauge group U(1), which at second order extends to any compact group.",
    ],
    'overlap-link-rp-2x2-witness': [
        "We show that the overlap determinant breaks reflection positivity in the smallest setting where the question can be posed: two-dimensional electrodynamics (gauge group U(1)) on a lattice of 8 time sites and 1 space site, reflected through a plane of links.",
        "It is enclosed rigorously by interval arithmetic, in two programs that share no code.",
        "What it does not show: anything for larger lattices, other kernel masses, four dimensions, non-abelian groups or the continuum limit",
    ],
    'relativized-causality-qft': [
        "In relativistic quantum field theory (QFT), the spectrum condition rules out sharp (projection-valued) translation-covariant spacetime reference frames.",
        "This paper establishes a split answer:",
        "Relativized Lüders channels signal at O(1)",
        "Relativized PSNI channels do not signal",
    ],
    'qrf-norm1-localization': [
        "In relativistic quantum field theory and quantum measurement theory, translation covariance rules out sharp (projection-valued) spacetime localization observables.",
        "This paper resolves two open questions from Fewster and Loveridge (arXiv:2611.21768v1, Rem. 2.10 & Sec. 5) and one open question from Heinonen, Lahti, Pellonpää, Pulmannová, and Ylinen (arXiv:quant-ph/0212091, Sec. 5.1)",
    ],
    'all-copies-jqm-chsh': [
        "Because weak positivity is not closed under composing independent copies while strong positivity is, Dowker, Henson, and Wallden (arXiv:1311.6287, Section 4) asked whether SPJQM follows from JQM plus closure under composition of independent systems.",
        "We settle the branching analogue of this question",
    ],
    'chsh-copies-pair-sets': [
        "Dowker, Henson, and Wallden (arXiv:1311.6287, Section 4) asked whether strong positivity follows from this condition together with closure under composition of independent systems.",
        "Which behaviours these are depends on which pairs of product events the functional must vanish on. This paper compares three such pair sets for the CHSH scenario",
    ],
    'spjqm-bell-scenarios': [
        "In histories-based quantum mechanics (quantum measure theory), a strongly positive joint quantum measure (SPJQM) represents an experimental probability table by a positive semidefinite decoherence functional on all fine-grained histories.",
        "We settle this completely for Bell scenarios",
    ],
    'two-copy-tsirelson': [
        "Henson asked whether the converse holds, that is, whether JQM is the same as Consistent Exclusivity.",
        "It is not.",
        "For two copies of the same box this is exactly Tsirelson's bound 2√2, where Consistent Exclusivity gives only 2.883.",
        "What it does not show: that JQM together with closure under composition singles out quantum theory in general (that question of Dowker, Henson and Wallden stays open), or anything about three or more copies or other Bell inequalities.",
    ],
    'qcd-dark-energy-adiabatic-switch': [
        "Van Waerbeke and Zhitnitsky propose that dark energy is a part of the vacuum energy of the strong nuclear force (QCD): the part that depends on how fast the universe expands.",
        'The effect is expected only while the expansion rate changes slowly, so they multiply it by a "switch" between 0 and 1.',
        "The note takes that step, for the smooth background universe only.",
        "It does not derive the switch from QCD. The families tested are trial functions.",
    ],
    'tilted-halbach-pair-desk-test': [
        "This is Part 1: a design and a prediction. Nothing in it has been printed, loaded or measured.",
        "A Halbach ring is a circle of permanent magnets, each turned so that their fields add up inside the circle and cancel outside.",
        "What we did not find reported is the gain itself, measured with the same magnets in both arrangements.",
        "It is not a new effect and not a new design rule. It is a replication at desk scale, with the same-cube ratio as its one addition.",
    ],
}

# The book, which stays on this page (in the words /work/ already used for it). Only the book: the earlier deposits
# that once sat beside it here are withdrawn (Clayton, 2 December 2026), and this page names none of them.
BOOK = ('Truth and Consequences', 'book · PhilArchive', 'The complete metaphysics — 71 chapters. Deposited on PhilArchive, open access.',
        'https://philpapers.org/rec/IGGTDO-4', 'philpapers.org/rec/IGGTDO-4')


def norm(s):
    """README text as a reader sees it: no ** or * emphasis, no code ticks, inline math unwrapped, one space."""
    s = s.replace('$`', '').replace('`$', '').replace('`', '')
    s = re.sub(r'\\(?:mathrm|mathcal|text)\{([^}]*)\}', r'\1', s)
    s = s.replace('**', '').replace('*', '')
    s = s.replace('’', "'")
    return re.sub(r'\s+', ' ', s).strip()


def git_files(rel):
    out = subprocess.run(['git', '-C', str(rel), 'ls-files'], capture_output=True, text=True, check=True).stdout
    return out.splitlines()


def release_dirs(files):
    """Every folder, at any depth, that holds README.md, documentation/ and verification/ (the template excepted)."""
    have = set()
    for f in files:
        parts = PurePosixPath(f).parts
        for i in range(1, len(parts)):
            have.add('/'.join(parts[:i]))
    dirs = []
    for f in files:
        if not f.endswith('/README.md'):
            continue
        d = f[:-len('/README.md')]
        if f'{d}/documentation' in have and f'{d}/verification' in have and d.split('/')[-1] not in NOT_RELEASES:
            dirs.append(d)
    return sorted(dirs)


def releases(rel):
    files = git_files(rel)
    found = []
    for d in release_dirs(files):
        parts = d.split('/')
        cat, slug, subject = parts[0], parts[-1], '/'.join(parts[1:-1])
        if cat not in CATS:
            sys.exit(f'no group for archive {cat!r} ({d}): add it to CATS')
        if subject and subject not in CATS[cat][1]:
            sys.exit(f'{d}: subject folder {subject!r} is not the one CATS names for {cat}: {CATS[cat][1]!r}')
        text = (rel / d / 'README.md').read_text(encoding='utf-8')
        lines = text.splitlines()
        if not lines or not lines[0].startswith('# '):
            sys.exit(f'{d}/README.md does not open with a title heading')
        title = lines[0].lstrip('#').strip()
        byline = next(l for l in lines[1:] if l.strip()).strip()
        dm = re.search(r'(\d{1,2}) (January|February|March|April|May|June|July|August|September|October|November|December) (\d{4})', byline)
        if not dm:
            sys.exit(f'{d}/README.md: no date in the byline {byline!r}')
        date = datetime.strptime(' '.join(dm.groups()), '%d %B %Y')
        pdfs = sorted(x for x in files if x.startswith(f'{d}/documentation/') and x.endswith('.pdf'))
        pdf = next((x for x in pdfs if x.endswith('/main.pdf')), pdfs[0] if pdfs else None)
        n = norm(text)
        frags = EXCERPTS.get(slug)
        if not frags:
            sys.exit(f'no excerpt chosen for {d}')
        for frag in frags:
            if norm(frag) not in n:
                sys.exit(f'NOT A QUOTE: {d}: {frag!r}')
        found.append(dict(cat=cat, slug=slug, path=d, title=title, byline=byline, date=date, pdf=pdf, frags=frags))
    if not found:
        sys.exit('no releases found')
    return found


def gh(kind, path):
    """A GitHub URL for a path in the releases repository, spaces and all percent-encoded."""
    return f'{GITHUB}/{kind}/main/{urlquote(path, safe="/")}'


def e(s):
    return html.escape(s, quote=True)


def quote(frags):
    out, prev_end = [], True
    for i, f in enumerate(frags):
        piece = e(f)
        if i:
            piece = ' &hellip; ' + piece
        out.append(piece)
    return ''.join(out)


def date_span(first, last):
    if (first.year, first.month) == (last.year, last.month):
        return f"{first.day} and {last.day} {last:%B %Y}"
    if first.year == last.year:
        return f"{first.day} {first:%B} and {last.day} {last:%B %Y}"
    return f"{first.day} {first:%B %Y} and {last.day} {last:%B %Y}"


def field_list(rels):
    names = [CATS[c][0].lower() for c in CATS if any(r['cat'] == c for r in rels)]
    return names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]


def count_word(n):
    return WORDS.get(n, str(n))


# The home card shows the three latest releases. It leaves out any release with CHSH in its title, as the first
# Atlas lane did by hand: the home page also carries The Wall Between, and nothing there should tie the two.
HOME_LATEST = 3


def home_card(rels):
    rels = sorted(rels, key=lambda r: (r['date'], r['slug']), reverse=True)
    first, last = min(r['date'] for r in rels), max(r['date'] for r in rels)
    latest = [r for r in rels if 'CHSH' not in r['title']][:HOME_LATEST]
    items = ''.join(f'''
            <li><a href="{gh('tree', r['path'])}">{e(r['title'])}</a><span class="coord">{e(r['cat'])} &middot; {r['date'].day} {r['date']:%B %Y}</span></li>'''
                    for r in latest)
    return f'''<!-- pubs:home (GENERATED by tools/build_publications.py; edit the script, not this block) -->
          <p>{count_word(len(rels))} papers released between {date_span(first, last)}, in {field_list(rels)}, each with its scripts and checks in the open.</p>
          <ul class="mini inner-links">{items}
          </ul>
          <!-- /pubs:home -->'''


def stamp_home(rels):
    home = ROOT / 'index.html'
    text = home.read_text(encoding='utf-8')
    m = re.search(r'<!-- pubs:home.*?<!-- /pubs:home -->', text, flags=re.S)
    if not m:
        sys.exit('index.html has no <!-- pubs:home --> ... <!-- /pubs:home --> block')
    new = text[:m.start()] + home_card(rels) + text[m.end():]
    if new != text:
        home.write_text(new, encoding='utf-8', newline='\n')
    return new != text


def page(rels):
    rels.sort(key=lambda r: (r['date'], r['slug']), reverse=True)
    first, last = min(r['date'] for r in rels), max(r['date'] for r in rels)
    groups = []
    for cat, (name, label) in CATS.items():
        items = [r for r in rels if r['cat'] == cat]
        if not items:
            continue
        rows = []
        for r in items:
            folder = gh('tree', r['path'])
            pdf = gh('blob', r['pdf']) if r['pdf'] else None
            links = [f'<a href="{folder}">The release on GitHub</a>']
            if pdf:
                links.append(f'<a href="{pdf}">The paper (PDF)</a>')
            links.append(f'<a href="{folder}/verification">Its checks</a>')
            rows.append(f'''
      <article class="rel" id="{r['slug']}">
        <p class="when">{r['date'].day} {r['date'].strftime('%B %Y')}<br /><span class="cat">{e(r['cat'])}</span></p>
        <div>
          <h3><a href="{folder}">{e(r['title'])}</a></h3>
          <p class="by">{e(r['byline'])}</p>
          <blockquote><p>{quote(r['frags'])}</p></blockquote>
          <p class="links">{' '.join(links)}</p>
        </div>
      </article>''')
        groups.append(f'''
    <section class="rel-group" aria-labelledby="g-{cat}">
      <h2 id="g-{cat}">{e(name)}</h2>
      <span class="kicker">{e(label)} &middot; {len(items)} paper{'s' if len(items) != 1 else ''}</span>{''.join(rows)}
    </section>''')
    book = BOOK
    span = date_span(first, last)
    fields = field_list(rels)
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Publications &mdash; Multi-DAC</title>
<meta name="description" content="Research papers by Clayton Iggulden-Schnell and Clawd, with Wren: {len(rels)} releases in {fields}, and the book Truth and Consequences." />
<!-- chrome:head -->
<!-- /chrome:head -->
</head>
<body>
<!-- chrome:masthead publications -->
<!-- /chrome:masthead -->

<!-- GENERATED by tools/build_publications.py from Multi-DAC/releases. Edit the script, not this file. -->

<figure class="inset">
  <picture>
    <source media="(max-width: 700px)" srcset="/assets/atlas/publications-900.webp" />
    <img src="/assets/atlas/publications-2000.webp" width="2000" height="520" alt="" fetchpriority="high" />
  </picture>
  <figcaption>Place 3 &middot; the period-doubling cascade on the antenna, toward the Feigenbaum point, c &asymp; &minus;1.4012</figcaption>
</figure>

<main id="main">
  <div class="wide">
    <header class="page-head">
      <p class="kicker"><b class="pin">3</b>Publications</p>
      <h1>Publications</h1>
      <p class="lede">{count_word(len(rels))} papers released between {span}, each in its own folder with the paper, its source, and the scripts that check every computed figure in it. Below them, the book.</p>
      <p class="quiet">Every title, byline and quotation on this page is copied from the release&rsquo;s own README by a script that refuses to print a quotation it cannot find there. Each release states its own limits; where it states them next to its result, they are quoted here too. The record is <a href="{GITHUB}">Multi-DAC/releases</a> on GitHub.</p>
    </header>
{''.join(groups)}

    <section class="rel-group" aria-labelledby="g-book">
      <h2 id="g-book">The book</h2>
      <span class="kicker">Open access on PhilArchive</span>
      <div class="pubs">
      <div class="pub"><div class="t">{e(book[0])}</div><div class="n">{e(book[1])}</div><div class="m">{e(book[2])} <a href="{book[3]}">{e(book[4])}</a></div></div>
      </div>
      <p>Its own page, with the whole contents, the first chapter and where to buy it, is <a href="/truth-and-consequences/">The Book</a>.</p>
    </section>
  </div>
</main>

<!-- chrome:footer -->
<!-- /chrome:footer -->
</body>
</html>
'''


def main():
    rel = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('C:/Users/ciggu/releases')
    rels = releases(rel)
    out = ROOT / 'publications' / 'index.html'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(rels), encoding='utf-8', newline='\n')
    print(f'wrote {out.relative_to(ROOT)}: {len(rels)} releases, every excerpt found in its README')
    print('index.html publications card:', 'rewritten' if stamp_home(rels) else 'already current')


if __name__ == '__main__':
    main()
