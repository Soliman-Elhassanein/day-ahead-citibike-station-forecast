/* aurora — big soft gradient blobs drifting slowly behind the deck.
   Quiet, good behind text-heavy slides. */
BGKit.register('aurora', {
  init: function (W, H, api) {
    var blobs = [], N = 5;
    for (var i = 0; i < N; i++) {
      blobs.push({
        x: Math.random() * W, y: Math.random() * H,
        vx: (Math.random() - 0.5) * 0.18, vy: (Math.random() - 0.5) * 0.12,
        r: Math.min(W, H) * (0.3 + Math.random() * 0.25),
        seed: Math.random() * 10
      });
    }
    return { blobs: blobs };
  },
  tick: function (ctx, W, H, ts, api, st) {
    var col = api.accent;
    function A(a) { return api.light ? Math.min(1, a * 1.4) : a; }
    st.blobs.forEach(function (b, i) {
      b.x += b.vx + Math.sin(ts * 0.0002 + b.seed) * 0.08;
      b.y += b.vy + Math.cos(ts * 0.00016 + b.seed) * 0.05;
      if (b.x < -b.r) b.x = W + b.r; if (b.x > W + b.r) b.x = -b.r;
      if (b.y < -b.r) b.y = H + b.r; if (b.y > H + b.r) b.y = -b.r;
      var hue = 1 - i / st.blobs.length * 0.6;   /* same accent, stepped brightness */
      var g = ctx.createRadialGradient(b.x, b.y, 0, b.x, b.y, b.r);
      g.addColorStop(0, 'rgba(' + col.join(',') + ',' + A(0.10 * hue).toFixed(3) + ')');
      g.addColorStop(1, 'rgba(' + col.join(',') + ',0)');
      ctx.fillStyle = g;
      ctx.fillRect(b.x - b.r, b.y - b.r, b.r * 2, b.r * 2);
    });
  }
});
