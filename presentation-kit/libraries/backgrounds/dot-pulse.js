/* dot-pulse — a grid of tiny dots; radial pulses ripple out from random
   origins. Matches the dotted base grid; very on-brand for this kit. */
BGKit.register('dot-pulse', {
  init: function (W, H, api) {
    var GAP = 44, pts = [];
    for (var y = GAP / 2; y < H; y += GAP)
      for (var x = GAP / 2; x < W; x += GAP)
        pts.push({ x: x, y: y, seed: Math.random() * 6.2832 });
    return {
      pts: pts,
      pulses: [],
      nextPulse: 0,
      spawn: function (W, H) { return { x: Math.random() * W, y: Math.random() * H, t0: 0 }; }
    };
  },
  tick: function (ctx, W, H, ts, api, st) {
    var col = api.accent.join(',');
    function A(a) { return api.light ? Math.min(1, a * 1.7) : a; }
    if (ts > st.nextPulse) {
      st.pulses.push({ x: Math.random() * W, y: Math.random() * H, t0: ts });
      st.nextPulse = ts + 1600 + Math.random() * 1200;
    }
    st.pulses = st.pulses.filter(function (p) { return ts - p.t0 < 2400; });
    st.pts.forEach(function (p) {
      var glow = 0;
      st.pulses.forEach(function (pl) {
        var age = (ts - pl.t0) / 2400;
        var d = Math.sqrt((p.x - pl.x) * (p.x - pl.x) + (p.y - pl.y) * (p.y - pl.y));
        var ring = age * Math.min(W, H) * 0.55;
        var w = Math.exp(-Math.pow(d - ring, 2) / 900);
        glow = Math.max(glow, w * (1 - age));
      });
      var base = 0.12 + 0.06 * Math.sin(ts * 0.0008 + p.seed);
      var a = Math.min(0.85, base + glow * 0.8);
      var r = 1 + glow * 1.6;
      ctx.beginPath();
      ctx.arc(p.x, p.y, r, 0, 6.2832);
      ctx.fillStyle = 'rgba(' + col + ',' + A(a).toFixed(3) + ')';
      ctx.fill();
    });
  }
});
