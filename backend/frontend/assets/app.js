/* ============================================================
   VocaFlash 共享底座 — API 客户端 / SVG 图标库 / 音效 / 组件
   ADHD 设计：即时反馈 · 进度可见 · 布局稳定 · 零 emoji
   ============================================================ */
"use strict";
const API = "";   // 同源部署

/* ---------------- 皮肤系统（默认：机械工坊；保留海岛奶油/夜灯） ---------------- */
const THEMES = [
  { key: "workshop", name: "机械工坊", chip: "#e98c2d", bg: "#f2d7c0" },
  { key: "light",    name: "海岛奶油", chip: "#19c8b9", bg: "#f8f8f0" },
  { key: "dark",     name: "海岛夜灯", chip: "#64dfcd", bg: "#362e26" },
];
const THEME_KEYS = THEMES.map((t) => t.key);
const THEME_STORE = "vf_animal_theme";
const THEME_LEGACY_STORE = "vf_theme";
const THEME_MIGRATE_KEY = "vf_ui_blueprint_v1";
const theme = {
  get() {
    try {
      // 蓝图 v1 首次运行：把旧的默认海岛主题迁到新的默认机械工坊；之后尊重用户选择。
      if (!localStorage.getItem(THEME_MIGRATE_KEY)) {
        localStorage.setItem(THEME_MIGRATE_KEY, "1");
        localStorage.setItem(THEME_STORE, "workshop");
      }
      let k = localStorage.getItem(THEME_STORE);
      if (!k) {
        const old = localStorage.getItem(THEME_LEGACY_STORE);
        if (old) k = old === "dark" ? "dark" : "workshop";
      }
      return THEME_KEYS.indexOf(k) >= 0 ? k : "workshop";
    } catch (e) { return "workshop"; }
  },
  set(k) {
    if (THEME_KEYS.indexOf(k) < 0) k = "workshop";
    document.documentElement.dataset.theme = k;
    document.documentElement.dataset.animalTheme = k;
    try { localStorage.setItem(THEME_STORE, k); } catch (e) {}
    const m = document.querySelector('meta[name="theme-color"]');
    if (m) m.setAttribute("content", (THEMES.find((t) => t.key === k) || {}).bg || "#f2d7c0");
    if (window.VocaWorkshop) { window.VocaWorkshop.ensureScene(); window.VocaWorkshop.fillLevel(); }
  },
  name(k) { const t = THEMES.find((x) => x.key === (k || theme.get())); return t ? t.name : "机械工坊"; },
};
theme.set(theme.get());   // 立即应用


/* ---------------- SVG 图标库（Lucide 风格 stroke=currentColor） ---------------- */
const ICON_PATHS = {
  home: '<path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/>',
  layers: '<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/>',
  target: '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
  book: '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
  library: '<path d="m16 6 4 14"/><path d="M12 6v14"/><path d="M8 8v12"/><path d="M4 4v16"/>',
  rotate: '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>',
  mic: '<path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" x2="12" y1="19" y2="22"/>',
  flame: '<path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.072-2.143-.224-4.054 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.153.433-2.294 1-3a2.5 2.5 0 0 0 2.5 2.5z"/>',
  volume: '<polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/>',
  volumeOff: '<polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><line x1="22" x2="16" y1="9" y2="15"/><line x1="16" x2="22" y1="9" y2="15"/>',
  check: '<polyline points="20 6 9 17 4 12"/>',
  x: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
  chevL: '<path d="m15 18-6-6 6-6"/>',
  chevR: '<path d="m9 18 6-6-6-6"/>',
  chevD: '<path d="m6 9 6 6 6-6"/>',
  palette: '<path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.926 0 1.648-.746 1.648-1.688 0-.437-.18-.835-.437-1.125-.29-.289-.438-.652-.438-1.125a1.64 1.64 0 0 1 1.668-1.668h1.996c3.051 0 5.555-2.503 5.555-5.554C21.965 6.012 17.461 2 12 2z"/><circle cx="13.5" cy="6.5" r=".7" fill="currentColor" stroke="none"/><circle cx="17.5" cy="10.5" r=".7" fill="currentColor" stroke="none"/><circle cx="8.5" cy="7.5" r=".7" fill="currentColor" stroke="none"/><circle cx="6.5" cy="12.5" r=".7" fill="currentColor" stroke="none"/>',
  zap: '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>',
  clock: '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
  calendar: '<rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" x2="16" y1="2" y2="6"/><line x1="8" x2="8" y1="2" y2="6"/><line x1="3" x2="21" y1="10" y2="10"/>',
  bulb: '<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6"/><path d="M10 22h4"/>',
  award: '<circle cx="12" cy="8" r="6"/><path d="M15.477 12.89 17 22l-5-3-5 3 1.523-9.11"/>',
  camera: '<path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z"/><circle cx="12" cy="13" r="3"/>',
  scan: '<path d="M3 7V5a2 2 0 0 1 2-2h2"/><path d="M17 3h2a2 2 0 0 1 2 2v2"/><path d="M21 17v2a2 2 0 0 1-2 2h-2"/><path d="M7 21H5a2 2 0 0 1-2-2v-2"/><line x1="7" y1="12" x2="17" y2="12"/>',
  edit: '<path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z"/><path d="m15 5 4 4"/>',
  clipboard: '<rect x="8" y="2" width="8" height="4" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/>',
  compass: '<circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/>',
  grid: '<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/>',
  pencil: '<path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z"/><path d="m15 5 4 4"/>',
  trophy: '<path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"/><path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"/><path d="M4 22h16"/><path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22"/><path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22"/><path d="M18 2H6v7a6 6 0 0 0 12 0V2Z"/>',
  lock: '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
  flag: '<path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1Z"/><line x1="4" y1="22" x2="4" y2="15"/>',
  plus: '<path d="M5 12h14"/><path d="M12 5v14"/>',
  trash: '<path d="M3 6h18"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/><path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
  search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  refresh: '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
  play: '<polygon points="6 3 20 12 6 21 6 3"/>',
  stop: '<rect x="5" y="5" width="14" height="14" rx="2"/>',
  sparkles: '<path d="m12 3-1.912 5.813a2 2 0 0 1-1.275 1.275L3 12l5.813 1.912a2 2 0 0 1 1.275 1.275L12 21l1.912-5.813a2 2 0 0 1 1.275-1.275L21 12l-5.813-1.912a2 2 0 0 1-1.275-1.275L12 3Z"/>',
  trending: '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/>',
  grad: '<path d="M22 10v6M2 10l10-5 10 5-10 5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/>',
  headphones: '<path d="M3 14h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-7a9 9 0 0 1 18 0v7a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3"/>',
  arrowR: '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
  alert: '<circle cx="12" cy="12" r="10"/><line x1="12" x2="12" y1="8" y2="12"/><line x1="12" x2="12.01" y1="16" y2="16"/>',
  film: '<rect x="2" y="2" width="20" height="20" rx="2.18"/><path d="M7 2v20"/><path d="M17 2v20"/><path d="M2 12h20"/><path d="M2 7h5"/><path d="M2 17h5"/><path d="M17 17h5"/><path d="M17 7h5"/>',
  eye: '<path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/>',
  heart: '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>',
  shield: '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>',
  swords: '<polyline points="14.5 17.5 3 6 3 3 6 3 17.5 14.5"/><line x1="13" x2="19" y1="19" y2="13"/><line x1="16" x2="22" y1="16" y2="22"/><line x1="19" x2="21" y1="21" y2="19"/><polyline points="14.5 6.5 18 3 21 3 21 6 17.5 9.5"/><line x1="5" x2="9" y1="14" y2="18"/><line x1="7" x2="4" y1="17" y2="20"/><line x1="3" x2="5" y1="19" y2="21"/>',
  infinity: '<path d="M12 12c-2-2.67-4-4-6-4a4 4 0 0 0 0 8c2 0 4-1.33 6-4Zm0 0c2 2.67 4 4 6 4a4 4 0 0 0 0-8c-2 0-4 1.33-6 4Z"/>',
  repeat: '<path d="m17 2 4 4-4 4"/><path d="M3 11v-1a4 4 0 0 1 4-4h14"/><path d="m7 22-4-4 4-4"/><path d="M21 13v1a4 4 0 0 1-4 4H3"/>',
  star: '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>',
  moon: '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
  map: '<path d="m9 4-6 2v14l6-2 6 2 6-2V4l-6 2-6-2Z"/><path d="M9 4v14"/><path d="M15 6v14"/>',
  type: '<polyline points="4 7 4 4 20 4 20 7"/><line x1="9" x2="15" y1="20" y2="20"/><line x1="12" x2="12" y1="4" y2="20"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/>',
  link: '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
};
function icon(name, size) {
  const p = ICON_PATHS[name] || ICON_PATHS.alert;
  const s = size || 18;
  return '<svg class="ic" width="' + s + '" height="' + s + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + p + "</svg>";
}

/* ---------------- 工具 ---------------- */
function $(id) { return document.getElementById(id); }
function optKeys(opts) {
  // 选项按字母序显示，只保留 A-Z 单字母键（丢弃乱序/杂质键，避免选项错位）
  return Object.keys(opts || {}).filter((k) => /^[A-Z]$/i.test(k)).sort();
}

function esc(s) {
  if (window.VocaSecurity && window.VocaSecurity.escapeHtml) return window.VocaSecurity.escapeHtml(s);
  return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}
function safeUrl(u, fallback) {
  if (window.VocaSecurity && window.VocaSecurity.safeUrl) return window.VocaSecurity.safeUrl(u, fallback);
  return u || fallback || "#";
}
/* 音标净化(2026-10): 词库里有 628 个词存了多套音标变体（用 ; 分隔），
   直接渲染会显示成 /ə'gen; ə'geɪn/ 这种两个音标并排。这里只保留主音标：
   - 去掉 "for v." / "for adj." 这类词性说明前缀
   - 只取第一个分号前的变体
   - 去掉 " -sent" / " -ɪz" 这种省略式尾部 */
function mainPhonetic(p) {
  if (!p) return "";
  let s = String(p);
  s = s.replace(/for\s+(v|n|adj|adv|prep|conj|pron|vt|vi|a)\.\s*/gi, "");
  s = s.split(";")[0];
  s = s.replace(/\s+[-–—]\S+$/, "");
  return s.trim();
}
/* 名词可数性徽章(2026-09): C 可数 / U 不可数 / B 均可 */
function countBadge(c) {
  if (c === "C") return '<span class="cnt-badge c" title="可数名词(可加 a/an/复数)">可数</span>';
  if (c === "U") return '<span class="cnt-badge u" title="不可数名词(不加 a/an/复数)">不可数</span>';
  if (c === "B") return '<span class="cnt-badge b" title="可数/不可数均可(视词义)">可数·不可数</span>';
  return "";
}
/* 名词复数(2026-09): 可数/均可名词显示复数形式 */
function pluralBadge(p) {
  return p ? '<span class="plural-t" title="复数形式">复数 ' + esc(p) + "</span>" : "";
}
/* 一词多词性/兼类徽章(2026-09): nv名动 an形名 av形副 adj_v形动 na副名 pv介副 cv连介副 triple三词性 multi多词性 */
function multiclassBadge(m) {
  var M = {
    nv: ["名·动", "兼作名词与动词", "nv"],
    an: ["形·名", "兼作形容词与名词", "an"],
    av: ["形·副", "兼作形容词与副词(同形副词)", "av"],
    adj_v: ["形·动", "兼作形容词与动词", "adjv"],
    na: ["副·名", "兼作副词与名词", "na"],
    pv: ["介·副", "兼作介词与副词(小品词)", "pv"],
    cv: ["连·介/副", "连词兼介词/副词", "cv"],
    triple: ["三词性", "兼作三种词性", "triple"],
    multi: ["多词性", "四种及以上词性", "multi"]
  };
  var t = M[m];
  return t ? '<span class="mc-badge ' + t[2] + '" title="' + t[1] + '">' + t[0] + "</span>" : "";
}
/* 兼类词单词文字颜色 class(2026-09): 返回 "mc-w-nv" 等, 无标注返回空串 */
function mcWordClass(m) {
  return m ? "mc-w-" + (m === "adj_v" ? "adjv" : m) : "";
}
/* 例句句子成分着色(2026-09): en 拆词 span, 每词按角色加色类(S 主/V 谓/O 宾/P 表/Z 修饰);
   无 roles 或长度失配 → 原样转义(不上色, 防错位)。全站例句渲染共用。 */
function coloredWords(en, roles, hlWord) {
  const wl = String(en || "").trim().split(/\s+/).filter(Boolean);
  if (wl.length < 2 || !Array.isArray(roles) || roles.length !== wl.length) return esc(en);
  const hl = String(hlWord || "").toLowerCase().replace(/[^a-z'’-]/g, "");
  return wl.map((w, i) => {
    const n = w.toLowerCase().replace(/[^a-z'’-]/g, "");
    const hlx = hl && n === hl ? " cw-hl" : "";
    const r = "ro-" + (roles[i] || "Z");
    return '<span class="cw ' + r + hlx + '">' + esc(w) + "</span>";
  }).join(" ");
}
function fmtDur(sec) {
  sec = Math.round(sec || 0);
  if (sec < 60) return sec + " 秒";
  const m = Math.floor(sec / 60), s = sec % 60;
  return m + " 分 " + s + " 秒";
}
const store = {
  get(k, dft) { try { const v = localStorage.getItem("vf_" + k); return v === null ? dft : v; } catch (e) { return dft; } },
  set(k, v) { try { localStorage.setItem("vf_" + k, String(v)); } catch (e) {} },
};

/* ---------------- HTTP ---------------- */
async function _req(method, path, body, isForm) {
  // 请求超时 + GET 自动重试：服务重启/浏览器复用失效的 keep-alive 连接时，
  // 旧实现要挂 30 秒才报“请求超时”；现在 8 秒超时并换新连接重试 2 次。
  const isGet = method === "GET" || method === "HEAD";
  const timeoutMs = isGet ? 8000 : 30000;
  let r;
  let lastErr;
  for (let attempt = 0; attempt < (isGet ? 3 : 1); attempt++) {
    const opt = { method, headers: {}, cache: "no-store" };
    if (body && !isForm) { opt.headers["Content-Type"] = "application/json"; opt.body = JSON.stringify(body); }
    if (body && isForm) { opt.body = body; }
    const ctl = (typeof AbortController !== "undefined") ? new AbortController() : null;
    const timer = ctl ? setTimeout(() => ctl.abort(), timeoutMs) : null;
    if (ctl) opt.signal = ctl.signal;
    try {
      r = await fetch(API + path, opt);
      lastErr = null;
      break;
    } catch (e) {
      lastErr = e;
      if (attempt < (isGet ? 2 : 0)) {
        await new Promise((res) => setTimeout(res, 350 * (attempt + 1)));
        continue;
      }
      if (e && e.name === "AbortError") throw new Error("请求超时，请重试");
      throw new Error("网络连接失败，请重试");
    } finally {
      if (timer) clearTimeout(timer);
    }
  }
  if (!r) {
    if (lastErr && lastErr.name === "AbortError") throw new Error("请求超时，请重试");
    throw new Error("网络连接失败，请重试");
  }
  let d = {};
  try { d = await r.json(); } catch (e) { d = {}; }
  if (r.status === 423) {
    const msg = (d && d.detail) || "每周测评已逾期，请先完成每周测评";
    if (window.toast) toast(msg, "gold");
    if (!location.pathname.startsWith("/weekly") && path.indexOf("/weekly") !== 0) {
      setTimeout(() => { location.href = "/weekly"; }, 600);
    }
    throw new Error(msg);
  }
  if (!r.ok) throw new Error((d && d.detail) || ("请求失败 HTTP " + r.status));
  return d;
}
const apiGet = (p) => _req("GET", p);
const apiPost = (p, b) => _req("POST", p, b || {});
const apiDel = (p) => _req("DELETE", p);
const apiPatch = (p, b) => _req("PATCH", p, b || {});
const apiUpload = (p, fd) => _req("POST", p, fd, true);

/* ---------------- Toast（即时反馈） ---------------- */
function toast(msg, type, ms, action) {
  let root = $("toastRoot");
  if (!root) { root = document.createElement("div"); root.id = "toastRoot"; document.body.appendChild(root); }
  root.setAttribute("role", "status");
  root.setAttribute("aria-live", type === "err" ? "assertive" : "polite");
  root.setAttribute("aria-atomic", "true");
  const t = document.createElement("div");
  t.className = "toast " + (type || "");
  const ic = type === "ok" ? "check" : type === "err" ? "alert" : type === "gold" ? "flame" : "bulb";
  t.innerHTML = icon(ic, 16) + "<span>" + esc(msg) + "</span>";
  if (action && action.label) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "toast-act";
    b.textContent = action.label;
    b.onclick = (ev) => {
      ev.stopPropagation();
      try { if (typeof action.onClick === "function") action.onClick(); } catch (e) {}
      t.classList.add("out"); setTimeout(() => t.remove(), 320);
    };
    t.appendChild(b);
  }
  root.appendChild(t);
  const life = ms || (action && action.label ? 5000 : 2400);
  setTimeout(() => { t.classList.add("out"); setTimeout(() => t.remove(), 320); }, life);
}

/* ---------------- 音效（WebAudio 合成，默认关，可开关） ---------------- */
const sfx = {
  _ctx: null,
  get on() { return store.get("sfx", "0") === "1"; },
  toggle() { store.set("sfx", this.on ? "0" : "1"); if (this.on) this.play("tap"); return this.on; },
  _beep(freq, delay, dur, type, vol) {
    try {
      if (!this._ctx) this._ctx = new (window.AudioContext || window.webkitAudioContext)();
      const ctx = this._ctx, o = ctx.createOscillator(), g = ctx.createGain();
      o.type = type || "sine"; o.frequency.value = freq;
      const t = ctx.currentTime + delay;
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(vol || 0.055, t + 0.015);
      g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
      o.connect(g); g.connect(ctx.destination);
      o.start(t); o.stop(t + dur + 0.02);
    } catch (e) {}
  },
  play(name) {
    if (!this.on) return;
    if (name === "correct") { this._beep(523, 0, 0.12); this._beep(784, 0.09, 0.18); }
    else if (name === "wrong") { this._beep(220, 0, 0.2, "triangle", 0.05); }
    else if (name === "flip") { this._beep(660, 0, 0.06, "sine", 0.03); }
    else if (name === "tap") { this._beep(740, 0, 0.05, "sine", 0.03); }
    else if (name === "complete") { [523, 659, 784, 1047].forEach((f, i) => this._beep(f, i * 0.1, 0.22)); }
    else if (name === "levelup") { [440, 554, 659].forEach((f, i) => this._beep(f, i * 0.07, 0.14)); }
    else if (name === "hit") { this._beep(740, 0, 0.07, "square", 0.035); this._beep(988, 0.05, 0.09, "square", 0.03); }
    else if (name === "kill") { this._beep(660, 0, 0.08); this._beep(523, 0.06, 0.1); this._beep(392, 0.12, 0.16); }
    else if (name === "hurt") { this._beep(180, 0, 0.22, "sawtooth", 0.05); this._beep(130, 0.08, 0.26, "sawtooth", 0.04); }
    else if (name === "shield") { this._beep(1047, 0, 0.07); this._beep(1568, 0.06, 0.12); }
    else if (name === "buff") { [660, 880, 1100].forEach((f, i) => this._beep(f, i * 0.06, 0.13)); }
    else if (name === "boss") { this._beep(140, 0, 0.35, "sawtooth", 0.06); this._beep(110, 0.16, 0.4, "sawtooth", 0.05); }
    else if (name === "victory") { [523, 659, 784, 1047, 1319].forEach((f, i) => this._beep(f, i * 0.11, 0.28)); }
    else if (name === "defeat") { [392, 330, 262].forEach((f, i) => this._beep(f, i * 0.16, 0.3)); }
  },
};

/* ---------------- 单词发音（共享 Audio 单例） ---------------- */
let __audio = null;
function fallbackSpeak(text, opts) {
  // 网络 TTS 失败/离线时的兜底：浏览器自带英文语音（一定能读）
  opts = opts || {};
  try {
    if (__audio) { try { __audio.pause(); } catch (e) {} }
    if (!window.speechSynthesis) { toast("音频加载失败，请稍后再试", "err"); return; }
    const u = new SpeechSynthesisUtterance(text);
    u.lang = "en-US";
    const r = parseFloat(String(opts.rate || "+0%").replace(/[^0-9.]/g, "")) || 0;
    u.rate = Math.max(0.5, 1 + r / 100);
    const vs = window.speechSynthesis.getVoices();
    const en = vs.find((v) => v.lang && v.lang.toLowerCase().indexOf("en") === 0);
    if (en) u.voice = en;
    if (typeof opts.onEnd === "function") { u.onend = () => { try { opts.onEnd(); } catch (e) {} }; }
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(u);
  } catch (e) { toast("音频加载失败，请稍后再试", "err"); }
}
function speak(text, opts) {
  if (!text) return;
  opts = opts || {};
  if (__audio) { try { __audio.pause(); } catch (e) {} }
  const url = audioUrl(text, opts);
  __audio = new Audio(url);
  __audio.preload = "auto";
  wireAudio(__audio);
  resumeAudio();
  if (typeof opts.onEnd === "function") {
    __audio.onended = () => { try { opts.onEnd(); } catch (e) {} };
  }
  let _fell = false;
  const doFallback = () => {
    if (_fell) return;
    _fell = true;
    // 只保留一个声音：切到浏览器语音前，彻底停掉/中止服务端音频，避免两路声音重叠
    try {
      if (__audio) {
        __audio.onended = null; __audio.onerror = null; __audio.onplaying = null;
        __audio.pause(); __audio.removeAttribute("src"); __audio.load();
      }
    } catch (e) {}
    fallbackSpeak(text, opts);
  };
  __audio.onerror = () => { doFallback(); };   // 502/网络失败 → 立即本地语音（不再干等）
  __audio.onplaying = () => { clearTimeout(_guard); };
  // 1.2 秒内还没出声（缓存未命中/网络抖动）→ 立刻切浏览器语音，只响一个声音
  const _guard = setTimeout(() => {
    if (!_fell && (!__audio || __audio.currentTime === 0.0)) doFallback();
  }, 1200);
  const tryPlay = (attempt) => {
    if (!__audio) return;
    __audio.play().then(() => { clearTimeout(_guard); }).catch(() => {
      if (attempt < 2) {
        setTimeout(() => { try { __audio.load(); } catch (e) {} tryPlay(attempt + 1); }, 500);
      } else {
        clearTimeout(_guard);
        doFallback();
      }
    });
  };
  tryPlay(0);
}
/* 后台预合成一批发音（页面加载时调用，点听零延迟） */
function audioUrl(text, opts) {
  opts = opts || {};
  const voice = opts.voice || store.get("voice", "en-US-JennyNeural");
  const rate = opts.rate || "+0%";
  return API + "/api/speech/audio?word=" + encodeURIComponent(text)
    + "&voice=" + encodeURIComponent(voice) + "&rate=" + encodeURIComponent(rate);
}
/* 让浏览器提前把音频拉进缓存(与后端合成并行), 播放时不再等网络 */
const __pre = [];
function preloadAudio(text, opts) {
  if (!text) return;
  try {
    const a = new Audio();
    a.preload = "auto";
    a.src = audioUrl(text, opts);
    a.load();
    __pre.push(a);
    if (__pre.length > 24) { const old = __pre.shift(); try { old.src = ""; } catch (e) {} }
  } catch (e) {}
}
function warmTts(texts) {
  const arr = (texts || []).filter((t) => t && typeof t === "string" && t.trim());
  if (!arr.length) return;
  // 同时做两件事: ① 后端合成 ② 浏览器预下载(合成完成后立刻可播, 避免"渲染完才请求"的 1 个 RTT)
  arr.slice(0, 8).forEach((t) => preloadAudio(t));
  apiPost("/api/speech/warm", { texts: arr.slice(0, 60) }).catch(() => {});
}
/* 音频统一响度：WebAudio 动态压限，让单词/句子等不同来源听感音量一致 */
let __actx = null, __master = null;
function audioMaster() {
  if (__master) return __master;
  try {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return null;
    __actx = new Ctx();
    const comp = __actx.createDynamicsCompressor();
    comp.threshold.value = -18;
    comp.knee.value = 24;
    comp.ratio.value = 10;
    comp.attack.value = 0.004;
    comp.release.value = 0.28;
    const gain = __actx.createGain();
    gain.gain.value = 0.95;
    comp.connect(gain);
    gain.connect(__actx.destination);
    __master = comp;
  } catch (e) { __master = null; }
  return __master;
}
function wireAudio(el) {
  // 空操作：不再把播放元素挂进 WebAudio 图（createMediaElementSource 在 Chromium 上
  // 会让音频元素延迟/卡住，是"点击 4-5 秒才出声 / 加载失败"的已知根因）。
  // 音量统一已由源头保证：TTS 归一化 -20dB，无需前端压限。
}
function resumeAudio() {
  const master = audioMaster();
  if (master && __actx && __actx.state === "suspended") { try { __actx.resume(); } catch (e) {} }
}
/* 播放音频 URL：带重试；TTS 服务失败时自动降级浏览器离线语音兜底（wordText 为朗读文本） */
function playAudio(url, wordText, opts) {
  opts = opts || {};
  if (!url) { if (wordText) { speak(wordText, opts); } else { toast("音频加载失败，稍后再试", "err"); } return; }
  const a = new Audio(API + url);
  wireAudio(a);
  resumeAudio();
  if (opts.slow) a.playbackRate = 0.72;
  let _pfell = false;
  const pFallback = () => { if (!_pfell) { _pfell = true; if (wordText) { fallbackSpeak(wordText, opts); } else { toast("音频加载失败，稍后再试", "err"); } } };
  a.onerror = () => { pFallback(); };   // 502/网络失败 → 立即本地语音
  const tryPlay = (attempt) => {
    a.play().catch(() => {
      if (attempt < 2) {
        setTimeout(() => { try { a.load(); } catch (e) {} tryPlay(attempt + 1); }, 450);
      } else {
        pFallback();
      }
    });
  };
  tryPlay(0);
}
// 预加载声音列表（让 speechSynthesis 有可用英文声音）
try { if (window.speechSynthesis && window.speechSynthesis.getVoices) { window.speechSynthesis.getVoices(); } } catch (e) {}

/* ---------------- 导航（顶栏 + 手机底栏 + 连胜 + 音效开关） ---------------- */
/* ADHD 规范：主导航 ≤7 项 → 6 项；词库并入背单词页内入口、发音并入教程页内入口（页面保留可直达） */
const NAV_ITEMS = [
  { key: "home", href: "/", label: "首页", ic: "home" },
  { key: "study", href: "/study", label: "标准学习", ic: "layers" },
  { key: "vocab", href: "/vocab", label: "词汇图鉴", ic: "library" },
  { key: "ability", href: "/#wsAbility", label: "能力工坊", ic: "compass" },
  { key: "practice", href: "/practice", label: "专项训练", ic: "target" },
  { key: "tutorials", href: "/tutorials", label: "语法教程", ic: "book" },
  { key: "essay", href: "/essay", label: "作文工作台", ic: "pencil" },
  { key: "weekly", href: "/weekly", label: "每周竞技场", ic: "trophy" },
  { key: "wrongs", href: "/wrongs", label: "错题档案", ic: "rotate" },
  { key: "history", href: "/history", label: "学习记录", ic: "clock" },
];
const NAV_MOBILE = ["home", "study", "vocab", "practice"];
/* 被合并页面对应的导航高亮归属 */
const NAV_ALIAS = { pronounce: "tutorials" };

/* 每个功能页顶部的「秒懂导语」（ADHD：先告诉你为什么 + 要多久） */
  function mountGuide(key) { return; }
function mountNav(active) {
  const root = $("navRoot");
  if (!root) return;
  active = NAV_ALIAS[active] || active;
  let links = "";
  NAV_ITEMS.forEach((n) => {
    links += '<a class="ws-navlink' + (n.key === active ? " active" : "") + '"'
      + (n.key === active ? ' aria-current="page"' : "") + ' href="' + esc(n.href) + '">'
      + icon(n.ic, 18) + "<span>" + esc(n.label) + "</span></a>";
  });
  let mlinks = "";
  NAV_MOBILE.forEach((k) => {
    const n = NAV_ITEMS.find((x) => x.key === k); if (!n) return;
    mlinks += '<a href="' + esc(n.href) + '" class="' + (n.key === active ? "active" : "") + '"'
      + (n.key === active ? ' aria-current="page"' : "") + '>'
      + icon(n.ic, 22) + "<span>" + esc(n.label) + "</span></a>";
  });
  const more = NAV_ITEMS.map((n) => '<a href="' + esc(n.href) + '" class="' + (n.key === active ? "active" : "") + '">'
    + icon(n.ic, 20) + "<span>" + esc(n.label) + "</span></a>").join("")
    + '<a href="/pronounce"' + (active === "tutorials" ? "" : "") + '>' + icon("mic", 20) + "<span>发音挑战</span></a>"
    + '<button type="button" data-theme-open>' + icon("palette", 20) + "<span>设置与主题</span></button>";
  root.innerHTML =
    '<aside class="ws-sidebar" aria-label="侧边导航">'
    + '<a class="ws-brand" href="/"><img src="/static/assets/art/mascot/mascot-avatar.png" alt="" width="64" height="64"><span>VocaFlash</span></a>'
    + '<nav class="ws-nav" aria-label="主导航">' + links + '</nav>'
    + '<div class="ws-side-foot"><button type="button" class="ws-side-settings" data-theme-open>' + icon("palette", 18) + '<span>设置与主题</span></button></div>'
    + '</aside>'
    + '<header class="ws-topbar"><div class="ws-top-right">'
    + '<div class="ws-level" id="wsLevelPill" title="学习等级">'
    + '<span class="ws-level-ico">' + icon("award", 15) + '</span>'
    + '<span class="ws-level-txt" id="wsLevelTxt">Lv.–</span>'
    + '<span class="ws-level-bar" aria-hidden="true"><i id="wsLevelBar"></i></span></div>'
    + '<span class="streak-pill" id="navStreak" title="连续打卡天数">' + icon("flame", 14) + '<span class="num" id="navStreakNum">–</span></span>'
    + '<button class="icon-btn" id="themeBtn" title="设置与主题" aria-label="设置与主题">' + icon("palette", 17) + '</button>'
    + '<button class="icon-btn" id="sfxBtn" title="音效开关" aria-label="音效开关">' + icon(sfx.on ? "volume" : "volumeOff", 17) + '</button>'
    + '</div></header>'
    + '<nav class="ws-bnav" aria-label="移动端导航">' + mlinks
    + '<button type="button" id="wsMoreBtn" aria-haspopup="true" aria-expanded="false" aria-controls="wsMoreSheet">' + icon("grid", 22) + "<span>更多</span></button></nav>"
    + '<div class="ws-more-sheet" id="wsMoreSheet" role="menu" aria-label="全部功能">' + more + '</div>';
  document.body.classList.add("ws-shell");
  if (!$("toastRoot")) {
    const tr = document.createElement("div");
    tr.id = "toastRoot";
    tr.setAttribute("role", "status");
    tr.setAttribute("aria-live", "polite");
    tr.setAttribute("aria-atomic", "true");
    document.body.appendChild(tr);
  }
  $("sfxBtn").onclick = () => {
    const on = sfx.toggle();
    $("sfxBtn").innerHTML = icon(on ? "volume" : "volumeOff", 17);
    $("sfxBtn").classList.toggle("on", on);
    toast(on ? "音效已开启" : "音效已关闭", "");
  };
  $("sfxBtn").classList.toggle("on", sfx.on);
  $("themeBtn").onclick = () => openThemePicker();
  document.querySelectorAll("[data-theme-open]").forEach((b) => { b.onclick = () => openThemePicker(); });
  apiGet("/api/stats/streak").then((d) => {
    const el = $("navStreakNum");
    if (el) el.textContent = d.streak_days;
  }).catch(() => {});
  if (window.VocaWorkshop) { window.VocaWorkshop.fillLevel(); }
}

/* ---------------- 专注模式：学习会话中隐藏导航（ADHD 单屏单任务） ---------------- */
function focusMode(on) {
  document.body.classList.toggle("focus", !!on);
}
/* ---------------- 会话进度存档（中断后续接：localStorage，默认 24h 有效） ---------------- */
function progressSave(key, obj) {
  try { store.set("prog_" + key, JSON.stringify(Object.assign({}, obj, { ts: Date.now() }))); } catch (e) {}
}
function progressLoad(key, maxAgeH) {
  try {
    const v = JSON.parse(store.get("prog_" + key, "null"));
    if (!v || !v.ts) return null;
    if (Date.now() - v.ts > (maxAgeH || 24) * 3600000) return null;
    return v;
  } catch (e) { return null; }
}
function progressClear(key) { store.set("prog_" + key, ""); }
/* 推荐条：每页顶部一个可执行的「下一步」（金色，唯一行动点） */
function recBarHTML(text, btnLabel, id) {
  return '<div class="rec-bar card"><span class="q-ic tone-gold">' + icon("zap", 17) + "</span>"
    + '<span class="grow rb-t">' + text + "</span>"
    + '<button class="btn btn-primary" id="' + id + '">' + icon("play", 14) + esc(btnLabel) + "</button></div>";
}

/* ---------------- 组件 ---------------- */
/* 进度环：pct 0-100 */
function ringSVG(pct, size, subLabel, color) {
  size = size || 120;
  const stroke = 9, r = (size - stroke) / 2, c = 2 * Math.PI * r;
  const off = c * (1 - Math.max(0, Math.min(100, pct)) / 100);
  const col = color || "var(--accent)";
  return '<span class="ring-wrap" style="width:' + size + "px;height:" + size + 'px">'
    + '<svg width="' + size + '" height="' + size + '">'
    + '<circle cx="' + size / 2 + '" cy="' + size / 2 + '" r="' + r + '" fill="none" stroke="var(--panel-3)" stroke-width="' + stroke + '"/>'
    + '<circle class="ring-fg" cx="' + size / 2 + '" cy="' + size / 2 + '" r="' + r + '" fill="none" stroke="' + col + '" stroke-width="' + stroke
    + '" stroke-linecap="round" stroke-dasharray="' + c.toFixed(1) + '" stroke-dashoffset="' + off.toFixed(1)
    + '" transform="rotate(-90 ' + size / 2 + " " + size / 2 + ')"/></svg>'
    + '<span class="ring-label"><span class="ring-num num">' + Math.round(pct) + '%</span>'
    + (subLabel ? '<br><span class="ring-sub">' + esc(subLabel) + "</span>" : "")
    + "</span></span>";
}
function emptyState(ic, title, sub) {
  return '<div class="empty">' + icon(ic, 44)
    + '<div class="e-title">' + esc(title) + "</div>"
    + '<div class="e-sub">' + esc(sub || "") + "</div></div>";
}
/* 庆祝粒子（短暂、克制） */
function burst(x, y) {
  if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const colors = ["#e8a838", "#4ade80", "#7fb2d9", "#fbbf24"];
  for (let i = 0; i < 14; i++) {
    const p = document.createElement("i");
    p.className = "particle";
    const a = (Math.PI * 2 * i) / 14 + Math.random() * 0.5;
    const d = 60 + Math.random() * 70;
    p.style.setProperty("--dx", Math.cos(a) * d + "px");
    p.style.setProperty("--dy", Math.sin(a) * d - 30 + "px");
    p.style.left = x + "px"; p.style.top = y + "px";
    p.style.background = colors[i % colors.length];
    document.body.appendChild(p);
    setTimeout(() => p.remove(), 950);
  }
}
function burstOn(el) {
  if (!el) return;
  const r = el.getBoundingClientRect();
  burst(r.left + r.width / 2, r.top + r.height / 2);
}
/* 数字滚动动画（即时反馈 + 成就感） */
function countUp(el, target, ms, suffix) {
  if (!el) return;
  const t0 = performance.now(), dur = ms || 700;
  function tick(t) {
    const k = Math.min(1, (t - t0) / dur);
    const eased = 1 - Math.pow(1 - k, 3);
    el.textContent = Math.round(target * eased) + (suffix || "");
    if (k < 1) requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}
/* 倒计时文案 */
function daysLeft(dateStr) {
  const today = new Date(); today.setHours(0, 0, 0, 0);
  const d = new Date(dateStr + "T00:00:00");
  return Math.round((d - today) / 86400000);
}
/* 页面骨架 */
function skeletonCards(n, h) {
  let s = "";
  for (let i = 0; i < (n || 3); i++) s += '<div class="sk" style="height:' + (h || 90) + 'px"></div>';
  return '<div class="grid" role="status" aria-label="正在加载" aria-busy="true">' + s + "</div>";
}

/* ============================================================
   学习教练 COACH：人话激励层（多邻国即时鼓励 × 刘晓艳式接地气）
   铁律：只燃不辱——绝不复刻“英语老师式”的羞辱与否定
   ============================================================ */
const COACH = (() => {
  const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];
  return {
    /* 完成一组 */
    done: () => pick([
      "这组啃完了。46 到 146，就是一天天这么啃出来的。",
      "漂亮，收工。明天同一时间，复习自动等你。",
      "今天的量到位了。记住：你是要上岸的人。",
      "搞定一组，离 146 又近一步。别停，但可以歇。",
    ]),
    /* 答错（不羞辱，收进错题本再战） */
    wrong: () => pick([
      "错就对了——真题里错一次，考场上就少错一次。",
      "这题收进错题本了，明天它还会来找你，多打几次就熟了。",
      "错了才知道哪儿不会，这正是进步的地图。",
      "没关系，这题先混个脸熟，下一轮见真章。",
    ]),
    /* 连错两次以上（盲区信号，降速弄懂） */
    retry: () => pick([
      "连着错是正常的，说明这儿真是盲区。放慢，先把这题弄懂再走。",
      "连续卡壳 = 找到宝藏了。弄懂它，你的分就加在这。",
    ]),
    /* 连胜 */
    streak: (n) => pick([
      "连对 " + n + " 个，手感烫手，继续。",
      "连对 " + n + " 个，脑子在线，稳住。",
    ]),
    /* 开始前 */
    start: () => pick([
      "别想太多，点一下就是赢。",
      "开工。这几步走完，今天就没白过。",
      "先把这组干掉，其他的等会儿再说。",
    ]),
    /* 今日全部完成 */
    allDone: () => pick([
      "今天的任务全清了。去玩吧，明天见。",
      "全部搞定，今天完美收工。火别灭在明天。",
    ]),
  };
})();

/* ============================================================
   统计保鲜：浏览器「返回/前进」会用缓存恢复旧页面，
   导致复习数/今日任务等数字停留在打开时——恢复自缓存时强制刷新
   ============================================================ */
window.addEventListener("pageshow", (e) => {
  if (e.persisted) location.reload();
});

/* ============================================================
   题目生词：点词即查 + 一键入生词本（Siphon/扇贝式轻交互）
   ============================================================ */
const WL_STOP = new Set(("a an the and or but if then else when while for nor so yet both either neither not only just also too very much many more most little few less least some any no none all each every of in on at by to from with without about into through during before after above below between among is are was were be been being am do does did done doing have has had having will would shall should can could may might must need i you he she it we they them him her his its our your their my me us this that these those there here where who whom whose which what why how as like than then so such same up down out off over under again once further because although though while whereas not no nor never").split(" "));

/* 把英文词包成可点击 span；text 是原始文本（内部先转义）；alreadyEsc=true 表示传入已是转义文本 */
function linkWords(text, alreadyEsc) {
  const s = alreadyEsc ? String(text == null ? "" : text) : esc(text == null ? "" : text);
  // 按 HTML 标签切段，只给「标签外」的纯文本加词链接 ——
  // 否则会把 <span class="passage-blank"> 这类标签里的 span/class 也包一层，
  // 导致闭合标签被破坏、页面直接漏出 HTML 源码（2026-11-25 选词填空答题页）。
  return s.split(/(<[^>]*>)/).map((seg) => {
    if (!seg || seg.charAt(0) === "<") return seg;
    // (?<!&) 跳过 HTML 实体(如 &quot; &amp;)里的词，避免把 quot/amp 当单词包进 span 破坏实体
    return seg.replace(/(?<!&)\b([A-Za-z][A-Za-z''\u2019-]{1,})\b/g, (m, w) => {
      const lw = w.toLowerCase().replace(/['\u2019-]/g, "");
      if (lw.length < 3) return m;
      if (/^[A-Z]{2,}$/.test(w)) return m;          // 全大写缩写不点
      if (WL_STOP.has(lw)) return m;                 // 停用词不点
      return '<span class="wl" data-w="' + w.replace(/"/g, "&quot;") + '">' + m + "</span>";
    });
  }).join("");
}

function openWordCard(word, sentence) {
  const w = (word || "").replace(/['\u2019-]/g, "");
  if (!w) return;
  document.querySelectorAll(".modal-mask").forEach((m) => m.remove());  // \u4e00\u6b21\u53ea\u5f00\u4e00\u4e2a\u67e5\u8bcd\u5361
  apiGet("/api/words/lookup?word=" + encodeURIComponent(w)).then((d) => {
    const mask = document.createElement("div");
    mask.className = "modal-mask";
    const found = d.found;
    const meaning = (d.meaning || (found ? "" : "（未收录，收藏后自动补义）"));
    const collected = d.collected;
    const baseWord = d.word || w;
    const isForm = d.original && d.original.toLowerCase() !== baseWord.toLowerCase();
    mask.innerHTML = '<div class="modal" style="max-width:520px"><div class="flex-between mb12">'
      + '<div><b class="wl-title">' + esc(baseWord) + (d.phonetic ? ' <span class="fs12 faint">' + esc(mainPhonetic(d.phonetic)) + "</span>" : "") + "</b>"
      + (isForm ? '<div class="fs12 faint mt2">\u4f60\u70b9\u7684\u662f <b>' + esc(d.original) + "</b>\uff0c\u662f\u539f\u5f62 <b>" + esc(baseWord) + "</b> \u7684\u53d8\u5f62</div>" : "")
      + "</div>"
      + '<button class="icon-btn" id="wcClose">' + icon("x", 16) + "</button></div>" 
      + '<div class="btn-row" style="margin:0 0 12px;gap:8px">'
      + '<button class="btn btn-ghost mini" id="wcSpeak">' + icon("volume", 14) + "发音</button>"
      + (d.exam_freq ? '<span class="pill red">真题出现 ' + d.exam_freq + " 次</span>" : "")
      + (d.in_library ? "" : '<span class="pill gold">超纲词</span>')
      + "</div>"
      + (meaning ? '<div class="wl-meaning">' + esc(meaning) + countBadge(d.countability) + pluralBadge(d.plural) + multiclassBadge(d.multiclass) + "</div>" : "")
      + ((d.phrases && d.phrases.length) ? '<div class="wl-coll mt10"><div class="fs12 dim mb6" style="display:flex;align-items:center;gap:5px">'
          + icon("layers", 12) + "常考搭配" + (d.phrases.some((x) => x.src === "真题") ? ' <span class="pill red" style="padding:0 6px;font-size:10px">含真题高频</span>' : "") + "</div>"
          + d.phrases.map((x) => '<div class="wl-coll-item' + (x.src === "真题" ? " wz" : "") + '"><span class="wl-ph">' + esc(x.p) + "</span>"
            + (x.src === "真题" ? '<span class="pill red" style="padding:0 5px;font-size:9px">真题</span>' : "")
            + '<span class="wl-m">' + esc(x.m) + "</span></div>").join("") + "</div>" : "")
      + (d.example ? '<div class="wl-ex mt8"><div class="fs12 dim">' + esc(d.example) + "</div>"
          + (d.example_cn ? '<div class="fs12 faint mt2">' + esc(d.example_cn) + "</div>" : "") + "</div>" : "")
      + (sentence ? '<div class="fs12 faint mt10" style="line-height:1.6;border-top:1px solid var(--border);padding-top:8px">来自原句：<span style="color:var(--dim)">' + esc(sentence) + "</span></div>" : "")
      + '<button class="btn ' + (collected ? "btn-ghost" : "btn-primary") + ' w-full mt14" id="wcCollect" ' + (collected ? "disabled" : "") + ">"
      + (collected ? icon("check", 15) + " 已在复习队列/生词本" : icon("plus", 15) + " 加入生词本（明天起复习）")
      + "</button></div>";
    document.body.appendChild(mask);
    mask.onclick = (e) => { if (e.target === mask) mask.remove(); };
    mask.querySelector("#wcClose").onclick = () => mask.remove();
    mask.querySelector("#wcSpeak").onclick = () => speak(w);
    const btn = mask.querySelector("#wcCollect");
    if (!collected) btn.onclick = async () => {
      btn.disabled = true;
      try {
        const r = await apiPost("/api/words/collect", { word: w, sentence: (sentence || "").slice(0, 120), source: "题目生词" });
        btn.classList.remove("btn-primary"); btn.classList.add("btn-ghost");
        btn.innerHTML = icon("check", 15) + " " + (r.status || "已加入");
        toast(r.status || "已加入", "ok");
        sfx && sfx.play && sfx.play("complete");
      } catch (e) { btn.disabled = false; toast(e.message, "err"); }
    };
  }).catch((e) => toast(e.message, "err"));
}

/* 全局委托：题目/错题/材料里的可点词
   - 非作答区（题干/材料/解析）：单击即查词
   - 作答区（选项）：单击=答题；长按单词=查词  */
function _wlSentence(el) {
  const holder = el.closest(".q-stem, .q-passage, .wrong-q, .opt, .pool-opt, .card-title, .q-t, .fb-panel") || {};
  return (holder.textContent || "").trim().slice(0, 160) || el.textContent;
}
function _wlInAnswer(el) { return !!(el.closest && el.closest(".opt, .pool-opt")); }

let _wlLongPress = false;
let _wlTimer = null, _wlTarget = null;
function _wlPress(e) {
  const el = e.target && e.target.closest ? e.target.closest(".wl") : null;
  if (!el) return;
  _wlTarget = el;
  if (_wlTimer) clearTimeout(_wlTimer);
  _wlTimer = setTimeout(() => {
    _wlLongPress = true;
    openWordCard(el.dataset.w, _wlSentence(el));
  }, 550);
}
function _wlRelease() {
  if (_wlTimer) { clearTimeout(_wlTimer); _wlTimer = null; }
  _wlTarget = null;
}
["pointerdown", "mousedown"].forEach((ev) => document.addEventListener(ev, _wlPress, true));
["pointerup", "pointercancel", "mouseup"].forEach((ev) => document.addEventListener(ev, _wlRelease, true));

/* 双击任意可查词（包括选项里）：PC 上单击答题、双击单词查词，不争执 */
document.addEventListener("dblclick", (e) => {
  const el = e.target && e.target.closest ? e.target.closest(".wl") : null;
  if (!el) return;
  e.preventDefault(); e.stopPropagation();
  openWordCard(el.dataset.w, _wlSentence(el));
}, true);

document.addEventListener("click", (e) => {
  const el = e.target && e.target.closest ? e.target.closest(".wl") : null;
  if (!el) return;
  if (_wlLongPress) { _wlLongPress = false; e.preventDefault(); e.stopPropagation(); return; }
  if (_wlInAnswer(el)) return;   // 选项内单击→交给按钮答题
  e.preventDefault(); e.stopPropagation();
  openWordCard(el.dataset.w, _wlSentence(el));
}, true);


/* ---------------- 皮肤选择器（顶栏 palette 按钮） ---------------- */
function openThemePicker() {
  const cur = theme.get();
  const pref = (k, d) => { try { return localStorage.getItem(k) || d; } catch (e) { return d; } };
  const illus = pref("vf_ws_illus", "full"), motion = pref("vf_ws_motion", "normal"), font = pref("vf_ws_font", "normal");
  const seg = (key, label, curV, opts) => '<div class="ws-setting-row"><span>' + label + '</span><span class="ws-seg" data-ws-key="' + key + '">'
    + opts.map((o) => '<button type="button" data-ws-val="' + o[0] + '" class="' + (curV === o[0] ? "on" : "") + '">' + o[1] + '</button>').join("")
    + '</span></div>';
  const mask = document.createElement("div");
  mask.className = "modal-mask";
  mask.innerHTML = '<div class="modal theme-modal" role="dialog" aria-modal="true" aria-label="设置与主题"><div class="flex-between mb14"><b>' + icon("palette", 16) + " 设置与主题</b>"
    + '<button class="icon-btn" id="tmClose" aria-label="关闭">' + icon("x", 16) + "</button></div>"
    + '<div class="ws-theme-grid">' + THEMES.map((t) =>
      '<button type="button" class="ws-theme-card' + (t.key === cur ? " on" : "") + '" data-t="' + t.key + '" aria-pressed="' + (t.key === cur) + '">'
      + '<span class="ws-theme-sw" style="background:' + t.bg + ';border-color:' + t.chip + '"><i style="background:' + t.chip + '"></i></span>'
      + '<span>' + t.name + "</span></button>").join("") + "</div>"
    + seg("illus", "插画背景", illus, [["full", "完整"], ["lean", "精简"], ["off", "关闭"]])
    + seg("motion", "装饰动效", motion, [["normal", "正常"], ["off", "减少"]])
    + seg("font", "文字大小", font, [["normal", "标准"], ["large", "大字"]])
    + '<div class="fs12 faint mt10" style="margin-top:10px">主题只换配色与背景；选择会记住。</div></div>';
  document.body.appendChild(mask);
  const prevFocus = document.activeElement;
  const close = () => { mask.remove(); document.removeEventListener("keydown", onEsc); if (prevFocus && prevFocus.focus) prevFocus.focus(); };
  mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
  const onEsc = (e) => { if (e.key === "Escape") close(); };
  document.addEventListener("keydown", onEsc);
  mask.querySelector("#tmClose").onclick = close;
  const first = mask.querySelector(".ws-theme-card.on") || mask.querySelector("#tmClose");
  if (first) first.focus();
  mask.querySelectorAll(".ws-theme-card").forEach((b) => {
    b.onclick = () => {
      theme.set(b.dataset.t);
      mask.querySelectorAll(".ws-theme-card").forEach((x) => { x.classList.toggle("on", x === b); x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      toast("已切换：" + theme.name(), "");
    };
  });
  mask.querySelectorAll(".ws-seg").forEach((g) => {
    g.querySelectorAll("button").forEach((b) => {
      b.onclick = () => {
        const k = g.dataset.wsKey, v = b.dataset.wsVal;
        if (window.VocaWorkshop) VocaWorkshop.setPref(k, v);
        else { try { localStorage.setItem("vf_ws_" + k, v); } catch (e) {} }
        g.querySelectorAll("button").forEach((x) => x.classList.toggle("on", x === b));
      };
    });
  });
}
