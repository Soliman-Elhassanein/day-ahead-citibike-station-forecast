/* shuffle-flow — the core big-data operation, alive.
   Map tasks sit along the bottom, reduce tasks along the top, and small
   data packets climb the shuffle between them — the movement every
   groupBy/repartition performs. Subtle, follows the slide accent. */
BGKit.register('shuffle-flow', {
  init: function (W, H, api) {
    var st = {};
    st.nMap = Math.max(4, Math.min(7, Math.floor(W / 260)));
    st.nRed = Math.max(3, Math.min(5, Math.floor(W / 300)));
    st.mapY = H - 42;
    st.redY = 40;
    st.packets = [];
    st.last = 0;
    return st;
  },
  tick: function (ctx, W, H, ts, api, st) {
    var col = api.accent.join(',');
    var gray = api.light ? '95,100,120' : '150,155,175';
    function A(a) { return api.light ? Math.min(1, a * 1.7) : a; }
    function mx(i) { return W / (st.nMap + 1) * (i + 1); }
    function rx(j) { return W / (st.nRed + 1) * (j + 1); }

    // -- spawn packets (roughly every 420 ms) --
    if (ts - st.last > 420) {
      st.last = ts;
      var i = Math.floor(Math.random() * st.nMap);
      var j = Math.floor(Math.random() * st.nRed);
      var x0 = mx(i), x1 = rx(j);
      st.packets.push({
        x0: x0, y0: st.mapY - 9, x1: x1, y1: st.redY + 9,
        cx: (x0 + x1) / 2 + (x1 - x0) * 0.18, cy: H * 0.56,
        t: 0, v: 0.0014 + Math.random() * 0.0011
      });
    }

    // -- map row (bottom): hollow squares, each with a small data block inside —
    // compute placed at the data's location ("move compute to the data")
    for (var i2 = 0; i2 < st.nMap; i2++) {
      var x = mx(i2);
      ctx.beginPath();
      ctx.rect(x - 6, st.mapY - 6, 12, 12);
      ctx.strokeStyle = 'rgba(' + gray + ',' + A(0.20).toFixed(3) + ')';
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.beginPath();
      ctx.rect(x - 3, st.mapY - 3, 6, 6);
      ctx.fillStyle = 'rgba(' + col + ',' + A(0.14).toFixed(3) + ')';
      ctx.fill();
    }
    // -- reduce row (top) --
    for (var j2 = 0; j2 < st.nRed; j2++) {
      var x2 = rx(j2);
      ctx.beginPath();
      ctx.rect(x2 - 6, st.redY - 6, 12, 12);
      ctx.strokeStyle = 'rgba(' + gray + ',' + A(0.20).toFixed(3) + ')';
      ctx.stroke();
    }

    // -- row labels --
    ctx.font = '10px "SF Mono", ui-monospace, Consolas, Menlo, monospace';
    ctx.fillStyle = 'rgba(' + gray + ',' + A(0.28).toFixed(3) + ')';
    ctx.fillText('map tasks — compute at the data', 14, st.mapY + 4);
    ctx.fillText('reduce tasks', 14, st.redY + 4);
    ctx.fillStyle = 'rgba(' + col + ',' + A(0.20).toFixed(3) + ')';
    ctx.fillText('the shuffle \u2197', 14, H / 2);

    // -- packets along quadratic curves --
    for (var p = st.packets.length - 1; p >= 0; p--) {
      var pk = st.packets[p];
      pk.t += pk.v * (60 / 60);
      if (pk.t >= 1) { st.packets.splice(p, 1); continue; }
      function q(pt, a, b, c) {
        var u = 1 - pt;
        return u * u * a + 2 * u * pt * b + pt * pt * c;
      }
      var hx = q(pk.t, pk.x0, pk.cx, pk.x1);
      var hy = q(pk.t, pk.y0, pk.cy, pk.y1);
      var t2 = Math.max(0, pk.t - 0.05);
      var tx = q(t2, pk.x0, pk.cx, pk.x1);
      var ty = q(t2, pk.y0, pk.cy, pk.y1);
      // trail
      ctx.beginPath();
      ctx.moveTo(tx, ty);
      ctx.lineTo(hx, hy);
      ctx.strokeStyle = 'rgba(' + col + ',' + A(0.22).toFixed(3) + ')';
      ctx.lineWidth = 1.5;
      ctx.stroke();
      // head: a tiny data block
      ctx.beginPath();
      ctx.rect(hx - 2.5, hy - 2, 5, 4);
      ctx.fillStyle = 'rgba(' + col + ',' + A(0.55).toFixed(3) + ')';
      ctx.fill();
    }
  }
});
