const { chromium } = require("playwright");
(async () => {
  const browser = await chromium.launch({ channel: "msedge" });
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  const reqFails = [];
  const consoleErrs = [];
  page.on("console", (m) => { if (m.type() === "error") consoleErrs.push(m.text().slice(0, 250)); });
  page.on("pageerror", (e) => consoleErrs.push("PAGE: " + String(e).slice(0, 250)));
  page.on("requestfailed", (r) => reqFails.push(r.url().slice(0, 120) + " => " + (r.failure() && r.failure().errorText)));
  page.on("requestfinished", (r) => {
    if (r.url().includes("/api/speech/audio")) {
      page.evaluate(() => {}).catch(() => {});
    }
  });
  await page.goto("http://127.0.0.1:8300/vocab", { waitUntil: "networkidle", timeout: 30000 });
  await page.waitForTimeout(1400);
  await page.click(".word-card");
  await page.waitForTimeout(700);
  // 用 evaluate 直接调用 speak 并捕获 play promise 结果（绕过 UI，拿到精确错误）
  const result = await page.evaluate(async () => {
    const out = { clicks: 0 };
    const btn = document.querySelector("#mPlay");
    if (!btn) return { err: "no #mPlay button" };
    // 劫持 Audio.prototype.play 记录 reject 原因
    const orig = Audio.prototype.play;
    const log = [];
    Audio.prototype.play = function () {
      return orig.apply(this).then(
        () => { log.push("play RESOLVED " + (this.src || "").slice(0, 80)); return undefined; },
        (e) => { log.push("play REJECTED: " + e.name + " / " + e.message); throw e; }
      );
    };
    btn.click();
    await new Promise((r) => setTimeout(r, 2500));
    return { log };
  });
  console.log("AUDIO-RESULT:", JSON.stringify(result, null, 2));
  console.log("REQ-FAILS:", reqFails.length ? reqFails.join(" || ") : "none");
  console.log("CONSOLE-ERRS:", consoleErrs.length ? consoleErrs.join(" || ") : "none");
  await browser.close();
})();
