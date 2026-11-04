const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");
const SHOT = path.join(process.cwd(), "research", "shots");
(async () => {
  const browser = await chromium.launch({ channel: "msedge" });
  const errs = [];
  const page = await browser.newPage({ viewport: { width: 1440, height: 950 } });
  page.on("pageerror", (e) => errs.push(String(e).slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 150)); });
  await page.goto("http://127.0.0.1:8300/", { waitUntil: "networkidle", timeout: 30000 });
  await page.waitForTimeout(1400);
  const home = await page.evaluate(() => ({
    nodes: document.querySelectorAll(".path-node").length,
    bubbles: Array.from(document.querySelectorAll(".node-bubble")).map((b) => b.className),
    dg: document.querySelector("#dgNum") ? document.querySelector("#dgNum").textContent : "N/A",
    navXP: document.querySelector("#navXP") ? document.querySelector("#navXP").textContent : "N/A",
    mascot: !!document.querySelector(".mascot"),
    studySub: document.querySelector("#studyNode .node-sub") ? document.querySelector("#studyNode .node-sub").textContent : "N/A",
  }));
  await page.screenshot({ path: path.join(SHOT, "home_path.png") });
  console.log("HOME:", JSON.stringify(home));
  // 进学习会话，答对看 XP
  await page.goto("http://127.0.0.1:8300/study", { waitUntil: "networkidle", timeout: 30000 });
  await page.waitForTimeout(800);
  await page.click("#modeNormal").catch(() => {});
  await page.waitForTimeout(1200);
  await page.click("#fcard").catch(() => {});
  await page.waitForTimeout(500);
  const xpBefore = await page.evaluate(() => xp.today());
  await page.click(".rate-btn.r-yes").catch(() => {});
  await page.waitForTimeout(900);
  const xpAfter = await page.evaluate(() => ({ today: xp.today(), total: xp.total(), nav: document.querySelector("#navXP") ? document.querySelector("#navXP").textContent : "N/A" }));
  console.log("XP before/after:", xpBefore, "->", JSON.stringify(xpAfter));
  console.log("ERRORS:", errs.length ? errs.join(" || ") : "none");
  await browser.close();
})();
