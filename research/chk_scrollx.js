const { chromium } = require("playwright");
(async () => {
  const b = await chromium.launch({ channel: "msedge" });
  const p = await b.newPage({ viewport: { width: 375, height: 740 } });
  await p.goto("http://127.0.0.1:8300/cartoon", { waitUntil: "networkidle", timeout: 40000 });
  await p.waitForTimeout(1800);
  const r = await p.evaluate(async () => {
    window.scrollTo(999, 0);
    await new Promise((r) => setTimeout(r, 300));
    return { scrollX: window.scrollX, canHScroll: window.scrollX > 0 };
  });
  console.log(JSON.stringify(r));
  await b.close();
})();
