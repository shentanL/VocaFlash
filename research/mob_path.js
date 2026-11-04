const { chromium } = require("playwright");
(async () => {
  const b = await chromium.launch({ channel: "msedge" });
  const p = await b.newPage({ viewport: { width: 375, height: 740 } });
  const errs = [];
  p.on("pageerror", (e) => errs.push(String(e).slice(0, 150)));
  await p.goto("http://127.0.0.1:8300/", { waitUntil: "networkidle", timeout: 30000 });
  await p.waitForTimeout(1200);
  const r = await p.evaluate(() => ({
    nodes: document.querySelectorAll(".path-node").length,
    overflow: document.documentElement.scrollWidth > document.documentElement.clientWidth,
    bottomNav: !!document.querySelector(".bottomnav"),
    mascot: !!document.querySelector(".mascot"),
  }));
  console.log("MOBILE-PATH:", JSON.stringify(r), errs.length ? errs.join("|") : "no-err");
  await b.close();
})();
