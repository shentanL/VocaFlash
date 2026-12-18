/* VocaFlash 安全工具（纯函数，无依赖）：HTML 转义与 URL scheme 白名单 */
(function (root) {
  function escapeHtml(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }
  function safeUrl(u, fallback) {
    var s = String(u == null ? "" : u).trim();
    if (!s) return fallback || "#";
    if (/^(\/(?!\/)|\.\/|\.\.\/|#)/.test(s)) return s;
    if (/^(https?:|mailto:|tel:)/i.test(s)) return s;
    return fallback || "#";
  }
  var api = { escapeHtml: escapeHtml, safeUrl: safeUrl };
  root.VocaSecurity = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
