const { chromium } = require("playwright");
(async () => {
  const b = await chromium.launch({ channel: "msedge" });
  const p = await b.newPage({ viewport: { width: 375, height: 740 } });
  await p.goto("http://127.0.0.1:8300/", { waitUntil: "networkidle", timeout: 30000 });
  await p.waitForTimeout(1200);
  const r = await p.evaluate(() => {
    const el = document.querySelector("polygon");
    if (!el) return "no polygon";
    const chain = [];
    let n = el;
    while (n && chain.length < 6) {
      const rect = n.getBoundingClientRect();
      chain.push({ tag: n.tagName, cls: (n.className && typeof n.className === "string") ? n.className.slice(0, 40) : "", left: Math.round(rect.left), right: Math.round(rect.right), w: Math.round(rect.width) });
      n = n.parentElement;
    }
    return chain;
  });
  console.log(JSON.stringify(r, null, 2));
  await b.close();
})();
