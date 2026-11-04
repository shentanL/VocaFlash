const { chromium } = require("playwright");
(async () => {
  const b = await chromium.launch({ channel: "msedge" });
  const p = await b.newPage({ viewport: { width: 375, height: 740 } });
  await p.goto("http://127.0.0.1:8300/cartoon", { waitUntil: "networkidle", timeout: 40000 });
  await p.waitForTimeout(2000);
  const r = await p.evaluate(() => {
    const vw = document.documentElement.clientWidth;
    const doc = { sw: document.documentElement.scrollWidth, cw: vw };
    const bad = [];
    document.querySelectorAll("*").forEach((el) => {
      const rect = el.getBoundingClientRect();
      if (rect.right > vw + 1) {
        bad.push({ tag: el.tagName, cls: String(el.className).slice(0, 50), right: Math.round(rect.right), left: Math.round(rect.left), w: Math.round(rect.width) });
      }
    });
    return { doc, count: bad.length, bad: bad.slice(0, 10) };
  });
  console.log(JSON.stringify(r, null, 2));
  await b.close();
})();
