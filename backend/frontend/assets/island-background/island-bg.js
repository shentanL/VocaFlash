/* VocaFlash island background loader. No dependencies.
   Builds the layer stack for the current theme and screen size. Every animated layer is a small image placed
   exactly where it sits in the scene, so the browser only re-composites a small area per frame. */
(function () {
  var MANIFEST = {"day":{"birds":[688,95,469,113],"boat":[836,584,136,174],"clouds-far":[110,220,1397,278],"clouds-near":[5,1,1168,351],"halo":[1015,0,430,385],"sea":[20,597,1580,303]},"day-p":{"birds":[318,345,109,53],"boat":[328,965,154,183],"clouds-far":[90,29,597,759],"clouds-near":[0,117,371,458],"halo":[375,35,425,430],"sea":[88,939,712,461]},"night":{"boat":[836,584,136,174],"clouds-far":[110,220,1397,278],"clouds-near":[5,1,1168,351],"halo":[1020,0,420,380],"lamp":[104,516,1464,220],"sea":[20,597,1580,303],"stars":[221,5,1354,518],"stars2":[47,19,1503,513]},"night-p":{"boat":[328,965,154,183],"clouds-far":[90,29,597,759],"clouds-near":[0,117,371,458],"halo":[380,40,420,420],"lamp":[134,1031,666,236],"sea":[88,939,712,461],"stars":[10,0,790,791],"stars2":[13,84,776,719]}};
  var LAYERS = {
    day:   ["base", "halo", "clouds-far", "clouds-near", "birds", "sea", "boat", "fore"],
    night: ["base", "halo", "stars", "stars2", "clouds-far", "clouds-near", "sea", "boat", "fore", "lamp"]
  };
  var DIM = { "": [1600, 900], "-p": [800, 1400] };
  var me = document.currentScript;
  var base = ((me && me.src) || "").replace(/[^\/]*$/, "island/");
  var root = document.documentElement, box = null, suf = "";
  var mq = window.matchMedia("(max-width: 640px)");
  function softwareOnly() {      /* no graphics acceleration: smooth motion would cost CPU */
    try {
      var gl = document.createElement("canvas").getContext("webgl", { failIfMajorPerformanceCaveat: true });
      if (!gl) return true;
      var ext = gl.getExtension("WEBGL_debug_renderer_info");
      var name = String(gl.getParameter(ext ? ext.UNMASKED_RENDERER_WEBGL : gl.RENDERER));
      return /swiftshader|llvmpipe|softpipe|basic render|software/i.test(name);
    } catch (e) { return false; }
  }
  var pref = null;               /* "on" / "off" chosen by the user wins over detection */
  try { pref = localStorage.getItem("vf_island_motion"); } catch (e) {}
  if (pref === "off" || (pref !== "on" && softwareOnly())) root.classList.add("ib-still");

  function layout() {            /* same maths as preserveAspectRatio="xMidYMax slice" */
    if (!box) return;
    var d = DIM[suf], vw = window.innerWidth, vh = window.innerHeight;
    var s = Math.max(vw / d[0], vh / d[1]);
    box.style.setProperty("--s", s + "px");
    box.style.setProperty("--ox", (vw - d[0] * s) / 2 + "px");
    box.style.setProperty("--oy", (vh - d[1] * s) + "px");
  }
  function build() {
    var theme = root.getAttribute("data-theme") === "dark" ? "night" : "day";
    var nsuf = mq.matches ? "-p" : "";
    var key = theme + nsuf;
    if (box && box.getAttribute("data-key") === key) return;
    if (box && box.parentNode) box.parentNode.removeChild(box);
    suf = nsuf;
    box = document.createElement("div");
    box.id = "island-bg"; box.setAttribute("aria-hidden", "true"); box.setAttribute("data-key", key);
    var boxes = MANIFEST[key] || {};
    LAYERS[theme].forEach(function (n) {
      var i = new Image(), b = boxes[n];
      i.className = "ib ib-" + n; i.alt = ""; i.decoding = "async"; i.draggable = false;
      if (b) {
        i.style.left = "calc(var(--ox) + " + b[0] + " * var(--s))";
        i.style.top = "calc(var(--oy) + " + b[1] + " * var(--s))";
        i.style.width = "calc(" + b[2] + " * var(--s))";
        i.style.height = "calc(" + b[3] + " * var(--s))";
      } else { i.style.left = "0"; i.style.top = "0"; i.style.width = "100%"; i.style.height = "100%"; }
      i.src = base + key + "-" + n + ".svg";
      box.appendChild(i);
    });
    if (theme === "day") { var v = document.createElement("div"); v.className = "ib-veil"; box.appendChild(v); }
    document.body.insertBefore(box, document.body.firstChild);
    layout();
  }
  var tick = 0;
  function onResize() { if (tick) return; tick = requestAnimationFrame(function () { tick = 0; layout(); }); }
  function start() {
    build();
    new MutationObserver(build).observe(root, { attributes: true, attributeFilter: ["data-theme"] });
    if (mq.addEventListener) mq.addEventListener("change", build); else mq.addListener(build);
    window.addEventListener("resize", onResize);
  }
  if (document.body) start(); else document.addEventListener("DOMContentLoaded", start);
})();
