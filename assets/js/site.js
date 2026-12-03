/* multidac.org — the small things every inner page shares.
 *
 * Videos marked data-loop: silent loops that play only while on screen, never on their own when the reader prefers
 * reduced motion, and always with a visible Pause/Play switch (WCAG 2.2.2). Nothing is fetched until a loop is
 * about to be seen (preload="none" in the HTML). Without this file, each video is an ordinary one with controls.
 */
(function () {
  'use strict';
  var mq = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  var vids = document.querySelectorAll('video[data-loop]');
  Array.prototype.forEach.call(vids, function (v) {
    var wrap = v.parentNode;
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'vid-toggle';
    wrap.appendChild(btn);
    v.removeAttribute('controls');
    var wanted = !(mq && mq.matches);     // the reader's choice once they press the switch
    var seen = false;
    function label() {
      var on = !v.paused;
      btn.textContent = on ? 'Pause' : 'Play';
      btn.setAttribute('aria-label', (on ? 'Pause' : 'Play') + ' the video: ' + (v.getAttribute('aria-label') || 'loop'));
    }
    function sync() {
      if (wanted && seen) { var p = v.play(); if (p && p.catch) p.catch(function () { wanted = false; label(); }); }
      else v.pause();
      label();
    }
    btn.addEventListener('click', function () { wanted = v.paused; sync(); });
    v.addEventListener('play', label);
    v.addEventListener('pause', label);
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (es) { seen = es[0].isIntersecting; sync(); }, { rootMargin: '120px 0px' }).observe(v);
    } else { seen = true; sync(); }
    document.addEventListener('visibilitychange', function () { if (document.hidden) v.pause(); else sync(); });
    label();
  });
})();
