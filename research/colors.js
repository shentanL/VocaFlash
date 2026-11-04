const { chromium } = require("playwright");
(async () => {
  const browser = await chromium.launch({ channel: "msedge" });
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  await page.goto("http://127.0.0.1:8300/", { waitUntil: "networkidle", timeout: 30000 });
  await page.waitForTimeout(1200);
  const c = await page.evaluate(() => {
    const gs = (sel, prop) => { const el = document.querySelector(sel); return el ? getComputedStyle(el)[prop] : "N/A"; };
    return {
      bodyBg: getComputedStyle(document.body).backgroundColor,
      bodyColor: getComputedStyle(document.body).color,
      navBg: getComputedStyle(document.querySelector(".topnav")).backgroundColor,
      navBorder: getComputedStyle(document.querySelector(".topnav")).borderBottomColor,
      cardBg: gs(".card", "backgroundColor"),
      cardBorder: gs(".card", "borderColor"),
      btnPrimaryBg: gs(".btn-primary", "backgroundImage"),
      btnPrimaryColor: gs(".btn-primary", "color"),
      statIconBlue: gs(".tone-blue", "backgroundColor"),
      statIconGold: gs(".tone-gold", "backgroundColor"),
      statIconGreen: gs(".tone-green", "backgroundColor"),
      statIconRed: gs(".tone-red", "backgroundColor"),
      pbarBg: gs(".pbar > div", "backgroundImage"),
      heroNumColor: gs("#dueNum", "color"),
    };
  });
  console.log(JSON.stringify(c, null, 2));
  await browser.close();
})();
