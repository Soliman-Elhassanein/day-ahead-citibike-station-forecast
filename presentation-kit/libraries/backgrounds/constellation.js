/* constellation — classic drifting particles linked by faint lines.
   Calm, generic, works with any topic. */
BGKit.register('constellation', {
  init: function (W, H, api) {
    var pts = [], N = Math.min(90, Math.floor(W * H / 16000));
    for (var i = 0; i < N; i++) {
      pts.push({
        x: Math.random() * W, y: Math.random() * H,
        vx: (Math.random() - 0.5) * 0.35, vy: (Math.random() - 0.5) * 0.35,
        r: Math.random() * 1.6 + 0.7
      });
    }
    return { pts: pts };
  },
  tick: function (ctx, W, H, ts, api, st) {
    var pts = st.pts, col = api.accent.join(','), R = 130;
    function A(a) { return api.light ? Math.min(1, a * 1.6) : a; }
    for (var i = 0; i < pts.length; i++) {
      var a = pts[i];
      a.x += a.vx; a.y += a.vy;
      if (a.x < -10) a.x = W + 10; if (a.x > W + 10) a.x = -10;
      if (a.y < -10) a.y = H + 10; if (a.y > H + 10) a.y = -10;
      for (var j = i + 1; j < pts.length; j++) {
        var b = pts[j], dx = a.x - b.x, dy = a.y - b.y, d = Math.sqrt(dx * dx + dy * dy);
        if (d < R) {
          ctx.beginPath();
          ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y);
          ctx.strokeStyle = 'rgba(' + col + ',' + (A(0.16 * (1 - d / R))).toFixed(3) + ')';
          ctx.lineWidth = 1;
          ctx.stroke();
        }
      }
      var tw = 0.75 + 0.25 * Math.sin(ts * 0.001 + i * 1.7);
      ctx.beginPath();
      ctx.arc(a.x, a.y, a.r * tw, 0, 6.2832);
      ctx.fillStyle = 'rgba(' + col + ',' + A(0.5 * tw).toFixed(3) + ')';
      ctx.fill();
    }
  }
});
