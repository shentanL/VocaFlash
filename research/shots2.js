const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");
const SHOT = path.join(process.cwd(), "research", "shots");
fs.mkdirSync(SHOT, { recursive: true });
async function shot(browser, url, name, width, height, actions) {
  const page = await browser.newPage({ viewport: { width, height: height || Math.round(width * 0.66) } });
  page.on("pageerror", (e) => console.log("PAGE-ERR [" + name + "]:", String(e).slice(0, 300)));
  page.on("console", (m) => { if (m.type() === "error") console.log("CONSOLE-ERR [" + name + "]:", m.text().slice(0, 200)); });
  page.on("requestfailed", (r) => console.log("REQ-FAIL [" + name + "]:", r.url().slice(-50), r.failure() && r.failure().errorText));
  try {
    await page.goto("http://127.0.0.1:8300" + url, { waitUntil: "networkidle", timeout: 30000 });
    await page.waitForTimeout(1100);
    if (actions) await actions(page);
    await page.screenshot({ path: path.join(SHOT, name + ".png") });
    console.log("shot ok:", name);
  } catch (e) { console.log("shot FAIL:", name, String(e).slice(0, 180)); }
  await page.close();
}
(async () => {
  const browser = await chromium.launch({ channel: "msedge" });
  await shot(browser, "/", "home_desktop", 1440);
  await shot(browser, "/", "home_mobile", 375, 720);
  await shot(browser, "/study", "study_entry", 1440);
  await shot(browser, "/study", "study_session", 1440, 950, async (p) => { await p.click("#modeNormal").catch(() => {}); await p.waitForTimeout(1300); });
  await shot(browser, "/study", "study_flipped", 1440, 950, async (p) => {
    await p.click("#modeNormal").catch(() => {}); await p.waitForTimeout(1000);
    await p.click("#fcard").catch(() => {}); await p.waitForTimeout(900);
  });
  await shot(browser, "/practice", "practice_home", 1440);
  await shot(browser, "/practice?tab=exam", "practice_exam", 1440);
  await shot(browser, "/tutorials", "tutorials", 1440);
  await shot(browser, "/vocab", "vocab", 1440);
  await shot(browser, "/wrongs", "wrongs", 1440);
  await shot(browser, "/pronounce", "pronounce", 1440);
  await browser.close();
  console.log("ALL DONE");
})();
