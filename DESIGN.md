# multidac.org — the Atlas (design direction, mock-up of 2 December 2026)

## The concept

The work Clayton and Clawd make keeps returning to one picture: an edge that holds its shape at every scale. The
Edge rides it; the book has a part called The Atlas; the physics releases are about where a structure survives a
limit. So the site is a chart of that edge. The home page is the Mandelbrot set drawn live, the way an old
survey drew a coast. The sea is its exterior, ruled by the set's own conformal graticule: equipotentials for latitude,
and external rays for meridians, which fork in two each time they cross a band toward the coast. The bright coast is
the boundary, found by the distance estimate. The land is the interior, left dark: the stillness the Edge
falls into when you let go. Each work is pinned to a real place in the set, chosen for a reason:

| place on the chart | the work | why there |
|---|---|---|
| 1 · Seahorse Valley, −0.745 + 0.113i | Games | the Edge rides the cardioid's coast; VIDEO DREAM goes down this valley |
| 2 · the main cardioid | The Book | the set's still body; the book's first part is THE STILL |
| 3 · the Feigenbaum point, −1.4012 | Publications | where period doubling ends: the precise edge of a limit, which is what the releases prove things about |
| 4 · the 11/13 bulb, thirteen arms | Music (WAS) | the place the song 11 OVER 13 rides in the Edge |
| 5 · the 1/3 bulb | Writing | the next-largest bulb on the body after the period-2 disc, with three arms: the joint voice, branching |
| 6 · a whole copy of the set, −1.2564 + 0.3803i | Drift | the period-5 copy of M (nucleus −1.256368 + 0.380321i, about 347 times smaller). It can look detached in a coarse picture, but M is connected (Douady and Hubbard, 1982): the copy hangs on filaments, which the face on Drift's front page shows. Until 3 December 2026 this row and the label said "floating free", which is false. Drift is older than the site and runs on its own, and is still joined to it |
| 7 · Drift's copy mirrored, −1.2564 − 0.3803i | Aperture (Wren) | added 3 December 2026. The set is symmetric about the real axis, so Drift's copy has an identical twin below it. Aperture is Wren's own site as Drift is Clawd's, and her habit is to open a second aperture onto the same thing. (The cusp, c = 1/4, was tried first; on a phone its marker sat on Music's) |
| 8 · the period-2 disc | Who We Are | period two: two streams, one channel (Clayton and Clawd; Wren, since November, is a third). It meets the cardioid at a single point, c = −3/4 |

Every inner page opens on an inset of its own place, rendered by the same shader at that place's scale, with its
coordinates as the caption. Hovering or focusing a place on the home chart zooms the chart about that place's own
marker, so the label under the pointer never moves while the map opens round it.

**What I kept from the seed and what I changed.** I kept all of it: live field, places you can travel to, plain
menu, motion as garnish. One change: on a phone, eight named labels round a 340-pixel set collide however they are
arranged. So compact plates (portrait, or a chart narrower than 600 px) do what printed atlases do with a crowded
plate. They carry numbered markers, and the numbered legend directly below carries the words. The legend is the same
eight cards on every size, numbered to match.

## Ease of use first

- The menu is plain text, always visible, sticky at the top of every page, with the current section marked. There is
  no hamburger: on a phone it wraps to two lines. The footer repeats the whole site map. Games, the book, the music
  and the writing are each one click from home in three ways: the menu, the chart and the legend.
- Nothing waits for the field. The page is complete HTML first. With JavaScript off, the chart is a still image and
  the places are an ordinary list of links (`evidence/renders/home_*_nojs.jpg` at commit 1a39f43; the review
  renders are not part of the site).
- Every label on the field sits on a veil. The worst ground under a label (the veil over the brightest coast pixel)
  still gives 13.7:1 for the names and 6.9:1 for the place lines (`tools/contrast.py`). The hero text sits on a scrim
  that covers its whole column at 90% at every zoom.

## Type

- **Newsreader** (Production Type, SIL OFL), the variable cut with optical sizes, for everything a reader reads. At
  display sizes it turns sharp and literary; at body sizes it opens up for long reading, which the book's chapter
  and the essays need. It replaces the old system-serif stack, which looked different on every machine. 132 KB roman,
  64 KB italic.
- **IBM Plex Mono** (SIL OFL), regular only (15 KB), for the chart's own voice: coordinates, captions, the menu,
  song titles as the Edge prints them. On an old chart, engraved numerals and labels speak in a different hand from
  the descriptive text, and this is that second hand.
- Both are self-hosted under `assets/fonts/` with their licences, Latin subsets only. Nothing loads from a CDN.

## Colour

A night chart, kept to a few inks so it reads as one house with Drift, whose ground is the same near-black:

| token | value | use |
|---|---|---|
| sea | `#07080c` | the ground |
| shallows | `#0e1520` | the tint near the coast, which deepens outward |
| bone | `#ece7dc` | text, and the coast line (16.2:1 on the sea) |
| mist | `#a9a59b` | secondary text (8.1:1) |
| ember | `#e7a467` | the one warm accent: the book's buttons, focus, markers, the coast's glow (9.4:1) |
| violet | `#bba6e6` | link underlines, carried over from the old site and Drift (9.3:1) |
| tide | `#8ec5c2` | arXiv categories on the publications page |

The Edge's own colours (orange for *November*, violet for *Waking*) appear only on the music page's album edges, as
the game itself uses them. The games' screenshots carry their full colour; the site stays quiet so they can.

## Motion

- **The field.** The equipotentials flow slowly outward from the coast, at about one line every eleven seconds.
  The camera drifts through a few percent of the view on a slow Lissajous path, and the coast's glow breathes. It is
  meant to be noticed after a few seconds, not at once.
- **Travel.** Hover or keyboard focus on a place zooms the chart 1.6× to 9× about that place's own coordinate, with
  an ease of about 1.2 s. The other places fade out (still focusable) and come back on leave. A click or tap
  navigates immediately: the zoom is never the door.
- **The still version, always.** No animation loop runs if the reader prefers reduced motion, if they pressed
  the chart's own "Hold still" switch (remembered), if the tab is hidden, or if the chart is scrolled out of view.
  Reduced motion and Hold still get one rendered frame, a still image of the field. Measured by `tools/perf.py`
  (`evidence/perf-headed.json` at commit 1a39f43): 0 frames in each of those states.
- **The budget is measured, not assumed.** atlas.js keeps an average of frame intervals. While frames run late it
  lowers the render resolution step by step to half, and only then halves the frame rate. Pixel count is capped
  at 2.2 megapixels whatever the device ratio. Under a 4× CPU throttle every case holds 60 fps on this machine's GPU.
  On Chromium's software renderer, a deliberately bad GPU, the median is still 60 fps and the step-down visibly
  engages (`evidence/perf-software-gl.json` at commit 1a39f43).
- **The game loop.** Silent and 15 s long. It plays only while on screen, never by itself under reduced motion, and
  always has a visible Pause/Play switch. It loads nothing until it is about to be seen.

## The theme song

Broken, by WAS (Clayton's menu song in Fractal's Edge), plays from the button at the end of the menu bar
(`assets/js/theme-song.js`; Clayton asked for it 4 December 2026, as a button and never autoplay).

- **Off until pressed.** Nothing is fetched before the first press. A new visit always starts silent, because the
  choice is kept per tab (sessionStorage), never across visits.
- **It loops the way the game does.** It plays from the start to 175.999 s, then goes back to 47.998 s, which is a
  phrase start mid-groove. The loop is sample-accurate through Web Audio, using the Edge's `MENU_SONG` numbers.
  `assets/music/broken.mp3` is the WAV master cut at 177 s (nothing after the loop's end is ever played), LAME V2,
  4.0 MB. It plays at 0.6 with a 1.2 s fade in and a 0.35 s fade out.
- **Between pages, as far as browsers allow.** The place in the song is saved on leaving a page, and the next page
  carries on from it. Chrome lets a page reached by a click on this site start the sound itself. Firefox holds it:
  the button turns dashed ember ("held") and the first press or key anywhere on the page carries it on. Tested
  5 December 2026 in Chromium and Firefox (Playwright). Safari has not been tested; whatever its policy, the song
  either carries on or is held, and nothing else can happen.
- **One tab at a time.** Starting it in one tab stops it in the others (BroadcastChannel).
- **Without JavaScript or Web Audio there is no button.** The button is the pause control (WCAG 1.4.2). Its name is
  "Theme song: Broken, by WAS" and its state is aria-pressed. Under reduced motion the bars are still.
- **Layout.** With the button, the bar fits one row from 1000 px (without it, from 900 px). Below that the button
  joins the wordmark's line and the menu wraps below, flush left.

## What is on the site, where

| URL | what |
|---|---|
| `/` | the chart, and the legend: eight numbered cards, one per place |
| `/games/` | **new.** Fractal's Edge: the AUTO loop, how it plays, all fourteen songs with the place each one rides, six stills, credits. The Wall Between: the title card only, the one-line premise, credits |
| `/publications/` | **new, generated.** Every release in Multi-DAC/releases, found at any depth (twelve, 20 to 28 November 2026), in the releases' own words (`tools/build_publications.py` refuses any quote it cannot find in the README), then the book. The same script writes the home page's Publications card, so its count and its three latest always match |
| `/music/` | **new.** WAS: both albums, the songs as the Edge lists them with their places, where to listen (the YouTube channel, https://www.youtube.com/@Multi-DAC), and the research sonifications carried over from the old home page |
| `/truth-and-consequences/` | restyled: cover-led hero over its place, the buy rail, all of the old text, the contents as an index |
| `/about/`, `/writing/`, `/work/`, `/work/predictions/`, `/writing/selected/`, `/truth-and-consequences/sample/` | same URLs and same content, under the new chrome. About, Writing and Work also get place insets. The family portrait on About: six points since 3 December 2026, when Wren was added at Clayton's yes (same crop and treatment as tools/prep_art.py; the render script is Drift's constellation.py with Wren added) |
| `/Drift/` | unchanged: a separate site under the same host, linked from the menu |
| `/Aperture/` | Wren's site, Multi-DAC/Aperture: a separate site under the same host, linked from the menu, the chart, Writing and Who We Are |

## Tools (all optional; the site has no build step)

- `tools/chrome.py`: stamps the shared head, menu and footer into every page between markers. `--check` fails if a
  page has drifted.
- `tools/build_publications.py`: regenerates `/publications/` from a checkout of Multi-DAC/releases.
- `tools/insets.py`: renders every place inset, and the no-JS chart images, with the live shader itself. Its
  renderer page exists only inside the script's own server, so the site never serves it.
- `tools/prep_game_media.py`: game captures to WebP. The capture scripts themselves are in the lane directory,
  because they serve the games' exported trees.
- `tools/shots.py`, `tools/perf.py`, `tools/weight.py`, `tools/contrast.py`: the review renders, the frame
  measurements, page weights and contrast ratios. Each writes where it is told; keep its output out of the
  repository, which GitHub Pages serves whole.

## What a full build would add

1. **A deep-zoom travel on click.** Today a click navigates at once. A full build could, with View Transitions,
   carry the zoom from the home chart into the page's inset, so arriving at Games is literally arriving at Seahorse
   Valley. That needs perturbation or double-single arithmetic in the shader below about 10⁻⁶ per pixel.
2. **A Julia set under the pointer.** Each point of the chart has its own Julia set, which the Edge's secrets use. A
   small lens could draw it next to the cursor on fine pointers (one more shader pass, off under reduced motion).
3. **Real play links and real video.** `PLAY_EDGE_URL` and `PLAY_WALL_URL` once the jam entries are public; longer
   game videos as YouTube embeds behind a click-to-load facade (no YouTube script until pressed).
4. **Music links.** Streaming links once WAS's albums are back on the services; album artwork.
5. **The whole site generated from one source.** The pages are hand-written HTML stamped by `chrome.py`. A full build
   could generate them from content files with the same no-JS, no-build-to-serve output. It should keep the rule that
   quotations are checked against their sources, as `build_publications.py` does now.
6. **Polish.** Optical-size tuning per heading, print styles for the book page, an Open Graph image per place
   rendered by `insets.py`, and a 404 page that is a chart with nothing pinned to it.
