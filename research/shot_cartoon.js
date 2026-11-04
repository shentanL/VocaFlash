const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const b = await chromium.launch({ channel: "msedge" });
  const p = await b.newPage({ viewport: { width: 1440, height: 950 } });
  await p.goto("http://127.0.0.1:8300/cartoon", { waitUntil: "networkidle", timeout: 30000 });
  await p.waitForTimeout(800);
  await p.fill("#q", "royal promise");
  await p.click("#goBtn");
  await p.waitForTimeout(1500);
  await p.click('[data-act="play"]');
  await p.waitForTimeout(1200);
  await p.screenshot({ path: path.join(process.cwd(), "research", "shots", "cartoon_play.png") });
  // 移动端
  const pm = await b.newPage({ viewport: { width: 375, height: 740 } });
  await pm.goto("http://127.0.0.1:8300/cartoon", { waitUntil: "networkidle", timeout: 30000 });
  await pm.waitForTimeout(1000);
  const mo = await pm.evaluate(() => ({
    overflow: document.documentElement.scrollWidth > document.documentElement.clientWidth,
    inputW: document.querySelector("#q") ? document.querySelector("#q").clientWidth : 0,
    bottomNav: !!document.querySelector(".bottomnav"),
  }));
  console.log("MOBILE:", JSON.stringify(mo));
  await b.close();
})();
