const { chromium } = require("playwright");
(async () => {
  const b = await chromium.launch({ channel: "msedge" });
  const p = await b.newPage({ viewport: { width: 375, height: 740 } });
  await p.goto("http://127.0.0.1:8300/", { waitUntil: "networkidle", timeout: 30000 });
  await p.waitForTimeout(1200);
  const r = await p.evaluate(() => {
    const vw = document.documentElement.clientWidth;
    const bad = [];
    document.querySelectorAll("*").forEach((el) => {
      const rect = el.getBoundingClientRect();
      if (rect.right > vw + 2 || rect.left < -2) {
        const tag = el.tagName.toLowerCase();
        const cls = el.className && typeof el.className === "string" ? el.className.slice(0, 50) : "";
        if (el.children.length === 0 || cls.includes("node") || cls.includes("chip") || cls.includes("path") || cls.includes("goal")) {
          bad.push({ tag, cls, right: Math.round(rect.right), left: Math.round(rect.left), w: Math.round(rect.width), txt: (el.textContent || "").slice(0, 24) });
        }
      }
    });
    return { vw, count: bad.length, bad: bad.slice(0, 14) };
  });
  console.log(JSON.stringify(r, null, 2));
  await b.close();
})();
