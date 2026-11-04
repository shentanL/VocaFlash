const { chromium } = require("playwright");
(async () => {
  const browser = await chromium.launch({ channel: "msedge" });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text().slice(0, 150)); });
  page.on("pageerror", (e) => errors.push("PAGE: " + String(e).slice(0, 200)));
  await page.goto("http://127.0.0.1:8300/", { waitUntil: "networkidle", timeout: 30000 });
  await page.waitForTimeout(1200);
  const data = await page.evaluate(() => {
    const cs = (sel, prop) => { const el = document.querySelector(sel); return el ? getComputedStyle(el)[prop] : "N/A"; };
    const bodyFont = getComputedStyle(document.body).fontFamily;
    const h1Font = document.querySelector("h1") ? getComputedStyle(document.querySelector("h1")).fontFamily : "N/A";
    return {
      bodyFont, h1Font,
      brand: document.querySelector(".brand") ? document.querySelector(".brand").textContent.trim() : "N/A",
      hero: !!document.querySelector(".hero"),
      stats: document.querySelectorAll(".stat").length,
      quick: document.querySelectorAll(".quick-card").length,
      weekBars: document.querySelectorAll(".week-bar").length,
      streak: document.querySelector("#navStreakNum") ? document.querySelector("#navStreakNum").textContent : "N/A",
      btnBg: cs(".btn-primary", "backgroundImage"),
      cardRadius: cs(".card", "borderRadius"),
      btnBorderBottom: cs(".btn-primary", "borderBottomWidth"),
      navHeight: cs(".topnav", "height"),
      bodyBg: getComputedStyle(document.body).backgroundImage,
      title: document.title,
    };
  });
  console.log(JSON.stringify(data, null, 2));
  console.log("ERRORS:", errors.length ? errors.join(" || ") : "none");
  // 移动端检查横向滚动
  const pageM = await browser.newPage({ viewport: { width: 375, height: 720 } });
  await pageM.goto("http://127.0.0.1:8300/", { waitUntil: "networkidle", timeout: 30000 });
  await pageM.waitForTimeout(1200);
  const mob = await pageM.evaluate(() => ({
    scrollW: document.documentElement.scrollWidth,
    clientW: document.documentElement.clientWidth,
    bottomNav: !!document.querySelector(".bottomnav"),
    overflowX: document.documentElement.scrollWidth > document.documentElement.clientWidth,
  }));
  console.log("MOBILE:", JSON.stringify(mob));
  await browser.close();
})();
