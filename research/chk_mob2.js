const { chromium } = require("playwright");
(async () => {
  const b = await chromium.launch({ channel: "msedge" });
  const p = await b.newPage({ viewport: { width: 375, height: 740 } });
  const errs = [];
  p.on("pageerror", (e) => errs.push(String(e).slice(0, 120)));
  await p.goto("http://127.0.0.1:8300/cartoon", { waitUntil: "networkidle", timeout: 40000 });
  await p.waitForTimeout(1500);
  const r = await p.evaluate(() => ({
    firstEp: document.querySelector(".ep-card") ? document.querySelector(".ep-card").textContent : "NONE",
    overflow: document.documentElement.scrollWidth > document.documentElement.clientWidth,
    bottomNav: !!document.querySelector(".bottomnav"),
    epCards: document.querySelectorAll(".ep-card").length,
  }));
  console.log("MOBILE:", JSON.stringify(r), errs.length ? errs.join("|") : "no-err");
  await b.close();
})();
