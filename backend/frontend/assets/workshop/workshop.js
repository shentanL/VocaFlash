/* VocaFlash · Workshop shell helpers: scene, level pill, mobile "more", UI prefs. */
(function () {
  "use strict";
  var root = document.documentElement;
  var PREF_KEYS = { illus: "vf_ws_illus", motion: "vf_ws_motion", font: "vf_ws_font" };

  function readPref(k, d) {
    try { return localStorage.getItem(PREF_KEYS[k]) || d; } catch (e) { return d; }
  }
  function applyPrefs() {
    var illus = readPref("illus", "full");
    var motion = readPref("motion", "normal");
    var font = readPref("font", "normal");
    root.dataset.wsIllus = illus;
    root.dataset.wsMotion = motion;
    root.dataset.wsFont = font;
    try {
      if (motion === "off") localStorage.setItem("vf_island_motion", "off");
      else if (localStorage.getItem("vf_island_motion") === "off") localStorage.removeItem("vf_island_motion");
    } catch (e) {}
    root.classList.toggle("ws-no-motion", motion === "off");
  }
  function setPref(k, v) {
    try { localStorage.setItem(PREF_KEYS[k], v); } catch (e) {}
    applyPrefs();
  }

  function ensureScene() {
    if (!document.body || document.body.classList.contains("ws-home-page") === false) return;
    if (document.getElementById("wsScene")) return;
    if (!document.getElementById("navRoot")) return;
    var el = document.createElement('div');
    el.id = "wsScene"; el.className = "ws-scene"; el.setAttribute("aria-hidden", "true");
    el.innerHTML = '<img src="/static/assets/art/backgrounds/bg-home-workshop.webp" alt="">';
    document.body.insertBefore(el, document.body.firstChild);
  }

  function fillLevel() {
    var txt = document.getElementById("wsLevelTxt");
    var bar = document.getElementById("wsLevelBar");
    if (!txt) return;
    apiGet("/api/stats/level").then(function (lv) {
      if (!lv || typeof lv.level === "undefined") { txt.textContent = "Lv.–"; return; }
      txt.textContent = "Lv." + lv.level + (lv.title ? " " + String(lv.title).replace("L" + lv.level, "").trim() : "");
      if (bar) bar.style.width = Math.max(4, Math.min(100, Math.round((lv.progress || 0) * 100))) + "%";
    }).catch(function () { txt.textContent = "Lv.–"; });
  }

  function setupMore() {
    var btn = document.getElementById("wsMoreBtn");
    var sheet = document.getElementById("wsMoreSheet");
    if (!btn || !sheet) return;
    btn.addEventListener("click", function (e) {
      e.stopPropagation();
      var open = sheet.classList.toggle("open");
      btn.setAttribute("aria-expanded", open ? "true" : "false");
    });
    document.addEventListener("click", function (e) {
      if (!sheet.classList.contains("open")) return;
      if (e.target === btn || btn.contains(e.target) || sheet.contains(e.target)) return;
      sheet.classList.remove("open"); btn.setAttribute("aria-expanded", "false");
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && sheet.classList.contains("open")) {
        sheet.classList.remove("open"); btn.setAttribute("aria-expanded", "false"); btn.focus();
      }
    });
  }

  function init() {
    applyPrefs();
    if (document.body) document.body.dataset.wsPage = location.pathname.replace(/\/+$/, "") || "/";
    if (document.getElementById("navRoot")) document.body.classList.add("ws-shell");
    if (document.getElementById("themeBtn")) document.body.classList.add("ws-shell");
    ensureScene();
    fillLevel();
    setupMore();
  }
  window.VocaWorkshop = { applyPrefs: applyPrefs, setPref: setPref, ensureScene: ensureScene, fillLevel: fillLevel };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
