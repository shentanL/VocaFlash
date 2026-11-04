const { chromium } = require("playwright");
(async () => {
  const b = await chromium.launch({ channel: "msedge" });
  const errs = [];
  const p = await b.newPage({ viewport: { width: 1440, height: 950 } });
  p.on("pageerror", (e) => errs.push(String(e).slice(0, 180)));
  p.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 120)); });
  await p.goto("http://127.0.0.1:8300/cartoon", { waitUntil: "networkidle", timeout: 40000 });
  await p.waitForTimeout(1600);
  const order = await p.evaluate(() => Array.from(document.querySelectorAll(".show-card .show-name")).map((el) => el.textContent.trim().split(" ")[0]));
  // 播放一集并快进，验证进度保存
  await p.click('.ep-card[data-show="adventure_time"][data-ep="adventure_time/AT_S01E01.mp4"]');
  await p.waitForTimeout(1500);
  const v = await p.$("#playerZone video");
  if (v) {
    await v.evaluate((el) => { el.currentTime = 120; el.dispatchEvent(new Event("timeupdate")); });
    await p.waitForTimeout(800);
  }
  await p.reload({ waitUntil: "networkidle", timeout: 40000 });
  await p.waitForTimeout(1600);
  const r = await p.evaluate(() => ({
    continueCard: !!document.querySelector("#continueCard"),
    continueText: document.querySelector("#continueCard") ? document.querySelector("#continueCard").textContent.trim().slice(0, 60) : "NONE",
    epFlag: document.querySelector('.ep-card[data-show="adventure_time"][data-ep="adventure_time/AT_S01E01.mp4"] .ep-flag') ? document.querySelector('.ep-card[data-show="adventure_time"][data-ep="adventure_time/AT_S01E01.mp4"] .ep-flag').textContent : "NONE",
  }));
  console.log("ORDER:", JSON.stringify(order));
  console.log("RESUME:", JSON.stringify(r));
  console.log("ERRORS:", errs.length ? errs.join(" || ") : "none");
  await b.close();
})();
