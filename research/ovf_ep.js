const { chromium } = require("playwright");
(async () => {
  const b = await chromium.launch({ channel: "msedge" });
  const p = await b.newPage({ viewport: { width: 375, height: 740 } });
  await p.goto("http://127.0.0.1:8300/cartoon", { waitUntil: "networkidle", timeout: 40000 });
  await p.waitForTimeout(1500);
  const r = await p.evaluate(() => {
    const vw = document.documentElement.clientWidth;
    const bad = [];
    document.querySelectorAll("*").forEach((el) => {
      const rect = el.getBoundingClientRect();
      if (rect.right > vw + 2 && el.children.length === 0) {
        bad.push({ tag: el.tagName, cls: String(el.className).slice(0, 40), right: Math.round(rect.right), txt: (el.textContent || "").slice(0, 30) });
      }
    });
    return { vw, bad: bad.slice(0, 8) };
  });
  console.log(JSON.stringify(r, null, 2));
  await b.close();
})();
