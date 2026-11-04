
const { chromium } = require("playwright");
const fs = require("fs");
const SHOT = "D:\\杩滅▼浼犺緭\\VocaFlash\\research\\shots\\";
fs.mkdirSync(SHOT, { recursive: true });
async function shot(browser, url, name, width, height, actions) {
  const page = await browser.newPage({ viewport: { width, height: height || Math.round(width * 0.66) } });
  page.on("console", (m) => { if (m.type() === "error") console.log("CONSOLE-ERR [" + name + "]:", m.text().slice(0, 250)); });
  page.on("pageerror", (e) => console.log("PAGE-ERR [" + name + "]:", String(e).slice(0, 350)));
  page.on("requestfailed", (r) => console.log("REQ-FAIL [" + name + "]:", r.url().slice(-60), r.failure() && r.failure().errorText));
  try {
    await page.goto("http://127.0.0.1:8300" + url, { waitUntil: "networkidle", timeout: 30000 });
    await page.waitForTimeout(1000);
    if (actions) await actions(page);
    await page.screenshot({ path: SHOT + name + ".png" });
    console.log("shot ok:", name);
  } catch (e) { console.log("shot FAIL:", name, String(e).slice(0, 200)); }
  await page.close();
}
(async () => {
  const browser = await chromium.launch({ channel: "msedge" });
  await shot(browser, "/", "home_desktop", 1440);
  await shot(browser, "/", "home_mobile", 375, 720);
  await shot(browser, "/study", "study_entry", 1440);
  await shot(browser, "/practice", "practice_home", 1440);
  await shot(browser, "/practice?tab=exam", "practice_exam", 1440);
  await shot(browser, "/tutorials", "tutorials", 1440);
  await shot(browser, "/vocab", "vocab", 1440);
  await shot(browser, "/wrongs", "wrongs", 1440);
  await shot(browser, "/pronounce", "pronounce", 1440);
  // 浜や簰娴侊細寮€濮嬪涔?鈫?缈婚潰 鈫?璇勭骇
  await shot(browser, "/study", "study_session", 1440, 950, async (page) => {
    await page.click("#modeNormal").catch(() => {});
    await page.waitForTimeout(1200);
  });
  await shot(browser, "/study", "study_flipped", 1440, 950, async (page) => {
    await page.click("#modeNormal").catch(() => {});
    await page.waitForTimeout(1000);
    await page.click("#fcard").catch(() => {});
    await page.waitForTimeout(800);
  });
  await browser.close();
  console.log("ALL DONE");
})();

