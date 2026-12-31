/* VocaFlash island scene. No dependencies, no image assets.
   One full-page canvas behind the interface: the house island, the lighthouse island, the sea, boats and
   sky of the original artwork, with everything that would move in real life moving.

   Still land is painted once into caches. Only moving things are drawn per frame.
   Motion stops when the system asks for reduced motion, or after localStorage.vf_island_motion = "off".
   Setting it to "on" keeps the scene moving even with reduced motion. On slow machines the picture is
   drawn at a lower resolution so that it stays smooth. */
(function () {
  "use strict";
  var root = document.documentElement;
  var TAU = Math.PI * 2;
  var box, cv, g;
  var W = 0, H = 0, DPR = 1, U = 1, BASE = 0, HY = 0, quality = 2, slow = 0, frames = 0;
  var night = false, still = false, raf = 0, clock = 0, last = 0;
  var C = {};            /* colours for the current theme */
  var cache = {};        /* offscreen layers and sprites */
  var things = {};       /* randomised placements, rebuilt on resize */

  /* ---------------------------------------------------------------- helpers */
  function rnd(seed) {                       /* small seeded generator, so a resize keeps the same scene */
    var s = seed % 2147483647; if (s <= 0) s += 2147483646;
    return function () { s = s * 16807 % 2147483647; return (s - 1) / 2147483646; };
  }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }
  function canvas(w, h) {
    var c = document.createElement("canvas");
    c.width = Math.max(1, Math.ceil(w * DPR)); c.height = Math.max(1, Math.ceil(h * DPR));
    var x = c.getContext("2d"); x.scale(DPR, DPR);
    c.lw = w; c.lh = h;
    return { c: c, x: x };
  }
  /* sprite with its origin at (ox, oy), so it can be rotated about a root or a hinge */
  function sprite(w, h, ox, oy, paint, noTint) {
    var s = canvas(w, h); s.x.translate(ox, oy); paint(s.x);
    if (night && !noTint) tint(s.x, s.c);
    s.c.ox = ox; s.c.oy = oy;
    return s.c;
  }
  function stamp(sp, x, y, rot, sx, sy, alpha) {
    g.save(); g.translate(x, y);
    if (rot) g.rotate(rot);
    if (sx !== undefined) g.scale(sx, sy === undefined ? sx : sy);
    if (alpha !== undefined) g.globalAlpha = alpha;
    g.drawImage(sp, -sp.ox, -sp.oy, sp.lw, sp.lh);
    g.restore();
  }
  function tint(x, c) {
    x.save(); x.setTransform(1, 0, 0, 1, 0, 0);
    x.globalCompositeOperation = "source-atop"; x.fillStyle = "rgba(14,26,72,.60)";
    x.fillRect(0, 0, c.width, c.height); x.restore();
  }
  function linear(x, x0, y0, x1, y1, stops) {
    var gr = x.createLinearGradient(x0, y0, x1, y1);
    for (var i = 0; i < stops.length; i++) gr.addColorStop(stops[i][0], stops[i][1]);
    return gr;
  }
  function radial(x, cx, cy, r0, r1, stops) {
    var gr = x.createRadialGradient(cx, cy, r0, cx, cy, r1);
    for (var i = 0; i < stops.length; i++) gr.addColorStop(stops[i][0], stops[i][1]);
    return gr;
  }
  function disc(x, cx, cy, r, fill) { x.beginPath(); x.arc(cx, cy, r, 0, TAU); x.fillStyle = fill; x.fill(); }
  function oval(x, cx, cy, rx, ry, fill, rot) { x.beginPath(); x.ellipse(cx, cy, rx, ry, rot || 0, 0, TAU); x.fillStyle = fill; x.fill(); }
  function poly(x, pts, fill) {
    x.beginPath(); x.moveTo(pts[0], pts[1]);
    for (var i = 2; i < pts.length; i += 2) x.lineTo(pts[i], pts[i + 1]);
    x.closePath(); x.fillStyle = fill; x.fill();
  }
  function shape(x, d, fill) { var p = new Path2D(d); x.fillStyle = fill; x.fill(p); return p; }
  function line(x, x0, y0, x1, y1, color, w) { x.beginPath(); x.moveTo(x0, y0); x.lineTo(x1, y1); x.strokeStyle = color; x.lineWidth = w; x.lineCap = "round"; x.stroke(); }

  function palette() {
    C = night ? {
      sky: [[0, "#081030"], [.45, "#152656"], [.82, "#324a7e"], [1, "#6a6f9c"]],
      sea: [[0, "#3b5688"], [.35, "#1f3a69"], [1, "#0d1f45"]],
      ridgeFar: "#2b3f70", ridgeNear: "#20335f", wave: "185,205,255", glint: "214,226,255",
      cloud: "#5a6c9d", cloudShade: "#33457a"
    } : {
      sky: [[0, "#86cbf6"], [.4, "#a8dcf8"], [.78, "#d3f0f7"], [1, "#fff0d2"]],
      sea: [[0, "#8fd6d3"], [.28, "#3fb1bd"], [1, "#146f95"]],
      ridgeFar: "#a9d3e6", ridgeNear: "#74b6c2", wave: "255,255,255", glint: "255,255,255",
      cloud: "#ffffff", cloudShade: "#c9e3f4"
    };
  }

  /* ---------------------------------------------------------------- still layers */
  function paintSky() {
    var s = canvas(W, H), x = s.x, r = rnd(41);
    x.fillStyle = linear(x, 0, 0, 0, HY, C.sky); x.fillRect(0, 0, W, HY + 2);
    /* far coast, two ridges, paler the further away */
    function ridge(y, amp, color, seed, trees) {
      var q = rnd(seed), px = -40, pts = [];
      var outline = new Path2D(); outline.moveTo(-40, HY + 1);
      while (px < W + 80) {
        var w = lerp(90, 210, q()) * U + 40, h = lerp(.35, 1, q()) * amp;
        var mid = 1 - .62 * Math.max(0, 1 - Math.abs((px + w / 2) / W - .5) / .28);     /* open sea in the middle */
        h *= mid;
        outline.bezierCurveTo(px + w * .25, y - h * .9, px + w * .42, y - h, px + w * .55, y - h);
        outline.bezierCurveTo(px + w * .7, y - h, px + w * .78, y - h * .35, px + w, y - 3);
        pts.push([px + w * .55, y - h, w, h]); px += w;
      }
      outline.lineTo(W + 80, HY + 1); outline.closePath(); x.fillStyle = color; x.fill(outline);
      if (!trees) return;
      var crest = outline;
      pts.forEach(function (p) {
        var n = 7 + Math.floor(q() * 10), from = (q() - .5) * .3;
        for (var i = 0; i < n; i++) {
          var dx = (from + (i / n - .5) * .5 + q() * .03) * p[2], th = lerp(5, 12, q()) * U + 2;
          var ty = p[1] - 8;
          while (ty < y && !x.isPointInPath(crest, (p[0] + dx) * DPR, ty * DPR)) ty++;
          ty += 3;
          if (ty < y - 1) poly(x, [p[0] + dx - th * .34, ty, p[0] + dx, ty - th, p[0] + dx + th * .34, ty], color);
        }
      });
    }
    ridge(HY, 92 * U, C.ridgeFar, 7, false);
    ridge(HY + 1, 48 * U, C.ridgeNear, 19, true);
    /* sea body */
    x.fillStyle = linear(x, 0, HY, 0, H, C.sea); x.fillRect(0, HY, W, H - HY);
    x.fillStyle = linear(x, 0, HY, 0, HY + 22, [[0, night ? "rgba(150,170,220,.35)" : "rgba(255,255,255,.65)"], [1, "rgba(255,255,255,0)"]]);
    x.fillRect(0, HY, W, 22);
    for (var i = 0; i < 70; i++) {                     /* faint still streaks give the water depth */
      var y = HY + Math.pow(r(), 1.6) * (H - HY), len = (12 + r() * 60) * (.3 + (y - HY) / (H - HY));
      x.fillStyle = "rgba(" + C.wave + "," + (.04 + r() * .07).toFixed(3) + ")";
      x.fillRect(r() * W, y, len, 1.5);
    }
    cache.sky = s.c;
  }

  function cloudSprite(w, seed) {
    var r = rnd(seed * 977 + 13), h = w * .5;
    return sprite(w * 1.16, h + 12, w * .08, h + 4, function (x) {
      var base = -h * .14, n = 4 + Math.floor(r() * 3), peak = .3 + r() * .4, i;
      var body = new Path2D();
      function puff(p, cx, cy, rad) { p.moveTo(cx + rad, cy); p.arc(cx, cy, rad, 0, TAU); }
      var lumps = [];
      for (i = 0; i < n; i++) {
        var q = i / (n - 1), rise = Math.max(0, 1 - Math.abs(q - peak) * 1.55);
        var rad = w * (.075 + .11 * rise + .025 * r());
        lumps.push([w * (.12 + .76 * q) + (r() - .5) * w * .05, base - rad * (.45 + .35 * rise), rad]);
      }
      lumps.forEach(function (l) { puff(body, l[0], l[1], l[2]); });
      body.roundRect(w * .02, base - w * .085, w * .96, w * .15, w * .075);
      x.fillStyle = linear(x, 0, -h * .9, 0, base + w * .07, [[0, C.cloud], [.6, C.cloud], [1, C.cloudShade]]);
      x.fill(body);
      x.save(); x.clip(body);                    /* soft light on the top of each lump */
      lumps.forEach(function (l) { disc(x, l[0], l[1], l[2] * 1.04, radial(x, l[0] - l[2] * .25, l[1] - l[2] * .5, 0, l[2] * 1.3, [[0, night ? "rgba(170,190,240,.22)" : "rgba(255,255,255,.95)"], [1, "rgba(255,255,255,0)"]])); });
      x.restore();
    }, true);
  }

  /* ---------------------------------------------------------------- island art (day colours; tinted at night) */
  function house(x, hx, hy) {
    x.save(); x.translate(hx, hy);
    oval(x, 4, 2, 62, 8, "rgba(20,60,40,.22)");
    /* chimney behind the roof */
    x.fillStyle = "#a95a45"; x.fillRect(22, -96, 14, 30); x.fillStyle = "#8c4636"; x.fillRect(20, -99, 18, 6);
    x.fillStyle = linear(x, -44, 0, 44, 0, [[0, "#fff7e6"], [.72, "#fbebd0"], [1, "#e9d2ae"]]);
    x.fillRect(-42, -56, 86, 56);
    poly(x, [-56, -52, -2, -102, 56, -52], "#d8654a");
    poly(x, [-2, -102, 56, -52, 40, -52, -2, -92], "#b84e39");
    x.strokeStyle = "rgba(120,40,25,.28)"; x.lineWidth = 1.4;
    for (var i = 1; i < 5; i++) { var yy = -102 + i * 10.4, half = i * 11.2; x.beginPath(); for (var sx = -half + 4; sx < half - 6; sx += 10) { x.moveTo(sx, yy); x.quadraticCurveTo(sx + 5, yy + 5, sx + 10, yy); } x.stroke(); }
    x.fillStyle = "#f7ead2"; x.fillRect(-58, -54, 116, 5);
    disc(x, 0, -72, 8, "#fff7e6"); disc(x, 0, -72, 5.5, "#7cc3df");
    x.fillStyle = "#8a5a3b"; x.beginPath(); x.roundRect(4, -36, 22, 36, [11, 11, 0, 0]); x.fill();
    x.fillStyle = "#a9744c"; x.beginPath(); x.roundRect(7, -33, 16, 33, [8, 8, 0, 0]); x.fill();
    disc(x, 20, -16, 1.8, "#ffd36b");
    x.fillStyle = "#c9b08a"; x.fillRect(1, -3, 28, 5);
    windowFrame(x, -32, -38); windowFrame(x, 31, -36, .72);
    x.restore();
  }
  function windowFrame(x, cx, cy, k) {
    k = k || 1; x.save(); x.translate(cx, cy); x.scale(k, k);
    x.fillStyle = "#8a5a3b"; x.beginPath(); x.roundRect(-12, -11, 24, 24, 4); x.fill();
    x.fillStyle = linear(x, -9, -8, 9, 10, [[0, "#c3ecf8"], [1, "#62aed0"]]); x.fillRect(-9, -8, 18, 18);
    x.fillStyle = "#8a5a3b"; x.fillRect(-1, -8, 2, 18); x.fillRect(-9, 0, 18, 2);
    x.fillStyle = "#a9744c"; x.fillRect(-14, 13, 28, 5);
    for (var i = 0; i < 6; i++) disc(x, -10 + i * 4, 13, 2.4, i % 2 ? "#e9665a" : "#ffc4d0");
    x.restore();
  }
  function fence(x, x0, y0, n, step, slope) {
    for (var i = 0; i < n; i++) {
      var px = x0 + i * step, py = y0 + i * slope;
      x.fillStyle = "#fbf3e2"; x.beginPath(); x.roundRect(px, py - 17, 5, 19, [2.5, 2.5, 0, 0]); x.fill();
    }
    line(x, x0, y0 - 11, x0 + (n - 1) * step + 4, y0 + (n - 1) * slope - 11, "#efe3c8", 3);
  }
  function trunk(x, bx, by, h, lean, w) {
    oval(x, bx + 4, by + 1, w * 2.4, w * .7, "rgba(20,60,40,.22)");
    var n = 11;
    for (var i = 0; i < n; i++) {
      var t = i / n, t2 = (i + 1.25) / n;
      var x0 = bx + lean * t * t, x1 = bx + lean * Math.min(1, t2) * Math.min(1, t2), y0 = by - h * t, y1 = by - h * Math.min(1, t2);
      var w0 = w * (1 - .42 * t), w1 = w * (1 - .42 * Math.min(1, t2));
      poly(x, [x0 - w0, y0, x0 + w0, y0, x1 + w1 * .82, y1, x1 - w1 * .82, y1], i % 2 ? "#a87650" : "#96653f");
      poly(x, [x0 + w0 * .35, y0, x0 + w0, y0, x1 + w1 * .82, y1, x1 + w1 * .3, y1], "rgba(70,35,15,.18)");
    }
  }
  function rock(x, rx, ry, s) {
    oval(x, rx + 2, ry + s * .5, s * 1.3, s * .36, "rgba(20,50,60,.22)");
    shape(x, "M" + (rx - s) + " " + (ry + s * .45) + "Q" + (rx - s * 1.05) + " " + (ry - s * .4) + " " + (rx - s * .3) + " " + (ry - s * .62) +
      "Q" + (rx + s * .55) + " " + (ry - s * .8) + " " + (rx + s) + " " + (ry - s * .05) + "Q" + (rx + s * 1.2) + " " + (ry + s * .5) + " " + rx + " " + (ry + s * .55) + "Z", "#9aa7a9");
    oval(x, rx - s * .2, ry - s * .28, s * .52, s * .2, "rgba(255,255,255,.35)", -.25);
  }
  function beach(x, d, top) {
    var p = new Path2D(d);
    x.save(); x.shadowColor = "rgba(0,50,70,.28)"; x.shadowBlur = 18; x.shadowOffsetY = 6; x.fillStyle = "#f3d99c"; x.fill(p); x.restore();
    x.fillStyle = linear(x, 0, top, 0, 46, [[0, "#fbe9bb"], [1, "#ebc682"]]); x.fill(p);
    x.save(); x.clip(p);
    var r = rnd(5);
    for (var i = 0; i < 240; i++) { x.fillStyle = r() > .5 ? "rgba(150,105,50,.22)" : "rgba(255,255,255,.5)"; x.fillRect(-380 + r() * 860, top + r() * (50 - top), 1.6, 1.6); }
    x.restore();
  }
  function hill(x, d, top, bottom, light, dark, seed, x0, x1) {
    var p = new Path2D(d);
    x.fillStyle = linear(x, 0, top, 0, bottom, [[0, light], [1, dark]]); x.fill(p);
    x.save(); x.clip(p);
    var r = rnd(seed);
    for (var i = 0; i < 170; i++) {
      var px = lerp(x0, x1, r()), py = lerp(top, bottom, r()), s = 2 + r() * 3.5;
      x.strokeStyle = r() > .5 ? "rgba(255,255,200,.28)" : "rgba(20,80,40,.24)"; x.lineWidth = 1.3; x.lineCap = "round";
      x.beginPath(); x.moveTo(px - s * .6, py - s); x.lineTo(px, py); x.lineTo(px + s * .6, py - s * 1.1); x.stroke();
    }
    x.restore();
    x.save(); x.clip(p); x.strokeStyle = "rgba(230,255,170,.55)"; x.lineWidth = 5; x.stroke(p); x.restore();
  }

  function paintLeftIsland(x) {
    beach(x, "M-20 62V-52C90 -82 290 -66 392 -34C440 -20 476 -8 478 10C480 34 410 50 300 56C200 63 80 62 -20 68Z", -76);
    hill(x, "M-20 -34V-158C40 -192 132 -194 204 -142C266 -98 332 -90 390 -40C300 -30 130 -36 -20 -34Z", -188, -34, "#8fce66", "#3f9150", 11, -20, 390);
    hill(x, "M-20 -30V-92C62 -122 168 -110 252 -74C302 -54 345 -46 382 -36C270 -18 100 -16 -20 -30Z", -118, -20, "#a5da6c", "#55a856", 23, -20, 382);
    /* path from the door to the beach */
    shape(x, "M160 -114C176 -96 152 -74 178 -56C200 -42 196 -34 208 -28L232 -30C214 -40 222 -52 200 -62C178 -74 200 -96 176 -115Z", "#f0d79b");
    fence(x, 72, -116, 6, 11, -.6);
    house(x, 150, -114);
    trunk(x, 268, -84, 96, -22, 6.5);
    trunk(x, 310, -62, 136, 30, 8.5);
    rock(x, 392, -18, 13); rock(x, 414, -8, 8); rock(x, 14, -26, 14);
    /* towel and starfish on the sand */
    poly(x, [160, -18, 214, -28, 228, -8, 174, 4], "#5bb7d6"); poly(x, [172, -20, 184, -22, 198, -1, 186, 1], "#fff6e4"); poly(x, [195, -24, 206, -26, 220, -6, 209, -4], "#fff6e4");
    starfish(x, 318, -6, 9, "#ef7f57"); starfish(x, 96, 2, 6, "#f4a259");
    /* pier */
    for (var i = 0; i < 6; i++) { var px = 422 + i * 25; x.fillStyle = "#7a5334"; x.fillRect(px, -22, 6, 38); }
    x.fillStyle = "#b98a5e"; x.fillRect(410, -27, 148, 9);
    x.fillStyle = "#98704a"; x.fillRect(410, -20, 148, 3);
    for (var k = 0; k < 12; k++) line(x, 420 + k * 12, -27, 420 + k * 12, -19, "rgba(80,50,25,.45)", 1);
  }
  function starfish(x, cx, cy, r, color) {
    var pts = [];
    for (var i = 0; i < 10; i++) { var a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? r * .45 : r; pts.push(cx + Math.cos(a) * rr, cy + Math.sin(a) * rr * .72); }
    poly(x, pts, color); disc(x, cx, cy, r * .14, "#ffe0c2");
  }
  function lighthouse(x, cx, by) {
    oval(x, cx + 8, by + 2, 46, 9, "rgba(20,60,40,.25)");
    var h = 168, wb = 29, wt = 18;
    function band(a, b, color) {
      var w0 = lerp(wb, wt, a), w1 = lerp(wb, wt, b);
      poly(x, [cx - w0, by - h * a, cx + w0, by - h * a, cx + w1, by - h * b, cx - w1, by - h * b], color);
    }
    band(0, .25, "#d9534a"); band(.25, .5, "#fbfaf5"); band(.5, .75, "#d9534a"); band(.75, 1, "#fbfaf5");
    poly(x, [cx + wb * .2, by, cx + wb, by, cx + wt, by - h, cx + wt * .2, by - h], "rgba(60,30,60,.16)");
    poly(x, [cx - wb * .72, by, cx - wb * .5, by, cx - wt * .5, by - h, cx - wt * .72, by - h], "rgba(255,255,255,.28)");
    x.fillStyle = "#8a5a3b"; x.beginPath(); x.roundRect(cx - 9, by - 24, 18, 24, [9, 9, 0, 0]); x.fill();
    disc(x, cx, by - 68, 6, "#44627a"); disc(x, cx - 2, by - 70, 2, "#cfeaf5"); disc(x, cx, by - 116, 6, "#44627a"); disc(x, cx - 2, by - 118, 2, "#cfeaf5");
    x.fillStyle = "#3d4a5c"; x.fillRect(cx - 27, by - h - 5, 54, 7);
    for (var i = -24; i <= 24; i += 8) line(x, cx + i, by - h - 5, cx + i, by - h - 14, "#3d4a5c", 1.8);
    line(x, cx - 26, by - h - 14, cx + 26, by - h - 14, "#3d4a5c", 2.4);
    x.fillStyle = "#ffe9a0"; x.fillRect(cx - 14, by - h - 32, 28, 27);
    x.fillStyle = "#3d4a5c"; for (var j = -14; j <= 12; j += 13) x.fillRect(cx + j, by - h - 32, 2.4, 27);
    shape(x, "M" + (cx - 21) + " " + (by - h - 31) + "Q" + cx + " " + (by - h - 66) + " " + (cx + 21) + " " + (by - h - 31) + "Z", "#c4463f");
    line(x, cx, by - h - 48, cx, by - h - 72, "#3d4a5c", 2.4);
  }
  function paintRightIsland(x) {
    beach(x, "M20 68V-56C-84 -82 -218 -64 -300 -30C-336 -16 -362 -2 -362 16C-362 38 -290 50 -200 56C-120 63 -50 62 20 68Z", -76);
    hill(x, "M20 -34V-146C-46 -178 -142 -160 -206 -98C-244 -62 -272 -46 -296 -36C-210 -22 -80 -24 20 -34Z", -172, -24, "#9ad468", "#418f4f", 31, -296, 20);
    shape(x, "M-108 -138C-124 -110 -96 -90 -130 -66C-156 -48 -150 -40 -176 -28L-150 -27C-128 -40 -132 -50 -110 -62C-78 -84 -108 -106 -94 -138Z", "#f0d79b");
    lighthouse(x, -102, -137);
    fence(x, -196, -88, 5, 12, -5);
    trunk(x, -228, -64, 116, -34, 7.5);
    rock(x, -318, -6, 17); rock(x, -296, 2, 10); rock(x, -30, -34, 16); rock(x, -52, -28, 9);
    starfish(x, -170, -4, 7.5, "#ef7f57");
  }

  /* ---------------------------------------------------------------- moving sprites */
  function makeSprites() {
    cache.frond = [["#2f8a55", "#54ad5a"], ["#3f9d55", "#79c65d"]].map(function (col) {
      return sprite(96, 66, 6, 30, function (x) {
        var i, t, pt = function (t) { return [86 * t, -30 * t * (1 - t) * 1.7 + 26 * t * t]; };
        for (i = 1; i < 17; i++) {
          t = i / 17; var p = pt(t), len = 21 * Math.sin(Math.PI * Math.min(.95, t * .86 + .1));
          x.beginPath(); x.moveTo(p[0] - 3, p[1]); x.quadraticCurveTo(p[0] + 8, p[1] - len * .5, p[0] + len * .72, p[1] - len * .62); x.quadraticCurveTo(p[0] + 6, p[1] - 2, p[0] + 4, p[1] + 2); x.fillStyle = col[1]; x.fill();
          x.beginPath(); x.moveTo(p[0] - 3, p[1]); x.quadraticCurveTo(p[0] + 4, p[1] + len * .6, p[0] + len * .5, p[1] + len * .92); x.quadraticCurveTo(p[0] + 7, p[1] + 6, p[0] + 4, p[1]); x.fillStyle = col[0]; x.fill();
        }
        x.beginPath(); x.moveTo(0, 0); x.quadraticCurveTo(43, -26, 84, 24); x.strokeStyle = "#8fca66"; x.lineWidth = 2; x.stroke();
      });
    });
    cache.coconuts = sprite(30, 24, 15, 8, function (x) {
      [[-6, 4], [6, 5], [0, -1]].forEach(function (p) { disc(x, p[0], p[1], 6, "#8a5a33"); disc(x, p[0] - 2, p[1] - 2, 1.8, "rgba(255,255,255,.35)"); });
    });
    cache.pine = sprite(70, 118, 35, 112, function (x) {
      oval(x, 2, 0, 24, 5, "rgba(20,60,40,.22)");
      x.fillStyle = "#8a5f3d"; x.fillRect(-4, -18, 8, 18);
      [[-14, 31, 42], [-36, 26, 40], [-57, 20, 38]].forEach(function (t) {
        var y = t[0], w = t[1], h = t[2];
        shape(x, "M0 " + (y - h) + "L" + w + " " + y + "Q0 " + (y + 9) + " " + (-w) + " " + y + "Z", "#3c8c5a");
        shape(x, "M0 " + (y - h) + "L" + (-w) + " " + y + "Q" + (-w * .4) + " " + (y + 5) + " 0 " + (y + 1) + "Z", "#56a766");
      });
    });
    cache.bush = sprite(84, 50, 42, 40, function (x) {
      oval(x, 2, 2, 36, 6, "rgba(20,60,40,.2)");
      [[-20, -9, 15], [20, -8, 14], [0, -17, 19], [-7, -5, 14], [10, -4, 14]].forEach(function (b, i) { disc(x, b[0], b[1], b[2], i < 3 ? "#4a9d55" : "#5fb258"); });
      disc(x, -5, -23, 8, "rgba(210,255,160,.35)");
    });
    cache.tuft = sprite(30, 24, 15, 20, function (x) {
      [[-9, -11], [-4, -17], [1, -13], [6, -18], [10, -10]].forEach(function (p, i) {
        x.beginPath(); x.moveTo(p[0] * .35, 1); x.quadraticCurveTo(p[0] * .5, p[1] * .6, p[0], p[1]);
        x.strokeStyle = i % 2 ? "#3f9150" : "#62ad55"; x.lineWidth = 2.6; x.lineCap = "round"; x.stroke();
      });
    });
    cache.flower = ["#ff8fa3", "#ffd45e", "#ffffff", "#c79bf2", "#ff9461"].map(function (col) {
      return sprite(18, 26, 9, 23, function (x) {
        line(x, 0, 0, 0, -13, "#3f9150", 1.8);
        for (var i = 0; i < 5; i++) { var a = i * TAU / 5; disc(x, Math.cos(a) * 3.6, -15 + Math.sin(a) * 3.6, 2.9, col); }
        disc(x, 0, -15, 2.2, "#f2a33a");
      });
    });
    cache.umbrella = sprite(96, 92, 48, 86, function (x) {
      oval(x, 10, 0, 34, 6, "rgba(120,80,30,.22)");
      line(x, 0, 0, -6, -66, "#8a5f3d", 4);
      x.save(); x.translate(-6, -62); x.rotate(-.14);
      var cols = ["#e8685a", "#fff6e4", "#e8685a", "#fff6e4", "#e8685a", "#fff6e4"];
      for (var i = 0; i < 6; i++) {
        var a = -42 + i * 14, b = a + 14;
        x.beginPath(); x.moveTo(0, -20); x.quadraticCurveTo(a * .8, -18, a, 4); x.quadraticCurveTo((a + b) / 2, 11, b, 4); x.quadraticCurveTo(b * .8, -18, 0, -20);
        x.fillStyle = cols[i]; x.fill();
      }
      disc(x, 0, -21, 3, "#c4463f"); x.restore();
    });
    cache.cloud = [cloudSprite(150, 3), cloudSprite(210, 8), cloudSprite(120, 15), cloudSprite(250, 21)];
  }

  function paintLand() {
    var s = canvas(W, H), x = s.x;
    x.save(); x.translate(0, BASE); x.scale(U, U); paintLeftIsland(x); x.restore();
    x.save(); x.translate(W, BASE); x.scale(U, U); paintRightIsland(x); x.restore();
    if (night) tint(x, s.c);
    cache.land = s.c;
  }

  function place() {
    var r = rnd(77), i;
    var cloudN = Math.max(5, Math.round(W / 210));
    things.clouds = [];
    for (i = 0; i < cloudN; i++) {
      var depth = i % 3;                                  /* 0 far, 2 near */
      things.clouds.push({ s: i % 4, depth: depth, x: (i + r() * .7) / cloudN, y: lerp(.1, .66, r()) * HY + depth * 4,
        k: [.38, .6, .88][depth] * clamp(U, .55, 1.1), v: [3.5, 7, 11][depth], a: night ? [.35, .42, .5][depth] : [.6, .82, .95][depth] });
    }
    things.stars = [];
    for (i = 0; i < 130; i++) things.stars.push({ x: r() * W, y: Math.pow(r(), 1.3) * HY * .88, s: .5 + r() * 1.4, p: r() * TAU, v: .8 + r() * 2.2 });
    things.glints = [];
    for (i = 0; i < Math.round(W / 22); i++) things.glints.push({ x: r() * W, y: HY + 5 + Math.pow(r(), 1.35) * (BASE - HY), p: r() * TAU, v: .7 + r() * 1.6, s: 1.6 + r() * 2.6 });
    things.waves = [];
    var rows = 14;
    for (i = 0; i < rows; i++) {
      var t = i / (rows - 1), y = HY + 8 + Math.pow(t, 1.3) * (H - HY - 16), gap = lerp(58, 150, t);
      for (var x = -r() * gap; x < W + gap; x += gap * (.75 + r() * .6))
        things.waves.push({ x: x, y: y + (r() - .5) * 9 * t, w: lerp(8, 30, t) * (.7 + r() * .6), t: t, p: r() * TAU });
    }
    things.tufts = []; things.flowers = [];
    var spots = [
      [0, 30, -100], [0, 58, -104], [0, 96, -106], [0, 232, -96], [0, 250, -68], [0, 300, -52], [0, 342, -44], [0, 70, -52], [0, 112, -70], [0, 26, -62], [0, 130, -40], [0, 286, -36], [0, 214, -118],
      [1, -36, -130], [1, -60, -104], [1, -150, -112], [1, -178, -90], [1, -210, -52], [1, -250, -46], [1, -84, -68], [1, -40, -58], [1, -128, -44], [1, -190, -38]];
    spots.forEach(function (p, n) {
      things.tufts.push({ side: p[0], x: p[1], y: p[2], p: r() * TAU, k: .8 + r() * .5 });
      for (var j = 0; j < 2; j++) if ((n + j) % 3 !== 2) things.flowers.push({ side: p[0], x: p[1] + (r() - .5) * 34, y: p[2] + 2 + r() * 12, c: Math.floor(r() * 5), p: r() * TAU, k: .62 + r() * .34 });
    });
    things.fireflies = [];
    for (i = 0; i < 26; i++) things.fireflies.push({ side: i % 2, x: (i % 2 ? -1 : 1) * r() * (i % 2 ? 300 : 380), y: -30 - r() * 150, p: r() * TAU, q: r() * TAU });
  }

  /* ---------------------------------------------------------------- per-frame drawing */
  function wind(t, p) {                        /* one shared breeze, with slow gusts */
    return (Math.sin(t * 1.35 + p) * .65 + Math.sin(t * 2.9 + p * 1.7) * .22) * (.75 + .25 * Math.sin(t * .23));
  }
  function sky(t) {
    var sx = W * (W < 640 ? .82 : .84), sy = Math.max(W < 640 ? 100 : 130, HY * .26), R = 34 * clamp(U, .75, 1.2);
    if (night) {
      things.stars.forEach(function (s) {
        g.globalAlpha = .35 + .65 * Math.abs(Math.sin(t * s.v * .7 + s.p));
        g.fillStyle = "#fff6d8"; g.fillRect(s.x, s.y, s.s, s.s);
      });
      g.globalAlpha = 1;
      var k = (t % 11) / .9;                   /* a shooting star now and then */
      if (k < 1) {
        var n = Math.floor(t / 11), ax = W * (.15 + .5 * ((n * .37) % 1)), ay = HY * (.08 + .25 * ((n * .61) % 1));
        g.strokeStyle = linear(g, ax + k * 180 - 70, ay + k * 70 - 27, ax + k * 180, ay + k * 70, [[0, "rgba(255,255,255,0)"], [1, "rgba(255,255,255," + (1 - k).toFixed(2) + ")"]]);
        g.lineWidth = 2; g.beginPath(); g.moveTo(ax + k * 180 - 70, ay + k * 70 - 27); g.lineTo(ax + k * 180, ay + k * 70); g.stroke();
      }
      g.fillStyle = radial(g, sx, sy, R * .6, R * 4.4, [[0, "rgba(200,215,255,.34)"], [1, "rgba(200,215,255,0)"]]);
      g.fillRect(sx - R * 4.4, sy - R * 4.4, R * 8.8, R * 8.8);
      disc(g, sx, sy, R * .92, "#f4f1d8");
      disc(g, sx - R * .3, sy - R * .18, R * .17, "rgba(150,160,190,.3)"); disc(g, sx + R * .28, sy + R * .24, R * .24, "rgba(150,160,190,.26)"); disc(g, sx + R * .2, sy - R * .4, R * .1, "rgba(150,160,190,.3)");
    } else {
      var breathe = 1 + Math.sin(t * .8) * .045;
      g.fillStyle = radial(g, sx, sy, R * .7, R * 5 * breathe, [[0, "rgba(255,238,170,.75)"], [.35, "rgba(255,236,170,.24)"], [1, "rgba(255,236,170,0)"]]);
      g.fillRect(sx - R * 5.4, sy - R * 5.4, R * 10.8, R * 10.8);
      g.save(); g.translate(sx, sy); g.rotate(t * .045);
      for (var i = 0; i < 14; i++) {
        g.rotate(TAU / 14);
        var len = R * (i % 2 ? 2.7 : 3.6) * (1 + Math.sin(t * .9 + i) * .06);
        g.fillStyle = radial(g, 0, 0, R, len, [[0, "rgba(255,245,190,.40)"], [1, "rgba(255,245,190,0)"]]);
        poly(g, [0, 0, len, -len * .065, len, len * .065], g.fillStyle);
      }
      g.restore();
      disc(g, sx, sy, R, radial(g, sx - R * .3, sy - R * .3, 2, R * 1.3, [[0, "#fffbe0"], [1, "#ffd45c"]]));
    }
    things.sun = { x: sx, y: sy };
    things.clouds.forEach(function (c) {
      var sp = cache.cloud[c.s], w = sp.lw * c.k, span = W + w * 2;
      var x = ((c.x * span + t * c.v) % span) - w;
      stamp(sp, x, c.y + sp.oy * c.k + Math.sin(t * .25 + c.x * 9) * 2, 0, c.k, c.k, c.a);
    });
  }
  function bird(x, y, s, flap) {
    g.beginPath();
    var lift = Math.sin(flap) * s * .75;
    g.moveTo(x - s * 1.5, y - lift);
    g.quadraticCurveTo(x - s * .7, y - s * .55 - lift * .2, x, y);
    g.quadraticCurveTo(x + s * .7, y - s * .55 - lift * .2, x + s * 1.5, y - lift);
    g.stroke();
  }
  function birds(t) {
    if (night) return;
    g.strokeStyle = "rgba(35,72,110,.72)"; g.lineWidth = 1.8; g.lineCap = "round";
    [[34, 0, .30, 5], [51, 19, .16, 3]].forEach(function (f, fi) {
      var span = W + 260, px = ((t / f[0] + f[1] / f[0]) % 1) * span - 130, py = HY * f[2];
      for (var i = 0; i < f[3]; i++) {
        var row = Math.ceil(i / 2), side = i % 2 ? 1 : -1;
        var bx = px - row * 24 * (fi ? .8 : 1), by = py + side * row * 11 + Math.sin(t * 1.3 + i) * 3;
        var glide = Math.sin(t * .7 + i * 2.1) > .55;                  /* flap, then glide */
        bird(bx, by, (fi ? 5 : 7) * clamp(U, .7, 1.1), glide ? .5 : t * 8.5 + i * 1.4);
      }
    });
  }
  function balloon(t) {
    if (H < 240) return;
    var k = clamp(U, .55, 1.1), x = W * (W < 640 ? .14 : .075) + Math.sin(t * .045) * W * .02, y = HY * (W < 640 ? .66 : .42) + Math.sin(t * .42) * 7;
    g.save(); g.translate(x, y); g.scale(k, k); g.rotate(Math.sin(t * .6) * .035);
    var cols = night ? ["#8d4a63", "#b9a58c", "#8d4a63", "#b9a58c", "#8d4a63"] : ["#e8685a", "#fff1d6", "#f29b4b", "#fff1d6", "#e8685a"];
    var half = [30, 20, 8];
    g.save();
    var body = new Path2D("M0 -44C30 -44 38 -18 30 0C24 14 9 22 7 32H-7C-9 22 -24 14 -30 0C-38 -18 -30 -44 0 -44Z");
    g.clip(body); g.fillStyle = cols[0]; g.fillRect(-40, -48, 80, 84);
    for (var i = 1; i < 3; i++) { g.fillStyle = cols[i]; g.beginPath(); g.ellipse(0, -6, half[i - 1] * (i === 1 ? .72 : .4), 46, 0, 0, TAU); g.fill(); }
    g.fillStyle = radial(g, -14, -26, 2, 62, [[0, "rgba(255,255,255,.34)"], [.5, "rgba(255,255,255,0)"], [1, "rgba(60,20,60,.28)"]]); g.fillRect(-40, -48, 80, 84);
    g.restore();
    line(g, -6, 32, -4, 44, "#5b4636", 1); line(g, 6, 32, 4, 44, "#5b4636", 1);
    var flame = .6 + .4 * Math.sin(t * 9) * Math.sin(t * 3.7);
    if (night) disc(g, 0, 36, 12, radial(g, 0, 36, 1, 12, [[0, "rgba(255,200,90," + (.8 * flame).toFixed(2) + ")"], [1, "rgba(255,200,90,0)"]]));
    g.fillStyle = "#8a5f3d"; g.beginPath(); g.roundRect(-7, 43, 14, 11, 2); g.fill();
    g.restore();
  }
  function swell(t) {
    [[.08, 2.2, 150, .5, .055], [.24, 3.2, 200, -.45, .06], [.46, 4.4, 260, .38, .065], [.72, 6, 340, -.3, .07]].forEach(function (s, i) {
      var y = HY + (BASE - HY) * s[0];
      g.beginPath();
      for (var c = 0; c <= W + 12; c += 12) { var cy = y - 2 + Math.sin(c / s[2] * TAU + t * s[3] * 2 + i) * s[1] + Math.sin(c / (s[2] * .43) - t * s[3]) * s[1] * .4; if (c) g.lineTo(c, cy); else g.moveTo(c, cy); }
      g.strokeStyle = "rgba(" + C.wave + "," + (night ? ".07" : ".16") + ")"; g.lineWidth = 2; g.stroke();
      g.beginPath(); g.moveTo(0, H);
      for (var x = 0; x <= W + 12; x += 12) g.lineTo(x, y + Math.sin(x / s[2] * TAU + t * s[3] * 2 + i) * s[1] + Math.sin(x / (s[2] * .43) - t * s[3]) * s[1] * .4);
      g.lineTo(W, H); g.closePath();
      g.fillStyle = "rgba(" + (night ? "6,16,44," : "6,88,128,") + s[4] + ")"; g.fill();
    });
  }
  function water(t) {
    swell(t);
    g.lineCap = "round";
    things.waves.forEach(function (w) {
      var a = Math.sin(t * .9 + w.p);
      if (a < -.55) return;
      var span = W + 120, x = ((w.x + t * lerp(3, 13, w.t) + 60) % span) - 60, y = w.y + Math.sin(t * 1.1 + w.p) * 1.6 * (.3 + w.t);
      g.strokeStyle = "rgba(" + C.wave + "," + ((a + .55) / 1.55 * .68).toFixed(3) + ")";
      g.lineWidth = lerp(1, 2.6, w.t);
      g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + w.w * .5, y - w.w * .14 * (1 + a * .5), x + w.w, y); g.stroke();
    });
    /* broken reflection of the sun or moon */
    var sx = things.sun.x;
    for (var i = 0; i < 46; i++) {
      var k = i / 45, y = HY + 4 + Math.pow(k, 1.2) * (BASE - HY - 6);
      var tw = Math.sin(t * (1.6 + (i % 5) * .35) + i * 2.3);
      if (tw < -.15) continue;
      var spread = lerp(8, 58, k), ox = (((i * 37) % 19) / 9 - 1) * spread + Math.sin(t * 1.1 + i) * 3;
      var w = lerp(5, 19, k) * (.45 + .55 * tw);
      g.fillStyle = "rgba(" + (night ? "232,236,255," : "255,246,190,") + (lerp(.9, .35, k) * (.4 + .6 * tw)).toFixed(2) + ")";
      g.beginPath(); g.roundRect(sx + ox - w / 2, y, Math.max(2, w), lerp(1.4, 2.8, k), 2); g.fill();
    }
    things.glints.forEach(function (s) {
      var a = Math.pow(Math.max(0, Math.sin(t * s.v + s.p)), 7);
      if (a < .05) return;
      var r = s.s * (.6 + a * .6);
      g.fillStyle = "rgba(" + C.glint + "," + a.toFixed(2) + ")";
      poly(g, [s.x, s.y - r, s.x + r * .24, s.y - r * .24, s.x + r, s.y, s.x + r * .24, s.y + r * .24, s.x, s.y + r, s.x - r * .24, s.y + r * .24, s.x - r, s.y, s.x - r * .24, s.y - r * .24], g.fillStyle);
    });
  }
  function hullAndSail(t, p, sail) {
    var puff = 2.4 * Math.sin(t * 2.2 + p) + 1.1 * Math.sin(t * 5.3 + p);
    line(g, 0, 0, 0, -66, night ? "#4a3a3a" : "#7a5334", 2.4);
    g.beginPath(); g.moveTo(2, -62); g.quadraticCurveTo(30 + puff, -36, 34 + puff * .4, -12); g.quadraticCurveTo(18, -9 + puff * .3, 2, -11); g.closePath();
    g.fillStyle = night ? "#9aa3c4" : "#fffaf0"; g.fill();
    g.beginPath(); g.moveTo(2, -44); g.quadraticCurveTo(22 + puff, -34, 27 + puff * .7, -28); g.lineTo(31 + puff * .5, -20); g.quadraticCurveTo(18, -28, 2, -30); g.closePath();
    g.fillStyle = sail; g.fill();
    g.beginPath(); g.moveTo(-3, -56); g.quadraticCurveTo(-14 - puff * .6, -34, -24, -13); g.lineTo(-3, -12); g.closePath();
    g.fillStyle = night ? "#7c86ab" : "#ffe9c4"; g.fill();
    var f = Math.sin(t * 7 + p) * 2.4;
    g.beginPath(); g.moveTo(0, -66); g.quadraticCurveTo(-8, -68 + f, -17, -63 - f * .4); g.lineTo(0, -60); g.closePath(); g.fillStyle = sail; g.fill();
    g.beginPath(); g.moveTo(-33, -9); g.lineTo(39, -9); g.quadraticCurveTo(33, 5, 18, 7); g.lineTo(-20, 7); g.quadraticCurveTo(-29, 2, -33, -9); g.closePath();
    g.fillStyle = night ? "#5c3b3d" : "#b8643f"; g.fill();
    g.fillStyle = night ? "#8a8fae" : "#fff3dc"; g.fillRect(-31, -9, 68, 3);
  }
  function sailboat(t, x, y, k, dir, p, sail) {
    var bob = Math.sin(t * 1.7 + p) * 2 * k, rock = Math.sin(t * 1.25 + p) * .045;
    /* wake */
    g.lineCap = "round";
    for (var i = 0; i < 4; i++) {
      var q = ((t * .55 + i / 4) % 1), wx = x - dir * (30 + q * 66) * k;
      g.strokeStyle = "rgba(" + C.wave + "," + ((1 - q) * .6).toFixed(2) + ")"; g.lineWidth = 2 * k;
      g.beginPath(); g.moveTo(wx, y + 5 * k + q * 4 * k); g.lineTo(wx - dir * (10 + q * 16) * k, y + 5 * k + q * 6 * k); g.stroke();
    }
    /* wavering reflection */
    for (var j = 0; j < 6; j++) {
      g.fillStyle = (night ? "rgba(150,165,210," : "rgba(255,250,235,") + (.3 - j * .042).toFixed(3) + ")";
      var w = (44 - j * 5) * k;
      g.beginPath(); g.roundRect(x - w / 2 + Math.sin(t * 2.6 + j * 1.8 + p) * 3 * k, y + (11 + j * 5) * k, w, 2.4 * k, 2); g.fill();
    }
    g.save(); g.translate(x, y + bob); g.rotate(rock); g.scale(dir * k, k); hullAndSail(t, p, sail); g.restore();
    g.strokeStyle = "rgba(" + C.wave + ",.75)"; g.lineWidth = 1.6 * k;
    g.beginPath(); g.moveTo(x - 36 * k, y + 6 * k + bob * .3); g.quadraticCurveTo(x, y + (10 + Math.sin(t * 3 + p)) * k, x + 40 * dir * k, y + 5 * k); g.stroke();
  }
  function boats(t) {
    var span = W + 80, k = clamp(U, .55, 1.15);
    sailboat(t, ((t * 3.2 + W * .3) % span) - 40, HY + 5, .26 * k, 1, 1, "#e8685a");
    sailboat(t, ((t * 11 + W * .84) % (W + 200)) - 100, HY + (BASE - HY) * .09, .6 * k, 1, 5, "#f2a33a");
    sailboat(t, W * .24 + Math.sin(t * .02 + 2) * W * .06, HY + (BASE - HY) * .14, .4 * k, Math.cos(t * .02 + 2) >= 0 ? 1 : -1, 3, "#3f8fc0");
    var narrow = W < 640;
    sailboat(t, W * (narrow ? .5 : .56) + Math.sin(t * .032) * W * (narrow ? .05 : .11), HY + (BASE - HY) * .42, (narrow ? .7 : .98) * k,
      Math.cos(t * .032) >= 0 ? 1 : -1, 0, "#ee7a4c");
  }
  function fish(t) {
    var period = 6.4, n = Math.floor(t / period), k = (t % period) / 1.05;
    if (k > 1.55) return;
    var r = rnd(n * 131 + 9);
    var x = W * lerp(.14, .86, r()), y = HY + (BASE - HY) * lerp(.55, .85, r()), dir = r() > .5 ? 1 : -1, s = clamp(U, .6, 1.1);
    function ring(cx, a) {
      if (a <= 0 || a >= 1) return;
      g.strokeStyle = "rgba(" + C.wave + "," + (.8 * (1 - a)).toFixed(2) + ")"; g.lineWidth = 1.6;
      g.beginPath(); g.ellipse(cx, y, (6 + a * 24) * s, (2 + a * 6) * s, 0, 0, TAU); g.stroke();
    }
    ring(x, k / .55); ring(x + dir * 62 * s, (k - 1) / .55);
    if (k > 1) return;
    var fx = x + dir * 62 * s * k, fy = y - Math.sin(Math.PI * k) * 44 * s;
    g.save(); g.translate(fx, fy); g.rotate(dir * (k - .5) * 1.9); g.scale(dir * s, s);
    oval(g, 0, 0, 11, 4.6, night ? "#7f93c4" : "#ff9a4d");
    poly(g, [-9, 0, -18, -6, -16, 0, -18, 6], night ? "#7f93c4" : "#f07f38");
    disc(g, 6, -1, 1.2, "#2a2a35"); g.restore();
  }
  function buoy(t) {
    var x = W * (W < 640 ? .57 : .74), y = HY + (BASE - HY) * (W < 640 ? .8 : .72) + Math.sin(t * 2 + 2) * 2.4, k = clamp(U, .6, 1.1);
    g.save(); g.translate(x, y); g.rotate(Math.sin(t * 1.5) * .14); g.scale(k, k);
    poly(g, [-9, 0, -5, -20, 5, -20, 9, 0], night ? "#80424e" : "#e25c4e");
    g.fillStyle = night ? "#8d93ad" : "#fff6e6"; g.fillRect(-7, -12, 14, 5);
    disc(g, 0, -23, 3.4, night && Math.sin(t * 3) > .3 ? "#ffd66b" : "#55606e");
    g.restore();
    g.strokeStyle = "rgba(" + C.wave + ",.7)"; g.lineWidth = 1.5;
    g.beginPath(); g.ellipse(x, y + 1, (12 + Math.sin(t * 2.4) * 2) * k, 3 * k, 0, .15, Math.PI - .15); g.stroke();
  }
  function foam(t) {
    function shore(pts, phase) {
      for (var layer = 0; layer < 2; layer++) {
        var push = (Math.sin(t * 1.15 + phase + layer * 1.6) + 1) * 3.2 + layer * 7 + 2;
        g.strokeStyle = "rgba(" + C.wave + "," + (layer ? .3 : .68) * (night ? .4 : 1) + ")"; g.lineWidth = (layer ? 1.4 : 2.6) * clamp(U, .6, 1.1); g.lineCap = "round";
        g.setLineDash(layer ? [7, 11] : [30, 7, 12, 7]); g.lineDashOffset = Math.sin(t * .6 + phase) * 12;
        g.beginPath();
        for (var i = 0; i <= 26; i++) {
          var q = i / 26, a = 1 - q, p = [0, 1].map(function (d) { return a * a * a * pts[d] + 3 * a * a * q * pts[2 + d] + 3 * a * q * q * pts[4 + d] + q * q * q * pts[6 + d]; });
          var wob = Math.sin(i * 1.3 + t * 2 + phase) * 1.6;
          if (i) g.lineTo(p[0] + push * pts[8], p[1] + wob); else g.moveTo(p[0] + push * pts[8], p[1] + wob);
        }
        g.stroke(); g.setLineDash([]);
      }
    }
    g.save(); g.translate(0, BASE); g.scale(U, U); shore([474, 14, 490, 36, 430, 52, 330, 58, 1], 0); g.restore();
    g.save(); g.translate(W, BASE); g.scale(U, U); shore([-310, -26, -362, -8, -378, 36, -266, 54, -1], 2.4); g.restore();
  }
  function palm(t, bx, by, h, lean, k, seed) {
    var tx = bx + lean, ty = by - h;
    var angles = [-2.95, -2.4, -1.85, -1.2, -.65, -.12, .5, 2.6];
    angles.forEach(function (a, i) {
      var left = Math.cos(a) < 0;
      stamp(cache.frond[i % 2], tx, ty, a + wind(t, seed + i * .8) * .11, k, left ? -k : k);
    });
    stamp(cache.coconuts, tx, ty + 3, Math.sin(t * 1.2 + seed) * .05, k);
  }
  function flag(t, x, y, color) {
    g.beginPath(); g.moveTo(x, y);
    var i, n = 8, len = 30;
    for (i = 1; i <= n; i++) g.lineTo(x + len * i / n, y + Math.sin(t * 7 - i * .85) * 2.8 * i / n);
    for (i = n; i >= 0; i--) g.lineTo(x + len * i / n, y + 14 - 4 * i / n + Math.sin(t * 7 - i * .85 - .5) * 2.8 * i / n);
    g.closePath(); g.fillStyle = color; g.fill();
  }
  function crab(t, k) {
    var u = (t * .045) % 2, q = u < 1 ? u : 2 - u;
    var x = 248 + 96 * (q * q * (3 - 2 * q)), moving = Math.sin(t * .7) > -.4, step = moving ? Math.sin(t * 14) * 2 : 0;
    g.save(); g.translate(x, -6); g.scale(k, k);
    var col = night ? "#8c4a58" : "#e65f43";
    for (var s = -1; s <= 1; s += 2) {
      for (var i = 0; i < 3; i++) line(g, s * 6, i * 2 - 1, s * (12 + i), 3 + i * 1.5 + (i % 2 ? step : -step) * .6, col, 1.6);
      var lift = Math.sin(t * 2.2 + s) * 2;
      line(g, s * 6, -2, s * 11, -8 + lift, col, 2); disc(g, s * 12, -10 + lift, 3, col);
    }
    oval(g, 0, 0, 9, 6, col);
    line(g, -3, -4, -3.5, -9, col, 1.4); line(g, 3, -4, 3.5, -9, col, 1.4);
    disc(g, -3.5, -9.5, 1.6, "#22222c"); disc(g, 3.5, -9.5, 1.6, "#22222c");
    g.restore();
  }
  function gull(t) {                              /* perched on the lighthouse rocks */
    var x = -318, y = -23, peck = Math.max(0, Math.sin(t * .9)) > .96 ? 4 : 0, look = Math.sin(t * .55) > 0 ? -1 : 1;
    g.save(); g.translate(x, y); g.scale(look, 1);
    line(g, -2, 4, -2, 10, "#e8953a", 1.6); line(g, 3, 4, 3, 10, "#e8953a", 1.6);
    oval(g, 0, 0, 10, 6, night ? "#8891b0" : "#ffffff", -.12);
    var wing = Math.sin(t * .9) > .9 ? Math.sin(t * 18) * .6 : 0;
    g.save(); g.translate(-1, -1); g.rotate(.15 - wing); oval(g, -3, 0, 8, 3.4, night ? "#5d6788" : "#aab9c6"); g.restore();
    disc(g, 8, -6 + peck, 4.2, night ? "#8891b0" : "#ffffff");
    poly(g, [11, -7 + peck, 18, -5 + peck, 11, -4 + peck], "#e8953a");
    disc(g, 9.4, -7 + peck, .9, "#22222c");
    g.restore();
  }
  function butterfly(t, cx, cy, p, col) {
    var x = cx + Math.sin(t * .5 + p) * 46 + Math.sin(t * 1.7 + p) * 9, y = cy + Math.sin(t * .9 + p * 2) * 18 + Math.sin(t * 3.1) * 3;
    var f = Math.abs(Math.sin(t * 9 + p)) * .85 + .15, heading = Math.cos(t * .5 + p) >= 0 ? 1 : -1;
    g.save(); g.translate(x, y); g.rotate(heading * .25);
    g.save(); g.scale(f, 1); oval(g, -4.5, -2.5, 5, 4, col, .5); oval(g, 4.5, -2.5, 5, 4, col, -.5); oval(g, -3.2, 3, 3.2, 3, col); oval(g, 3.2, 3, 3.2, 3, col); g.restore();
    line(g, 0, -4, 0, 5, "#3b2f3a", 1.6);
    g.restore();
  }
  function smoke(t) {
    for (var i = 0; i < 6; i++) {
      var k = ((t * .16 + i / 6) % 1);
      var x = 150 + 29 + k * k * 46 + Math.sin(t * 1.1 + i * 1.7) * 3 * k, y = -114 - 100 - k * 78;
      disc(g, x, y, 3.5 + k * 11, "rgba(" + (night ? "170,182,214," : "255,255,255,") + ((1 - k) * (k < .1 ? k * 10 : 1) * .72).toFixed(3) + ")");
    }
  }
  function litWindows(t) {
    [[118, -152, 1], [181, -150, .72]].forEach(function (w, i) {
      var f = .9 + Math.sin(t * 6 + i * 2) * .04 + Math.sin(t * 13 + i) * .03, k = w[2];
      g.fillStyle = radial(g, w[0], w[1], 2, 34 * k, [[0, "rgba(255,200,100," + (.5 * f).toFixed(2) + ")"], [1, "rgba(255,200,100,0)"]]);
      g.fillRect(w[0] - 34, w[1] - 34, 68, 68);
      g.fillStyle = "rgba(255,214,120," + f.toFixed(2) + ")";
      g.fillRect(w[0] - 9 * k, w[1] - 8 * k, 8 * k, 8 * k); g.fillRect(w[0] + 1 * k, w[1] - 8 * k, 8 * k, 8 * k);
      g.fillRect(w[0] - 9 * k, w[1] + 2 * k, 8 * k, 8 * k); g.fillRect(w[0] + 1 * k, w[1] + 2 * k, 8 * k, 8 * k);
    });
  }
  function beam(t) {
    var lx = -102, ly = -323, a = t * .7, reach = 620;
    var swing = Math.cos(a), depth = Math.sin(a);       /* a lamp turning, seen from the side */
    g.save(); g.globalCompositeOperation = "lighter";
    var len = reach * Math.abs(swing) + 30, dir = swing >= 0 ? 1 : -1, spread = 22 + 40 * (1 - Math.abs(swing));
    g.fillStyle = linear(g, lx, ly, lx + dir * len, ly, [[0, "rgba(255,236,160," + (.42 + .16 * depth).toFixed(2) + ")"], [1, "rgba(255,236,160,0)"]]);
    g.beginPath(); g.moveTo(lx, ly - 7); g.lineTo(lx + dir * len, ly - spread); g.lineTo(lx + dir * len, ly + spread * .8); g.lineTo(lx, ly + 7); g.closePath(); g.fill();
    var flare = Math.pow(Math.max(0, depth), 6);
    g.fillStyle = radial(g, lx, ly, 2, 36 + flare * 60, [[0, "rgba(255,240,175,.95)"], [1, "rgba(255,240,175,0)"]]);
    g.fillRect(lx - 100, ly - 100, 200, 200);
    g.restore();
  }
  function flora(t, side) {
    things.tufts.forEach(function (o) { if (o.side === side) stamp(cache.tuft, o.x, o.y + 4, wind(t, o.p) * .2, o.k); });
    things.flowers.forEach(function (o) { if (o.side === side) stamp(cache.flower[o.c], o.x, o.y + 4, wind(t, o.p) * .17, o.k); });
  }
  function leftLife(t) {
    g.save(); g.translate(0, BASE); g.scale(U, U);
    stamp(cache.pine, 34, -128, wind(t, .4) * .025, .78);
    stamp(cache.pine, 66, -150, wind(t, 1.9) * .03, .98);
    stamp(cache.bush, 226, -122, wind(t, 3) * .035, .85);
    stamp(cache.bush, 8, -100, wind(t, 5) * .03, 1.05);
    palm(t, 268, -84, 96, -22, .74, 1.1);
    palm(t, 310, -62, 136, 30, 1, 4.2);
    smoke(t);
    if (night) litWindows(t);
    stamp(cache.umbrella, 212, -10, wind(t, 2.2) * .028, 1);
    flora(t, 0);
    crab(t, .95);
    var bob = Math.sin(t * 1.8) * 2.2;                /* rowing boat tied to the pier */
    g.save(); g.translate(588, -10 + bob); g.rotate(Math.sin(t * 1.3 + 1) * .06);
    g.beginPath(); g.moveTo(-26, -7); g.quadraticCurveTo(0, -2, 26, -7); g.quadraticCurveTo(19, 8, 0, 8); g.quadraticCurveTo(-19, 8, -26, -7); g.closePath(); g.fillStyle = night ? "#5a3f46" : "#c2774a"; g.fill();
    line(g, -25, -6, 25, -6, night ? "#8a8fae" : "#fbe7c4", 2.4); g.restore();
    g.strokeStyle = night ? "#3a3040" : "#7a5334"; g.lineWidth = 1; g.beginPath(); g.moveTo(556, -23); g.quadraticCurveTo(560, -8 + bob, 564, -15 + bob); g.stroke();
    if (night) fireflies(t, 0); else { butterfly(t, 92, -96, 0, "#ffb02e"); butterfly(t, 262, -58, 2.6, "#8fd0ff"); }
    g.restore();
  }
  function rightLife(t) {
    g.save(); g.translate(W, BASE); g.scale(U, U);
    flag(t, -101, -377, night ? "#9a4a55" : "#ee6a4a");
    stamp(cache.bush, -34, -132, wind(t, 1.2) * .03, 1.05);
    stamp(cache.pine, -40, -84, wind(t, 2.8) * .03, .78);
    stamp(cache.bush, -188, -84, wind(t, 4) * .035, .72);
    palm(t, -228, -64, 116, -34, .86, 2.7);
    flora(t, 1);
    gull(t);
    if (night) { beam(t); fireflies(t, 1); } else butterfly(t, -150, -90, 4.4, "#ff86a8");
    g.restore();
  }
  function fireflies(t, side) {
    things.fireflies.forEach(function (f) {
      if (f.side !== side) return;
      var x = f.x + Math.sin(t * .4 + f.p) * 18, y = f.y + Math.sin(t * .63 + f.q) * 12, a = Math.max(0, Math.sin(t * 1.5 + f.p * 3));
      if (a < .05) return;
      disc(g, x, y, 7, radial(g, x, y, 0, 7, [[0, "rgba(220,255,150," + a.toFixed(2) + ")"], [1, "rgba(220,255,150,0)"]]));
      disc(g, x, y, 1.4, "rgba(250,255,210," + a.toFixed(2) + ")");
    });
  }
  function frame(t) {
    g.setTransform(DPR, 0, 0, DPR, 0, 0);
    g.drawImage(cache.sky, 0, 0, W, H);
    sky(t); birds(t); balloon(t);
    water(t); boats(t); fish(t); buoy(t);
    g.drawImage(cache.land, 0, 0, W, H);
    leftLife(t); rightLife(t); foam(t);
  }

  /* ---------------------------------------------------------------- lifecycle */
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
  function decideStill() {
    var pref = null;
    try { pref = localStorage.getItem("vf_island_motion"); } catch (e) {}
    still = pref === "off" || (pref !== "on" && reduced.matches);
    root.classList.toggle("ib-still", still);
  }
  function stop() { if (raf) cancelAnimationFrame(raf); raf = 0; }
  function tick(now) {
    raf = requestAnimationFrame(tick);
    var raw = last ? (now - last) / 1000 : .016;
    last = now; clock += Math.min(.05, raw);
    frame(clock);
    /* if the machine cannot keep up, draw fewer pixels */
    if (raw < .5) { frames++; if (raw > .028) slow++; }
    if (frames >= 90) {
      var struggling = slow > 45 && DPR > 1;
      frames = slow = 0;
      if (struggling) { quality = Math.max(1, DPR - .5); build(); }
    }
  }
  function run() {
    stop(); last = 0;
    if (!cache.sky) return;
    if (still || document.hidden) { frame(clock || 7.3); return; }
    raf = requestAnimationFrame(tick);
  }
  function build() {
    if (!box) return;
    var w = box.clientWidth, h = box.clientHeight;
    if (!w || !h) { stop(); return; }
    W = w; H = h;
    DPR = Math.min(window.devicePixelRatio || 1, quality, W * H > 2600000 ? 1.5 : 2);
    night = root.getAttribute("data-theme") === "dark";
    var narrow = W < 640;
    U = narrow ? clamp(H / 1800, .36, .45) : clamp(Math.min(H / 800, W / 1250), .5, 1.3);
    BASE = H - 30 * U - (W <= 760 ? 66 : 4);            /* clear of the phone tab bar */
    HY = Math.round(Math.min(H * .63, BASE - 150 * U));
    cv.width = Math.round(W * DPR); cv.height = Math.round(H * DPR);
    palette(); paintSky(); makeSprites(); place(); paintLand();
    run();
  }
  var pending = 0;
  function rebuild() { if (!pending) pending = requestAnimationFrame(function () { pending = 0; decideStill(); build(); }); }

  function start() {
    if (box || !document.body) return;
    box = document.createElement("div");
    box.id = "island-bg"; box.setAttribute("aria-hidden", "true");
    cv = document.createElement("canvas"); box.appendChild(cv);
    g = cv.getContext("2d");
    document.body.insertBefore(box, document.body.firstChild);
    decideStill(); build();
    if (window.ResizeObserver) new ResizeObserver(function () { if (box.clientWidth !== W || box.clientHeight !== H) rebuild(); }).observe(box);
    else window.addEventListener("resize", rebuild);
    new MutationObserver(rebuild).observe(root, { attributes: true, attributeFilter: ["data-theme"] });
    document.addEventListener("visibilitychange", run);
    if (reduced.addEventListener) reduced.addEventListener("change", rebuild);
    window.addEventListener("storage", rebuild);
  }
  if (document.body) start(); else document.addEventListener("DOMContentLoaded", start);
})();
