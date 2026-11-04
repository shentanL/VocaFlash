const { chromium } = require("playwright");
(async () => {
  const b = await chromium.launch({ channel: "msedge" });
  const p = await b.newPage({ viewport: { width: 375, height: 740 } });
  await p.goto("http://127.0.0.1:8300/cartoon", { waitUntil: "networkidle", timeout: 40000 });
  await p.waitForTimeout(1500);
  const r = await p.evaluate(() => {
    const vw = document.documentElement.clientWidth;
    const bad = [];
    document.querySelectorAll(".show-head, .show-name, .show-meta, .show-card, .ep-grid, .wrap, #app, .page-head").forEach((el) => {
      const rect = el.getBoundingClientRect();
      if (rect.right > vw + 2) bad.push({ cls: el.className, right: Math.round(rect.right), w: Math.round(rect.width), scrollW: el.scrollWidth });
    });
    return { vw, bad };
  });
  console.log(JSON.stringify(r, null, 2));
  await b.close();
})();
