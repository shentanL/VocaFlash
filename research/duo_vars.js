const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");
const OUT = path.join(process.cwd(), "research", "duolingo");
(async () => {
  const browser = await chromium.launch({ channel: "msedge" });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const fonts = new Set();
  page.on("response", async (r) => {
    const u = r.url();
    if (/.(woff2?|ttf)(\?|$)/i.test(u)) {
      fonts.add(u.split("?")[0]);
      try {
        const b = await r.body();
        const name = u.split("/").pop().split("?")[0];
        fs.writeFileSync(path.join(OUT, "fonts", name), b);
      } catch (e) {}
    }
  });
  await page.goto("https://www.duolingo.cn/", { waitUntil: "networkidle", timeout: 90000 }).catch(() => {});
  await page.waitForTimeout(6000);
  // 读运行时 CSS 变量
  const vars = await page.evaluate(() => {
    const s = getComputedStyle(document.documentElement);
    const out = {};
    for (let i = 0; i < s.length; i++) {
      const n = s[i];
      if (n.startsWith("--color")) out[n] = s.getPropertyValue(n).trim();
    }
    return out;
  });
  fs.writeFileSync(path.join(OUT, "parsed", "runtime_colors.json"), JSON.stringify(vars, null, 2), "utf8");
  // 页面实际 font-family
  const fam = await page.evaluate(() => {
    const el = document.querySelector("h1") || document.body;
    return getComputedStyle(el).fontFamily;
  });
  fs.writeFileSync(path.join(OUT, "parsed", "font_family.txt"), fam, "utf8");
  console.log("COLOR VARS:", Object.keys(vars).length);
  console.log("FONT:", fam);
  console.log("FONT FILES:", fonts.size);
  await browser.close();
})();
