"""Game stills for the site: PNG/JPEG captures in, WebP at two widths out.

    python tools/prep_game_media.py CAPTURE_DIR TITLES_DIR

CAPTURE_DIR is a capture_edge.py run (still_N_1280x720.png, frames/fNNNNN.jpg); TITLES_DIR holds
edge_title_1600x900.png and wall_title_5s_1600x900.png (capture_titles.py). Both scripts live in the lane directory
of the 2026-12-02 site round, not here, because they serve the games' own exported trees.
The Wall's picture is its title card and nothing else (PROTOCOL rule 5).
"""
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
EDGE = ROOT / 'assets' / 'games' / 'edge'
WALL = ROOT / 'assets' / 'games' / 'wall'

# name on the site <- source file in the capture
EDGE_STILLS = {
    'edge-ride-tunnel': 'still_0_1280x720.png',
    'edge-ride-spiral': 'still_1_1280x720.png',
    'edge-ride-arms': 'still_2_1280x720.png',
    'edge-ride-filament': 'still_3_1280x720.png',
    'edge-ride-phrase': 'frames/f00500.jpg',
}


def save(img, out, widths=(1280, 640), q=80):
    for w in widths:
        h = round(img.height * w / img.width)
        im = img if img.width == w else img.resize((w, h), Image.LANCZOS)
        p = out.parent / f'{out.name}-{w}.webp'
        im.save(p, 'WEBP', quality=q, method=6)
        print(p.relative_to(ROOT), p.stat().st_size)


def main():
    cap, titles = Path(sys.argv[1]), Path(sys.argv[2])
    EDGE.mkdir(parents=True, exist_ok=True)
    WALL.mkdir(parents=True, exist_ok=True)
    for name, src in EDGE_STILLS.items():
        save(Image.open(cap / src).convert('RGB'), EDGE / name)
    save(Image.open(titles / 'edge_title_1600x900.png').convert('RGB'), EDGE / 'edge-title')
    save(Image.open(titles / 'wall_title_5s_1600x900.png').convert('RGB'), WALL / 'wall-title')


if __name__ == '__main__':
    main()
