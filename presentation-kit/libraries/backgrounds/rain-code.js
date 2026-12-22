/* rain-code — glyph columns raining down, matrix-style but calm and
   accent-tinted. Good for CS / security / NLP decks.
   Set GLYPHS to fit the topic. */
BGKit.register('rain-code', {
  init: function (W, H, api) {
    var GLYPHS = '01<>{}[]()=+-*/#$%&@!?;:~^|λΣπ'.split('');
    var COL_W = 26;
    var cols = Math.floor(W / COL_W), drops = [];
    for (var i = 0; i < cols; i++) {
      drops.push({ y: Math.random() * H, sp: 0.4 + Math.random() * 0.9 });
    }
    return { drops: drops, glyphs: GLYPHS, cw: COL_W, last: 0 };
  },
  tick: function (ctx, W, H, ts, api, st) {
    var col = api.accent.join(',');
    function A(a) { return api.light ? Math.min(1, a * 1.5) : a; }
    if (ts - st.last < 50) return;             /* step ~20fps: calmer, cheaper */
    st.last = ts;
    ctx.font = '13px "SF Mono", monospace';
    ctx.textAlign = 'center';
    for (var i = 0; i < st.drops.length; i++) {
      var d = st.drops[i];
      var x = i * st.cw + st.cw / 2;
      var ch = st.glyphs[Math.floor(Math.random() * st.glyphs.length)];
      ctx.fillStyle = 'rgba(' + col + ',' + A(0.55) + ')';
      ctx.fillText(ch, x, d.y);
      /* fading tail */
      ctx.fillStyle = api.light ? 'rgba(70,78,102,' + A(0.25) + ')' : 'rgba(130,138,160,0.2)';
      ctx.fillText(st.glyphs[Math.floor(Math.random() * st.glyphs.length)], x, d.y - 18);
      d.y += d.sp * 14;
      if (d.y > H + 20) { d.y = -20; d.sp = 0.4 + Math.random() * 0.9; }
    }
  }
});
