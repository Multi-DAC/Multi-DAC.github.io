/* multidac.org — the theme song: Broken, by WAS, from the button in the masthead.
 *
 * Off until the reader presses it, and nothing is fetched before that. Once on, it loops the way Fractal's Edge loops
 * it on its menus: from the start through 175.999 s, then back to 47.998 s, a phrase start mid-groove, sample-accurate
 * (Web Audio; the numbers are MENU_SONG in the-edge src/menumusic.js). The file is the WAV master cut at 177 s and
 * encoded once (assets/music/broken.mp3), since nothing after the loop's end is ever played.
 *
 * The choice and the place in the song are kept for this tab only (sessionStorage), so the next page carries on from
 * where the last one stopped, and a new visit always starts silent. Whether a new page may start sound by itself is
 * the browser's call: Chrome lets a page reached by a click on this site carry on; where a browser holds it, the
 * button says so ("held") and the reader's first press or key anywhere on the page carries it on. The button is the
 * pause control (WCAG 1.4.2). If another tab starts the song, this one stops.
 */
(function () {
  'use strict';
  var btn = document.querySelector('.theme-song');
  if (!btn) return;
  var AC = window.AudioContext || window.webkitAudioContext;
  if (!AC || !window.fetch || !window.Promise) { btn.hidden = true; return; }

  var SONG = { url: '/assets/music/broken.mp3', loopStart: 47.998, loopEnd: 175.999 };
  var LEVEL = 0.6, FADE_IN = 1.2, FADE_OUT = 0.35;
  var KEY = 'multidac:theme-song';
  var TITLES = {
    off: 'Play Broken, by WAS: the theme song',
    loading: 'Loading Broken…',
    playing: 'Pause Broken',
    held: 'Paused when the page changed: press to carry on'
  };

  var ctx = null, buffer = null, loading = null, voice = null;
  var saved = read();
  var want = !!saved.on;                 // the reader's choice, for this tab
  var lastPos = +saved.pos || 0;         // where in the song to carry on from
  var state = '';
  var chan = window.BroadcastChannel ? new BroadcastChannel('multidac-theme-song') : null;
  var me = Math.random().toString(36).slice(2);

  function read() { try { return JSON.parse(sessionStorage.getItem(KEY)) || {}; } catch (e) { return {}; } }
  function save() { try { sessionStorage.setItem(KEY, JSON.stringify({ on: want, pos: position() })); } catch (e) { /* private mode */ } }

  // Where in the buffer a looping source is `elapsed` s after it started at `offset`: straight on until loopEnd,
  // then round [loopStart, loopEnd). The same rule as the game's loopPos.
  function loopPos(offset, elapsed) {
    var p = offset + Math.max(0, elapsed);
    if (p < SONG.loopEnd) return p;
    return SONG.loopStart + ((p - SONG.loopStart) % (SONG.loopEnd - SONG.loopStart));
  }
  function position() { return voice ? loopPos(voice.offset, ctx.currentTime - voice.at) : lastPos; }

  function show(s) {
    if (s === state) return;
    state = s;
    btn.setAttribute('data-state', s);
    btn.setAttribute('aria-pressed', s === 'playing' || s === 'loading' ? 'true' : 'false');
    btn.title = TITLES[s];
  }

  function context() {
    if (!ctx) {
      // iPhone: Web Audio is silenced by the ring switch unless the page asks to be a player; the reader pressed play
      // (the Edge does the same, src/touch.js).
      try { if (navigator.audioSession) navigator.audioSession.type = 'playback'; } catch (e) { /* older WebKit */ }
      ctx = new AC();
      ctx.onstatechange = sync;
    }
    return ctx;
  }

  function load() {
    if (!loading) {
      loading = fetch(SONG.url)
        .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); })
        .then(function (ab) { return new Promise(function (ok, no) { ctx.decodeAudioData(ab, ok, no); }); })
        .then(function (b) { buffer = b; })
        .catch(function (e) {
          loading = null; want = false; save(); show('off');
          btn.title = 'The song could not be loaded';
          if (window.console) console.warn('theme song:', e);
        });
    }
    return loading;
  }

  function start(pos) {
    var now = ctx.currentTime;
    var g = ctx.createGain();
    g.gain.setValueAtTime(0, now);
    g.gain.linearRampToValueAtTime(LEVEL, now + FADE_IN);
    g.connect(ctx.destination);
    var s = ctx.createBufferSource();
    s.buffer = buffer;
    s.loop = true;
    s.loopStart = SONG.loopStart;
    s.loopEnd = Math.min(SONG.loopEnd, buffer.duration);
    s.connect(g);
    pos = loopPos(pos, 0);
    s.start(now, pos);
    voice = { s: s, g: g, at: now, offset: pos };
    if (chan) chan.postMessage({ from: me, playing: true });
  }

  function stop(fade) {
    if (!voice) return;
    var v = voice, now = ctx.currentTime;
    lastPos = position();
    voice = null;
    v.g.gain.cancelScheduledValues(now);
    v.g.gain.setValueAtTime(v.g.gain.value, now);
    v.g.gain.linearRampToValueAtTime(0, now + fade);
    v.s.onended = function () { v.g.disconnect(); };
    v.s.stop(now + fade + 0.05);
  }

  // One place decides what should be heard: called on every press, load, state change and page show.
  function sync() {
    if (!want) { stop(FADE_OUT); disarm(); show('off'); return; }
    context();
    if (!buffer) { show('loading'); load().then(function () { if (buffer) sync(); }); return; }
    if (ctx.state === 'running') {
      if (!voice) start(lastPos);
      disarm();
      show('playing');
    } else {
      show('held');
      arm();
    }
  }

  // Held: the first press or key anywhere (except on the button, which does it itself) carries the song on.
  var EVENTS = ['pointerdown', 'keydown', 'touchend'];
  var armed = false;
  function wake(e) {
    if (e && e.target && btn.contains(e.target)) return;
    if (ctx && ctx.state !== 'running') ctx.resume().then(sync, function () {});
  }
  function arm() { if (armed) return; armed = true; EVENTS.forEach(function (t) { document.addEventListener(t, wake, true); }); }
  function disarm() { if (!armed) return; armed = false; EVENTS.forEach(function (t) { document.removeEventListener(t, wake, true); }); }

  btn.addEventListener('click', function () {
    want = !(state === 'playing' || state === 'loading');
    if (want) {
      context();
      if (ctx.state !== 'running') ctx.resume().then(sync, function () {});   // inside the press: allowed
    }
    save();
    sync();
  });

  if (chan) chan.onmessage = function (m) {
    if (m.data && m.data.from !== me && m.data.playing && want) { want = false; save(); sync(); }
  };

  // Keep the place in the song for the next page. pagehide is the one event every browser fires on leaving.
  window.addEventListener('pagehide', save);
  document.addEventListener('visibilitychange', function () { if (document.hidden) save(); });
  setInterval(function () { if (voice) save(); }, 1000);

  // Back/forward cache: a restored page takes up whatever the page it returns from left behind.
  window.addEventListener('pageshow', function (e) {
    if (!e.persisted) return;
    var s = read();
    if (voice) { voice.s.onended = null; try { voice.s.stop(); } catch (x) { /* already stopped */ } voice.g.disconnect(); voice = null; }
    want = !!s.on; lastPos = +s.pos || 0;
    sync();
  });

  show('off');
  if (want) sync();
})();
