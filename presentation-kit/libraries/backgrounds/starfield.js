/* starfield — slow parallax star drift with soft twinkling.
   Clean and minimal; good for formal or space-y decks. */
BGKit.register('starfield', {
  init: function (W, H, api) {
    var stars = [], N = Math.min(220, Math.floor(W * H / 7000));
    for (var i = 0; i < N; i++) {
      var layer = Math.random();               /* depth: small+slow .. big+fast */
      stars.push({
        x: Math.random() * W, y: Math.random() * H,
        z: 0.2 + layer * 0.8,
        r: 0.4 + layer * 1.4,
        tw: Math.random() * 6.2832
      });
    }
    return { stars: stars };
  },
  tick: function (ctx, W, H, ts, api, st) {
    var col = api.accent.join(',');
    function A(a) { return api.light ? Math.min(1, a * 1.7) : a; }
    st.stars.forEach(function (s) {
      s.x -= s.z * 0.06;                       /* gentle leftward drift */
      if (s.x < -4) { s.x = W + 4; s.y = Math.random() * H; }
      var tw = 0.55 + 0.45 * Math.sin(ts * 0.0015 + s.tw);
      ctx.beginPath();
      ctx.arc(s.x, s.y, s.r, 0, 6.2832);
      ctx.fillStyle = 'rgba(' + col + ',' + A(0.5 * s.z * tw).toFixed(3) + ')';
      ctx.fill();
    });
  }
});
