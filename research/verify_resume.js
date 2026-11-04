const { chromium } = require("playwright");
(async () => {
  const b = await chromium.launch({ channel: "msedge" });
  const errs = [];
  const p = await b.newPage({ viewport: { width: 1440, height: 950 } });
  p.on("pageerror", (e) => errs.push(String(e).slice(0, 180)));
  p.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 120)); });
  await p.goto("http://127.0.0.1:8300/cartoon", { waitUntil: "networkidle", timeout: 40000 });
  await p.waitForTimeout(1200);
  // 注入两集进度：冒险时光 S01E02 看到 300s；咱们裸熊 S01E01 看完
  await p.evaluate(() => {
    const set = (k, v) => localStorage.setItem("vf_ep_" + encodeURIComponent(k), JSON.stringify(v));
    set("adventure_time|adventure_time/AT_S01E02.mp4", { t: 300, d: 684, at: Date.now(), done: false });
    set("we_bare_bears|we_bare_bears/we_bare_bears_S1E01.mp4", { t: 700, d: 700, at: Date.now() - 1000, done: true });
  });
  await p.reload({ waitUntil: "networkidle", timeout: 40000 });
  await p.waitForTimeout(1500);
  const r1 = await p.evaluate(() => ({
    continueText: document.querySelector("#continueCard") ? document.querySelector("#continueCard").textContent.trim().slice(0, 70) : "NONE",
    atFlag: document.querySelector('.ep-card[data-show="adventure_time"][data-ep="adventure_time/AT_S01E02.mp4"] .ep-flag') ? document.querySelector('.ep-card[data-show="adventure_time"][data-ep="adventure_time/AT_S01E02.mp4"] .ep-flag').textContent : "NONE",
    wbbDone: document.querySelector('.ep-card[data-show="we_bare_bears"][data-ep="we_bare_bears/we_bare_bears_S1E01.mp4"] .ep-flag') ? document.querySelector('.ep-card[data-show="we_bare_bears"][data-ep="we_bare_bears/we_bare_bears_S1E01.mp4"] .ep-flag').textContent : "NONE",
    doneFlag: !!document.querySelector('.ep-card[data-show="we_bare_bears"][data-ep="we_bare_bears/we_bare_bears_S1E01.mp4"] .ep-flag.done'),
  }));
  // 点继续观看 → 应播放 AT_S01E02 并 seek 到 300
  await p.click("#continueCard");
  await p.waitForTimeout(1800);
  const r2 = await p.evaluate(() => {
    const v = document.querySelector("#playerZone video");
    return { src: v ? v.getAttribute("src") : "NONE", ct: v ? Math.round(v.currentTime) : -1 };
  });
  console.log("CONTINUE:", JSON.stringify(r1));
  console.log("PLAY:", JSON.stringify(r2));
  console.log("ERRORS:", errs.length ? errs.join(" || ") : "none");
  await b.close();
})();
