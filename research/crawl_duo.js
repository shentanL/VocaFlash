const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");
const OUT = path.join(process.cwd(), "research", "duolingo");
fs.mkdirSync(OUT, { recursive: true });
(async () => {
  const browser = await chromium.launch({ channel: "msedge" });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, userAgent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36" });
  const resources = new Set();
  const errors = [];
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text().slice(0, 150)); });
  page.on("pageerror", (e) => errors.push("PAGE: " + String(e).slice(0, 200)));
  page.on("response", (r) => {
    const u = r.url();
    if (/.(css|js|png|jpg|jpeg|webp|svg|woff2?|ttf|otf|gif)(\?|$)/i.test(u)) resources.add(u.split("?")[0]);
  });
  let status = "n/a";
  try {
    const resp = await page.goto("https://www.duolingo.cn/", { waitUntil: "domcontentloaded", timeout: 60000 });
    status = resp ? resp.status() : "no-resp";
    await page.waitForTimeout(5000);
  } catch (e) { errors.push("GOTO: " + String(e).slice(0, 250)); }
  await page.screenshot({ path: path.join(OUT, "duolingo_top.png") }).catch(() => {});
  await page.screenshot({ path: path.join(OUT, "duolingo_full.png"), fullPage: true }).catch(() => {});
  const info = await page.evaluate(() => ({
    title: document.title,
    lang: document.documentElement.lang,
    h1: Array.from(document.querySelectorAll("h1")).map(h => h.textContent.trim().slice(0, 60)).slice(0, 5),
    h2: Array.from(document.querySelectorAll("h2")).map(h => h.textContent.trim().slice(0, 60)).slice(0, 8),
    bodyTextLen: document.body.innerText.length,
    bodyText: document.body.innerText.slice(0, 1500),
    links: Array.from(document.querySelectorAll("a[href]")).map(a => a.href).filter(h => h.includes("duolingo")).slice(0, 20),
    cssLinks: Array.from(document.querySelectorAll('link[rel="stylesheet"]')).map(l => l.href),
    colors: (() => {
      const cs = getComputedStyle(document.body);
      return { bg: cs.backgroundColor, color: cs.color, font: cs.fontFamily };
    })(),
  }));
  fs.writeFileSync(path.join(OUT, "info.json"), JSON.stringify(info, null, 2), "utf8");
  fs.writeFileSync(path.join(OUT, "resources.txt"), Array.from(resources).join("\n"), "utf8");
  fs.writeFileSync(path.join(OUT, "errors.txt"), errors.join("\n"), "utf8");
  console.log("STATUS:", status);
  console.log("TITLE:", info.title);
  console.log("RESOURCES:", resources.size);
  console.log("ERRORS:", errors.length);
  console.log("BODY-LEN:", info.bodyTextLen);
  await browser.close();
})();
