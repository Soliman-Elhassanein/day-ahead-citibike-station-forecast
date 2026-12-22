/* ============================================================
   transliteration-field — the original deck's ambient background:
   arabic glyphs and arabizi glyphs drift, morph particles flip
   between a letter and its latin form, dialect-tag pills float,
   cross-script pairs are wired together with a traveling signal.
   Accent-colored, follows the slide accent.
   ============================================================ */
BGKit.register('transliteration-field', {
  init: function (W, H, api) {
    var GLYPH_AR = ['ا','ب','ت','ث','ج','ح','خ','د','ر','س','ش','ص','ط','ع','ف','ق','ك','ل','م','ن','ه','و','ي'];
    var GLYPH_LAT = ['2','3','7','8','9','a','e','h','k','s','t','sh','kh','ou','gh'];
    var MORPH = { 'ع':'3', 'ح':'7', 'خ':'8', 'ق':'9', 'ط':'6', 'س':'s', 'ش':'sh', 'ك':'k', 'ت':'t',
                  'ن':'n', 'م':'m', 'ر':'r', 'ل':'l', 'د':'d', 'ف':'f', 'غ':'gh', 'ي':'ee', 'و':'ou' };
    var TAGS = ['<LEV>', '<MGR>', '<EGY>', '<MSA>'];
    var MORPH_KEYS = Object.keys(MORPH);
    var pts = [];
    var N = Math.min(64, Math.floor(W * H / 24000));
    var ctxProbe = document.createElement('canvas').getContext('2d');
    for (var i = 0; i < N; i++) {
      var roll = Math.random();
      var type = roll < 0.24 ? 'dot' : (roll < 0.40 ? 'ar' : (roll < 0.52 ? 'lat' : (roll < 0.86 ? 'morph' : 'tag')));
      var ch = null, pair = null;
      if (type === 'ar') ch = GLYPH_AR[Math.floor(Math.random() * GLYPH_AR.length)];
      if (type === 'lat') ch = GLYPH_LAT[Math.floor(Math.random() * GLYPH_LAT.length)];
      if (type === 'morph') { ch = MORPH_KEYS[Math.floor(Math.random() * MORPH_KEYS.length)]; pair = MORPH[ch]; }
      if (type === 'tag') ch = TAGS[Math.floor(Math.random() * TAGS.length)];
      var tspd = type === 'tag' ? 0.15 : 0.12;
      var pt = {
        x: Math.random() * W, y: Math.random() * H,
        vx: (Math.random() - 0.5) * tspd, vy: (Math.random() - 0.5) * tspd,
        r: Math.random() * 1.6 + 0.8,
        type: type, ch: ch, pair: pair,
        fs: (type === 'tag' ? 10 : 11) + Math.random() * 4,
        flipSeed: Math.random() * 8400,
        rad: 0
      };
      if (type === 'tag') {
        ctxProbe.font = pt.fs + 'px "SF Mono", monospace';
        pt.rad = ctxProbe.measureText(pt.ch).width / 2 + 9;
        pt.x = Math.min(Math.max(pt.x, pt.rad), W - pt.rad);
        pt.y = Math.min(Math.max(pt.y, pt.rad * 0.9), H - pt.rad * 0.9);
      }
      pts.push(pt);
    }
    /* wire each arabic glyph to its latin counterpart */
    var spareDots = [], byLat = {};
    pts.forEach(function (pt, k) {
      if (pt.type === 'dot') spareDots.push(k);
      if (pt.type === 'lat' && !pt.mate) (byLat[pt.ch] = byLat[pt.ch] || []).push(k);
    });
    pts.forEach(function (pt) {
      if (pt.type === 'ar' && !pt.mate && MORPH[pt.ch]) {
        var want = MORPH[pt.ch], matePt = null;
        if (byLat[want] && byLat[want].length) matePt = pts[byLat[want].pop()];
        else if (spareDots.length) {
          var k2 = spareDots.pop();
          pts[k2].type = 'lat'; pts[k2].ch = want; pts[k2].fs = 12;
          matePt = pts[k2];
        }
        if (matePt) {
          var ang = Math.random() * 6.2832, d0 = 70 + Math.random() * 60;
          matePt.x = Math.min(Math.max(pt.x + Math.cos(ang) * d0, 20), W - 20);
          matePt.y = Math.min(Math.max(pt.y + Math.sin(ang) * d0, 20), H - 20);
          pt.mate = matePt; matePt.mate = pt;
        }
      }
    });
    return { pts: pts, pulse: null, lastPulseT: 0 };
  },
  tick: function (ctx, W, H, ts, api, st) {
    var pts = st.pts;
    function A(a) { return api.light ? Math.min(1, a * 1.5) : a; }
    var col = api.accent.join(',');
    var R = 120;
    var bestPair = null, bestD = 1e9;
    var linked = new Array(pts.length).fill(false);
    var nIdx = new Array(pts.length).fill(-1);
    var nD = new Array(pts.length).fill(1e9);
    for (var i = 0; i < pts.length; i++) {
      var a = pts[i];
      for (var j = i + 1; j < pts.length; j++) {
        var b = pts[j], dx = a.x - b.x, dy = a.y - b.y, d2 = dx * dx + dy * dy;
        var d = Math.sqrt(d2);
        if (d < nD[i]) { nD[i] = d; nIdx[i] = j; }
        if (d < nD[j]) { nD[j] = d; nIdx[j] = i; }
        if (d2 < R * R) {
          linked[i] = linked[j] = true;
          var cross = (a.type === 'ar' && b.type === 'lat') || (a.type === 'lat' && b.type === 'ar');
          ctx.beginPath();
          ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y);
          ctx.strokeStyle = cross
            ? 'rgba(' + col + ',' + A(0.22 * (1 - d / R)).toFixed(3) + ')'
            : (api.light ? 'rgba(60,68,92,' + A(0.10 * (1 - d / R)).toFixed(3) + ')'
                         : 'rgba(120,128,150,' + (0.07 * (1 - d / R)).toFixed(3) + ')');
          ctx.lineWidth = cross ? 1.2 : 1;
          ctx.stroke();
          if (cross && d < bestD) { bestD = d; bestPair = [a, b]; }
        }
      }
    }
    /* soulmate wires with a traveling signal dot */
    for (var i = 0; i < pts.length; i++) {
      var a = pts[i];
      if (a.mate && pts.indexOf(a.mate) > i) {
        var m = a.mate;
        var wd = Math.sqrt((m.x - a.x) * (m.x - a.x) + (m.y - a.y) * (m.y - a.y));
        var stretch = Math.max(0, wd - 150);
        var wal = Math.min(0.55, 0.18 + stretch / 350);
        ctx.beginPath();
        ctx.moveTo(a.x, a.y); ctx.lineTo(m.x, m.y);
        ctx.strokeStyle = 'rgba(' + col + ',' + A(wal).toFixed(3) + ')';
        ctx.lineWidth = 1.1;
        ctx.stroke();
        var tt = ((ts * 0.00045) + (a.flipSeed % 1000) / 1000) % 1;
        var sx = a.x + (m.x - a.x) * tt, sy = a.y + (m.y - a.y) * tt;
        ctx.beginPath();
        ctx.arc(sx, sy, 1.8, 0, 6.2832);
        ctx.fillStyle = 'rgba(' + col + ',' + A(0.5).toFixed(3) + ')';
        ctx.fill();
        linked[i] = true;
        linked[pts.indexOf(m)] = true;
      }
    }
    for (var i = 0; i < pts.length; i++) {
      if (!linked[i] && nIdx[i] >= 0) {
        var a = pts[i], b = pts[nIdx[i]];
        ctx.beginPath();
        ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y);
        ctx.strokeStyle = api.light ? 'rgba(60,68,92,' + A(0.08).toFixed(3) + ')' : 'rgba(120,128,150,0.08)';
        ctx.lineWidth = 1;
        ctx.stroke();
      }
    }
    /* translation pulse every ~2.8s on the closest cross-script pair */
    if (bestPair && ts - st.lastPulseT > 2800 && bestD < 90) {
      st.pulse = { a: bestPair[0], b: bestPair[1], t0: ts };
      st.lastPulseT = ts;
    }
    if (st.pulse) {
      var p = (ts - st.pulse.t0) / 1200;
      if (p >= 1) st.pulse = null;
      else {
        var fade = 1 - p;
        [st.pulse.a, st.pulse.b].forEach(function (g) {
          ctx.beginPath();
          ctx.arc(g.x, g.y, 6 + 22 * p, 0, 6.2832);
          ctx.strokeStyle = 'rgba(' + col + ',' + A(0.35 * fade).toFixed(3) + ')';
          ctx.lineWidth = 1.5;
          ctx.stroke();
        });
        ctx.beginPath();
        ctx.moveTo(st.pulse.a.x, st.pulse.a.y); ctx.lineTo(st.pulse.b.x, st.pulse.b.y);
        ctx.strokeStyle = 'rgba(' + col + ',' + A(0.5 * fade).toFixed(3) + ')';
        ctx.lineWidth = 1.6;
        ctx.stroke();
      }
    }
    /* glyphs and dots on top */
    for (var i = 0; i < pts.length; i++) {
      var a = pts[i];
      if (a.mate) {
        var mdx = a.mate.x - a.x, mdy = a.mate.y - a.y, md = Math.sqrt(mdx * mdx + mdy * mdy) || 1;
        if (md > 150) {
          var f = (md - 150) * 0.0002;
          a.vx += (mdx / md) * f; a.vy += (mdy / md) * f;
        }
      }
      var maxSp = 0.2;
      var sp = Math.sqrt(a.vx * a.vx + a.vy * a.vy);
      if (sp > maxSp) { a.vx *= maxSp / sp; a.vy *= maxSp / sp; }
      a.x += a.vx; a.y += a.vy;
      if (a.type === 'tag') {
        if (a.x < a.rad) { a.x = a.rad; a.vx = Math.abs(a.vx); }
        if (a.x > W - a.rad) { a.x = W - a.rad; a.vx = -Math.abs(a.vx); }
        if (a.y < a.rad * 0.9) { a.y = a.rad * 0.9; a.vy = Math.abs(a.vy); }
        if (a.y > H - a.rad * 0.9) { a.y = H - a.rad * 0.9; a.vy = -Math.abs(a.vy); }
      } else {
        if (a.x < -14) a.x = W + 14; if (a.x > W + 14) a.x = -14;
        if (a.y < -14) a.y = H + 14; if (a.y > H + 14) a.y = -14;
      }
      if (a.type === 'dot') {
        ctx.beginPath();
        ctx.arc(a.x, a.y, a.r, 0, 6.2832);
        ctx.fillStyle = 'rgba(' + col + ',' + A(0.35).toFixed(3) + ')';
        ctx.fill();
      } else if (a.type === 'tag') {
        ctx.font = a.fs + 'px "SF Mono", monospace';
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        var tw = ctx.measureText(a.ch).width;
        ctx.setLineDash([3, 3]);
        ctx.strokeStyle = 'rgba(' + col + ',' + A(0.3).toFixed(3) + ')';
        ctx.strokeRect(a.x - tw / 2 - 6, a.y - a.fs * 0.75, tw + 12, a.fs * 1.5);
        ctx.setLineDash([]);
        ctx.fillStyle = 'rgba(' + col + ',' + A(0.38).toFixed(3) + ')';
        ctx.fillText(a.ch, a.x, a.y);
      } else if (a.type === 'morph') {
        var cyc = (ts + a.flipSeed) % 8400;
        var arA = 1, latA = 0;
        if (cyc >= 4200) { arA = 0; latA = 1; }
        if (cyc > 3600 && cyc < 4200) { var f1 = (cyc - 3600) / 600; arA = 1 - f1; latA = f1; }
        if (cyc > 7800) { var f2 = (cyc - 7800) / 600; arA = f2; latA = 1 - f2; }
        ctx.font = (a.fs + 2) + 'px "SF Mono", monospace';
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        if (arA > 0.02) {
          ctx.fillStyle = 'rgba(' + col + ',' + A(0.42 * arA).toFixed(3) + ')';
          ctx.fillText(a.ch, a.x, a.y);
        }
        if (latA > 0.02) {
          ctx.fillStyle = api.light
            ? 'rgba(70,78,102,' + A(0.55 * latA).toFixed(3) + ')'
            : 'rgba(130,138,160,' + (0.45 * latA).toFixed(3) + ')';
          ctx.fillText(a.pair, a.x, a.y);
        }
        if (arA > 0.05 && latA > 0.05) {
          ctx.beginPath();
          ctx.arc(a.x, a.y, 8, 0, 6.2832);
          ctx.strokeStyle = 'rgba(' + col + ',' + A(0.3).toFixed(3) + ')';
          ctx.lineWidth = 1.2;
          ctx.stroke();
        }
      } else {
        ctx.font = a.fs + 'px "SF Mono", monospace';
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillStyle = a.type === 'ar'
          ? 'rgba(' + col + ',' + A(0.42).toFixed(3) + ')'
          : (api.light ? 'rgba(70,78,102,' + A(0.5).toFixed(3) + ')' : 'rgba(130,138,160,0.45)');
        ctx.fillText(a.ch, a.x, a.y);
      }
    }
    /* tag pills bounce off each other */
    for (var ci = 0; ci < pts.length; ci++) {
      var ta = pts[ci];
      if (ta.type !== 'tag') continue;
      for (var cj = ci + 1; cj < pts.length; cj++) {
        var tb = pts[cj];
        if (tb.type !== 'tag') continue;
        var cdx = tb.x - ta.x, cdy = tb.y - ta.y;
        var cd = Math.sqrt(cdx * cdx + cdy * cdy) || 0.01;
        var minD = ta.rad + tb.rad - 4;
        if (cd < minD) {
          var nx = cdx / cd, ny = cdy / cd;
          var half = (minD - cd) / 2;
          ta.x -= nx * half; ta.y -= ny * half;
          tb.x += nx * half; tb.y += ny * half;
          var rvn = (tb.vx - ta.vx) * nx + (tb.vy - ta.vy) * ny;
          if (rvn < 0) {
            ta.vx += nx * rvn; ta.vy += ny * rvn;
            tb.vx -= nx * rvn; tb.vy -= ny * rvn;
          }
        }
      }
    }
  }
});
