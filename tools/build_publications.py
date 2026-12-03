"""Build /publications/ from the public releases repository (Multi-DAC/releases), in the releases' own words.

    python tools/build_publications.py [RELEASES_DIR]     # default C:/Users/ciggu/releases
    python tools/chrome.py                                # then stamp the menu into the new page

Each release folder <arxiv-category>/<slug>/ gives:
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
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GITHUB = 'https://github.com/Multi-DAC/releases'
WORDS = {n: w for n, w in enumerate('Zero One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve'.split())}
CATS = {
    'hep-lat': ('Lattice gauge theory', 'hep-lat · High Energy Physics, Lattice'),
    'math-ph': ('Mathematical physics', 'math-ph · Mathematical Physics'),
    'quant-ph': ('Quantum physics', 'quant-ph · Quantum Physics'),
}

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
}

# The deposits that came before the releases, in the words /work/ already uses for them.
EARLIER = [
    ('Truth and Consequences', 'book · PhilArchive', 'The complete metaphysics — 71 chapters. Deposited on PhilArchive, open access.',
     'https://philpapers.org/rec/IGGTDO-4', 'philpapers.org/rec/IGGTDO-4'),
    ('Corpus Perspectival', 'Zenodo', 'A Unified Theory of Consciousness, Navigation, and Being. The philosophy the framework grew out of.',
     'https://doi.org/10.5281/zenodo.19501896', '10.5281/zenodo.19501896'),
    ('Project Meridian — Technical Summary', 'Zenodo', "The short form of the cosmology: the derivation and the prediction, without the monograph's apparatus.",
     'https://doi.org/10.5281/zenodo.19519818', '10.5281/zenodo.19519818'),
    ('The Meridian Monograph', 'Zenodo', 'Five-Dimensional Self-Tuning Cosmology. Dark energy derived from one hidden dimension and one bulk scalar.',
     'https://doi.org/10.5281/zenodo.19634864', '10.5281/zenodo.19634864'),
    ('The Coherence Principle', 'Zenodo', 'The formal foundation: three axioms, the theorem pairs, the corollaries, in paired prose and category theory.',
     'https://doi.org/10.5281/zenodo.19911019', '10.5281/zenodo.19911019'),
    ('Coherent Structure', 'Zenodo', 'The category-theoretic companion — every formal object in the framework, indexed and defined.',
     'https://doi.org/10.5281/zenodo.19911381', '10.5281/zenodo.19911381'),
]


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


def releases(rel):
    files = git_files(rel)
    found = []
    for f in files:
        m = re.fullmatch(r'([^/]+)/([^/]+)/README\.md', f)
        if not m:
            continue
        cat, slug = m.groups()
        text = (rel / f).read_text(encoding='utf-8')
        lines = text.splitlines()
        title = lines[0].lstrip('#').strip()
        byline = next(l for l in lines[1:] if l.strip()).strip()
        dm = re.search(r'(\d{1,2}) (January|February|March|April|May|June|July|August|September|October|November|December) (\d{4})', byline)
        date = datetime.strptime(' '.join(dm.groups()), '%d %B %Y')
        pdfs = sorted(x for x in files if x.startswith(f'{cat}/{slug}/documentation/') and x.endswith('.pdf'))
        pdf = next((x for x in pdfs if x.endswith('/main.pdf')), pdfs[0] if pdfs else None)
        n = norm(text)
        frags = EXCERPTS.get(slug)
        if not frags:
            sys.exit(f'no excerpt chosen for {cat}/{slug}')
        for frag in frags:
            if norm(frag) not in n:
                sys.exit(f'NOT A QUOTE: {cat}/{slug}: {frag!r}')
        found.append(dict(cat=cat, slug=slug, title=title, byline=byline, date=date, pdf=pdf, frags=frags))
    return found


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
            folder = f"{GITHUB}/tree/main/{r['cat']}/{r['slug']}"
            pdf = f"{GITHUB}/blob/main/{r['pdf']}" if r['pdf'] else None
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
    earlier = ''.join(f'''
      <div class="pub"><div class="t">{e(t)}</div><div class="n">{e(n)}</div><div class="m">{e(m)} <a href="{u}">{e(lbl)}</a></div></div>'''
                      for t, n, m, u, lbl in EARLIER)
    span = f"{first.day} and {last.day} {last.strftime('%B %Y')}" if first.month == last.month else f"{first:%d %B} and {last:%d %B %Y}"
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Publications &mdash; Multi-DAC</title>
<meta name="description" content="Research papers by Clayton Iggulden-Schnell and Clawd, with Wren: {len(rels)} releases in lattice gauge theory, mathematical physics and quantum physics, and the earlier deposits behind the book." />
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
      <p class="lede">{WORDS.get(len(rels), str(len(rels)))} papers released between {span}, each in its own folder with the paper, its source, and the scripts that check every computed figure in it. Below them, the deposits that came first.</p>
      <p class="quiet">Every title, byline and quotation on this page is copied from the release&rsquo;s own README by a script that refuses to print a quotation it cannot find there. Each release states its own limits; where it states them next to its result, they are quoted here too. The record is <a href="{GITHUB}">Multi-DAC/releases</a> on GitHub.</p>
    </header>
{''.join(groups)}

    <section class="rel-group" aria-labelledby="g-earlier">
      <h2 id="g-earlier">Before the releases</h2>
      <span class="kicker">The deposits the book stands on</span>
      <div class="pubs">{earlier}
      </div>
      <p>The program these come from, with its figures, its null results and how it is kept honest, is on <a href="/work/">the research page</a>. Every prediction it registered in its first seventy-three days, the falsified ones at the same size as the rest, is in <a href="/work/predictions/">the prediction registry</a>.</p>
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


if __name__ == '__main__':
    main()
