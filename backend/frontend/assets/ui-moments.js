/* VocaFlash UI Moments — 轻量交互增强层（无依赖、无 emoji）
   收集/参考：guanmo-ai/ui-moments、React Bits、Magic UI、Uiverse 等；只提供通用小动效。 */
(function () {
  "use strict";

  function reduced() {
    return !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }

  /* ---------- Ripple Pad ---------- */
  document.addEventListener("pointerdown", function (ev) {
    if (ev.button !== undefined && ev.button !== 0) return;
    if (reduced()) return;
    var el = ev.target && ev.target.closest
      ? ev.target.closest(".btn, .chip, .tab-btn, .hv-link, .hv-pill, .theme-card")
      : null;
    if (!el || el.disabled || el.getAttribute("aria-disabled") === "true") return;
    var r = el.getBoundingClientRect();
    var size = Math.max(r.width, r.height) * 2.1;
    var s = document.createElement("span");
    s.className = "vf-ripple";
    s.style.width = size + "px";
    s.style.height = size + "px";
    s.style.left = (ev.clientX - r.left - size / 2) + "px";
    s.style.top = (ev.clientY - r.top - size / 2) + "px";
    el.appendChild(s);
    var kill = function () { if (s.parentNode) s.parentNode.removeChild(s); };
    s.addEventListener("animationend", kill);
    setTimeout(kill, 900);
  }, { passive: true });

  /* ---------- Odometer Stepper ---------- */
  function odometer(el, value) {
    if (!el) return;
    var txt = String(value == null ? "" : value);
    if (!/^\d+$/.test(txt) || reduced()) {
      el.textContent = txt;
      return;
    }
    el.classList.add("vf-odo");
    el.setAttribute("aria-label", txt);
    el.innerHTML = "";
    var chars = txt.split("");
    chars.forEach(function (ch, i) {
      var col = document.createElement("span");
      col.className = "vf-odo-col";
      col.setAttribute("aria-hidden", "true");
      var reel = document.createElement("span");
      reel.className = "vf-odo-reel";
      var loops = 2 + Math.min(i, 2);
      var target = Number(ch);
      for (var l = 0; l < loops; l++) {
        for (var d = 0; d <= 9; d++) {
          var s = document.createElement("span");
          s.textContent = String(d);
          reel.appendChild(s);
        }
      }
      for (var t = 0; t <= target; t++) {
        var e = document.createElement("span");
        e.textContent = String(t);
        reel.appendChild(e);
      }
      col.appendChild(reel);
      el.appendChild(col);
      reel.style.setProperty("--vf-end-y", "-" + (loops * 10 + target) + "em");
      reel.style.animationDelay = (i * 70) + "ms";
    });
  }

  /* ---------- Spotlight / Magnet 柔光 ---------- */
  function spotlight(el) {
    if (!el) return;
    el.classList.add("vf-spotlight");
    if (reduced()) return;
    if (el.dataset.vfSpot === "1") return;
    el.dataset.vfSpot = "1";
    el.addEventListener("pointermove", function (ev) {
      if (ev.pointerType === "touch") return;
      var r = el.getBoundingClientRect();
      if (!r.width || !r.height) return;
      el.style.setProperty("--vf-mx", ((ev.clientX - r.left) / r.width * 100).toFixed(1) + "%");
      el.style.setProperty("--vf-my", ((ev.clientY - r.top) / r.height * 100).toFixed(1) + "%");
    });
    el.addEventListener("pointerleave", function () {
      el.style.removeProperty("--vf-mx");
      el.style.removeProperty("--vf-my");
    });
  }

  /* ---------- Leaf Tabs 滑块 ---------- */
  function tabs(root) {
    if (!root) return;
    root.classList.add("vf-tabs");
    var g = root.querySelector(":scope > .vf-tab-glider");
    if (!g) {
      g = document.createElement("span");
      g.className = "vf-tab-glider";
      g.setAttribute("aria-hidden", "true");
      root.appendChild(g);
    }
    function move() {
      var active = root.querySelector(".tab-btn.active");
      if (!active) { g.style.opacity = "0"; return; }
      var rr = root.getBoundingClientRect();
      var ar = active.getBoundingClientRect();
      if (!ar.width || !ar.height) { g.style.opacity = "0"; return; }
      g.style.opacity = "1";
      g.style.width = ar.width + "px";
      g.style.height = ar.height + "px";
      g.style.transform = "translate(" + (ar.left - rr.left + root.scrollLeft) + "px, "
        + (ar.top - rr.top + root.scrollTop) + "px)";
    }
    if (root.dataset.vfTabsBound !== "1") {
      root.dataset.vfTabsBound = "1";
      root.addEventListener("click", function () { setTimeout(move, 0); });
      window.addEventListener("resize", function () { requestAnimationFrame(move); });
      if (window.ResizeObserver) {
        try { new ResizeObserver(function () { requestAnimationFrame(move); }).observe(root); } catch (e) {}
      }
      if (window.MutationObserver) {
        try {
          new MutationObserver(function () { requestAnimationFrame(move); })
            .observe(root, { subtree: true, attributes: true, attributeFilter: ["class"] });
        } catch (e) {}
      }
    }
    requestAnimationFrame(move);
    setTimeout(move, 80);
  }

  /* ---------- Copy Button ---------- */
  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text).then(function () { return true; }).catch(function () { return fallbackCopy(text); });
    }
    return Promise.resolve(fallbackCopy(text));
  }
  function fallbackCopy(text) {
    try {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.left = "-9999px";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      var ok = document.execCommand("copy");
      document.body.removeChild(ta);
      return !!ok;
    } catch (e) { return false; }
  }
  function bindCopy(btn, text, opts) {
    if (!btn) return;
    opts = opts || {};
    var original = btn.innerHTML;
    var timer = null;
    btn.addEventListener("click", function () {
      copyText(String(text == null ? "" : text)).then(function (ok) {
        if (!ok) {
          if (window.toast) toast("复制失败，请手动选择文本", "err");
          return;
        }
        btn.classList.add("vf-copied");
        var check = window.icon ? icon("check", 15) : "";
        btn.innerHTML = check + "<span>" + (opts.copiedLabel || "已复制") + "</span>";
        if (window.sfx) { try { sfx.play("tap"); } catch (e) {} }
        if (window.burstOn) { try { burstOn(btn); } catch (e) {} }
        if (typeof opts.onCopied === "function") { try { opts.onCopied(); } catch (e) {} }
        if (timer) clearTimeout(timer);
        timer = setTimeout(function () {
          btn.classList.remove("vf-copied");
          btn.innerHTML = original;
        }, 1500);
      });
    });
  }

  window.VocaMoments = {
    odometer: odometer,
    spotlight: spotlight,
    tabs: tabs,
    copyText: copyText,
    bindCopy: bindCopy,
    reducedMotion: reduced
  };
})();
