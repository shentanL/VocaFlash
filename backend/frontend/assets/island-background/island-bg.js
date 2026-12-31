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
  var skyRun = 0, night = false, still = false, raf = 0, clock = 0, last = 0;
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
      sky: [[0, "#7cc4f5"], [.36, "#a2d9f9"], [.68, "#cbecfa"], [.88, "#eef6ee"], [1, "#ffeccb"]],
      sea: [[0, "#8fd6d3"], [.28, "#3fb1bd"], [1, "#146f95"]],
      ridgeFar: "#a9d3e6", ridgeNear: "#74b6c2", wave: "255,255,255", glint: "255,255,255",
      cloud: "#ffffff", cloudShade: "#c9e3f4"
    };
  }

  /* ---------------------------------------------------------------- still layers */
  function paintSky() {
    var s = canvas(W, HY + 4), x = s.x;
    x.fillStyle = linear(x, 0, 0, 0, HY, C.sky); x.fillRect(0, 0, W, HY + 4);
    var sx = sunPlace().x;                                 /* the sky warms towards the sun or moon */
    x.fillStyle = radial(x, sx, HY, 0, W * .55, [[0, night ? "rgba(146,156,214,.3)" : "rgba(255,226,168,.5)"], [1, night ? "rgba(146,156,214,0)" : "rgba(255,226,168,0)"]]);
    x.fillRect(0, 0, W, HY + 4);
    cache.sky = s.c;
  }
  function paintSea() {
    var s = canvas(W, H), x = s.x, r = rnd(41);
    paintCoast(x);
    /* sea body */
    x.fillStyle = linear(x, 0, HY, 0, H, C.sea); x.fillRect(0, HY, W, H - HY);
    x.fillStyle = linear(x, 0, HY, 0, HY + 22, [[0, night ? "rgba(150,170,220,.35)" : "rgba(255,255,255,.65)"], [1, "rgba(255,255,255,0)"]]);
    x.fillRect(0, HY, W, 22);
    for (var i = 0; i < 70; i++) {                     /* faint still streaks give the water depth */
      var y = HY + Math.pow(r(), 1.6) * (H - HY), len = (12 + r() * 60) * (.3 + (y - HY) / (H - HY));
      x.fillStyle = "rgba(" + C.wave + "," + (.04 + r() * .07).toFixed(3) + ")";
      x.fillRect(r() * W, y, len, 1.5);
    }
    cache.sea = s.c;
  }

  /* ---------------------------------------------------------------- noise, for clouds and moon */
  function hash(x, y) { var n = Math.imul(x, 374761393) + Math.imul(y, 668265263); n = Math.imul(n ^ (n >>> 13), 1274126177); return ((n ^ (n >>> 16)) >>> 0) / 4294967295; }
  function vnoise(x, y) {
    var xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi, u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
    return lerp(lerp(hash(xi, yi), hash(xi + 1, yi), u), lerp(hash(xi, yi + 1), hash(xi + 1, yi + 1), u), v);
  }
  function fbm(x, y, oct) { var s = 0, a = .5; for (var i = 0; i < oct; i++) { s += a * vnoise(x, y); x = x * 2.03 + 17.1; y = y * 2.03 + 5.7; a *= .5; } return s / (1 - Math.pow(.5, oct)); }
  function smooth(a, b, v) { var t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
  function rgb(hex) { return [parseInt(hex.slice(1, 3), 16), parseInt(hex.slice(3, 5), 16), parseInt(hex.slice(5, 7), 16)]; }
  function mix(a, b, t) { return [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)]; }
  /* paint a sprite pixel by pixel; shade(x, y) gets css coordinates relative to the origin and returns [r,g,b,a 0..1] */
  function pixels(w, h, ox, oy, scale, shade) {
    var c = document.createElement("canvas"), pw = Math.ceil(w * scale), ph = Math.ceil(h * scale);
    c.width = pw; c.height = ph; c.lw = pw / scale; c.lh = ph / scale; c.ox = ox; c.oy = oy;
    var x = c.getContext("2d"), img = x.createImageData(pw, ph), d = img.data, i = 0;
    for (var py = 0; py < ph; py++) for (var px = 0; px < pw; px++, i += 4) {
      var v = shade(px / scale - ox, py / scale - oy, px, py);
      if (!v || v[3] <= 0) continue;
      var dither = hash(px, py) - .5;                       /* avoids banding in soft gradients */
      d[i] = v[0]; d[i + 1] = v[1]; d[i + 2] = v[2]; d[i + 3] = clamp(v[3] * 255 + dither, 0, 255);
    }
    x.putImageData(img, 0, 0);
    return c;
  }

  /* ---------------------------------------------------------------- sun and moon */
  function sunArt(R, scale) {
    var G = R * 6.4, warm = rgb("#ffe7a6"), pale = rgb("#fff8dc");
    var glow = pixels(G * 2, G * 2, G, G, Math.min(scale, 1), function (x, y) {
      var r = Math.hypot(x, y) / R, k = Math.max(0, r - .92);
      var a = (.62 * Math.exp(-k / .42) + .3 * Math.exp(-k / 1.7)) * smooth(6.4, 3.2, r);
      var c = mix(pale, warm, smooth(1, 2.6, r)); return [c[0], c[1], c[2], a];
    });
    var D = R + 6, c0 = rgb("#fffef6"), c1 = rgb("#fff6bd"), c2 = rgb("#ffe06c"), c3 = rgb("#ffc648");
    var disc = pixels(D * 2, D * 2, D, D, scale, function (x, y) {
      var r = Math.hypot(x, y), t = r / R; if (r > D) return null;
      var c = t < .42 ? mix(c0, c1, t / .42) : t < .78 ? mix(c1, c2, (t - .42) / .36) : mix(c2, c3, clamp((t - .78) / .22, 0, 1));
      var edge = smooth(R + 1.2, R - 1.2, r), halo = .55 * smooth(D, R, r);        /* the rim melts into the glare */
      if (edge < 1) c = mix(rgb("#ffe79a"), c, edge);
      return [c[0], c[1], c[2], edge + (1 - edge) * halo];
    });
    return { glow: glow, disc: disc };
  }
  function sunRays(R, scale, which) {
    var G = R * 6.4;
    function rays(count, seed, strength) {
      var q = rnd(seed), list = [];
      for (var i = 0; i < count; i++) list.push({ a: (i + (q() - .5) * .55) / count * TAU, w: .028 + q() * .05, len: 1.2 + q() * 2.4, s: .45 + q() * .55 });
      return pixels(G * 2, G * 2, G, G, Math.min(scale, 1), function (x, y) {
        var r = Math.hypot(x, y) / R; if (r < 1 || r > 6.2) return null;
        var th = Math.atan2(y, x), a = 0;
        for (var i = 0; i < list.length; i++) {
          var l = list[i], d = Math.atan2(Math.sin(th - l.a), Math.cos(th - l.a));
          if (d > .3 || d < -.3) continue;
          a += l.s * Math.exp(-(d * d) / (l.w * l.w)) * Math.exp(-(r - 1) / l.len);
        }
        return [255, 244, 196, Math.min(1, a) * strength * smooth(1.02, 1.55, r) * smooth(6.2, 4, r)];
      });
    }
    return which === "a" ? rays(11, 5, .55) : rays(16, 9, .34);
  }
  function moonArt(R, scale) {
    var G = R * 5.5;
    var glow = pixels(G * 2, G * 2, G, G, Math.min(scale, 1), function (x, y) {
      var r = Math.hypot(x, y) / R, k = Math.max(0, r - .95);
      return [196, 214, 255, (.38 * Math.exp(-k / .35) + .2 * Math.exp(-k / 1.6)) * smooth(5.5, 2.8, r)];
    });
    var D = R + 3, light = rgb("#fbf6df"), sea = rgb("#c4c4c0"), dark = rgb("#8d97bb");
    var disc = pixels(D * 2, D * 2, D, D, scale, function (x, y) {
      var r = Math.hypot(x, y); if (r > R + 1) return null;
      var nx = x / R, ny = y / R, nz = Math.sqrt(Math.max(0, 1 - nx * nx - ny * ny));
      var m = smooth(.48, .68, fbm(nx * 2.3 + 8, ny * 2.3 + 3, 4)), c = mix(light, sea, m * .8);
      var crater = fbm(nx * 7 + 2, ny * 7 + 9, 3); c = mix(c, sea, smooth(.62, .75, crater) * .45);
      var lit = nx * .55 - ny * .25 + nz * .8;                          /* soft shadow on one side */
      c = mix(c, dark, smooth(.62, .05, lit) * .7);
      return [c[0], c[1], c[2], smooth(R + .7, R - .7, r)];
    });
    return { glow: glow, disc: disc };
  }

  /* ---------------------------------------------------------------- clouds: soft volume, lit from the sun's side */
  function cumulus(w, seed, scale) {
    var r = rnd(seed * 613 + 7), puffs = [], n = 6 + Math.floor(r() * 3), peak = .34 + r() * .32, i;
    for (i = 0; i < n; i++) {                                    /* a row of billows, tallest near the peak */
      var q = i / (n - 1), rise = Math.max(0, 1 - Math.abs(q - peak) * 1.7), rad = w * (.07 + .1 * rise + .025 * r());
      puffs.push([w * (.14 + .72 * q) + (r() - .5) * w * .05, -rad * (.12 + .75 * rise), rad]);
    }
    for (i = 0; i < 10; i++) {                                   /* smaller billows on the shoulders */
      var b = puffs[1 + Math.floor(r() * (n - 2))], a = -Math.PI * (.15 + .7 * r());
      puffs.push([b[0] + Math.cos(a) * b[2] * .78, b[1] + Math.sin(a) * b[2] * .78, b[2] * (.3 + r() * .2)]);
    }
    var top = 0; puffs.forEach(function (p) { top = Math.min(top, p[1] - p[2]); });
    var pad = w * .22, W0 = w + pad * 2, H0 = -top + pad * 1.6, ox = pad, oy = -top + pad;
    var pw = Math.ceil(W0 * scale), ph = Math.ceil(H0 * scale), n0 = pw * ph;
    var hgt = new Float32Array(n0), sd = new Float32Array(n0), f = 5.2 / w, amp = w * .055, idx = 0;
    for (var py = 0; py < ph; py++) for (var px = 0; px < pw; px++, idx++) {
      var x = px / scale - ox, y = py / scale - oy, near = 1e9;
      for (var m = 0; m < puffs.length; m++) near = Math.min(near, Math.hypot(x - puffs[m][0], y - puffs[m][1]) - puffs[m][2]);
      if (near > amp * 1.5 + w * .06 || y > w * .09) { sd[idx] = 1e3; continue; }
      var wx = x + (fbm(x * f + seed, y * f, 4) - .5) * amp * 2, wy = y + (fbm(x * f + 31, y * f + seed, 4) - .5) * amp * 2;
      var d = 1e9, sum = 0;
      for (var k = 0; k < puffs.length; k++) {
        var p = puffs[k], dx = wx - p[0], dy = wy - p[1], dist = Math.sqrt(dx * dx + dy * dy);
        d = Math.min(d, dist - p[2]);
        if (dist < p[2]) sum += Math.pow(p[2] * p[2] - dist * dist, 2);       /* smooth union of spheres */
      }
      var base = w * .012 + (fbm(x * f * 1.6, seed, 3) - .5) * w * .03;
      sd[idx] = Math.max(d, (y - base) * 1.25);
      hgt[idx] = Math.sqrt(Math.sqrt(sum));
    }
    var tmp = new Float32Array(n0), rad2 = Math.max(2, Math.round(w * .022 * scale));
    function blur(src, dst, step, len, lines, lineStep) {
      for (var l = 0; l < lines; l++) {
        var start = l * lineStep, acc = 0, m;
        for (m = -rad2; m <= rad2; m++) acc += src[start + clamp(m, 0, len - 1) * step];
        for (m = 0; m < len; m++) { dst[start + m * step] = acc / (rad2 * 2 + 1); acc += src[start + Math.min(len - 1, m + rad2 + 1) * step] - src[start + Math.max(0, m - rad2) * step]; }
      }
    }
    blur(hgt, tmp, 1, pw, ph, pw); blur(tmp, hgt, pw, ph, pw, 1);
    var lit = rgb(night ? "#8496c8" : "#ffffff"), mid = rgb(night ? "#4a5d94" : "#eef7ff"), shade = rgb(night ? "#2c3d70" : "#bcdaf6"), under = rgb(night ? "#24335f" : "#a6c9ee"), warm = rgb(night ? "#93a4d6" : "#fff7e2");
    var H1 = -top, step = Math.max(1, Math.round(scale * 1.5));
    var out = pixels(W0, H0, ox, oy, scale, function (x, y, px, py) {
      var j = py * pw + px, s = sd[j];
      var soft = .8 + w * .003 + smooth(-w * .05, w * .02, y) * w * .015;       /* crisp above, soft below */
      var a = smooth(soft, -soft, s);
      a = Math.max(a, .2 * smooth(w * .05, 0, s) * fbm(x * f * 3, y * f * 3, 3));    /* wisps */
      if (a <= .004) return null;
      var gx = (hgt[py * pw + Math.min(pw - 1, px + step)] - hgt[py * pw + Math.max(0, px - step)]) * scale / (step * 2);
      var gy = (hgt[Math.min(ph - 1, py + step) * pw + px] - hgt[Math.max(0, py - step) * pw + px]) * scale / (step * 2);
      var len = Math.sqrt(gx * gx + gy * gy + 1), diff = Math.max(0, (-gx * .52 + gy * .68 + .52) / len);
      var c = mix(shade, mid, smooth(.08, .62, diff));
      c = mix(c, lit, smooth(.55, .95, diff));
      c = mix(c, warm, smooth(.82, 1, diff) * .75);
      c = mix(c, under, smooth(-H1 * .42, 0, y) * .68);
      var tex = fbm(x * f * 2.4 + 50, y * f * 2.4, 3) - .5; c = [c[0] + tex * 9, c[1] + tex * 8, c[2] + tex * 6];
      var ends = smooth(-w * .02, w * .16, x) * smooth(w * 1.02, w * .84, x);     /* the flanks thin out near the base */
      a *= lerp(1, ends, smooth(-H1 * .4, -H1 * .05, y));
      return [clamp(c[0], 0, 255), clamp(c[1], 0, 255), clamp(c[2], 0, 255), a * .97];
    });
    return out;
  }
  function cirrus(w, seed, scale) {                              /* thin high streaks */
    var h = w * .2;
    return pixels(w, h, w / 2, h / 2, Math.min(scale, 1), function (x, y) {
      var u = x / (w / 2), v = (y + u * u * h * .16 - x * .05) / (h / 2);
      var env = Math.max(0, 1 - u * u) * Math.exp(-v * v * 3.2); if (env < .01) return null;
      var n = fbm(x / w * 7 + seed + fbm(x / w * 3, y / h * 2, 3), y / h * 9 + seed * 3, 5);
      var c = night ? [130, 148, 196] : [255, 255, 255];
      return [c[0], c[1], c[2], smooth(.42, .78, n) * env * (night ? .34 : .8)];
    });
  }
  function mistSprite(w, h) {
    return pixels(w, h, w / 2, h / 2, .5, function (x, y) {
      var u = x / (w / 2), v = y / (h / 2), env = Math.max(0, 1 - u * u) * Math.max(0, 1 - v * v);
      var c = night ? [112, 130, 184] : [240, 249, 252];
      return [c[0], c[1], c[2], env * env * (.35 + .65 * fbm(x / 60 + w, y / 26, 3))];
    });
  }

  /* ---------------------------------------------------------------- mountains */
  function profile(points, rough, seed) {                        /* control peaks, broken up into a natural ridge line */
    var q = rnd(seed), out = [points[0]];
    function split(a, b, amp, depth) {
      if (depth === 0 || b[0] - a[0] < 3) { out.push(b); return; }
      var t = .4 + q() * .2, m = [lerp(a[0], b[0], t), lerp(a[1], b[1], t) + (q() - .5) * amp];
      split(a, m, amp * .52, depth - 1); split(m, b, amp * .52, depth - 1);
    }
    for (var i = 1; i < points.length; i++) split(points[i - 1], points[i], Math.min(70, points[i][0] - points[i - 1][0]) * rough * 2, 6);
    return out;
  }
  function yAt(line, px) {
    for (var i = 1; i < line.length; i++) if (line[i][0] >= px) { var a = line[i - 1], b = line[i]; return lerp(a[1], b[1], (px - a[0]) / Math.max(.001, b[0] - a[0])); }
    return line[line.length - 1][1];
  }
  function range(x, spec) {
    var k = clamp(U * 1.05, .55, 1.3) * (W < 640 ? 1.25 : 1), base = HY + 3, q = rnd(spec.seed + 4);
    var ctrl = spec.peaks.map(function (p) { return [p[0] * W, HY - p[1] * k]; });
    var line = profile(ctrl, spec.rough, spec.seed), body = new Path2D(), top = base;
    body.moveTo(line[0][0], base);
    line.forEach(function (p) { body.lineTo(p[0], p[1]); top = Math.min(top, p[1]); });
    body.lineTo(line[line.length - 1][0], base); body.closePath();
    x.fillStyle = linear(x, 0, top, 0, base, [[0, spec.top], [1, spec.foot]]); x.fill(body);
    x.save(); x.clip(body);
    var sunX = W * .84;
    for (var i = 1; i < ctrl.length - 1; i++) {                  /* shaded flank and lit crest of every summit */
      var P = ctrl[i];
      if (!(P[1] < ctrl[i - 1][1] && P[1] < ctrl[i + 1][1])) continue;
      var away = P[0] < sunX ? -1 : 1, V = ctrl[i + away], L = ctrl[i - away], py = yAt(line, P[0]), h = base - py;
      var flank = line.filter(function (p) { return (p[0] - P[0]) * away >= 0 && (V[0] - p[0]) * away >= 0; });
      if (away < 0) flank.reverse();
      var shadow = new Path2D(); shadow.moveTo(P[0], py);
      flank.forEach(function (p) { shadow.lineTo(p[0], p[1]); });
      shadow.lineTo(V[0], base);
      var dx = V[0] - P[0];
      shadow.lineTo(P[0] + dx * .34, base);
      shadow.lineTo(P[0] + dx * (.1 + q() * .08), py + h * (.62 + q() * .1));
      shadow.lineTo(P[0] + dx * (.17 + q() * .06), py + h * (.42 + q() * .08));
      shadow.lineTo(P[0] + dx * (.02 + q() * .05), py + h * (.18 + q() * .08));
      shadow.closePath();
      x.fillStyle = linear(x, 0, py, 0, base, [[0, spec.shade], [1, spec.shadeFoot]]); x.fill(shadow);
      for (var s = 0; s < 3; s++) {                              /* gullies */
        var gx = P[0] + (s - 1) * h * .42 + (q() - .5) * h * .2, gy = yAt(line, gx) + 4, len = h * (.22 + q() * .28);
        x.beginPath(); x.moveTo(gx, gy); x.quadraticCurveTo(gx + away * len * .12, gy + len * .5, gx + away * len * .46, gy + len); x.quadraticCurveTo(gx + away * len * .08, gy + len * .62, gx, gy);
        x.fillStyle = spec.gully; x.fill();
      }
      x.beginPath(); x.moveTo(P[0], py + 1);
      var crest = line.filter(function (p) { return (p[0] - P[0]) * -away >= 0 && Math.abs(p[0] - P[0]) < Math.abs(L[0] - P[0]) * .62; });
      if (away > 0) crest.reverse();
      crest.forEach(function (p) { x.lineTo(p[0], p[1] + 1); });
      x.strokeStyle = spec.rim; x.lineWidth = 2.2; x.lineJoin = "round"; x.stroke();
    }
    x.restore();
    if (spec.forest) forest(x, line, base, spec, q);
    x.fillStyle = linear(x, 0, base - spec.haze * k, 0, base, [[0, "rgba(" + spec.mist + ",0)"], [1, "rgba(" + spec.mist + ",.85)"]]);
    x.save(); x.clip(body); x.fillRect(0, base - spec.haze * k, W, spec.haze * k); x.restore();
    return line;
  }
  function forest(x, line, base, spec, q) {
    var trees = [], i;
    for (var px = -4; px < W + 4; px += 3.2) {                   /* a dense canopy, thickest along the ridge */
      var top = yAt(line, px), h = base - top;
      if (h < 5) continue;
      trees.push([px + (q() - .5) * 3, top + 3 + q() * 2, 5 + q() * 6]);
      for (i = 0; i < h / 9; i++) trees.push([px + (q() - .5) * 8, top + 6 + Math.pow(q(), 1.1) * (h - 8), 4 + q() * 5]);
    }
    trees.sort(function (a, b) { return a[1] - b[1]; });
    trees.forEach(function (t, n) {
      var s = t[2] * clamp(U, .6, 1.15), tone = spec.leaves[n * 7 % spec.leaves.length];
      if (n % 5 < 3) poly(x, [t[0] - s * .36, t[1], t[0], t[1] - s, t[0] + s * .36, t[1]], tone);
      else { disc(x, t[0], t[1] - s * .36, s * .38, tone); }
    });
  }
  function village(x, line, at) {
    var k = clamp(U, .6, 1.1);
    [[0, 9, 8], [13, 12, 11], [28, 8, 7], [39, 10, 9]].forEach(function (h, i) {
      var px = at + h[0] * k, y = HY - 1 - (i % 2) * 2;
      x.fillStyle = night ? "#3a4670" : "#fbf4e6"; x.fillRect(px, y - h[2] * k, h[1] * k, h[2] * k);
      poly(x, [px - 1.5, y - h[2] * k, px + h[1] * k / 2, y - (h[2] + 6) * k, px + h[1] * k + 1.5, y - h[2] * k], night ? "#4a2f4a" : "#d9755c");
      x.fillStyle = night ? "#ffd27a" : "#7fa8bd"; x.fillRect(px + h[1] * k * .35, y - h[2] * k * .65, 2.2 * k, 2.6 * k);
    });
  }
  /* A distant range, shaded pixel by pixel: every summit throws a ridge down to the valley, the side away
     from the sun is in shadow, smaller spurs follow the fall of the slope, and tall peaks hold snow. */
  function ridgeModel(spec) {
    var k = clamp(U * 1.05, .55, 1.3) * (W < 640 ? 1.25 : 1), base = HY + 3, sunX = sunPlace().x;
    var ctrl = spec.peaks.map(function (p) { return [p[0] * W, HY - p[1] * k]; });
    var line = profile(ctrl, spec.rough, spec.seed), top = base, edges = [], q = rnd(spec.seed + 4);
    line.forEach(function (p) { top = Math.min(top, p[1]); });
    for (var i = 1; i < ctrl.length - 1; i++) {
      var P = ctrl[i], summit = P[1] < ctrl[i - 1][1] && P[1] < ctrl[i + 1][1], valley = P[1] > ctrl[i - 1][1] && P[1] > ctrl[i + 1][1];
      if (summit || valley) edges.push({ x: P[0], y: yAt(line, P[0]), summit: summit, away: P[0] < sunX ? -1 : 1, lean: .16 + q() * .3, seed: i * 9.7 + spec.seed });
    }
    edges.forEach(function (e, i) {                       /* which way a valley's far flank faces follows its summit */
      var next = edges[i + 1];
      e.litRight = e.summit ? e.away < 0 : !(next ? next.away < 0 : e.away < 0);
      if (!e.summit) e.lean = next ? next.lean * .7 : e.lean;
    });
    return { k: k, base: base, line: line, top: top, edges: edges };
  }
  function ridgeArt(spec, M, scale) {
    var k = M.k, base = M.base, y0 = Math.floor(M.top) - 2, h = base - y0, n = M.edges.length;
    var cw = Math.ceil(W * scale), ch = Math.ceil(h * scale), tops = new Float32Array(cw), col, row, e;
    for (col = 0; col < cw; col++) tops[col] = yAt(M.line, col / scale);
    var bx = new Float32Array(ch * n);                    /* where each ridge or gully line sits on every pixel row */
    for (row = 0; row < ch; row++) for (e = 0; e < n; e++) {
      var E = M.edges[e], d = Math.max(0, row / scale + y0 - E.y);
      bx[row * n + e] = E.x + E.away * d * E.lean + (fbm(E.seed, d * .05, 4) - .5) * Math.min(d, 90) * .8;
    }
    var cTop = rgb(spec.top), cFoot = rgb(spec.foot), cShade = rgb(spec.shade), cRim = rgb(spec.rim), cMist = rgb(spec.mist);
    var snowLit = rgb(spec.snow ? spec.snow[0] : "#ffffff"), snowShade = rgb(spec.snow ? spec.snow[1] : "#ffffff");
    var tallest = base - M.top, haze = spec.haze * k;
    return pixels(W, h, 0, -y0, scale, function (x, y, px, py) {
      var ridge = tops[px], cover = clamp((y - ridge) * scale + .5, 0, 1);
      if (!cover) return null;
      var at = -1, i, o = py * n;
      for (i = 0; i < n; i++) { if (bx[o + i] <= x) at = i; else break; }
      var lit;
      if (n === 0) lit = 1;
      else if (at < 0) lit = M.edges[0].litRight ? 0 : 1;
      else lit = M.edges[at].litRight ? 1 : 0;
      if (at >= 0 && x - bx[o + at] < 1 && at > 0) lit = lerp(M.edges[at - 1].litRight ? 1 : 0, lit, clamp(x - bx[o + at], 0, 1));
      var depth = y - ridge, lean = at >= 0 ? M.edges[at].away : -1;
      var down = x - lean * (y - M.top) * .62;            /* coordinate that runs with the fall of the slope */
      var spur = fbm(down * .05 / k, y * .014, 4), fade = smooth(0, 18, depth);
      var tone = clamp(lit + (smooth(.55, .66, spur) * .42 - smooth(.45, .34, spur) * .42) * fade, 0, 1);
      var up = clamp((base - y) / tallest, 0, 1);
      var body = mix(cFoot, cTop, up);
      var c = mix(mix(body, cShade, spec.depth * (.35 + .65 * up)), mix(body, cRim, .2 * up), tone);
      if (spec.snow) {
        var fall = fbm(down * .11 / k, y * .022, 3), rag = fbm(x * .07, y * .09, 3);
        var above = (base - y) - tallest * spec.snowline + ((fall - .5) * 74 + (rag - .5) * 26) * k;
        var snow = smooth(-1.2, 1.2, above);
        if (snow > 0) c = mix(c, mix(snowShade, snowLit, tone), snow * .96);
      }
      if (depth < 2.4 && lit > .5) c = mix(c, cRim, .7 * smooth(2.4, .6, depth));
      var grain = (vnoise(x * .35, y * .35) - .5) * 5;
      c = [c[0] + grain, c[1] + grain, c[2] + grain];
      c = mix(c, cMist, smooth(base - haze, base, y) * .9);
      return [clamp(c[0], 0, 255), clamp(c[1], 0, 255), clamp(c[2], 0, 255), cover];
    });
  }
  function silhouette(x, spec, M) {                        /* shown for the split second before the shading is ready */
    var p = new Path2D(); p.moveTo(M.line[0][0], M.base);
    M.line.forEach(function (q) { p.lineTo(q[0], q[1]); });
    p.lineTo(M.line[M.line.length - 1][0], M.base); p.closePath();
    x.fillStyle = linear(x, 0, M.top, 0, M.base, [[0, spec.top], [1, spec.foot]]); x.fill(p);
  }
  var rangeRun = 0;
  function paintRanges() {
    var far = canvas(W, HY + 6), x = far.x;
    var P = night
      ? { a: { top: "#394e8c", foot: "#5c6a9c", shade: "#162252", depth: .66, rim: "#8d9fdc", mist: "#6e7aa8", snow: ["#aebdea", "#66769f"], snowline: .62 },
          b: { top: "#22356c", foot: "#3f5386", shade: "#0a1238", depth: .6, rim: "#6076b8", mist: "#5c6c9e" } }
      : { a: { top: "#7ea6d8", foot: "#cfe4ee", shade: "#4d6aa8", depth: .62, rim: "#fdf1dc", mist: "#e8f3f4", snow: ["#fffaf0", "#bccdee"], snowline: .62 },
          b: { top: "#4f8fae", foot: "#a9d2d6", shade: "#285078", depth: .62, rim: "#c6e8cc", mist: "#d6eeec" } };
    function spec(o, extra) { for (var key in o) extra[key] = o[key]; return extra; }
    var layers = [
      spec(P.a, { seed: 11, rough: .2, haze: 78, peaks: [[-.06, 40], [.065, 178], [.135, 86], [.205, 134], [.31, 40], [.405, 84], [.5, 26], [.6, 66], [.665, 34], [.765, 128], [.83, 82], [.925, 196], [1.06, 60]] }),
      spec(P.b, { seed: 23, rough: .17, haze: 46, peaks: [[-.06, 62], [.02, 104], [.085, 48], [.15, 90], [.24, 18], [.3, 46], [.38, 8], [.47, 2], [.55, 4], [.645, 40], [.71, 16], [.815, 92], [.875, 42], [.965, 116], [1.06, 56]] })
    ];
    var models = layers.map(ridgeModel), scale = Math.min(window.devicePixelRatio || 1, 1.25);
    var key = [night, W, HY, U.toFixed(3), scale].join("|"), run_ = ++rangeRun;
    if (cache.rangeKey !== key) { cache.rangeKey = key; cache.ridges = []; }
    var art = cache.ridges;
    function compose() {
      x.clearRect(0, 0, W, HY + 6);
      layers.forEach(function (l, i) {
        if (art[i]) x.drawImage(art[i], 0, -art[i].oy, art[i].lw, art[i].lh);
        else silhouette(x, l, models[i]);
      });
    }
    compose();
    cache.far = far.c;
    (function next(i) {
      if (i >= layers.length) return;
      if (art[i]) { next(i + 1); return; }
      setTimeout(function () {
        if (run_ !== rangeRun) return;
        art[i] = ridgeArt(layers[i], models[i], scale);
        compose();
        if (still || document.hidden) frame(clock || 7.3);
        next(i + 1);
      }, 30);
    })(0);
  }
  function paintCoast(x) {
    var leaves = night ? ["#132650", "#1b315e", "#0f2046"] : ["#3c8573", "#55a184", "#347564", "#6bb08a"];
    var spec = { seed: 37, rough: .13, haze: 12, forest: true, leaves: leaves,
      top: night ? "#162a58" : "#3f8d7c", foot: night ? "#213a68" : "#63aa94", shade: night ? "rgba(4,10,36,.3)" : "rgba(16,70,82,.24)", shadeFoot: "rgba(16,70,82,0)",
      gully: night ? "rgba(4,10,36,.2)" : "rgba(16,70,82,.18)", rim: night ? "rgba(140,170,230,.2)" : "rgba(214,250,190,.45)", mist: night ? "70,92,140" : "190,230,226",
      peaks: [[-.06, 30], [.055, 52], [.12, 16], [.19, 36], [.27, 4], [.33, 16], [.39, -14], [.62, -14], [.69, 26], [.745, 6], [.83, 30], [.89, 14], [.955, 48], [1.06, 30]] };
    var line = range(x, spec);
    village(x, line, W * .175);
    if (W > 900) village(x, line, W * .9);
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
  function makeSky() {
    var scale = Math.min(window.devicePixelRatio || 1, 1.5), key = [night, scale, things.clouds.map(function (c) { return Math.round(c.w); }), Math.round(sunPlace().r)].join("|");
    if (cache.skyKey === key) return;
    cache.skyKey = key;
    var fresh = cache.skyNight !== night;                           /* sun <-> moon: nothing old can be reused */
    cache.skyNight = night;
    var R = sunPlace().r, run_ = ++skyRun, jobs = [];
    if (fresh) { cache.lamp = {}; cache.cloud = []; cache.cirrus = []; cache.mist = null; }   /* otherwise keep showing the old art until the new is ready */
    jobs.push(function () {
      var art = night ? moonArt(R * .92, scale) : sunArt(R, scale);
      art.a = cache.lamp.a; art.b = cache.lamp.b; cache.lamp = art;
    });
    jobs.push(function () { cache.mist = mistSprite(520, 46); });
    things.clouds.forEach(function (c, i) {
      jobs.push(function () { var sp = cumulus(Math.round(c.w), c.s * 3 + i, Math.min(scale, 1.15)); sp.born = cache.cloud[i] ? cache.cloud[i].born : clock; cache.cloud[i] = sp; });
    });
    if (!night) ["a", "b"].forEach(function (n) { jobs.push(function () { cache.lamp[n] = sunRays(R, .45, n); }); });   /* soft light needs few pixels */
    things.cirrus.forEach(function (c, i) { jobs.push(function () { cache.cirrus[i] = cirrus(Math.round(c.w), c.s, scale); }); });
    (function next() {
      setTimeout(function () {
        if (run_ !== skyRun || !jobs.length) return;                 /* a newer theme or size has taken over */
        jobs.shift()();
        if (still || document.hidden) frame(clock || 7.3);
        next();
      }, 24);
    })();
  }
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
    /* x: share of the width; y: share of the sky; w: size; v: pixels per second */
    var cs = clamp(Math.min(W / 1440, H / 860), .5, 1.25);
    things.clouds = [
      [.02, .52, 130, 0, 2.4, .8], [.34, .68, 108, 1, 2.8, .72, .66], [.69, .55, 140, 2, 2.2, .78, .8],
      [.56, .22, 190, 3, 5.5, .94], [.93, .6, 236, 4, 6.5, .97], [.15, .36, 300, 5, 9, 1], [.43, .55, 170, 1, 4.5, .9, 1.18], [.76, .42, 120, 0, 3.8, .86, .7]
    ].map(function (c) { return { x: c[0], y: c[1] * HY, w: c[2] * (W < 640 ? .62 : cs), s: c[3], v: c[4], a: c[5], h: c[6] || 1 }; });
    things.cirrus = [[.22, .2, 460, 2, 2], [.66, .12, 380, 5, 1.6], [.9, .34, 320, 8, 2.4]].map(function (c) { return { x: c[0], y: c[1] * HY, w: c[2] * cs, s: c[3], v: c[4] }; });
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
  function sunPlace() {
    return { x: W * (W < 640 ? .8 : .84), y: Math.max(W < 640 ? 104 : 140, HY * .27), r: 36 * clamp(U, .75, 1.2) };
  }
  function sky(t) {
    var S = sunPlace(), sx = S.x, sy = S.y, R = S.r;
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
      if (cache.lamp.glow) {
        stamp(cache.lamp.glow, sx, sy, 0, 1 + Math.sin(t * .5) * .025);
        stamp(cache.lamp.disc, sx, sy);
      }
    } else {
      var L = cache.lamp;
      if (L.glow) stamp(L.glow, sx, sy, 0, 1 + Math.sin(t * .7) * .035);
      else disc(g, sx, sy, R, "#ffdf72");
      if (L.a && L.b) {
        stamp(L.a, sx, sy, t * .032, 1, 1, .8 + .2 * Math.sin(t * .53));
        stamp(L.b, sx, sy, -t * .021, 1, 1, .8 + .2 * Math.sin(t * .71 + 2));
      }
      if (L.disc) stamp(L.disc, sx, sy);
    }
    things.sun = { x: sx, y: sy };
    things.cirrus.forEach(function (c, i) {
      var sp = cache.cirrus[i], span = W + c.w * 1.6;
      if (!sp) return;
      stamp(sp, ((c.x * span + t * c.v) % span) - c.w * .8, c.y);
    });
    things.clouds.forEach(function (c, i) {
      var sp = cache.cloud[i], w = c.w * 1.2, span = W + w * 2;
      if (!sp) return;
      var fade = still ? 1 : clamp((clock - sp.born) / .7, 0, 1);
      var x = ((c.x * span + t * c.v) % span) - w;
      stamp(sp, x, c.y + Math.sin(t * .22 + i * 2) * 1.8, 0, 1, c.h, c.a * (night ? .72 : 1) * fade);
    });
  }
  function mist(t) {                              /* slow banks of mist at the foot of the far mountains */
    if (!cache.mist) return;
    [[.12, 6, 1, 3.4], [.5, 13, .7, -2.6], [.86, 4, 1.15, 2.1]].forEach(function (m, i) {
      var span = W + 700, x = (((m[0] * span + t * m[3]) % span) + span) % span - 350;
      stamp(cache.mist, x, HY - m[1] * U, 0, m[2], 1, (night ? .34 : .62) + .1 * Math.sin(t * .2 + i * 2));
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
    g.drawImage(cache.sky, 0, 0, cache.sky.lw, cache.sky.lh);
    sky(t);
    g.drawImage(cache.far, 0, 0, cache.far.lw, cache.far.lh);
    mist(t);
    g.drawImage(cache.sea, 0, 0, W, H);
    birds(t); balloon(t);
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
    palette(); place(); paintSky(); paintRanges(); paintSea(); makeSky(); makeSprites(); paintLand();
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
