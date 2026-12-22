/* waves — layered sine waves flowing across the bottom of the screen.
   Subtle, business-friendly. */
BGKit.register('waves', {
  init: function (W, H, api) {
    return { layers: 4, last: 0, pts: [] };
  },
  tick: function (ctx, W, H, ts, api, st) {
    var col = api.accent;
    function A(a) { return api.light ? Math.min(1, a * 1.5) : a; }
    var base = H * 0.72;
    for (var l = 0; l < st.layers; l++) {
      var amp = 26 + l * 14;
      var y0 = base - l * 26;
      var speed = 0.00035 + l * 0.00012;
      ctx.beginPath();
      ctx.moveTo(0, H);
      for (var x = 0; x <= W; x += 8) {
        var y = y0 + Math.sin(x * 0.006 + ts * speed + l * 1.9) * amp
                  + Math.sin(x * 0.002 + ts * speed * 0.6) * amp * 0.4;
        ctx.lineTo(x, y);
      }
      ctx.lineTo(W, H);
      ctx.closePath();
      var alpha = A(0.05 + l * 0.018);
      var g = ctx.createLinearGradient(0, y0 - amp, 0, H);
      g.addColorStop(0, 'rgba(' + col.join(',') + ',' + alpha.toFixed(3) + ')');
      g.addColorStop(1, 'rgba(' + col.join(',') + ',0)');
      ctx.fillStyle = g;
      ctx.fill();
      /* hairline crest */
      ctx.beginPath();
      for (var x = 0; x <= W; x += 8) {
        var y = y0 + Math.sin(x * 0.006 + ts * speed + l * 1.9) * amp
                  + Math.sin(x * 0.002 + ts * speed * 0.6) * amp * 0.4;
        if (x === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      ctx.strokeStyle = 'rgba(' + col.join(',') + ',' + A(0.14).toFixed(3) + ')';
      ctx.lineWidth = 1;
      ctx.stroke();
    }
  }
});
