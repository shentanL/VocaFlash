const { chromium } = require("playwright");
const pages = [
  ["/", "home"], ["/study", "study"], ["/practice", "practice"], ["/practice?tab=exam", "exam"],
  ["/tutorials", "tutorials"], ["/vocab", "vocab"], ["/wrongs", "wrongs"], ["/pronounce", "pronounce"],
];
(async () => {
  const browser = await chromium.launch({ channel: "msedge" });
  for (const [url, name] of pages) {
    const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
    const errs = [];
    page.on("pageerror", (e) => errs.push("PAGE: " + String(e).slice(0, 220)));
    page.on("console", (m) => { if (m.type() === "error") errs.push("CONSOLE: " + m.text().slice(0, 220)); });
    try {
      await page.goto("http://127.0.0.1:8300" + url, { waitUntil: "networkidle", timeout: 30000 });
      await page.waitForTimeout(1300);
      const has = await page.evaluate(() => ({
        h1: document.querySelector("h1") ? document.querySelector("h1").textContent.trim().slice(0, 30) : "NO-H1",
        cards: document.querySelectorAll(".card").length,
        skeletons: document.querySelectorAll(".sk").length,
        empty: !!document.querySelector(".empty"),
      }));
      console.log("[" + name + "]", JSON.stringify(has), errs.length ? "ERR: " + errs.join(" || ") : "OK");
    } catch (e) { console.log("[" + name + "] LOAD-FAIL: " + String(e).slice(0, 160)); }
    await page.close();
  }
  await browser.close();
})();
