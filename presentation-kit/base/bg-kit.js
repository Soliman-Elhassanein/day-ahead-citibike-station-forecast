/* ============================================================
   presentation-kit · bg-kit.js
   The plug-in system for animated backgrounds.
   A background file registers itself:
     BGKit.register('name', { init(W, H, api) -> state, tick(ctx, W, H, t, api, state) });
   api = { accent: [r,g,b], light: bool }  — accent follows the slide accent.
   The deck starts whichever background is named in <body data-bg="...">.
   ============================================================ */
(function () {
  var defs = {};
  var api = { accent: [204, 95, 135], light: false };

  function hexToRgb(hex) {
    return [parseInt(hex.slice(1, 3), 16), parseInt(hex.slice(3, 5), 16), parseInt(hex.slice(5, 7), 16)];
  }

  window.BGKit = {
    register: function (name, def) { defs[name] = def; },
    list: function () { return Object.keys(defs); },
    setAccent: function (hex) { if (hex) { try { api.accent = hexToRgb(hex.trim()); } catch (e) {} } },
    setLight: function (v) { api.light = !!v; },
    start: function (canvas, name) {
      var def = defs[name];
      if (!def || !canvas) return false;
      var ctx = canvas.getContext('2d');
      var W, H;
      function resize() { W = canvas.width = window.innerWidth; H = canvas.height = window.innerHeight; }
      window.addEventListener('resize', function () {
        resize();
        if (def.init) state = def.init(W, H, api) || {};
      });
      resize();
      var state = def.init ? (def.init(W, H, api) || {}) : {};
      (function loop(t) {
        ctx.clearRect(0, 0, W, H);
        def.tick(ctx, W, H, t, api, state);
        requestAnimationFrame(loop);
      })(0);
      return true;
    }
  };
})();
