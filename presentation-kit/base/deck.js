/* ============================================================
   presentation-kit · deck.js
   Deck engine: slide navigation, dots, counter, per-slide accent,
   count-up numbers, light/dark toggle, fullscreen, keyboard.
   Slides may carry data-accent="#hex" to recolor the deck on entry.
   Numbers with data-count / data-dec / data-suffix / data-comma count up.
   ============================================================ */
(function () {
  var tablet = document.getElementById('tablet');
  var slides = Array.prototype.slice.call(document.querySelectorAll('.slide'));
  var dotsBox = document.getElementById('dots');
  var counter = document.getElementById('counter');
  var DEFAULT_ACCENT = getComputedStyle(tablet).getPropertyValue('--accent').trim() || '#e8689c';
  var cur = 0;

  function hexA(hex, a) {
    var r = parseInt(hex.slice(1, 3), 16), g = parseInt(hex.slice(3, 5), 16), b = parseInt(hex.slice(5, 7), 16);
    return 'rgba(' + r + ',' + g + ',' + b + ',' + a + ')';
  }
  function accentOf(i) { return slides[i].getAttribute('data-accent') || DEFAULT_ACCENT; }
  function themeAccent(i) {
    var c = accentOf(i), t = tablet.style;
    t.setProperty('--accent', c);
    t.setProperty('--accent-45', hexA(c, 0.45));
    t.setProperty('--accent-16', hexA(c, 0.13));
    if (window.BGKit) BGKit.setAccent(c);
  }

  slides.forEach(function (s, i) {
    var d = document.createElement('div');
    d.className = 'dot';
    d.style.color = accentOf(i);
    d.title = 'slide ' + (i + 1);
    d.addEventListener('click', function () { go(i); });
    dotsBox.appendChild(d);
  });
  var dots = Array.prototype.slice.call(dotsBox.children);

  /* ---------- count-up numbers on slide enter ---------- */
  function countUp(slide) {
    slide.querySelectorAll('[data-count]').forEach(function (el) {
      var target = parseFloat(el.getAttribute('data-count'));
      var dec = parseInt(el.getAttribute('data-dec') || '0', 10);
      var suffix = el.getAttribute('data-suffix') || '';
      var comma = el.getAttribute('data-comma');
      var t0 = performance.now(), dur = 950;
      function fmt(v) {
        var out = v.toFixed(dec);
        if (comma) out = Number(out).toLocaleString('en-US');
        return out + suffix;
      }
      function step(t) {
        var p = Math.min(1, (t - t0) / dur);
        var e = 1 - Math.pow(1 - p, 3);
        el.textContent = fmt(target * e);
        if (p < 1) requestAnimationFrame(step);
      }
      requestAnimationFrame(step);
    });
  }

  function go(i) {
    cur = Math.max(0, Math.min(slides.length - 1, i));
    slides.forEach(function (s, k) { s.classList.toggle('active', k === cur); });
    dots.forEach(function (d, k) { d.classList.toggle('on', k === cur); });
    counter.textContent = (cur + 1) + ' / ' + slides.length;
    themeAccent(cur);
    countUp(slides[cur]);
  }

  document.getElementById('prev').addEventListener('click', function () { go(cur - 1); });
  document.getElementById('next').addEventListener('click', function () { go(cur + 1); });

  document.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'PageDown') { go(cur + 1); e.preventDefault(); }
    if (e.key === 'ArrowLeft' || e.key === 'PageUp') { go(cur - 1); e.preventDefault(); }
    if (e.key === 'Home') { go(0); }
    if (e.key === 'End') { go(slides.length - 1); }
    if (e.key === 'f' || e.key === 'F') { toggleFs(); }
    if (e.key === 'l' || e.key === 'L') { toggleTheme(); }
  });

  function toggleFs() {
    if (!document.fullscreenElement) { (tablet.requestFullscreen || function () {}).call(tablet); }
    else { document.exitFullscreen(); }
  }
  document.getElementById('fsbtn').addEventListener('click', toggleFs);

  function toggleTheme() {
    var light = tablet.classList.toggle('light');
    if (window.BGKit) BGKit.setLight(light);
  }
  document.getElementById('themebtn').addEventListener('click', toggleTheme);

  go(0);

  /* ---------- start the background from <body data-bg> ---------- */
  if (window.BGKit) {
    BGKit.setAccent(accentOf(0));
    var started = BGKit.start(document.getElementById('bgnet'), document.body.getAttribute('data-bg'));
    if (!started) document.getElementById('bgnet').style.display = 'none';
  }
})();
