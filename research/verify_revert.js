const { chromium } = require("playwright");
(async () => {
  const b = await chromium.launch({ channel: "msedge" });
  const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const errs = [];
  p.on("pageerror", (e) => errs.push(String(e).slice(0, 180)));
  p.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 120)); });
  await p.goto("http://127.0.0.1:8300/", { waitUntil: "networkidle", timeout: 30000 });
  await p.waitForTimeout(1300);
  const r = await p.evaluate(() => ({
    bodyBg: getComputedStyle(document.body).backgroundColor,
    bodyColor: getComputedStyle(document.body).color,
    mascot: !!document.querySelector(".mascot"),
    pathNodes: document.querySelectorAll(".path-node").length,
    navXP: !!document.querySelector("#navXP"),
    hero: !!document.querySelector(".hero"),
    statCards: document.querySelectorAll(".stat").length,
    quickCards: document.querySelectorAll(".quick-card").length,
  }));
  console.log(JSON.stringify(r, null, 2));
  console.log("ERRORS:", errs.length ? errs.join(" || ") : "none");
  await b.close();
})();
