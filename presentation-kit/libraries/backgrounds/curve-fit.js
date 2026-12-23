/* curve-fit — regression, alive. Trip counts over one day drift smoothly from
   a weekday shape (two commute peaks) to a weekend shape (one midday hump) and
   back, while the model keeps following them by gradient descent. No reset:
   one seamless 20 s loop. Illustrative, not real data. */
BGKit.register('curve-fit', {
  init: function (W, H, api) {
    var K = 14, st = { pts: [], w: [] };
    function g(x, m, s) { return Math.exp(-Math.pow((x - m) / s, 2)); }
    function basis(x) {
      var b = [], n = 0;
      for (var k = 0; k < K; k++) { b.push(g(x, k / (K - 1), 1 / (K - 1))); n += b[k]; }
      return b.map(function (v) { return v / n; });
    }
    st.predict = function (b) {
      var s = 0;
      for (var k = 0; k < K; k++) s += st.w[k] * b[k];
      return s;
    };
    st.move = function (ts) { // where the data is at time ts
      var a = 0.5 - 0.5 * Math.cos(2 * Math.PI * ts / 20000);
      st.pts.forEach(function (p) { p.y = p.day + a * (p.end - p.day) + p.noise; });
    };
    st.learn = function () { // one full-batch gradient step
      var grad = st.w.map(function () { return 0; });
      st.pts.forEach(function (p) {
        var err = st.predict(p.b) - p.y;
        for (var k = 0; k < K; k++) grad[k] += err * p.b[k];
      });
      for (var k = 0; k < K; k++) st.w[k] -= 0.04 * grad[k];
    };
    for (var i = 0; i < 70; i++) {
      var x = (i + Math.random()) / 70;
      st.pts.push({
        x: x, b: basis(x), noise: (Math.random() - 0.5) * 0.18,
        day: 0.08 + 0.72 * g(x, 0.33, 0.07) + 0.9 * g(x, 0.72, 0.1) + 0.28 * g(x, 0.52, 0.14),
        end: 0.08 + 0.7 * g(x, 0.58, 0.2)
      });
    }
    for (var k = 0; k < K; k++) st.w.push(0.25);
    st.curve = [];
    for (var j = 0; j <= 120; j++) st.curve.push(basis(j / 120));
    st.move(0);
    for (var n = 0; n < 600; n++) st.learn(); // start already fitted
    return st;
  },
  tick: function (ctx, W, H, ts, api, st) {
    var col = api.accent.join(',');
    var gray = api.light ? '95,100,120' : '150,155,175';
    function py(y) { return H * 0.9 - y * H * 0.55; }

    st.move(ts);
    st.learn();

    // residuals and observed points
    ctx.lineWidth = 1;
    st.pts.forEach(function (p) {
      var x = p.x * W;
      ctx.beginPath();
      ctx.moveTo(x, py(p.y));
      ctx.lineTo(x, py(st.predict(p.b)));
      ctx.strokeStyle = 'rgba(' + gray + ',0.22)';
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(x, py(p.y), 2.5, 0, 7);
      ctx.fillStyle = 'rgba(' + gray + ',0.55)';
      ctx.fill();
    });

    // the model's current curve
    ctx.beginPath();
    st.curve.forEach(function (b, j) {
      var x = j / 120 * W, y = py(st.predict(b));
      if (j) ctx.lineTo(x, y); else ctx.moveTo(x, y);
    });
    ctx.strokeStyle = 'rgba(' + col + ',0.7)';
    ctx.lineWidth = 2;
    ctx.stroke();
  }
});
