const { chromium } = require("playwright");
(async () => {
  const browser = await chromium.launch({ channel: "msedge" });
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
  page.on("pageerror", (e) => console.log("PAGE-ERR:", String(e).slice(0, 300)));
  page.on("console", (m) => { if (m.type() === "error") console.log("CONSOLE-ERR:", m.text().slice(0, 200)); });
  await page.goto("http://127.0.0.1:8300/pronounce", { waitUntil: "networkidle", timeout: 30000 });
  await page.waitForTimeout(1600);
  const r = await page.evaluate(() => {
    const ph = document.querySelector("#phZone");
    const tiles = document.querySelectorAll(".ph-tile").length;
    const emptyEls = Array.from(document.querySelectorAll(".empty")).map((e) => e.textContent.trim().slice(0, 40));
    const word = document.querySelector("#pWord") ? document.querySelector("#pWord").textContent : "N/A";
    const voices = document.querySelector("#voiceSel") ? document.querySelector("#voiceSel").options.length : 0;
    return { tiles, emptyEls, word, voices, phHtml: ph ? ph.innerHTML.slice(0, 80) : "NONE" };
  });
  console.log(JSON.stringify(r, null, 2));
  await browser.close();
})();
