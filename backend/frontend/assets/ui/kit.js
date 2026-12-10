/* VocaFlash UI kit — builders + native dialog + live region + state.
   Classic script, global VF. No framework, no build step. */
(function () {
  "use strict";

  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  function el(tag, attrs, html) {
    const n = document.createElement(tag);
    Object.entries(attrs || {}).forEach(([k, v]) => {
      if (v == null || v === false) return;
      if (k === "class") n.className = v;
      else n.setAttribute(k, v === true ? "" : String(v));
    });
    if (html != null) n.innerHTML = html;
    return n;
  }

  const ui = {
    esc,
    button(label, opts) {
      const o = opts || {};
      const tag = o.href ? "a" : "button";
      const attrs = { class: "btn " + (o.variant ? "btn-" + o.variant : "") + (o.size ? " btn-" + o.size : "") };
      if (o.href) attrs.href = o.href; else attrs.type = "button";
      if (o.id) attrs.id = o.id;
      if (o.ariaLabel) attrs["aria-label"] = o.ariaLabel;
      if (o.disabled) attrs.disabled = "";
      return "<" + tag + " " + Object.entries(attrs).map(([k, v]) => k + '="' + esc(v) + '"').join(" ") + ">" + (o.icon || "") + "<span>" + esc(label) + "</span></" + tag + ">";
    },
    card(title, body, opts) {
      const o = opts || {};
      return '<section class="card card-pad ' + (o.class || "") + '">'
        + (title ? '<div class="card-title">' + esc(title) + "</div>" : "")
        + (body || "") + "</section>";
    },
    pill(text, kind) { return '<span class="pill ' + (kind || "faint") + '">' + esc(text) + "</span>"; },
    progress(value, max, label) {
      const v = Math.max(0, Math.min(100, Math.round((value / (max || 1)) * 100)));
      return '<div class="goal-bar" role="progressbar" aria-valuenow="' + value + '" aria-valuemin="0" aria-valuemax="' + max + '" aria-label="' + esc(label || "进度") + '">'
        + '<div class="goal-fill" style="width:' + v + '%"></div></div>';
    },
    state(kind, o) {
      o = o || {};
      const icon = { loading: "…", empty: "○", error: "!", complete: "✓" }[kind] || "•";
      return '<div class="c-state c-state--' + kind + ' card card-pad" role="' + (kind === "error" ? "alert" : "status") + '"'
        + (kind === "loading" ? ' aria-busy="true"' : "") + '>'
        + '<div class="c-state__icon" aria-hidden="true">' + icon + "</div>"
        + '<div class="c-state__title">' + esc(o.title || "") + "</div>"
        + (o.reason ? '<div class="c-state__reason">' + esc(o.reason) + "</div>" : "")
        + (o.action ? '<div class="mt12">' + o.action + "</div>" : "") + "</div>";
    },
  };

  const live = {
    say(text) {
      const node = document.getElementById("vfLive");
      if (!node) return;
      node.textContent = "";
      setTimeout(() => { node.textContent = String(text || ""); }, 30);
    },
  };

  function dialogRoot() {
    let d = document.getElementById("vfDialog");
    if (d) return d;
    d = el("dialog", { id: "vfDialog", class: "c-dialog" });
    d.innerHTML = '<form method="dialog" class="c-dialog__inner">'
      + '<h2 class="c-dialog__title" id="vfDialogTitle"></h2>'
      + '<div class="c-dialog__body" id="vfDialogBody"></div>'
      + '<div class="c-dialog__actions" id="vfDialogActions"></div></form>';
    document.body.appendChild(d);
    return d;
  }

  const dialog = {
    open(opts) {
      const o = opts || {};
      const d = dialogRoot();
      d.querySelector("#vfDialogTitle").textContent = o.title || "";
      d.querySelector("#vfDialogBody").innerHTML = o.body || "";
      const acts = d.querySelector("#vfDialogActions");
      acts.innerHTML = "";
      const opener = document.activeElement;
      const actions = o.actions || [{ label: "关闭", value: "close", variant: "secondary" }];
      actions.forEach((a, i) => {
        const b = el("button", { type: "button", class: "btn " + (a.variant ? "btn-" + a.variant : "") },
          esc(a.label || "确定"));
        b.onclick = () => {
          if (a.onClick) a.onClick();
          d.close(a.value || a.label || "close");
        };
        acts.appendChild(b);
        if (i === 0 && !o.focusDestructive) setTimeout(() => b.focus(), 0);
      });
      d.onclose = () => { if (opener && opener.focus) opener.focus(); };
      d.showModal();
      return d;
    },
    confirm(title, body, actions) {
      return new Promise((resolve) => {
        const d = dialog.open({
          title, body,
          actions: (actions || [{ label: "取消", value: "cancel", variant: "ghost" },
            { label: "确定", value: "ok", variant: "primary" }]).map((a) =>
            ({ ...a, onClick: () => resolve(a.value) })),
        });
        d.addEventListener("close", () => resolve(d.returnValue || "close"), { once: true });
      });
    },
  };

  const focus = {
    toHeading() {
      const h = document.querySelector("main h1, main .ws-greet");
      if (h) { h.setAttribute("tabindex", "-1"); h.focus(); }
    },
  };

  window.VF = { ui, live, dialog, focus, esc };

  // Add c-dialog styling once (kept here so pages need no extra stylesheet)
  const css = document.createElement("style");
  css.textContent = `
  .c-dialog{border:0;padding:0;background:transparent;max-width:min(94vw,40rem);width:100%;color:var(--color-text)}
  .c-dialog::backdrop{background:var(--scrim)}
  .c-dialog__inner{background:var(--color-surface-1);border:1px solid var(--color-border-strong);border-radius:var(--radius-lg);padding:var(--space-5);box-shadow:var(--shadow-pop)}
  .c-dialog__title{font-size:var(--fs-xl);margin:0 0 var(--space-3)}
  .c-dialog__body{color:var(--color-text-2);line-height:1.7}
  .c-dialog__actions{display:flex;gap:var(--space-2);justify-content:flex-end;margin-top:var(--space-5);flex-wrap:wrap}
  .c-state{text-align:center;padding:var(--space-6)}
  .c-state__icon{font-size:28px;line-height:1;color:var(--color-text-3);margin-bottom:var(--space-2)}
  .c-state__title{font-weight:600;font-size:var(--fs-lg)}
  .c-state__reason{color:var(--color-text-3);font-size:var(--fs-sm);margin-top:var(--space-1)}
  .c-state--error .c-state__icon{color:var(--color-danger)}
  .c-state--complete .c-state__icon{color:var(--color-ok)}
  `;
  document.head.appendChild(css);
})();
