const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");
const OUT = path.join(process.cwd(), "research", "shots");
(async () => {
  const browser = await chromium.launch({ channel: "msedge" });
  const page = await browser.newPage({ viewport: { width: 1440, height: 950 } });
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e).slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 150)); });
  await page.goto("http://127.0.0.1:8300/", { waitUntil: "networkidle", timeout: 30000 });
  await page.waitForTimeout(1300);
  const m = await page.evaluate(() => {
    const img = document.querySelector(".mascot");
    if (!img) return { found: false };
    return { found: true, src: img.src, w: img.clientWidth, h: img.clientHeight,
             naturalW: img.naturalWidth, naturalH: img.naturalHeight };
  });
  await page.screenshot({ path: path.join(OUT, "home_mascot.png") });
  console.log("MASCOT:", JSON.stringify(m));
  console.log("ERRORS:", errs.length ? errs.join(" || ") : "none");
  await browser.close();
})();
