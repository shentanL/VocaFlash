const { chromium } = require("playwright");
(async () => {
  const b = await chromium.launch({ channel: "msedge" });
  const p = await b.newPage({ viewport: { width: 375, height: 740 } });
  await p.goto("http://127.0.0.1:8300/", { waitUntil: "networkidle", timeout: 30000 });
  await p.waitForTimeout(1200);
  const r = await p.evaluate(() => {
    const out = [];
    document.querySelectorAll("polygon, line, rect, circle, path").forEach((el) => {
      const rect = el.getBoundingClientRect();
      if (rect.right > 377) {
        const chain = [];
        let n = el;
        while (n && chain.length < 5) {
          const rr = n.getBoundingClientRect();
          chain.push(n.tagName + "." + (n.className && typeof n.className === "string" ? n.className.slice(0, 30) : "") + "@" + Math.round(rr.left) + "-" + Math.round(rr.right));
          n = n.parentElement;
        }
        out.push({ el: el.tagName, chain });
      }
    });
    return out;
  });
  console.log(JSON.stringify(r, null, 2));
  await b.close();
})();
